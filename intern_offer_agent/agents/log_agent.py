from __future__ import annotations

from ..models import InternLogAnalysis
from ..services.llm_service import LLMError, LLMService, as_str, as_str_list
from ..text_utils import compact_text, detect_domain, find_skills, split_sentences, today_iso


class InternLogAgent:
    problem_keywords = ["问题", "异常", "不稳定", "失败", "报错", "丢包", "卡死", "崩溃", "遇到", "无法"]
    solution_keywords = ["解决", "修复", "定位", "发现", "调整", "修改", "优化", "通过", "使用", "分析", "排查"]
    result_keywords = ["完成", "实现", "正常", "稳定", "成功", "提升", "降低", "通过", "恢复", "减少"]

    def analyze(self, raw_text: str, log_date: str | None = None, llm: LLMService | None = None) -> InternLogAnalysis:
        text = raw_text.strip()
        fallback_note = ""
        fallback_source = "rules"
        if llm and llm.is_enabled():
            try:
                return self._analyze_with_llm(text, log_date, llm)
            except LLMError as exc:
                fallback_source = "rules_fallback"
                fallback_note = str(exc)
        sentences = split_sentences(text)
        skills = find_skills(text)
        domain = detect_domain(skills, text)
        task = self._extract_task(sentences, skills)
        problem = self._extract_by_keywords(sentences, self.problem_keywords)
        solution = self._extract_by_keywords(sentences, self.solution_keywords)
        result = self._extract_by_keywords(sentences, self.result_keywords)
        missing = self._missing_questions(problem, solution, result, text)
        resume_bullet = self._resume_bullet(task, problem, solution, result, skills)
        interview_value = self._interview_value(domain, skills, problem)
        return InternLogAnalysis(
            date=log_date or today_iso(),
            raw_text=text,
            task=task,
            domain=domain,
            skills=skills,
            problem=problem,
            solution=solution,
            result=result,
            interview_value=interview_value,
            resume_bullet_candidate=resume_bullet,
            missing_info_questions=missing,
            analysis_source=fallback_source,
            analysis_note=fallback_note,
        )

    def _analyze_with_llm(self, text: str, log_date: str | None, llm: LLMService) -> InternLogAnalysis:
        system_prompt = (
            "你是一个面向嵌入式实习复盘和秋招准备的日志分析 Agent。"
            "请把用户的中文实习日志整理为严格 JSON，不要输出 Markdown。"
            "字段必须包括：task, domain, skills, problem, solution, result, "
            "interview_value, resume_bullet_candidate, missing_info_questions。"
            "skills 必须是字符串数组，missing_info_questions 必须是字符串数组。"
            "重点识别 C/C++、STM32、RTOS、Linux 驱动、UART、SPI、I2C、CAN、中断、DMA、调试工具等嵌入式能力。"
        )
        user_prompt = f"日期：{log_date or today_iso()}\n实习日志：\n{text}"
        payload = llm.chat_json(system_prompt, user_prompt)
        llm_skills = as_str_list(payload.get("skills"))
        rule_skills = find_skills(text)
        skills = list(dict.fromkeys([*llm_skills, *rule_skills]))
        domain = as_str(payload.get("domain")) or detect_domain(skills, text)
        problem = as_str(payload.get("problem"))
        solution = as_str(payload.get("solution"))
        result = as_str(payload.get("result"))
        missing = as_str_list(payload.get("missing_info_questions"))
        if not missing:
            missing = self._missing_questions(problem, solution, result, text)
        return InternLogAnalysis(
            date=log_date or today_iso(),
            raw_text=text,
            task=as_str(payload.get("task")) or self._extract_task(split_sentences(text), skills),
            domain=domain,
            skills=skills,
            problem=problem,
            solution=solution,
            result=result,
            interview_value=as_str(payload.get("interview_value")) or self._interview_value(domain, skills, problem),
            resume_bullet_candidate=as_str(payload.get("resume_bullet_candidate"))
            or self._resume_bullet(as_str(payload.get("task")), problem, solution, result, skills),
            missing_info_questions=missing,
            analysis_source="api",
            analysis_note=f"API 模型调用成功：{llm.model}",
        )

    def _extract_task(self, sentences: list[str], skills: list[str]) -> str:
        if not sentences:
            return ""
        first = sentences[0]
        for prefix in ["今天", "今日", "上午", "下午", "晚上", "本周"]:
            first = first.removeprefix(prefix)
        if skills and len(first) < 15:
            return f"围绕 {', '.join(skills[:4])} 进行开发或调试"
        return compact_text(first, 80)

    def _extract_by_keywords(self, sentences: list[str], keywords: list[str]) -> str:
        selected = [sentence for sentence in sentences if any(keyword in sentence for keyword in keywords)]
        return "；".join(compact_text(sentence, 90) for sentence in selected[:3])

    def _missing_questions(self, problem: str, solution: str, result: str, text: str) -> list[str]:
        questions: list[str] = []
        if not problem:
            questions.append("这条日志里还缺少明确问题，可以补充遇到的 bug、异常现象或性能瓶颈。")
        if not solution:
            questions.append("可以补充你具体如何定位和解决问题，例如使用了哪些工具、断点或日志。")
        if not result:
            questions.append("可以补充最终结果，例如是否恢复正常、性能提升多少、是否通过测试。")
        if not any(char.isdigit() for char in text):
            questions.append("如果有量化结果，建议补充耗时、频率、丢包率、内存占用或性能指标。")
        return questions

    def _resume_bullet(
        self,
        task: str,
        problem: str,
        solution: str,
        result: str,
        skills: list[str],
    ) -> str:
        skill_text = "、".join(skills[:5]) if skills else "嵌入式相关模块"
        parts = [f"围绕 {skill_text} 完成{task}"]
        if problem:
            parts.append(f"定位{compact_text(problem, 48)}")
        if solution:
            parts.append(f"并通过{compact_text(solution, 48)}完成修复或优化")
        if result:
            parts.append(f"最终{compact_text(result, 48)}")
        return "，".join(parts) + "。"

    def _interview_value(self, domain: str, skills: list[str], problem: str) -> str:
        if problem:
            return f"适合作为{domain}方向的问题定位与调试案例，关键词：{', '.join(skills[:6]) or '嵌入式'}。"
        return f"适合作为{domain}方向的经历素材，但需要补充问题、行动和结果后再用于面试。"
