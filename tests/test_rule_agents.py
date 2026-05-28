import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from intern_offer_agent.agents.jd_agent import JDAnalysisAgent
from intern_offer_agent.job_status import job_status_label, normalize_job_status
from intern_offer_agent.agents.log_agent import InternLogAgent
from intern_offer_agent.agents.resume_agent import ResumeAgent
from intern_offer_agent.services.llm_service import LLMError, LLMService, extract_json_object
from intern_offer_agent.services.resume_parser import parse_resume_file
from intern_offer_agent.models import JobPost
from intern_offer_agent.storage import AgentDatabase


class RuleAgentTests(unittest.TestCase):
    def test_log_agent_extracts_embedded_skills(self):
        text = "今天调试 STM32 UART DMA 接收，遇到 IDLE 中断不稳定，调整 HAL 库处理顺序后恢复正常。"
        result = InternLogAgent().analyze(text, "2026-05-25")
        self.assertIn("STM32", result.skills)
        self.assertIn("UART", result.skills)
        self.assertIn("DMA", result.skills)
        self.assertTrue(result.resume_bullet_candidate)

    def test_jd_agent_extracts_required_skills(self):
        jd = "嵌入式软件工程师，要求熟悉 C 语言、STM32、UART、SPI、I2C，了解 FreeRTOS 优先。"
        result = JDAnalysisAgent().analyze(jd, "测试公司", "嵌入式软件工程师")
        self.assertIn("STM32", result.required_skills)
        self.assertIn("UART", result.required_skills)
        self.assertIn("FreeRTOS", result.bonus_skills)

    def test_delete_intern_log(self):
        with TemporaryDirectory() as tmp:
            db = AgentDatabase(Path(tmp) / "test.db")
            analysis = InternLogAgent().analyze("今天调试 STM32 UART DMA，修复中断异常后恢复正常。", "2026-05-25")
            log_id = db.add_intern_log(analysis)

            self.assertEqual(len(db.list_intern_logs()), 1)
            self.assertTrue(db.delete_intern_log(log_id))
            self.assertEqual(db.list_intern_logs(), [])
            self.assertFalse(db.delete_intern_log(log_id))

    def test_job_status_normalizes_legacy_values(self):
        self.assertEqual(normalize_job_status("new"), "unapplied")
        self.assertEqual(normalize_job_status("saved"), "unapplied")
        self.assertEqual(normalize_job_status("written_test"), "written_test")
        self.assertEqual(job_status_label("offer"), "已发offer")

    def test_resume_agent_rule_review_detects_embedded_skills(self):
        text = "项目经历：基于 STM32 使用 C 语言实现 UART DMA 接收，并通过逻辑分析仪定位串口丢包问题。"
        review = ResumeAgent().analyze(text, filename="resume.md", target_role="嵌入式软件工程师")
        self.assertIn("STM32", review.detected_skills)
        self.assertIn("UART", review.detected_skills)
        self.assertTrue(review.optimized_resume)

    def test_resume_parser_reads_markdown_text(self):
        text = parse_resume_file("resume.md", "熟悉 STM32 和 UART 调试".encode("utf-8"))
        self.assertIn("STM32", text)

    def test_resume_agent_uses_enabled_llm(self):
        class FakeLLM:
            model = "fake-model"

            def is_enabled(self):
                return True

            def chat_json(self, system_prompt, user_prompt, temperature=0.1, max_tokens=None):
                return {
                    "detected_skills": ["STM32", "UART"],
                    "strengths": ["项目经历具体"],
                    "issues": ["缺少量化结果"],
                    "missing_keywords": ["FreeRTOS"],
                    "optimization_strategy": ["补充真实指标"],
                    "optimized_summary": "面向嵌入式岗位的优化概要。",
                    "optimized_project_bullets": ["实现 UART DMA 接收并完成调试。"],
                    "optimized_resume": "# 优化稿",
                    "action_items": ["补充验证数据"],
                }

        review = ResumeAgent().analyze(
            "项目经历：基于 STM32 调试 UART DMA 接收问题，并完成验证。",
            llm=FakeLLM(),
        )
        self.assertEqual(review.analysis_source, "api")
        self.assertEqual(review.analysis_note, "API 模型调用成功：fake-model")

    def test_database_delete_job_resume_and_interview_material(self):
        with TemporaryDirectory() as tmp:
            db = AgentDatabase(Path(tmp) / "test.db")
            job = JobPost(
                company="测试公司",
                position="嵌入式软件工程师",
                raw_text="要求 STM32 UART",
                batch="秋招正式批",
                city=["深圳"],
                degree="本科及以上",
                source_name="manual",
                source_url="",
                domain="MCU / 外设驱动",
                required_skills=["STM32", "UART"],
                bonus_skills=[],
                responsibilities=[],
                interview_topics=[],
                deadline="未标记",
                status="unapplied",
                priority="medium",
            )
            job_id, _ = db.upsert_job_post(job)
            material_id = db.add_interview_material(job_id, {"self_intro": "demo"})
            review_id = db.add_resume_review(
                {
                    "filename": "resume.md",
                    "target_role": "嵌入式软件工程师",
                    "target_jd": "",
                    "original_text": "熟悉 STM32",
                }
            )

            self.assertTrue(db.delete_interview_material(material_id))
            self.assertFalse(db.list_interview_materials(job_id))
            self.assertTrue(db.delete_resume_review(review_id))
            self.assertFalse(db.list_resume_reviews())
            self.assertTrue(db.delete_job_post(job_id))
            self.assertIsNone(db.get_job_post(job_id))

    def test_extract_json_object_from_markdown(self):
        payload = extract_json_object('```json\n{"task": "调试串口", "skills": ["UART"]}\n```')
        self.assertEqual(payload["task"], "调试串口")
        self.assertEqual(payload["skills"], ["UART"])

    def test_api_llm_requires_key_when_enabled(self):
        service = LLMService(enabled=True, base_url="https://api.example.com/v1", model="demo", api_key="")
        self.assertFalse(service.is_enabled())
        ok, message = service.health()
        self.assertFalse(ok)
        self.assertIn("API Key", message)

        configured = LLMService(enabled=True, base_url="https://api.example.com/v1", model="demo", api_key="sk-test")
        self.assertTrue(configured.is_enabled())

    def test_api_empty_response_becomes_llm_error(self):
        class EmptyResponse:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return b""

        service = LLMService(enabled=True, base_url="https://api.example.com/v1", model="demo", api_key="sk-test")
        with patch("urllib.request.urlopen", return_value=EmptyResponse()):
            with self.assertRaises(LLMError):
                service.chat("system", "user")

    def test_chat_passes_optional_max_tokens(self):
        captured = {}

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return b'{"choices":[{"message":{"content":"OK"}}]}'

        def fake_urlopen(request, timeout):
            captured["payload"] = request.data
            captured["timeout"] = timeout
            return Response()

        service = LLMService(
            enabled=True,
            base_url="https://api.example.com/v1",
            model="demo",
            api_key="sk-test",
            timeout=240,
        )
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            self.assertEqual(service.chat("system", "user", max_tokens=8), "OK")
        self.assertIn(b'"max_tokens": 8', captured["payload"])
        self.assertEqual(captured["timeout"], 240)

    def test_api_base_url_accepts_full_chat_endpoint(self):
        service = LLMService(
            enabled=True,
            base_url="https://api.example.com/v1/chat/completions",
            model="demo",
            api_key="sk-test",
        )
        self.assertEqual(service.normalized_base_url(), "https://api.example.com/v1")
        self.assertEqual(service.chat_url(), "https://api.example.com/v1/chat/completions")
        self.assertEqual(service.models_url(), "https://api.example.com/v1/models")

    def test_580ai_root_url_is_normalized_to_v1(self):
        service = LLMService(
            enabled=True,
            base_url="https://cc.580ai.net",
            model="demo",
            api_key="sk-test",
        )
        self.assertEqual(service.normalized_base_url(), "https://cc.580ai.net/v1")
        self.assertEqual(service.chat_url(), "https://cc.580ai.net/v1/chat/completions")


if __name__ == "__main__":
    unittest.main()
