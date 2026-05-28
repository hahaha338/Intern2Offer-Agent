from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class InternLogAnalysis:
    date: str
    raw_text: str
    task: str
    domain: str
    skills: list[str]
    problem: str
    solution: str
    result: str
    interview_value: str
    resume_bullet_candidate: str
    missing_info_questions: list[str] = field(default_factory=list)
    analysis_source: str = "rules"
    analysis_note: str = ""


@dataclass
class JDAnalysis:
    company: str
    position: str
    raw_jd: str
    position_domain: str
    required_skills: list[str]
    bonus_skills: list[str]
    responsibilities: list[str]
    hidden_requirements: list[str]
    interview_topics: list[str]
    resume_keywords: list[str]
    difficulty: str
    preparation_priority: list[str]
    analysis_source: str = "rules"
    analysis_note: str = ""


@dataclass
class JobPost:
    company: str
    position: str
    raw_text: str
    batch: str
    city: list[str]
    degree: str
    source_name: str
    source_url: str
    domain: str
    required_skills: list[str]
    bonus_skills: list[str]
    responsibilities: list[str]
    interview_topics: list[str]
    deadline: str
    status: str
    priority: str
    match_score: int = 0
    id: int | None = None
    analysis_source: str = "rules"
    analysis_note: str = ""


@dataclass
class MatchReport:
    job_id: int
    score: int
    strong_matches: list[dict[str, Any]]
    weak_matches: list[dict[str, Any]]
    gaps: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    action_plan: list[str]


@dataclass
class InterviewMaterial:
    job_id: int
    self_intro: str
    star_stories: list[str]
    resume_bullets: list[str]
    technical_qa: list[dict[str, str]]
    follow_up_questions: list[str]
    analysis_source: str = "rules"
    analysis_note: str = ""


@dataclass
class ResumeReview:
    filename: str
    target_role: str
    target_jd: str
    original_text: str
    detected_skills: list[str]
    strengths: list[str]
    issues: list[str]
    missing_keywords: list[str]
    optimization_strategy: list[str]
    optimized_summary: str
    optimized_project_bullets: list[str]
    optimized_resume: str
    action_items: list[str]
    analysis_source: str = "rules"
    analysis_note: str = ""
