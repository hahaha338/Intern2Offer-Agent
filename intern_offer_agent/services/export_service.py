from __future__ import annotations

from typing import Any

from ..job_status import job_status_label


def logs_to_markdown(logs: list[dict[str, Any]]) -> str:
    lines = ["# 实习日志复盘", ""]
    for log in logs:
        lines.extend(
            [
                f"## {log.get('date')} - {log.get('task')}",
                "",
                f"- 领域：{log.get('domain')}",
                f"- 技能：{'、'.join(log.get('skills', []))}",
                f"- 问题：{log.get('problem') or '未补充'}",
                f"- 方案：{log.get('solution') or '未补充'}",
                f"- 结果：{log.get('result') or '未补充'}",
                f"- 简历候选句：{log.get('resume_bullet')}",
                "",
            ]
        )
    return "\n".join(lines)


def jobs_to_markdown(jobs: list[dict[str, Any]]) -> str:
    lines = ["# 嵌入式校招岗位库", ""]
    for job in jobs:
        lines.extend(
            [
                f"## {job.get('company')} - {job.get('position')}",
                "",
                f"- 批次：{job.get('batch')}",
                f"- 城市：{'、'.join(job.get('city', []))}",
                f"- 学历：{job.get('degree')}",
                f"- 方向：{job.get('domain')}",
                f"- 状态：{job_status_label(job.get('status'))}",
                f"- 截止日期：{job.get('deadline')}",
                f"- 链接：{job.get('source_url') or '未填写'}",
                f"- 必备技能：{'、'.join(job.get('required_skills', []))}",
                f"- 加分技能：{'、'.join(job.get('bonus_skills', []))}",
                "",
                "### 岗位职责",
                *[f"- {item}" for item in job.get("responsibilities", [])],
                "",
                "### JD 原文",
                job.get("raw_text", ""),
                "",
            ]
        )
    return "\n".join(lines)


def resume_review_to_markdown(review: dict[str, Any]) -> str:
    lines = [
        f"# 简历分析与优化：{review.get('filename', 'resume')}",
        "",
        f"- 目标岗位：{review.get('target_role') or '未填写'}",
        f"- 分析来源：{review.get('analysis_source') or 'rules'}",
        "",
        "## 识别到的嵌入式技能",
        "、".join(review.get("detected_skills", [])) or "未识别",
        "",
        "## 优势",
    ]
    lines.extend(f"- {item}" for item in review.get("strengths", []))
    lines.extend(["", "## 问题"])
    lines.extend(f"- {item}" for item in review.get("issues", []))
    lines.extend(["", "## 缺失关键词"])
    lines.extend(f"- {item}" for item in review.get("missing_keywords", []))
    lines.extend(["", "## 优化策略"])
    lines.extend(f"- {item}" for item in review.get("optimization_strategy", []))
    lines.extend(["", "## 优化概要", review.get("optimized_summary", "")])
    lines.extend(["", "## 项目/实习 Bullet"])
    lines.extend(f"- {item}" for item in review.get("optimized_project_bullets", []))
    lines.extend(["", "## 完整优化稿", review.get("optimized_resume", "")])
    lines.extend(["", "## 后续行动"])
    lines.extend(f"- {item}" for item in review.get("action_items", []))
    return "\n".join(lines)
