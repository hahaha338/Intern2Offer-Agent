from __future__ import annotations

import html
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from intern_offer_agent.agents.interview_agent import InterviewMaterialAgent
from intern_offer_agent.agents.job_discovery_agent import JobDiscoveryAgent
from intern_offer_agent.agents.log_agent import InternLogAgent
from intern_offer_agent.agents.match_agent import SkillMatchAgent
from intern_offer_agent.services.export_service import (
    jobs_to_markdown,
    logs_to_markdown,
    match_report_to_markdown,
)
from intern_offer_agent.storage import AgentDatabase
from intern_offer_agent.text_utils import priority_from_match


st.set_page_config(
    page_title="Intern2Offer Agent",
    layout="wide",
    initial_sidebar_state="expanded",
)


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
          --bg: #f6f7f9;
          --panel: #ffffff;
          --border: #dfe5ec;
          --text: #17202a;
          --muted: #657386;
          --accent: #1f6feb;
          --accent-soft: #eaf2ff;
          --green: #16794c;
          --green-soft: #e7f5ee;
          --amber: #9a5b00;
          --amber-soft: #fff4dd;
          --red: #b42318;
          --red-soft: #feeceb;
          --slate-soft: #eef2f6;
        }

        [data-testid="stAppViewContainer"] {
          background: var(--bg);
        }

        [data-testid="stSidebar"] {
          background: #ffffff;
          border-right: 1px solid var(--border);
        }

        .block-container {
          padding-top: 4.25rem;
          padding-bottom: 3rem;
          max-width: 1220px;
        }

        h1, h2, h3 {
          letter-spacing: 0;
          color: var(--text);
        }

        .page-head {
          margin: 0 0 1.15rem 0;
          padding-top: 0.35rem;
          padding-bottom: 0.75rem;
          border-bottom: 1px solid var(--border);
        }

        .page-head .kicker {
          margin: 0 0 0.35rem 0;
          color: var(--accent);
          font-size: 0.82rem;
          font-weight: 700;
        }

        .page-head h1 {
          margin: 0;
          font-size: 2rem;
          line-height: 1.2;
        }

        .page-head p {
          margin: 0.45rem 0 0 0;
          color: var(--muted);
          font-size: 0.98rem;
        }

        .section-title {
          margin: 1.25rem 0 0.65rem 0;
          font-size: 1.05rem;
          font-weight: 750;
          color: var(--text);
        }

        .metric-card {
          background: var(--panel);
          border: 1px solid var(--border);
          border-radius: 10px;
          padding: 1rem 1.05rem;
          min-height: 104px;
          box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }

        .metric-card .label {
          color: var(--muted);
          font-size: 0.86rem;
          margin-bottom: 0.45rem;
        }

        .metric-card .value {
          color: var(--text);
          font-size: 1.9rem;
          font-weight: 760;
          line-height: 1.1;
        }

        .metric-card .hint {
          color: var(--muted);
          font-size: 0.82rem;
          margin-top: 0.45rem;
        }

        .badge {
          display: inline-flex;
          align-items: center;
          height: 1.6rem;
          padding: 0 0.55rem;
          border-radius: 999px;
          font-size: 0.78rem;
          font-weight: 650;
          margin: 0 0.3rem 0.32rem 0;
          border: 1px solid transparent;
          white-space: nowrap;
        }

        .badge-blue { color: #1554a3; background: var(--accent-soft); border-color: #c9dcff; }
        .badge-green { color: var(--green); background: var(--green-soft); border-color: #bfe6d2; }
        .badge-amber { color: var(--amber); background: var(--amber-soft); border-color: #f2d392; }
        .badge-red { color: var(--red); background: var(--red-soft); border-color: #fac7c2; }
        .badge-slate { color: #465568; background: var(--slate-soft); border-color: #d8e0e8; }

        .summary-box {
          background: var(--panel);
          border: 1px solid var(--border);
          border-left: 4px solid var(--accent);
          border-radius: 10px;
          padding: 1rem 1.1rem;
          color: var(--text);
          box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }

        .muted {
          color: var(--muted);
        }

        .field-label {
          color: var(--muted);
          font-size: 0.78rem;
          font-weight: 700;
          margin-bottom: 0.15rem;
        }

        .field-value {
          color: var(--text);
          margin-bottom: 0.55rem;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
          border-color: var(--border);
          border-radius: 10px;
          box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
          background: #ffffff;
        }

        div.stButton > button,
        div.stDownloadButton > button,
        div.stLinkButton > a {
          border-radius: 8px;
          border: 1px solid var(--border);
          font-weight: 650;
        }

        div.stButton > button[kind="primary"],
        div.stDownloadButton > button[kind="primary"] {
          background: var(--accent);
          border-color: var(--accent);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


apply_theme()


def get_db() -> AgentDatabase:
    return AgentDatabase()


db = get_db()
log_agent = InternLogAgent()
job_agent = JobDiscoveryAgent()
match_agent = SkillMatchAgent()
interview_agent = InterviewMaterialAgent()


STATUS_LABELS = {
    "new": "新增",
    "saved": "已收藏",
    "applied": "已投递",
    "interviewing": "面试中",
    "rejected": "未通过",
    "expired": "已过期",
    "ignored": "已忽略",
}

STATUS_TONES = {
    "new": "blue",
    "saved": "green",
    "applied": "green",
    "interviewing": "amber",
    "rejected": "red",
    "expired": "slate",
    "ignored": "slate",
}

PRIORITY_LABELS = {
    "high": "高优先级",
    "medium": "中优先级",
    "low": "低优先级",
}

PRIORITY_TONES = {
    "high": "green",
    "medium": "amber",
    "low": "slate",
}


def page_header(title: str, description: str, kicker: str = "Intern2Offer Agent") -> None:
    st.markdown(
        f"""
        <div class="page-head">
          <p class="kicker">{html.escape(kicker)}</p>
          <h1>{html.escape(title)}</h1>
          <p>{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_title(title: str) -> None:
    st.markdown(f'<div class="section-title">{html.escape(title)}</div>', unsafe_allow_html=True)


def badge(text: str, tone: str = "blue") -> str:
    return f'<span class="badge badge-{tone}">{html.escape(str(text))}</span>'


def render_badges(items: list[str], tone: str = "blue") -> None:
    if not items:
        st.caption("暂无标签")
        return
    st.markdown("".join(badge(item, tone) for item in items), unsafe_allow_html=True)


def render_skill_tags(skills: list[str]) -> None:
    render_badges(skills, "blue")


def metric_card(label: str, value: int | str, hint: str = "") -> None:
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="label">{html.escape(label)}</div>
          <div class="value">{html.escape(str(value))}</div>
          <div class="hint">{html.escape(hint)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def field(label: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="field-label">{html.escape(label)}</div>
        <div class="field-value">{html.escape(value or "未补充")}</div>
        """,
        unsafe_allow_html=True,
    )


def job_label(job: dict[str, Any]) -> str:
    return f"#{job['id']} {job.get('company')} - {job.get('position')}｜{job.get('batch')}｜{job.get('match_score')}分"


def show_job_card(job: dict[str, Any]) -> None:
    with st.container(border=True):
        left, right = st.columns([3, 1])
        with left:
            st.subheader(f"{job.get('company')} - {job.get('position')}")
            meta = (
                f"{job.get('batch')} · {'、'.join(job.get('city', []))} · "
                f"{job.get('degree')} · {job.get('domain')}"
            )
            st.markdown(f'<span class="muted">{html.escape(meta)}</span>', unsafe_allow_html=True)
            st.markdown(
                badge(PRIORITY_LABELS.get(job.get("priority"), job.get("priority", "")), PRIORITY_TONES.get(job.get("priority"), "slate"))
                + badge(STATUS_LABELS.get(job.get("status"), job.get("status", "")), STATUS_TONES.get(job.get("status"), "slate")),
                unsafe_allow_html=True,
            )
            render_skill_tags(job.get("required_skills", [])[:10])
            if job.get("source_url"):
                st.link_button("打开岗位链接", job["source_url"])
        with right:
            st.metric("匹配度", f"{job.get('match_score', 0)}")
            field("截止日期", job.get("deadline", "未标记"))


def dashboard_page() -> None:
    page_header("总览", "跟踪实习复盘、岗位库和匹配报告的整体状态。")
    logs = db.list_intern_logs()
    jobs = db.list_job_posts()
    reports = db.list_match_reports()
    high_jobs = [job for job in jobs if job.get("priority") == "high"]
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("实习日志", len(logs), "可沉淀为项目和面试素材")
    with col2:
        metric_card("岗位数量", len(jobs), "提前批、秋招、春招统一管理")
    with col3:
        metric_card("高优先级岗位", len(high_jobs), "建议优先准备和投递")
    with col4:
        metric_card("匹配报告", len(reports), "含技能缺口和证据链")

    section_title("今日岗位简报")
    st.markdown(f'<div class="summary-box">{html.escape(job_agent.daily_summary(jobs)).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)

    section_title("最近实习日志")
    for log in logs[:5]:
        with st.container(border=True):
            st.write(f"**{log.get('date')}｜{log.get('task')}**")
            render_skill_tags(log.get("skills", []))
            st.caption(log.get("resume_bullet", ""))


def log_page() -> None:
    page_header("每日实习日志", "把每天的实习内容整理成技能证据、复盘条目和简历候选句。")
    with st.form("log_form", clear_on_submit=False):
        log_date = st.date_input("日期")
        raw_text = st.text_area(
            "今天做了什么",
            height=180,
            placeholder="例如：今天调试 STM32 UART DMA 接收，遇到 IDLE 中断不稳定，后来通过检查 HAL 库清标志顺序解决。",
        )
        submitted = st.form_submit_button("结构化并保存")

    if submitted:
        if not raw_text.strip():
            st.warning("请先输入日志内容。")
        else:
            analysis = log_agent.analyze(raw_text, log_date.isoformat())
            log_id = db.add_intern_log(analysis)
            st.success(f"已保存日志 #{log_id}")
            with st.container(border=True):
                field("任务", analysis.task)
                field("领域", analysis.domain)
                render_skill_tags(analysis.skills)
                field("问题", analysis.problem or "未识别")
                field("方案", analysis.solution or "未识别")
                field("结果", analysis.result or "未识别")
                field("简历候选句", analysis.resume_bullet_candidate)
                if analysis.missing_info_questions:
                    st.info("\n".join(f"- {item}" for item in analysis.missing_info_questions))

    section_title("历史日志")
    for log in db.list_intern_logs(limit=20):
        log_id = int(log["id"])
        with st.expander(f"#{log_id}｜{log.get('date')}｜{log.get('task')}"):
            st.write(log.get("raw_text"))
            render_skill_tags(log.get("skills", []))
            field("问题", log.get("problem") or "未补充")
            field("方案", log.get("solution") or "未补充")
            field("结果", log.get("result") or "未补充")
            st.code(log.get("resume_bullet", ""), language="markdown")
            confirm_delete = st.checkbox("确认删除这条日志", key=f"confirm_delete_log_{log_id}")
            if st.button("删除日志", key=f"delete_log_{log_id}", disabled=not confirm_delete):
                deleted = db.delete_intern_log(log_id)
                if deleted:
                    st.success(f"已删除日志 #{log_id}。如果之前生成过匹配报告，建议重新生成以刷新证据链。")
                    st.rerun()
                else:
                    st.warning("这条日志不存在或已经被删除。")


def job_page() -> None:
    page_header("岗位发现与 JD 分析", "手动导入嵌入式校招岗位，形成可筛选、可评分的岗位库。")
    st.caption("第一版支持手动导入岗位和链接；后续可扩展为定时采集。")
    with st.form("job_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        company = col1.text_input("公司")
        position = col2.text_input("岗位")
        col3, col4 = st.columns(2)
        source_name = col3.text_input("来源", value="manual")
        source_url = col4.text_input("岗位链接")
        raw_jd = st.text_area("岗位 JD", height=260, placeholder="粘贴嵌入式校招 JD、提前批或春招岗位描述")
        submitted = st.form_submit_button("分析并保存岗位")

    if submitted:
        if not raw_jd.strip():
            st.warning("请先粘贴岗位 JD。")
        else:
            logs = db.list_intern_logs()
            job = job_agent.ingest_manual_job(raw_jd, company, position, source_name, source_url, logs)
            job_id, created = db.upsert_job_post(job)
            saved_job = db.get_job_post(job_id)
            if saved_job:
                report = match_agent.match(saved_job, logs)
                db.add_match_report(report)
                db.update_job_match(job_id, report.score, priority_from_match(report.score, saved_job.get("deadline", "未标记")))
            st.success(f"{'新增' if created else '已存在，已更新'}岗位 #{job_id}")

    section_title("岗位库")
    status_filter = st.selectbox("状态筛选", ["全部", "new", "saved", "applied", "interviewing", "rejected", "expired", "ignored"])
    jobs = db.list_job_posts(None if status_filter == "全部" else status_filter)
    for job in jobs:
        show_job_card(job)
        cols = st.columns([1, 1, 1, 5])
        if cols[0].button("收藏", key=f"save_{job['id']}"):
            db.update_job_status(job["id"], "saved")
            st.rerun()
        if cols[1].button("已投递", key=f"apply_{job['id']}"):
            db.update_job_status(job["id"], "applied")
            st.rerun()
        if cols[2].button("忽略", key=f"ignore_{job['id']}"):
            db.update_job_status(job["id"], "ignored")
            st.rerun()


def match_page() -> None:
    page_header("技能匹配度报告", "用日志证据解释岗位匹配度，并明确当前技能缺口。")
    jobs = db.list_job_posts()
    if not jobs:
        st.info("请先在岗位页面新增一个 JD。")
        return
    selected = st.selectbox("选择岗位", jobs, format_func=job_label)
    if st.button("重新生成匹配报告"):
        logs = db.list_intern_logs()
        report = match_agent.match(selected, logs)
        db.add_match_report(report)
        db.update_job_match(selected["id"], report.score, priority_from_match(report.score, selected.get("deadline", "未标记")))
        st.success("匹配报告已生成。")
        st.rerun()

    reports = db.list_match_reports(selected["id"])
    if not reports:
        st.warning("该岗位还没有匹配报告。")
        return
    report = reports[0]
    metric_card("当前岗位匹配度", f"{report.get('score')}/100", "基于岗位技能要求和历史日志证据")
    tab1, tab2, tab3, tab4 = st.tabs(["强匹配", "弱匹配", "缺口", "行动计划"])
    with tab1:
        for item in report.get("strong_matches", []):
            st.success(f"{item.get('skill')}：{item.get('reason')}")
    with tab2:
        for item in report.get("weak_matches", []):
            st.warning(f"{item.get('skill')}：{item.get('reason')}｜相关经验：{', '.join(item.get('related', []))}")
    with tab3:
        for item in report.get("gaps", []):
            st.error(f"{item.get('skill')}：{item.get('reason')}")
    with tab4:
        for item in report.get("action_plan", []):
            st.write(f"- {item}")

    section_title("证据链")
    for item in report.get("evidence", []):
        with st.container(border=True):
            st.write(f"**{item.get('source')}｜{item.get('skill')}**")
            st.write(item.get("task"))
            st.caption(item.get("resume_bullet"))

    markdown = match_report_to_markdown(selected, report)
    st.download_button("导出匹配报告 Markdown", markdown, file_name=f"match_report_{selected['id']}.md")


def interview_page() -> None:
    page_header("面试素材生成", "基于目标岗位和实习日志生成自我介绍、STAR 故事和技术问答。")
    jobs = db.list_job_posts()
    if not jobs:
        st.info("请先新增岗位。")
        return
    selected = st.selectbox("选择岗位", jobs, format_func=job_label)
    if st.button("生成面试素材"):
        reports = db.list_match_reports(selected["id"])
        material = interview_agent.generate(selected, db.list_intern_logs(), reports[0] if reports else None)
        material_dict = asdict(material)
        db.add_interview_material(selected["id"], material_dict)
        st.success("面试素材已生成。")
        st.rerun()

    materials = db.list_interview_materials(selected["id"])
    if not materials:
        st.warning("该岗位还没有面试素材。")
        return
    material = materials[0]["material"]
    section_title("自我介绍")
    st.write(material.get("self_intro"))

    section_title("STAR 故事")
    for story in material.get("star_stories", []):
        st.code(story, language="markdown")

    section_title("简历 bullet")
    for bullet in material.get("resume_bullets", []):
        st.write(f"- {bullet}")

    section_title("技术问答")
    for item in material.get("technical_qa", []):
        with st.expander(item.get("question", "")):
            st.write(item.get("answer_hint", ""))

    section_title("可能追问")
    for question in material.get("follow_up_questions", []):
        st.write(f"- {question}")


def export_page() -> None:
    page_header("数据导出", "将日志、岗位库和匹配报告导出为 Markdown，方便继续整理。")
    logs = db.list_intern_logs()
    jobs = db.list_job_posts()
    col1, col2 = st.columns(2)
    col1.download_button("导出实习日志 Markdown", logs_to_markdown(logs), file_name="intern_logs.md")
    col2.download_button("导出岗位库 Markdown", jobs_to_markdown(jobs), file_name="embedded_jobs.md")

    section_title("数据库位置")
    st.code(str(db.db_path))


PAGES = {
    "总览": dashboard_page,
    "每日实习日志": log_page,
    "岗位发现与 JD 分析": job_page,
    "匹配度报告": match_page,
    "面试素材": interview_page,
    "导出": export_page,
}


def main() -> None:
    st.sidebar.title("Intern2Offer")
    st.sidebar.caption("嵌入式实习复盘与校招岗位管理")
    page_name = st.sidebar.radio("功能", list(PAGES.keys()))
    PAGES[page_name]()


if __name__ == "__main__":
    main()
