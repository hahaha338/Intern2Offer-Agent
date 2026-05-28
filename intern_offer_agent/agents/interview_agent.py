from __future__ import annotations

from typing import Any

from ..models import InterviewMaterial
from ..services.llm_service import LLMError, LLMService, as_str, as_str_list
from ..skill_taxonomy import INTERVIEW_TOPICS
from ..text_utils import compact_text


class InterviewMaterialAgent:
    def generate(
        self,
        job: dict[str, Any],
        logs: list[dict[str, Any]],
        report: dict[str, Any] | None = None,
        llm: LLMService | None = None,
    ) -> InterviewMaterial:
        fallback_source = "rules"
        fallback_note = ""
        if llm and llm.is_enabled():
            try:
                return self._generate_with_llm(job, logs, report, llm)
            except LLMError as exc:
                fallback_source = "rules_fallback"
                fallback_note = str(exc)
        relevant_logs = self._relevant_logs(job, logs)
        bullets = self._resume_bullets(relevant_logs)
        stories = self._star_stories(relevant_logs)
        qa = self._technical_qa(job)
        intro = self._self_intro(job, relevant_logs, report)
        follow_up = self._follow_up_questions(job, report)
        return InterviewMaterial(
            job_id=int(job["id"]),
            self_intro=intro,
            star_stories=stories,
            resume_bullets=bullets,
            technical_qa=qa,
            follow_up_questions=follow_up,
            analysis_source=fallback_source,
            analysis_note=fallback_note,
        )

    def _generate_with_llm(
        self,
        job: dict[str, Any],
        logs: list[dict[str, Any]],
        report: dict[str, Any] | None,
        llm: LLMService,
    ) -> InterviewMaterial:
        relevant_logs = self._relevant_logs(job, logs)
        system_prompt = (
            "你是一个嵌入式秋招面试素材生成 Agent。"
            "请根据目标岗位和实习日志生成严格 JSON，不要输出 Markdown。"
            "字段必须包括：self_intro, star_stories, resume_bullets, technical_qa, follow_up_questions。"
            "star_stories、resume_bullets、follow_up_questions 是字符串数组。"
            "technical_qa 是对象数组，每个对象包含 question 和 answer_hint。"
            "表达要自然、具体、适合面试，不要编造日志中不存在的量化结果。"
        )
        user_prompt = (
            f"目标岗位：{job.get('company')} - {job.get('position')}\n"
            f"岗位方向：{job.get('domain')}\n"
            f"必备技能：{', '.join(job.get('required_skills', []))}\n"
            f"加分技能：{', '.join(job.get('bonus_skills', []))}\n"
            f"相关日志：{relevant_logs}\n"
        )
        payload = llm.chat_json(system_prompt, user_prompt, temperature=0.25)
        qa = payload.get("technical_qa") or []
        normalized_qa: list[dict[str, str]] = []
        if isinstance(qa, list):
            for item in qa:
                if isinstance(item, dict):
                    question = as_str(item.get("question"))
                    answer_hint = as_str(item.get("answer_hint"))
                    if question:
                        normalized_qa.append({"question": question, "answer_hint": answer_hint})
        return InterviewMaterial(
            job_id=int(job["id"]),
            self_intro=as_str(payload.get("self_intro")) or self._self_intro(job, relevant_logs, report),
            star_stories=as_str_list(payload.get("star_stories")) or self._star_stories(relevant_logs),
            resume_bullets=as_str_list(payload.get("resume_bullets")) or self._resume_bullets(relevant_logs),
            technical_qa=normalized_qa or self._technical_qa(job),
            follow_up_questions=as_str_list(payload.get("follow_up_questions")) or self._follow_up_questions(job, report),
            analysis_source="api",
            analysis_note=f"API 模型调用成功：{llm.model}",
        )

    def _relevant_logs(self, job: dict[str, Any], logs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        target_skills = set(job.get("required_skills", []) + job.get("bonus_skills", []))
        scored = []
        for log in logs:
            overlap = target_skills & set(log.get("skills", []))
            completeness = int(bool(log.get("problem"))) + int(bool(log.get("solution"))) + int(bool(log.get("result")))
            scored.append((len(overlap) * 3 + completeness, log))
        return [log for score, log in sorted(scored, key=lambda item: item[0], reverse=True) if score > 0][:5]

    def _resume_bullets(self, logs: list[dict[str, Any]]) -> list[str]:
        bullets = [log.get("resume_bullet", "") for log in logs if log.get("resume_bullet")]
        return bullets[:6] or ["请先补充与目标岗位相关的实习日志，系统会自动生成简历 bullet。"]

    def _star_stories(self, logs: list[dict[str, Any]]) -> list[str]:
        stories: list[str] = []
        for log in logs[:3]:
            skill_text = "、".join(log.get("skills", [])[:4]) or "嵌入式模块"
            stories.append(
                "\n".join(
                    [
                        f"主题：{compact_text(log.get('task', '嵌入式问题定位'), 40)}",
                        f"S：在实习中，我参与了 {skill_text} 相关开发或调试。",
                        f"T：需要处理的问题是：{log.get('problem') or '将功能稳定落地并完成验证'}。",
                        f"A：我的行动是：{log.get('solution') or '阅读文档、增加日志、断点调试并逐步缩小问题范围'}。",
                        f"R：最终结果是：{log.get('result') or '完成阶段性验证，形成可复用的调试经验'}。",
                    ]
                )
            )
        return stories or ["暂无足够日志生成 STAR 故事。建议补充至少一条包含问题、行动、结果的实习日志。"]

    def _technical_qa(self, job: dict[str, Any]) -> list[dict[str, str]]:
        qa: list[dict[str, str]] = []
        for skill in job.get("required_skills", [])[:8]:
            topics = INTERVIEW_TOPICS.get(skill, [f"{skill} 的核心原理和项目使用场景"])
            qa.append(
                {
                    "question": f"请结合项目说明你对 {skill} 的理解。",
                    "answer_hint": "先讲使用场景，再讲关键原理，最后讲一次具体问题定位或工程取舍。",
                }
            )
            for topic in topics[:1]:
                qa.append({"question": topic, "answer_hint": f"围绕 {skill} 准备定义、原理、常见问题和项目证据。"})
        return qa[:12]

    def _self_intro(self, job: dict[str, Any], logs: list[dict[str, Any]], report: dict[str, Any] | None) -> str:
        company = job.get("company", "贵公司")
        position = job.get("position", "嵌入式相关岗位")
        skills = "、".join(job.get("required_skills", [])[:5]) or "嵌入式软件开发"
        evidence = "；".join(log.get("task", "") for log in logs[:2] if log.get("task"))
        return (
            f"您好，我主要关注嵌入式软件方向，目标岗位是 {company} 的 {position}。"
            f"我目前重点积累的能力包括 {skills}。"
            f"在实习或项目中，我有过 {evidence or '外设调试、问题定位和工程实现'} 等经历。"
            "我希望结合已有调试经验和持续学习能力，在岗位中参与稳定可靠的嵌入式系统开发。"
        )

    def _follow_up_questions(self, job: dict[str, Any], report: dict[str, Any] | None) -> list[str]:
        questions = [
            "这个问题你是怎么定位到根因的？",
            "如果问题在线上复现概率很低，你会怎么排查？",
            "你在实现中做过哪些工程取舍？",
        ]
        if report:
            for gap in report.get("gaps", [])[:3]:
                questions.append(f"你对 {gap.get('skill')} 了解多少？如果入职后需要用它，你准备怎么补齐？")
        return questions
