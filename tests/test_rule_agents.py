import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from intern_offer_agent.agents.jd_agent import JDAnalysisAgent
from intern_offer_agent.agents.log_agent import InternLogAgent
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


if __name__ == "__main__":
    unittest.main()
