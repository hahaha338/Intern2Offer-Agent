from __future__ import annotations

from collections import Counter
from typing import Any

from ..models import MatchReport
from ..skill_taxonomy import SKILL_TO_CATEGORY
from ..text_utils import priority_from_match


class SkillMatchAgent:
    def match(self, job: dict[str, Any], logs: list[dict[str, Any]]) -> MatchReport:
        required = list(job.get("required_skills", []))
        bonus = list(job.get("bonus_skills", []))
        evidence_by_skill = self._collect_evidence(logs)
        strong: list[dict[str, Any]] = []
        weak: list[dict[str, Any]] = []
        gaps: list[dict[str, Any]] = []
        evidence: list[dict[str, Any]] = []

        for skill in required:
            skill_evidence = evidence_by_skill.get(skill, [])
            if skill_evidence:
                strong.append({"skill": skill, "reason": "日志或项目中有直接证据", "count": len(skill_evidence)})
                evidence.extend(skill_evidence[:2])
            else:
                related = self._related_evidence(skill, evidence_by_skill)
                if related:
                    weak.append({"skill": skill, "reason": "有同类技能经验，但没有直接证据", "related": related[:3]})
                else:
                    gaps.append({"skill": skill, "reason": "当前日志和项目材料中没有发现对应证据"})

        for skill in bonus:
            if skill in evidence_by_skill and skill not in required:
                strong.append({"skill": skill, "reason": "加分技能已有经历证据", "count": len(evidence_by_skill[skill])})

        score = self._score(required, bonus, strong, weak, gaps, logs, job)
        action_plan = self._action_plan(gaps, weak, job)
        return MatchReport(
            job_id=int(job["id"]),
            score=score,
            strong_matches=strong,
            weak_matches=weak,
            gaps=gaps,
            evidence=evidence[:12],
            action_plan=action_plan,
        )

    def _collect_evidence(self, logs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        evidence: dict[str, list[dict[str, Any]]] = {}
        for log in logs:
            for skill in log.get("skills", []):
                evidence.setdefault(skill, []).append(
                    {
                        "source": f"{log.get('date', '')} 实习日志 #{log.get('id')}",
                        "skill": skill,
                        "task": log.get("task", ""),
                        "problem": log.get("problem", ""),
                        "solution": log.get("solution", ""),
                        "result": log.get("result", ""),
                        "resume_bullet": log.get("resume_bullet", ""),
                    }
                )
        return evidence

    def _related_evidence(self, skill: str, evidence_by_skill: dict[str, list[dict[str, Any]]]) -> list[str]:
        category = SKILL_TO_CATEGORY.get(skill)
        if not category:
            return []
        return [
            existing
            for existing in evidence_by_skill
            if existing != skill and SKILL_TO_CATEGORY.get(existing) == category
        ]

    def _score(
        self,
        required: list[str],
        bonus: list[str],
        strong: list[dict[str, Any]],
        weak: list[dict[str, Any]],
        gaps: list[dict[str, Any]],
        logs: list[dict[str, Any]],
        job: dict[str, Any],
    ) -> int:
        required_count = max(len(required), 1)
        strong_required = sum(1 for item in strong if item["skill"] in required)
        weak_required = len(weak)
        hard_skill = (strong_required + weak_required * 0.5) / required_count * 35

        job_domain = job.get("domain", "")
        domain_logs = sum(1 for log in logs if log.get("domain") == job_domain)
        domain_score = min(25, domain_logs * 6 + (8 if domain_logs else 0))

        evidence_count = sum(len(log.get("skills", [])) for log in logs)
        complete_logs = sum(1 for log in logs if log.get("problem") and log.get("solution") and log.get("result"))
        evidence_score = min(20, evidence_count * 1.2 + complete_logs * 3)

        tool_keywords = {"Git", "GDB", "JTAG", "SWD", "示波器", "逻辑分析仪", "CMake", "Makefile"}
        all_log_skills = Counter(skill for log in logs for skill in log.get("skills", []))
        tool_score = min(10, sum(1 for skill in tool_keywords if all_log_skills[skill]) * 2)

        expression_score = min(10, complete_logs * 2 + len(logs) * 0.5)
        total = hard_skill + domain_score + evidence_score + tool_score + expression_score
        if not logs:
            total = min(total, 35)
        return max(0, min(100, round(total)))

    def _action_plan(self, gaps: list[dict[str, Any]], weak: list[dict[str, Any]], job: dict[str, Any]) -> list[str]:
        plan: list[str] = []
        for gap in gaps[:5]:
            skill = gap["skill"]
            plan.append(f"补充 {skill} 的学习记录或小项目，并沉淀一条包含问题、定位、结果的日志。")
        for item in weak[:3]:
            plan.append(f"将 {item['skill']} 与已有同类经验关联，整理一段能解释迁移能力的面试表达。")
        if not plan:
            plan.append("整理 2 到 3 条与该岗位最相关的 STAR 故事，并把简历 bullet 改成岗位关键词导向。")
        deadline = job.get("deadline")
        if deadline and deadline != "未标记":
            plan.insert(0, f"该岗位截止日期为 {deadline}，建议优先完成投递材料。")
        return plan

    def priority(self, score: int, deadline: str = "未标记") -> str:
        return priority_from_match(score, deadline)
