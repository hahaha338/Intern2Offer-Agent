from __future__ import annotations

import re

from ..models import JDAnalysis
from ..services.llm_service import LLMError, LLMService, as_str, as_str_list
from ..skill_taxonomy import INTERVIEW_TOPICS
from ..text_utils import compact_text, detect_domain, find_skills, split_sentences


class JDAnalysisAgent:
    bonus_keywords = ["优先", "加分", "更佳", "熟悉者优先", "有经验者优先", "了解"]
    required_keywords = ["要求", "熟悉", "掌握", "精通", "具备", "能够", "负责", "参与"]
    responsibility_keywords = ["负责", "参与", "完成", "开发", "设计", "维护", "优化", "调试", "验证"]

    def analyze(self, raw_jd: str, company: str = "", position: str = "", llm: LLMService | None = None) -> JDAnalysis:
        text = raw_jd.strip()
        fallback_note = ""
        fallback_source = "rules"
        if llm and llm.is_enabled():
            try:
                return self._analyze_with_llm(text, company, position, llm)
            except LLMError as exc:
                fallback_source = "rules_fallback"
                fallback_note = str(exc)
        skills = find_skills(text)
        required, bonus = self._split_required_bonus(text, skills)
        responsibilities = self._responsibilities(text)
        domain = detect_domain(skills, text)
        interview_topics = self._interview_topics(required + bonus)
        hidden = self._hidden_requirements(required + bonus, domain)
        difficulty = self._difficulty(required, bonus, responsibilities)
        priority = self._preparation_priority(required, bonus)
        return JDAnalysis(
            company=company.strip() or "未填写公司",
            position=position.strip() or "未填写岗位",
            raw_jd=text,
            position_domain=domain,
            required_skills=required,
            bonus_skills=bonus,
            responsibilities=responsibilities,
            hidden_requirements=hidden,
            interview_topics=interview_topics,
            resume_keywords=required[:8] + [skill for skill in bonus[:5] if skill not in required],
            difficulty=difficulty,
            preparation_priority=priority,
            analysis_source=fallback_source,
            analysis_note=fallback_note,
        )

    def _analyze_with_llm(self, text: str, company: str, position: str, llm: LLMService) -> JDAnalysis:
        system_prompt = (
            "你是一个嵌入式校招 JD 分析 Agent。"
            "请把岗位 JD 分析为严格 JSON，不要输出 Markdown。"
            "字段必须包括：position_domain, required_skills, bonus_skills, responsibilities, "
            "hidden_requirements, interview_topics, resume_keywords, difficulty, preparation_priority。"
            "数组字段必须是字符串数组。difficulty 只能是 低、中、高 之一。"
            "请区分必备技能和加分技能，并识别岗位隐含要求。"
        )
        user_prompt = f"公司：{company or '未填写'}\n岗位：{position or '未填写'}\nJD：\n{text}"
        payload = llm.chat_json(system_prompt, user_prompt)
        rule_skills = find_skills(text)
        required = as_str_list(payload.get("required_skills"))
        bonus = as_str_list(payload.get("bonus_skills"))
        for skill in rule_skills:
            if skill not in required and skill not in bonus:
                required.append(skill)
        domain = as_str(payload.get("position_domain")) or detect_domain(required + bonus, text)
        responsibilities = as_str_list(payload.get("responsibilities")) or self._responsibilities(text)
        interview_topics = as_str_list(payload.get("interview_topics")) or self._interview_topics(required + bonus)
        hidden = as_str_list(payload.get("hidden_requirements")) or self._hidden_requirements(required + bonus, domain)
        difficulty = as_str(payload.get("difficulty")) or self._difficulty(required, bonus, responsibilities)
        if difficulty not in {"低", "中", "高"}:
            difficulty = self._difficulty(required, bonus, responsibilities)
        priority = as_str_list(payload.get("preparation_priority")) or self._preparation_priority(required, bonus)
        resume_keywords = as_str_list(payload.get("resume_keywords")) or required[:8] + [
            skill for skill in bonus[:5] if skill not in required
        ]
        return JDAnalysis(
            company=company.strip() or "未填写公司",
            position=position.strip() or "未填写岗位",
            raw_jd=text,
            position_domain=domain,
            required_skills=required,
            bonus_skills=bonus,
            responsibilities=responsibilities[:10],
            hidden_requirements=hidden[:10],
            interview_topics=interview_topics[:14],
            resume_keywords=resume_keywords[:12],
            difficulty=difficulty,
            preparation_priority=priority[:10],
            analysis_source="api",
            analysis_note=f"API 模型调用成功：{llm.model}",
        )

    def _split_required_bonus(self, text: str, skills: list[str]) -> tuple[list[str], list[str]]:
        required: list[str] = []
        bonus: list[str] = []
        fragments = [fragment.strip() for fragment in re.split(r"[，,；;\n。]+", text) if fragment.strip()]
        for fragment in fragments:
            fragment_skills = find_skills(fragment)
            if not fragment_skills:
                continue
            if any(keyword in fragment for keyword in self.bonus_keywords):
                for skill in fragment_skills:
                    if skill not in bonus:
                        bonus.append(skill)
            else:
                for skill in fragment_skills:
                    if skill not in required:
                        required.append(skill)
        for skill in skills:
            if skill not in required and skill not in bonus:
                required.append(skill)
        required = [skill for skill in required if skill not in bonus]
        return required, bonus

    def _responsibilities(self, text: str) -> list[str]:
        sentences = split_sentences(text)
        result = [
            compact_text(sentence, 100)
            for sentence in sentences
            if any(keyword in sentence for keyword in self.responsibility_keywords)
        ]
        return result[:8]

    def _interview_topics(self, skills: list[str]) -> list[str]:
        topics: list[str] = []
        for skill in skills:
            topics.extend(INTERVIEW_TOPICS.get(skill, []))
        return list(dict.fromkeys(topics))[:12]

    def _hidden_requirements(self, skills: list[str], domain: str) -> list[str]:
        requirements = ["能清晰说明问题定位过程和工程取舍。"]
        if "C" in skills or "C++" in skills:
            requirements.append("需要扎实的内存、指针、编译和调试基础。")
        if {"Linux", "Linux 驱动", "设备树"} & set(skills):
            requirements.append("需要理解 Linux 设备模型和内核态调试方式。")
        if {"FreeRTOS", "RTOS", "中断", "DMA"} & set(skills):
            requirements.append("需要理解并发、实时性、中断和资源同步。")
        if "MCU" in domain or "外设" in domain:
            requirements.append("需要能结合手册、波形和日志定位硬件接口问题。")
        return list(dict.fromkeys(requirements))

    def _difficulty(self, required: list[str], bonus: list[str], responsibilities: list[str]) -> str:
        score = len(required) + len(bonus) * 0.5 + len(responsibilities) * 0.3
        if score >= 13:
            return "高"
        if score >= 7:
            return "中"
        return "低"

    def _preparation_priority(self, required: list[str], bonus: list[str]) -> list[str]:
        priorities = [f"优先准备 {skill} 的项目证据和常见面试题。" for skill in required[:5]]
        priorities.extend(f"将 {skill} 作为加分项补充了解。" for skill in bonus[:3])
        return priorities
