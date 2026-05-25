from __future__ import annotations

from typing import Any

from ..models import JobPost
from ..text_utils import detect_batch, detect_cities, detect_deadline, detect_degree, priority_from_match
from .jd_agent import JDAnalysisAgent
from .match_agent import SkillMatchAgent


class JobDiscoveryAgent:
    def __init__(self) -> None:
        self.jd_agent = JDAnalysisAgent()
        self.match_agent = SkillMatchAgent()

    def ingest_manual_job(
        self,
        raw_text: str,
        company: str = "",
        position: str = "",
        source_name: str = "manual",
        source_url: str = "",
        logs: list[dict[str, Any]] | None = None,
    ) -> JobPost:
        jd = self.jd_agent.analyze(raw_text, company=company, position=position)
        batch = detect_batch(raw_text + " " + position)
        cities = detect_cities(raw_text)
        degree = detect_degree(raw_text)
        deadline = detect_deadline(raw_text)
        preliminary_score = self._preliminary_score(jd.required_skills, logs or [])
        priority = priority_from_match(preliminary_score, deadline)
        return JobPost(
            company=jd.company,
            position=jd.position,
            raw_text=raw_text.strip(),
            batch=batch,
            city=cities,
            degree=degree,
            source_name=source_name or "manual",
            source_url=source_url.strip(),
            domain=jd.position_domain,
            required_skills=jd.required_skills,
            bonus_skills=jd.bonus_skills,
            responsibilities=jd.responsibilities,
            interview_topics=jd.interview_topics,
            deadline=deadline,
            status="new",
            priority=priority,
            match_score=preliminary_score,
        )

    def daily_summary(self, jobs: list[dict[str, Any]]) -> str:
        new_jobs = [job for job in jobs if job.get("status") == "new"]
        high_jobs = [job for job in jobs if job.get("priority") == "high"]
        lines = [f"今日岗位库中共有 {len(jobs)} 个岗位，其中新增 {len(new_jobs)} 个，高优先级 {len(high_jobs)} 个。"]
        if high_jobs:
            lines.append("")
            lines.append("高优先级岗位：")
            for job in high_jobs[:8]:
                city = "、".join(job.get("city", []))
                lines.append(
                    f"- {job.get('company')} - {job.get('position')} - {city} - "
                    f"{job.get('batch')} - 匹配度 {job.get('match_score')}"
                )
        lines.append("")
        lines.append("建议今日处理：")
        if high_jobs:
            lines.append("- 优先投递匹配度高于 75 的岗位。")
        lines.append("- 为缺口技能补充日志证据或小项目。")
        lines.append("- 检查未标记截止日期的岗位，避免错过网申。")
        return "\n".join(lines)

    def _preliminary_score(self, required_skills: list[str], logs: list[dict[str, Any]]) -> int:
        if not required_skills:
            return 0
        log_skills = {skill for log in logs for skill in log.get("skills", [])}
        direct = sum(1 for skill in required_skills if skill in log_skills)
        return round(direct / len(required_skills) * 100)
