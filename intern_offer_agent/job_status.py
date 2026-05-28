from __future__ import annotations

from typing import Any


JOB_STATUS_OPTIONS = [
    "unapplied",
    "applied",
    "written_test",
    "interviewing",
    "offer",
]

JOB_STATUS_LABELS = {
    "unapplied": "未投递",
    "applied": "已投递",
    "written_test": "笔试中",
    "interviewing": "面试中",
    "offer": "已发offer",
}

JOB_STATUS_TONES = {
    "unapplied": "slate",
    "applied": "blue",
    "written_test": "amber",
    "interviewing": "green",
    "offer": "green",
}

LEGACY_STATUS_ALIASES = {
    "new": "unapplied",
    "saved": "unapplied",
    "updated": "unapplied",
    "ignored": "unapplied",
    "expired": "unapplied",
    "rejected": "unapplied",
}


def normalize_job_status(status: Any) -> str:
    value = str(status or "unapplied")
    value = LEGACY_STATUS_ALIASES.get(value, value)
    return value if value in JOB_STATUS_OPTIONS else "unapplied"


def job_status_label(status: Any) -> str:
    return JOB_STATUS_LABELS[normalize_job_status(status)]


def job_status_tone(status: Any) -> str:
    return JOB_STATUS_TONES[normalize_job_status(status)]
