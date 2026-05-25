from __future__ import annotations

import hashlib
import re
from datetime import date

from .skill_taxonomy import COMMON_CITIES, JOB_BATCH_KEYWORDS, SKILL_ALIASES, SKILL_CATEGORIES


def today_iso() -> str:
    return date.today().isoformat()


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"[。！？!?；;\n\r]+", text)
    return [part.strip(" \t-•") for part in parts if part.strip(" \t-•")]


def compact_text(text: str, max_len: int = 120) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= max_len else text[: max_len - 1] + "…"


def content_hash(text: str) -> str:
    normalized = re.sub(r"\s+", "", text).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _contains_alias(text: str, alias: str) -> bool:
    lower = text.lower()
    alias_lower = alias.lower()
    if alias in {"C", "c"}:
        return bool(re.search(r"(?<![A-Za-z0-9_+#])c(?![A-Za-z0-9_+#])", lower))
    if alias in {"C++", "c++"}:
        return bool(re.search(r"(?<![A-Za-z0-9_])c\+\+(?![A-Za-z0-9_])", lower))
    return alias_lower in lower


def find_skills(text: str) -> list[str]:
    found: list[str] = []
    for skills in SKILL_CATEGORIES.values():
        for skill in skills:
            aliases = [skill, *SKILL_ALIASES.get(skill, [])]
            if any(_contains_alias(text, alias) for alias in aliases):
                found.append(skill)
    return sorted(set(found), key=found.index)


def find_skills_by_sentence(text: str) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for sentence in split_sentences(text):
        skills = find_skills(sentence)
        for skill in skills:
            result.setdefault(skill, []).append(sentence)
    return result


def detect_domain(skills: list[str], text: str = "") -> str:
    text_upper = text.upper()
    skill_set = set(skills)
    if {"Linux", "Linux 驱动", "设备树", "内核模块", "字符设备", "BSP"} & skill_set:
        return "嵌入式 Linux / 驱动开发"
    if {"FreeRTOS", "RTOS", "Zephyr", "任务调度", "信号量", "消息队列"} & skill_set:
        return "RTOS / 实时系统"
    if {"CAN", "车载"} & skill_set or "AUTOSAR" in text_upper:
        return "车载嵌入式"
    if {"机器人"} & skill_set or "ROS" in text_upper:
        return "机器人 / 控制系统"
    if {"IoT", "通信模块", "智能硬件"} & skill_set:
        return "IoT / 智能硬件"
    if {"STM32", "ESP32", "MCU", "ARM", "ARM Cortex-M", "UART", "SPI", "I2C", "DMA"} & skill_set:
        return "MCU / 外设驱动"
    return "嵌入式软件"


def detect_batch(text: str) -> str:
    for batch, keywords in JOB_BATCH_KEYWORDS:
        if any(keyword.lower() in text.lower() for keyword in keywords):
            return batch
    return "未标记"


def detect_cities(text: str) -> list[str]:
    cities = [city for city in COMMON_CITIES if city in text]
    return cities or ["未标记"]


def detect_degree(text: str) -> str:
    if "博士" in text:
        return "博士"
    if "硕士" in text or "研究生" in text:
        return "硕士及以上"
    if "本科" in text:
        return "本科及以上"
    if "大专" in text or "专科" in text:
        return "大专及以上"
    return "未标记"


def detect_deadline(text: str) -> str:
    patterns = [
        r"(?:截止|投递截止|网申截止)[^\d]*(20\d{2}[-/.年]\d{1,2}[-/.月]\d{1,2})",
        r"(20\d{2}[-/.年]\d{1,2}[-/.月]\d{1,2})[^\n。]*(?:截止|前)",
        r"(\d{1,2}月\d{1,2}日)[^\n。]*(?:截止|前)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).replace("年", "-").replace("月", "-").replace("日", "")
    return "未标记"


def priority_from_match(score: int, deadline: str = "未标记") -> str:
    if score >= 75:
        return "high"
    if score >= 60:
        return "medium"
    return "low"
