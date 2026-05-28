from __future__ import annotations

from typing import Any

from ..job_status import normalize_job_status
from ..models import JobPost
from ..services.llm_service import LLMService
from ..text_utils import detect_batch, detect_cities, detect_deadline, detect_degree
from .jd_agent import JDAnalysisAgent


class JobDiscoveryAgent:
    def __init__(self) -> None:
        self.jd_agent = JDAnalysisAgent()

    def ingest_manual_job(
        self,
        raw_text: str,
        company: str = "",
        position: str = "",
        source_name: str = "manual",
        source_url: str = "",
        logs: list[dict[str, Any]] | None = None,
        llm: LLMService | None = None,
    ) -> JobPost:
        jd = self.jd_agent.analyze(raw_text, company=company, position=position, llm=llm)
        batch = detect_batch(raw_text + " " + position)
        cities = detect_cities(raw_text)
        degree = detect_degree(raw_text)
        deadline = detect_deadline(raw_text)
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
            status="unapplied",
            priority="medium",
            match_score=0,
            analysis_source=jd.analysis_source,
            analysis_note=jd.analysis_note,
        )

    def daily_summary(self, jobs: list[dict[str, Any]]) -> str:
        unapplied_jobs = [job for job in jobs if normalize_job_status(job.get("status")) == "unapplied"]
        lines = [
            f"今日岗位库中共有 {len(jobs)} 个岗位，其中未投递 {len(unapplied_jobs)} 个，"
            f"投递推进中 {len(jobs) - len(unapplied_jobs)} 个。"
        ]
        if unapplied_jobs:
            lines.append("")
            lines.append("待处理岗位：")
            for job in unapplied_jobs[:8]:
                city = "、".join(job.get("city", []))
                lines.append(
                    f"- {job.get('company')} - {job.get('position')} - {city} - "
                    f"{job.get('batch')} - 截止 {job.get('deadline') or '未标记'}"
                )
        lines.append("")
        lines.append("建议今日处理：")
        if unapplied_jobs:
            lines.append("- 优先处理仍未投递且截止日期明确的岗位。")
        lines.append("- 为缺口技能补充日志证据或小项目。")
        lines.append("- 检查未标记截止日期的岗位，避免错过网申。")
        return "\n".join(lines)
