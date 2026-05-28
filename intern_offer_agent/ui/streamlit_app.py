from __future__ import annotations

import html
import os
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
from intern_offer_agent.agents.resume_agent import ResumeAgent
from intern_offer_agent.job_status import (
    JOB_STATUS_LABELS,
    JOB_STATUS_OPTIONS,
    job_status_label,
    job_status_tone,
    normalize_job_status,
)
from intern_offer_agent.services.export_service import (
    jobs_to_markdown,
    logs_to_markdown,
    resume_review_to_markdown,
)
from intern_offer_agent.services.llm_service import LLMService
from intern_offer_agent.services.resume_parser import parse_resume_file
from intern_offer_agent.storage import AgentDatabase


DEFAULT_API_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_API_MODEL = "qwen-max"
DEFAULT_API_TIMEOUT = 240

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
          --bg: #f4f8fb;
          --panel: #ffffff;
          --border: #d8e3ef;
          --text: #111827;
          --muted: #627083;
          --accent: #1769e0;
          --accent-2: #0f9f9a;
          --accent-3: #f59e0b;
          --accent-soft: #e9f2ff;
          --green: #128457;
          --green-soft: #e7f5ee;
          --amber: #9a5b00;
          --amber-soft: #fff4dd;
          --red: #b42318;
          --red-soft: #feeceb;
          --slate-soft: #eef2f6;
        }

        [data-testid="stAppViewContainer"] {
          background:
            linear-gradient(180deg, #edf7ff 0, #f8fbff 220px, var(--bg) 100%);
        }

        [data-testid="stSidebar"] {
          background: linear-gradient(180deg, #ffffff 0%, #f3f8ff 100%);
          border-right: 1px solid var(--border);
        }

        [data-testid="stSidebar"] h1 {
          color: var(--text);
          font-weight: 820;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label {
          border-radius: 8px;
          padding: 0.15rem 0.3rem;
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
          padding: 1.15rem 1.25rem;
          border: 1px solid #cfe0f2;
          border-radius: 16px;
          background:
            linear-gradient(135deg, rgba(23, 105, 224, 0.14), rgba(15, 159, 154, 0.10) 48%, rgba(245, 158, 11, 0.12)),
            #ffffff;
          box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08);
          position: relative;
          overflow: hidden;
        }

        .page-head .kicker {
          margin: 0 0 0.35rem 0;
          color: var(--accent);
          font-size: 0.82rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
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

        .page-head::after {
          content: "";
          position: absolute;
          left: 0;
          right: 0;
          bottom: 0;
          height: 4px;
          background: linear-gradient(90deg, var(--accent), var(--accent-2), var(--accent-3));
        }

        .section-title {
          margin: 1.25rem 0 0.65rem 0;
          font-size: 1.05rem;
          font-weight: 750;
          color: var(--text);
          display: flex;
          align-items: center;
          gap: 0.55rem;
        }

        .section-title::before {
          content: "";
          width: 0.42rem;
          height: 1.05rem;
          border-radius: 999px;
          background: linear-gradient(180deg, var(--accent), var(--accent-2));
        }

        .metric-card {
          background:
            linear-gradient(#ffffff, #ffffff) padding-box,
            linear-gradient(135deg, rgba(23,105,224,.55), rgba(15,159,154,.42), rgba(245,158,11,.36)) border-box;
          border: 1px solid var(--border);
          border-radius: 14px;
          padding: 1rem 1.05rem;
          min-height: 104px;
          box-shadow: 0 8px 18px rgba(15, 23, 42, 0.08);
          position: relative;
          overflow: hidden;
        }

        .metric-card::before {
          content: "";
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          height: 3px;
          background: linear-gradient(90deg, var(--accent), var(--accent-2));
        }

        .metric-card .label {
          color: var(--muted);
          font-size: 0.86rem;
          margin-bottom: 0.45rem;
        }

        .metric-card .value {
          color: var(--text);
          font-size: 2.05rem;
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
          padding: 0 0.62rem;
          border-radius: 999px;
          font-size: 0.78rem;
          font-weight: 650;
          margin: 0 0.3rem 0.32rem 0;
          border: 1px solid transparent;
          white-space: nowrap;
        }

        .badge-blue { color: #1554a3; background: var(--accent-soft); border-color: #b9d5ff; }
        .badge-green { color: var(--green); background: var(--green-soft); border-color: #bfe6d2; }
        .badge-amber { color: var(--amber); background: var(--amber-soft); border-color: #f2d392; }
        .badge-red { color: var(--red); background: var(--red-soft); border-color: #fac7c2; }
        .badge-slate { color: #465568; background: var(--slate-soft); border-color: #d8e0e8; }

        .summary-box {
          background:
            linear-gradient(135deg, rgba(23, 105, 224, 0.07), rgba(15, 159, 154, 0.05)),
            var(--panel);
          border: 1px solid var(--border);
          border-left: 5px solid var(--accent);
          border-radius: 14px;
          padding: 1rem 1.1rem;
          color: var(--text);
          box-shadow: 0 8px 18px rgba(15, 23, 42, 0.07);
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
          border-radius: 14px;
          box-shadow: 0 8px 18px rgba(15, 23, 42, 0.06);
          background: #ffffff;
        }

        div.stButton > button,
        div.stDownloadButton > button,
        div.stLinkButton > a {
          border-radius: 9px;
          border: 1px solid var(--border);
          font-weight: 650;
        }

        div.stButton > button:hover,
        div.stDownloadButton > button:hover,
        div.stLinkButton > a:hover {
          border-color: var(--accent);
          color: var(--accent);
          box-shadow: 0 4px 12px rgba(23, 105, 224, 0.14);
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
interview_agent = InterviewMaterialAgent()
resume_agent = ResumeAgent()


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


def job_status_counts(jobs: list[dict[str, Any]]) -> dict[str, int]:
    counts = {status: 0 for status in JOB_STATUS_OPTIONS}
    for job in jobs:
        counts[normalize_job_status(job.get("status"))] += 1
    return counts


def field(label: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="field-label">{html.escape(label)}</div>
        <div class="field-value">{html.escape(value or "未补充")}</div>
        """,
        unsafe_allow_html=True,
    )


def render_source_notice(source: str | None, note: str = "") -> None:
    source = source or "rules"
    if source == "api":
        st.success(f"本次分析来源：API 模型。{note}")
    elif source == "rules_fallback":
        st.warning(f"本次分析来源：规则兜底。API 调用未成功：{note or '未返回具体原因'}")
    else:
        st.info("本次分析来源：规则分析。")


def get_llm_service() -> LLMService:
    timeout_value = st.session_state.get("api_timeout", os.getenv("LLM_TIMEOUT", DEFAULT_API_TIMEOUT))
    try:
        timeout = int(timeout_value)
    except (TypeError, ValueError):
        timeout = DEFAULT_API_TIMEOUT
    return LLMService(
        base_url=st.session_state.get("api_base_url", os.getenv("LLM_BASE_URL", DEFAULT_API_BASE_URL)),
        model=st.session_state.get("api_model", os.getenv("LLM_MODEL", DEFAULT_API_MODEL)),
        api_key=st.session_state.get("api_key", os.getenv("LLM_API_KEY", "")),
        enabled=bool(st.session_state.get("api_enabled", False)),
        timeout=timeout,
    )


def render_model_status(compact: bool = False) -> None:
    llm = get_llm_service()
    if not llm.is_enabled():
        st.caption("API 模型：未启用或配置不完整，当前使用规则分析。")
        return
    if compact:
        st.success("API 模型已启用")
        return
    ok, message = llm.health()
    if ok:
        st.success(message)
    else:
        st.warning(message)


def render_sidebar() -> str:
    st.sidebar.title("Intern2Offer")
    st.sidebar.caption("嵌入式实习复盘与校招岗位管理")
    page_name = st.sidebar.radio("功能", list(PAGES.keys()))
    with st.sidebar.expander("API 模型", expanded=False):
        st.checkbox("启用 API 模型", key="api_enabled")
        st.text_input(
            "Base URL",
            key="api_base_url",
            value=st.session_state.get("api_base_url", os.getenv("LLM_BASE_URL", DEFAULT_API_BASE_URL)),
            help="推荐填到 /v1。若误填完整 /chat/completions，系统会自动修正。",
        )
        st.text_input(
            "API Key",
            key="api_key",
            value=st.session_state.get("api_key", os.getenv("LLM_API_KEY", "")),
            type="password",
        )
        st.text_input(
            "模型名称",
            key="api_model",
            value=st.session_state.get("api_model", os.getenv("LLM_MODEL", DEFAULT_API_MODEL)),
            help="默认使用阿里 DashScope 的 qwen-max，也可以改成 qwen-plus、qwen-turbo 等。",
        )
        st.number_input(
            "请求超时秒数",
            min_value=30,
            max_value=600,
            value=int(st.session_state.get("api_timeout", os.getenv("LLM_TIMEOUT", DEFAULT_API_TIMEOUT))),
            step=30,
            key="api_timeout",
            help="简历分析输入较长，qwen-max 建议 240 秒以上。",
        )
        llm = get_llm_service()
        st.caption(f"实际聊天请求：{llm.chat_url()}｜超时：{llm.timeout} 秒")
        if "580ai.net" in st.session_state.get("api_base_url", ""):
            st.caption("580AI / New API 地址会自动补全为 /v1/chat/completions。")
        if st.button("检查 API 状态"):
            render_model_status()
            if llm.is_enabled():
                try:
                    models = llm.list_models()
                    if models:
                        st.caption("可用模型：" + "、".join(models[:6]))
                except Exception:
                    pass
        if st.button("发送测试请求"):
            llm = get_llm_service()
            if not llm.is_enabled():
                st.warning("请先启用 API 模型，并填写 Base URL、API Key 和模型名称。")
            else:
                try:
                    result = llm.chat("你是 API 连通性测试助手。", "只回复 OK。", temperature=0, max_tokens=8)
                    st.success(f"测试成功：{result[:120]}")
                except Exception as exc:
                    st.error(f"测试失败：{exc}")
        st.caption("API Key 只保存在当前页面会话里；未启用或调用失败时，系统会自动使用规则分析。")
    return page_name


def job_label(job: dict[str, Any]) -> str:
    return (
        f"#{job['id']} {job.get('company')} - {job.get('position')}"
        f"｜{job_status_label(job.get('status'))}｜{job.get('batch')}"
    )


def show_job_card(job: dict[str, Any]) -> None:
    status = normalize_job_status(job.get("status"))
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
                badge(JOB_STATUS_LABELS[status], job_status_tone(status)),
                unsafe_allow_html=True,
            )
            render_skill_tags(job.get("required_skills", [])[:10])
            if job.get("source_url"):
                st.link_button("打开岗位链接", job["source_url"])
        with right:
            field("当前状态", JOB_STATUS_LABELS[status])
            field("截止日期", job.get("deadline", "未标记"))
        with st.expander("查看岗位描述 / JD 原文", expanded=False):
            if job.get("responsibilities"):
                section_title("岗位职责")
                for item in job.get("responsibilities", []):
                    st.write(f"- {item}")
            if job.get("bonus_skills"):
                section_title("加分技能")
                render_badges(job.get("bonus_skills", []), "green")
            if job.get("interview_topics"):
                section_title("可能面试主题")
                for item in job.get("interview_topics", []):
                    st.write(f"- {item}")
            section_title("JD 原文")
            st.text_area(
                "JD 原文",
                job.get("raw_text", ""),
                height=220,
                disabled=True,
                label_visibility="collapsed",
                key=f"job_raw_text_{job.get('id')}",
            )


def dashboard_page() -> None:
    page_header("总览", "跟踪实习复盘、岗位库、简历优化和面试素材的整体状态。")
    render_model_status(compact=True)
    logs = db.list_intern_logs()
    jobs = db.list_job_posts()
    resume_reviews = db.list_resume_reviews()
    unapplied_jobs = [job for job in jobs if normalize_job_status(job.get("status")) == "unapplied"]
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("实习日志", len(logs), "可沉淀为项目和面试素材")
    with col2:
        metric_card("岗位数量", len(jobs), "提前批、秋招、春招统一管理")
    with col3:
        metric_card("未投递岗位", len(unapplied_jobs), "需要继续推进投递")
    with col4:
        metric_card("简历分析", len(resume_reviews), "支持上传后分析与优化")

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
            analysis = log_agent.analyze(raw_text, log_date.isoformat(), llm=get_llm_service())
            log_id = db.add_intern_log(analysis)
            st.success(f"已保存日志 #{log_id}")
            render_source_notice(analysis.analysis_source, analysis.analysis_note)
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
        with st.expander(f"{log.get('date')}｜{log.get('task')}"):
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
                    st.success(f"已删除日志 #{log_id}。如果后续要优化简历或生成面试素材，建议重新分析以刷新证据链。")
                    st.rerun()
                else:
                    st.warning("这条日志不存在或已经被删除。")


def job_page() -> None:
    page_header("岗位发现与 JD 分析", "手动导入嵌入式校招岗位，形成可筛选、可跟踪的岗位库。")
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
            job = job_agent.ingest_manual_job(raw_jd, company, position, source_name, source_url, logs, llm=get_llm_service())
            job_id, created = db.upsert_job_post(job)
            st.success(f"{'新增' if created else '已存在，已更新'}岗位 #{job_id}")
            render_source_notice(job.analysis_source, job.analysis_note)

    section_title("岗位库")
    all_jobs = db.list_job_posts()
    counts = job_status_counts(all_jobs)
    count_cols = st.columns(6)
    with count_cols[0]:
        metric_card("全部", len(all_jobs), "岗位总数")
    for index, status in enumerate(JOB_STATUS_OPTIONS, start=1):
        with count_cols[index]:
            metric_card(JOB_STATUS_LABELS[status], counts[status], "当前状态")

    status_tabs = ["全部", *JOB_STATUS_OPTIONS]
    status_filter = st.radio(
        "状态筛选",
        status_tabs,
        horizontal=True,
        format_func=lambda value: "全部" if value == "全部" else JOB_STATUS_LABELS[value],
    )
    jobs = [
        job
        for job in all_jobs
        if status_filter == "全部" or normalize_job_status(job.get("status")) == status_filter
    ]
    if not jobs:
        st.info("当前状态下还没有岗位。")
        return
    for job in jobs:
        show_job_card(job)
        current_status = normalize_job_status(job.get("status"))
        cols = st.columns([2, 1, 1.4, 3.6])
        selected_status = cols[0].selectbox(
            "修改岗位状态",
            JOB_STATUS_OPTIONS,
            index=JOB_STATUS_OPTIONS.index(current_status),
            key=f"status_select_{job['id']}",
            format_func=lambda value: JOB_STATUS_LABELS[value],
        )
        if cols[1].button("更新", key=f"update_status_{job['id']}", disabled=selected_status == current_status):
            db.update_job_status(job["id"], selected_status)
            st.rerun()
        confirm_delete_job = cols[2].checkbox("确认删除", key=f"confirm_delete_job_{job['id']}")
        if cols[3].button("删除岗位", key=f"delete_job_{job['id']}", disabled=not confirm_delete_job):
            deleted = db.delete_job_post(int(job["id"]))
            if deleted:
                st.success("岗位已删除。")
                st.rerun()
            else:
                st.warning("岗位不存在或已经被删除。")


def render_resume_review(review: dict[str, Any], key_prefix: str) -> None:
    render_source_notice(review.get("analysis_source"), review.get("analysis_note", ""))
    col1, col2, col3 = st.columns(3)
    with col1:
        metric_card("识别技能", len(review.get("detected_skills", [])), "来自简历与目标 JD")
    with col2:
        metric_card("待优化问题", len(review.get("issues", [])), "结构、关键词、量化表达")
    with col3:
        metric_card("缺失关键词", len(review.get("missing_keywords", [])), "填写目标 JD 后更准确")

    tab1, tab2, tab3, tab4 = st.tabs(["诊断", "优化稿", "项目 bullet", "行动清单"])
    with tab1:
        section_title("识别到的技能")
        render_skill_tags(review.get("detected_skills", []))
        section_title("优势")
        for item in review.get("strengths", []):
            st.success(item)
        section_title("主要问题")
        for item in review.get("issues", []):
            st.warning(item)
        if review.get("missing_keywords"):
            section_title("相对目标 JD 缺失的关键词")
            render_badges(review.get("missing_keywords", []), "amber")
    with tab2:
        section_title("优化概要")
        st.write(review.get("optimized_summary", ""))
        section_title("完整优化稿")
        st.code(review.get("optimized_resume", ""), language="markdown")
    with tab3:
        for bullet in review.get("optimized_project_bullets", []):
            st.write(f"- {bullet}")
    with tab4:
        section_title("优化策略")
        for item in review.get("optimization_strategy", []):
            st.write(f"- {item}")
        section_title("下一步动作")
        for item in review.get("action_items", []):
            st.write(f"- {item}")

    st.download_button(
        "导出本次简历优化 Markdown",
        resume_review_to_markdown(review),
        file_name="resume_review.md",
        key=f"download_resume_review_{key_prefix}",
    )


def resume_page() -> None:
    page_header("简历分析与优化", "上传本地简历，让模型按嵌入式校招方向做诊断、改写和行动建议。")
    llm = get_llm_service()
    if llm.is_enabled():
        st.success(f"简历分析将调用 API 模型：{llm.model}，请求地址：{llm.chat_url()}，超时：{llm.timeout} 秒")
        st.caption("为降低超时概率，系统会自动压缩简历/JD 输入，并要求模型返回精简优化稿。")
    else:
        st.warning("简历分析当前没有可用 API 配置。请在左侧启用 API 模型并填写 API Key，否则只会使用规则兜底。")
    with st.form("resume_form", clear_on_submit=False):
        uploaded_file = st.file_uploader("上传简历", type=["txt", "md", "markdown", "pdf", "docx"])
        pasted_resume = st.text_area(
            "或直接粘贴简历文本",
            height=180,
            placeholder="如果 PDF 是扫描件或解析为空，可以把简历文本粘贴到这里。",
        )
        target_role = st.text_input("目标岗位方向", value="嵌入式软件工程师")
        target_jd = st.text_area(
            "目标 JD（可选）",
            height=180,
            placeholder="如果有具体岗位 JD，可以粘贴进来，系统会据此检查关键词缺口和改写方向。",
        )
        submitted = st.form_submit_button("分析并优化简历")

    if submitted:
        resume_text = pasted_resume.strip()
        filename = "粘贴文本"
        if uploaded_file is not None:
            try:
                resume_text = parse_resume_file(uploaded_file.name, uploaded_file.getvalue())
                filename = uploaded_file.name
            except ValueError as exc:
                if not resume_text:
                    st.error(str(exc))
                    return
                st.warning(f"上传文件解析失败，已改用粘贴文本：{exc}")
        if not resume_text:
            st.warning("请先上传一份简历，或直接粘贴简历文本。")
            return
        if len(resume_text.strip()) < 40:
            st.warning("解析出的简历文本过短，请检查文件内容，或把简历正文粘贴到文本框。")
            return
        with st.expander("查看本次解析出的简历文本", expanded=False):
            st.text_area("解析结果", resume_text[:6000], height=240, disabled=True)
        review = resume_agent.analyze(
            resume_text,
            filename=filename,
            target_role=target_role,
            target_jd=target_jd,
            logs=db.list_intern_logs(),
            llm=llm,
        )
        if review.analysis_source == "rules":
            st.warning(f"本次未调用 API：{review.analysis_note}")
        elif review.analysis_source == "rules_fallback":
            st.warning(f"已尝试调用 API，但失败后使用规则兜底：{review.analysis_note}")
        review_dict = asdict(review)
        review_id = db.add_resume_review(review_dict)
        st.success(f"简历分析已完成并保存 #{review_id}")
        render_resume_review(review_dict, f"new_{review_id}")

    section_title("最近简历分析")
    reviews = db.list_resume_reviews(limit=5)
    if not reviews:
        st.info("还没有简历分析记录。")
        return
    for item in reviews:
        review_id = int(item["id"])
        review = item["review"]
        with st.expander(f"{item.get('created_at')}｜{item.get('filename')}｜{item.get('target_role') or '未填写目标岗位'}"):
            render_resume_review(review, f"history_{review_id}")
            confirm_delete = st.checkbox("确认删除这条简历分析", key=f"confirm_delete_resume_{review_id}")
            if st.button("删除简历分析", key=f"delete_resume_{review_id}", disabled=not confirm_delete):
                deleted = db.delete_resume_review(review_id)
                if deleted:
                    st.success("简历分析记录已删除。")
                    st.rerun()
                else:
                    st.warning("这条记录不存在或已经被删除。")


def interview_page() -> None:
    page_header("面试素材生成", "基于目标岗位和实习日志生成自我介绍、STAR 故事和技术问答。")
    jobs = db.list_job_posts()
    if not jobs:
        st.info("请先新增岗位。")
        return
    selected = st.selectbox("选择岗位", jobs, format_func=job_label)
    if st.button("生成面试素材"):
        material = interview_agent.generate(selected, db.list_intern_logs(), None, llm=get_llm_service())
        material_dict = asdict(material)
        db.add_interview_material(selected["id"], material_dict)
        st.success("面试素材已生成。")
        st.rerun()

    materials = db.list_interview_materials(selected["id"])
    if not materials:
        st.warning("该岗位还没有面试素材。")
        return
    for index, record in enumerate(materials, start=1):
        material_id = int(record["id"])
        material = record["material"]
        title = f"面试素材 #{material_id}｜{record.get('created_at')}"
        with st.expander(title, expanded=index == 1):
            render_source_notice(material.get("analysis_source"), material.get("analysis_note", ""))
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
                with st.container(border=True):
                    st.write(f"**{item.get('question', '')}**")
                    st.write(item.get("answer_hint", ""))

            section_title("可能追问")
            for question in material.get("follow_up_questions", []):
                st.write(f"- {question}")

            confirm_delete = st.checkbox("确认删除这条面试素材", key=f"confirm_delete_material_{material_id}")
            if st.button("删除面试素材", key=f"delete_material_{material_id}", disabled=not confirm_delete):
                deleted = db.delete_interview_material(material_id)
                if deleted:
                    st.success("面试素材已删除。")
                    st.rerun()
                else:
                    st.warning("这条面试素材不存在或已经被删除。")


def export_page() -> None:
    page_header("数据导出", "将日志和岗位库导出为 Markdown，方便继续整理。")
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
    "简历分析与优化": resume_page,
    "面试素材": interview_page,
    "导出": export_page,
}


def main() -> None:
    page_name = render_sidebar()
    PAGES[page_name]()


if __name__ == "__main__":
    main()
