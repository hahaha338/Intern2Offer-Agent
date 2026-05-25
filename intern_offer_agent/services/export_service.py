from __future__ import annotations

from typing import Any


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
                f"- 匹配度：{job.get('match_score')}",
                f"- 优先级：{job.get('priority')}",
                f"- 状态：{job.get('status')}",
                f"- 截止日期：{job.get('deadline')}",
                f"- 链接：{job.get('source_url') or '未填写'}",
                f"- 必备技能：{'、'.join(job.get('required_skills', []))}",
                f"- 加分技能：{'、'.join(job.get('bonus_skills', []))}",
                "",
            ]
        )
    return "\n".join(lines)


def match_report_to_markdown(job: dict[str, Any], report: dict[str, Any]) -> str:
    lines = [
        f"# 匹配度报告：{job.get('company')} - {job.get('position')}",
        "",
        f"匹配度：{report.get('score')}/100",
        "",
        "## 强匹配",
    ]
    lines.extend(f"- {item.get('skill')}：{item.get('reason')}" for item in report.get("strong_matches", []))
    lines.extend(["", "## 弱匹配"])
    lines.extend(f"- {item.get('skill')}：{item.get('reason')}" for item in report.get("weak_matches", []))
    lines.extend(["", "## 缺口"])
    lines.extend(f"- {item.get('skill')}：{item.get('reason')}" for item in report.get("gaps", []))
    lines.extend(["", "## 行动计划"])
    lines.extend(f"- {item}" for item in report.get("action_plan", []))
    lines.extend(["", "## 证据"])
    for item in report.get("evidence", []):
        lines.append(f"- {item.get('source')}：{item.get('task')} / {item.get('resume_bullet')}")
    return "\n".join(lines)
