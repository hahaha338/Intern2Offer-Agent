from __future__ import annotations

from typing import Any

from ..models import InterviewMaterial
from ..skill_taxonomy import INTERVIEW_TOPICS
from ..text_utils import compact_text


class InterviewMaterialAgent:
    def generate(self, job: dict[str, Any], logs: list[dict[str, Any]], report: dict[str, Any] | None = None) -> InterviewMaterial:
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
        score_text = f"当前系统评估匹配度为 {report.get('score')} 分。" if report else ""
        return (
            f"您好，我主要关注嵌入式软件方向，目标岗位是 {company} 的 {position}。"
            f"我目前重点积累的能力包括 {skills}。"
            f"在实习或项目中，我有过 {evidence or '外设调试、问题定位和工程实现'} 等经历。"
            f"{score_text} 我希望结合已有调试经验和持续学习能力，在岗位中参与稳定可靠的嵌入式系统开发。"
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
