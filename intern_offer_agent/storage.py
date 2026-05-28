from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from .job_status import normalize_job_status
from .models import InternLogAnalysis, JobPost, MatchReport
from .text_utils import content_hash


def default_db_path() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "intern_offer.db"


class AgentDatabase:
    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def session(self) -> sqlite3.Connection:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.session() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS intern_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    task TEXT,
                    problem TEXT,
                    solution TEXT,
                    result TEXT,
                    skills_json TEXT,
                    domain TEXT,
                    interview_value TEXT,
                    resume_bullet TEXT,
                    missing_info_json TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS job_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    base_url TEXT,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    fetch_mode TEXT NOT NULL DEFAULT 'manual',
                    last_checked_at TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS job_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT,
                    position TEXT,
                    batch TEXT,
                    city_json TEXT,
                    degree TEXT,
                    source_name TEXT,
                    source_url TEXT,
                    raw_text TEXT NOT NULL,
                    domain TEXT,
                    required_skills_json TEXT,
                    bonus_skills_json TEXT,
                    responsibilities_json TEXT,
                    interview_topics_json TEXT,
                    deadline TEXT,
                    first_seen_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    match_score INTEGER NOT NULL DEFAULT 0,
                    content_hash TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS match_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    strong_matches_json TEXT,
                    weak_matches_json TEXT,
                    gaps_json TEXT,
                    evidence_json TEXT,
                    action_plan_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(job_id) REFERENCES job_posts(id)
                );

                CREATE TABLE IF NOT EXISTS interview_materials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    material_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(job_id) REFERENCES job_posts(id)
                );

                CREATE TABLE IF NOT EXISTS resume_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    target_role TEXT,
                    target_jd TEXT,
                    original_text TEXT NOT NULL,
                    review_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _dump(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False)

    @staticmethod
    def _load(value: str | None, default: Any) -> Any:
        if not value:
            return default
        return json.loads(value)

    def add_intern_log(self, analysis: InternLogAnalysis) -> int:
        with self.session() as conn:
            cursor = conn.execute(
                """
                INSERT INTO intern_logs (
                    date, raw_text, task, problem, solution, result, skills_json,
                    domain, interview_value, resume_bullet, missing_info_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis.date,
                    analysis.raw_text,
                    analysis.task,
                    analysis.problem,
                    analysis.solution,
                    analysis.result,
                    self._dump(analysis.skills),
                    analysis.domain,
                    analysis.interview_value,
                    analysis.resume_bullet_candidate,
                    self._dump(analysis.missing_info_questions),
                    self._now(),
                ),
            )
            return int(cursor.lastrowid)

    def list_intern_logs(self, limit: int | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM intern_logs ORDER BY date DESC, id DESC"
        params: tuple[Any, ...] = ()
        if limit:
            query += " LIMIT ?"
            params = (limit,)
        with self.session() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_log(row) for row in rows]

    def delete_intern_log(self, log_id: int) -> bool:
        with self.session() as conn:
            cursor = conn.execute("DELETE FROM intern_logs WHERE id = ?", (log_id,))
            return cursor.rowcount > 0

    def _row_to_log(self, row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["skills"] = self._load(data.pop("skills_json", "[]"), [])
        data["missing_info_questions"] = self._load(data.pop("missing_info_json", "[]"), [])
        return data

    def upsert_job_post(self, job: JobPost) -> tuple[int, bool]:
        now = self._now()
        job_hash = content_hash(job.raw_text + job.company + job.position)
        with self.session() as conn:
            existing = conn.execute(
                "SELECT id FROM job_posts WHERE content_hash = ?", (job_hash,)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE job_posts
                    SET last_seen_at = ?, updated_at = ?, match_score = ?, priority = ?, status = CASE
                        WHEN status IN ('new', 'saved', 'updated', 'ignored', 'expired', 'rejected') THEN 'unapplied'
                        ELSE status
                    END
                    WHERE id = ?
                    """,
                    (now, now, job.match_score, job.priority, int(existing["id"])),
                )
                return int(existing["id"]), False

            cursor = conn.execute(
                """
                INSERT INTO job_posts (
                    company, position, batch, city_json, degree, source_name, source_url,
                    raw_text, domain, required_skills_json, bonus_skills_json,
                    responsibilities_json, interview_topics_json, deadline,
                    first_seen_at, last_seen_at, status, priority, match_score,
                    content_hash, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.company,
                    job.position,
                    job.batch,
                    self._dump(job.city),
                    job.degree,
                    job.source_name,
                    job.source_url,
                    job.raw_text,
                    job.domain,
                    self._dump(job.required_skills),
                    self._dump(job.bonus_skills),
                    self._dump(job.responsibilities),
                    self._dump(job.interview_topics),
                    job.deadline,
                    now,
                    now,
                    normalize_job_status(job.status),
                    job.priority,
                    job.match_score,
                    job_hash,
                    now,
                    now,
                ),
            )
            return int(cursor.lastrowid), True

    def update_job_status(self, job_id: int, status: str) -> None:
        status = normalize_job_status(status)
        with self.session() as conn:
            conn.execute(
                "UPDATE job_posts SET status = ?, updated_at = ? WHERE id = ?",
                (status, self._now(), job_id),
            )

    def delete_job_post(self, job_id: int) -> bool:
        with self.session() as conn:
            conn.execute("DELETE FROM match_reports WHERE job_id = ?", (job_id,))
            conn.execute("DELETE FROM interview_materials WHERE job_id = ?", (job_id,))
            cursor = conn.execute("DELETE FROM job_posts WHERE id = ?", (job_id,))
            return cursor.rowcount > 0

    def update_job_match(self, job_id: int, score: int, priority: str) -> None:
        with self.session() as conn:
            conn.execute(
                "UPDATE job_posts SET match_score = ?, priority = ?, updated_at = ? WHERE id = ?",
                (score, priority, self._now(), job_id),
            )

    def list_job_posts(self, status: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM job_posts"
        params: tuple[Any, ...] = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY first_seen_at DESC, match_score DESC, id DESC"
        with self.session() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_job(row) for row in rows]

    def get_job_post(self, job_id: int) -> dict[str, Any] | None:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM job_posts WHERE id = ?", (job_id,)).fetchone()
        return self._row_to_job(row) if row else None

    def _row_to_job(self, row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["city"] = self._load(data.pop("city_json", "[]"), [])
        data["required_skills"] = self._load(data.pop("required_skills_json", "[]"), [])
        data["bonus_skills"] = self._load(data.pop("bonus_skills_json", "[]"), [])
        data["responsibilities"] = self._load(data.pop("responsibilities_json", "[]"), [])
        data["interview_topics"] = self._load(data.pop("interview_topics_json", "[]"), [])
        return data

    def add_match_report(self, report: MatchReport) -> int:
        with self.session() as conn:
            cursor = conn.execute(
                """
                INSERT INTO match_reports (
                    job_id, score, strong_matches_json, weak_matches_json, gaps_json,
                    evidence_json, action_plan_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.job_id,
                    report.score,
                    self._dump(report.strong_matches),
                    self._dump(report.weak_matches),
                    self._dump(report.gaps),
                    self._dump(report.evidence),
                    self._dump(report.action_plan),
                    self._now(),
                ),
            )
            return int(cursor.lastrowid)

    def list_match_reports(self, job_id: int | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM match_reports"
        params: tuple[Any, ...] = ()
        if job_id:
            query += " WHERE job_id = ?"
            params = (job_id,)
        query += " ORDER BY id DESC"
        with self.session() as conn:
            rows = conn.execute(query, params).fetchall()
        result = []
        for row in rows:
            data = dict(row)
            data["strong_matches"] = self._load(data.pop("strong_matches_json", "[]"), [])
            data["weak_matches"] = self._load(data.pop("weak_matches_json", "[]"), [])
            data["gaps"] = self._load(data.pop("gaps_json", "[]"), [])
            data["evidence"] = self._load(data.pop("evidence_json", "[]"), [])
            data["action_plan"] = self._load(data.pop("action_plan_json", "[]"), [])
            result.append(data)
        return result

    def add_interview_material(self, job_id: int, material: dict[str, Any]) -> int:
        with self.session() as conn:
            cursor = conn.execute(
                """
                INSERT INTO interview_materials (job_id, material_json, created_at)
                VALUES (?, ?, ?)
                """,
                (job_id, self._dump(material), self._now()),
            )
            return int(cursor.lastrowid)

    def list_interview_materials(self, job_id: int | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM interview_materials"
        params: tuple[Any, ...] = ()
        if job_id:
            query += " WHERE job_id = ?"
            params = (job_id,)
        query += " ORDER BY id DESC"
        with self.session() as conn:
            rows = conn.execute(query, params).fetchall()
        result = []
        for row in rows:
            data = dict(row)
            data["material"] = self._load(data.pop("material_json", "{}"), {})
            result.append(data)
        return result

    def delete_interview_material(self, material_id: int) -> bool:
        with self.session() as conn:
            cursor = conn.execute("DELETE FROM interview_materials WHERE id = ?", (material_id,))
            return cursor.rowcount > 0

    def add_resume_review(self, review: dict[str, Any]) -> int:
        with self.session() as conn:
            cursor = conn.execute(
                """
                INSERT INTO resume_reviews (
                    filename, target_role, target_jd, original_text, review_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    review.get("filename", ""),
                    review.get("target_role", ""),
                    review.get("target_jd", ""),
                    review.get("original_text", ""),
                    self._dump(review),
                    self._now(),
                ),
            )
            return int(cursor.lastrowid)

    def list_resume_reviews(self, limit: int | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM resume_reviews ORDER BY id DESC"
        params: tuple[Any, ...] = ()
        if limit:
            query += " LIMIT ?"
            params = (limit,)
        with self.session() as conn:
            rows = conn.execute(query, params).fetchall()
        result = []
        for row in rows:
            data = dict(row)
            data["review"] = self._load(data.pop("review_json", "{}"), {})
            result.append(data)
        return result

    def delete_resume_review(self, review_id: int) -> bool:
        with self.session() as conn:
            cursor = conn.execute("DELETE FROM resume_reviews WHERE id = ?", (review_id,))
            return cursor.rowcount > 0
