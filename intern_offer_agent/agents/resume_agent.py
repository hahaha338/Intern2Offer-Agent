from __future__ import annotations

from typing import Any

from ..models import ResumeReview
from ..services.llm_service import LLMError, LLMService, as_str, as_str_list
from ..text_utils import compact_text, find_skills


class ResumeAgent:
    def analyze(
        self,
        resume_text: str,
        filename: str = "",
        target_role: str = "嵌入式软件工程师",
        target_jd: str = "",
        logs: list[dict[str, Any]] | None = None,
        llm: LLMService | None = None,
    ) -> ResumeReview:
        text = resume_text.strip()
        fallback_source = "rules"
        fallback_note = "API 模型未启用或配置不完整。"
        if llm and llm.is_enabled():
            try:
                return self._analyze_with_llm(text, filename, target_role, target_jd, logs or [], llm)
            except LLMError as exc:
                fallback_source = "rules_fallback"
                fallback_note = str(exc)
        return self._analyze_with_rules(
            text,
            filename,
            target_role,
            target_jd,
            logs or [],
            fallback_source,
            fallback_note,
        )

    def _analyze_with_llm(
        self,
        resume_text: str,
        filename: str,
        target_role: str,
        target_jd: str,
        logs: list[dict[str, Any]],
        llm: LLMService,
    ) -> ResumeReview:
        log_evidence = self._log_evidence(logs)
        system_prompt = (
            "你是一个面向嵌入式校招的简历分析与优化 Agent。"
            "请输出严格 JSON，不要输出 Markdown 代码块。"
            "字段必须包括：detected_skills, strengths, issues, missing_keywords, "
            "optimization_strategy, optimized_summary, optimized_project_bullets, optimized_resume, action_items。"
            "其中 detected_skills、strengths、issues、missing_keywords、optimization_strategy、"
            "optimized_project_bullets、action_items 都是字符串数组。"
            "optimized_resume 是一份精简中文 Markdown 简历优化稿，控制在 1800 中文字以内。"
            "必须基于原简历和实习日志证据优化，不要编造学校、公司、奖项、论文、量化指标或不存在的经历。"
            "如果原简历缺少量化结果，只能用占位提示，例如“将耗时/丢包率/性能指标补充为真实数据”。"
            "重点面向 C/C++、STM32、RTOS、Linux 驱动、UART、SPI、I2C、CAN、中断、DMA、调试工具等嵌入式岗位关键词。"
            "所有数组字段最多返回 6 条，每条不超过 80 字。"
        )
        user_prompt = (
            f"文件名：{filename}\n"
            f"目标岗位：{target_role or '嵌入式软件工程师'}\n"
            f"目标 JD：\n{compact_text(target_jd, 2500)}\n\n"
            f"候选人原始简历：\n{compact_text(resume_text, 6500)}\n\n"
            f"系统中已有实习日志证据：\n{log_evidence}\n"
        )
        payload = llm.chat_json(system_prompt, user_prompt, temperature=0.15, max_tokens=2600)
        rule_skills = find_skills(resume_text + "\n" + target_jd)
        llm_skills = as_str_list(payload.get("detected_skills"))
        skills = list(dict.fromkeys([*llm_skills, *rule_skills]))
        return ResumeReview(
            filename=filename,
            target_role=target_role or "嵌入式软件工程师",
            target_jd=target_jd,
            original_text=resume_text,
            detected_skills=skills,
            strengths=as_str_list(payload.get("strengths")),
            issues=as_str_list(payload.get("issues")),
            missing_keywords=as_str_list(payload.get("missing_keywords")),
            optimization_strategy=as_str_list(payload.get("optimization_strategy")),
            optimized_summary=as_str(payload.get("optimized_summary")),
            optimized_project_bullets=as_str_list(payload.get("optimized_project_bullets")),
            optimized_resume=as_str(payload.get("optimized_resume")) or self._fallback_optimized_resume(resume_text, skills, logs),
            action_items=as_str_list(payload.get("action_items")),
            analysis_source="api",
            analysis_note=f"API 模型调用成功：{llm.model}",
        )

    def _analyze_with_rules(
        self,
        resume_text: str,
        filename: str,
        target_role: str,
        target_jd: str,
        logs: list[dict[str, Any]],
        source: str,
        note: str,
    ) -> ResumeReview:
        skills = find_skills(resume_text)
        target_skills = find_skills(target_jd) if target_jd else []
        missing = [skill for skill in target_skills if skill not in skills][:10]
        issues = self._rule_issues(resume_text, skills)
        bullets = self._project_bullets(logs, skills)
        strategy = [
            "把项目经历改成“背景/任务 - 行动 - 结果”的表达，突出问题定位和工程闭环。",
            "将嵌入式关键词前置到技能栈和项目标题附近，提高 JD 关键词命中率。",
            "补充真实量化指标，例如通信速率、丢包率、启动耗时、内存占用、测试覆盖或问题复现频率。",
        ]
        if missing:
            strategy.append("针对目标 JD 缺失关键词补充学习记录、项目证据或实习日志，不建议硬塞没有证据的技能。")
        return ResumeReview(
            filename=filename,
            target_role=target_role or "嵌入式软件工程师",
            target_jd=target_jd,
            original_text=resume_text,
            detected_skills=skills,
            strengths=self._rule_strengths(skills, resume_text),
            issues=issues,
            missing_keywords=missing,
            optimization_strategy=strategy,
            optimized_summary=self._optimized_summary(skills, target_role),
            optimized_project_bullets=bullets,
            optimized_resume=self._fallback_optimized_resume(resume_text, skills, logs),
            action_items=self._action_items(missing, issues),
            analysis_source=source,
            analysis_note=note,
        )

    def _rule_strengths(self, skills: list[str], resume_text: str) -> list[str]:
        strengths: list[str] = []
        if skills:
            strengths.append(f"简历中已出现嵌入式相关关键词：{'、'.join(skills[:8])}。")
        if "实习" in resume_text or "项目" in resume_text:
            strengths.append("已有经历模块，适合继续改造成可面试追问的项目叙述。")
        if any(keyword in resume_text for keyword in ["调试", "定位", "解决", "优化"]):
            strengths.append("存在问题定位或调试表达，可以进一步补充工具、过程和结果。")
        return strengths or ["简历已有基础信息，下一步需要补充嵌入式项目、技能证据和结果指标。"]

    def _rule_issues(self, resume_text: str, skills: list[str]) -> list[str]:
        issues: list[str] = []
        if len(skills) < 5:
            issues.append("嵌入式关键词偏少，可能无法充分覆盖 MCU、外设、RTOS、Linux 驱动或调试工具要求。")
        if not any(char.isdigit() for char in resume_text):
            issues.append("缺少量化结果，建议补充真实数据支撑经历价值。")
        if "项目" not in resume_text and "实习" not in resume_text:
            issues.append("缺少项目或实习经历模块，校招简历说服力会不足。")
        if not any(keyword in resume_text for keyword in ["问题", "定位", "调试", "验证", "测试"]):
            issues.append("经历描述偏结果罗列，缺少嵌入式岗位重视的问题定位、验证和调试过程。")
        return issues or ["主要问题不明显，建议继续增强关键词密度、量化结果和项目闭环表达。"]

    def _optimized_summary(self, skills: list[str], target_role: str) -> str:
        skill_text = "、".join(skills[:6]) or "C/C++、MCU 外设、RTOS、调试工具"
        return (
            f"面向{target_role or '嵌入式软件工程师'}岗位，具备{skill_text}等基础，"
            "关注嵌入式模块开发、问题定位和软硬件联调，能够将实习/项目经历沉淀为可验证的工程结果。"
        )

    def _project_bullets(self, logs: list[dict[str, Any]], skills: list[str]) -> list[str]:
        bullets = [log.get("resume_bullet", "") for log in logs if log.get("resume_bullet")]
        if bullets:
            return bullets[:6]
        skill_text = "、".join(skills[:5]) or "嵌入式相关模块"
        return [
            f"围绕{skill_text}完成模块开发与调试，补充真实问题、定位方法、验证结果后可作为项目 bullet。",
            "使用串口日志、断点调试、示波器/逻辑分析仪等方法定位通信或时序问题，并沉淀复盘记录。",
        ]

    def _fallback_optimized_resume(self, resume_text: str, skills: list[str], logs: list[dict[str, Any]]) -> str:
        summary = self._optimized_summary(skills, "嵌入式软件工程师")
        bullets = self._project_bullets(logs, skills)
        return "\n".join(
            [
                "# 简历优化稿",
                "",
                "## 个人概要",
                summary,
                "",
                "## 技能栈",
                "、".join(skills[:12]) if skills else "C/C++、STM32、UART/SPI/I2C、RTOS、GDB、Git（请按真实掌握情况删改）",
                "",
                "## 项目/实习经历优化 bullet",
                *[f"- {bullet}" for bullet in bullets],
                "",
                "## 原简历保留内容",
                compact_text(resume_text, 2500),
            ]
        )

    def _action_items(self, missing: list[str], issues: list[str]) -> list[str]:
        actions = [
            "逐条检查项目经历是否包含背景、你的动作、使用工具、结果验证四个要素。",
            "把简历中泛泛的“负责/参与/熟悉”改成具体动作，例如“实现、调试、定位、验证、优化”。",
        ]
        if missing:
            actions.append(f"优先补齐目标 JD 相关关键词证据：{'、'.join(missing[:6])}。")
        if any("量化" in issue for issue in issues):
            actions.append("回看实习日志，补充真实量化指标，不能凭空编造。")
        return actions

    def _log_evidence(self, logs: list[dict[str, Any]]) -> list[dict[str, str]]:
        evidence = []
        for log in logs[:5]:
            evidence.append(
                {
                    "date": str(log.get("date", "")),
                    "task": compact_text(str(log.get("task", "")), 80),
                    "skills": "、".join(log.get("skills", [])[:8]),
                    "resume_bullet": compact_text(str(log.get("resume_bullet", "")), 140),
                }
            )
        return evidence
