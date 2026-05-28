from __future__ import annotations

import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class LLMError(RuntimeError):
    """Raised when the model call fails."""


@dataclass
class LLMService:
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    model: str = "qwen-max"
    api_key: str = ""
    enabled: bool = False
    timeout: int = 240

    def normalized_base_url(self) -> str:
        base = self.base_url.strip().rstrip("/")
        if base.endswith("/chat/completions"):
            base = base[: -len("/chat/completions")]
        if base.endswith("/models"):
            base = base[: -len("/models")]
        parsed = urllib.parse.urlparse(base)
        new_api_hosts = {
            "cc.580ai.net",
            "cc.zhihuiapi.com",
            "cc1.zhihuiapi.top",
            "polocdn.580ai.net",
        }
        if parsed.netloc in new_api_hosts and parsed.path in {"", "/"}:
            base = urllib.parse.urlunparse(parsed._replace(path="/v1"))
        return base

    def chat_url(self) -> str:
        return f"{self.normalized_base_url()}/chat/completions"

    def models_url(self) -> str:
        return f"{self.normalized_base_url()}/models"

    def is_enabled(self) -> bool:
        return bool(self.enabled and self.base_url and self.model and self.api_key)

    def health(self) -> tuple[bool, str]:
        if not self.enabled:
            return False, "API 模型未启用。"
        if not self.api_key:
            return False, "请先填写 API Key。"
        if not self.base_url or not self.model:
            return False, "请填写 Base URL 和模型名称。"
        try:
            request = urllib.request.Request(
                self.models_url(),
                headers=self._headers(),
                method="GET",
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                if response.status != 200:
                    return False, f"模型服务返回状态码 {response.status}。"
                payload = _loads_response_json(response.read())
            models = [item.get("id", "") for item in payload.get("data", [])]
            if models and self.model not in models:
                return True, f"API 可用，但模型列表中未直接看到 {self.model}，请确认模型名是否正确。"
            return True, f"API 可用，当前模型：{self.model}。"
        except urllib.error.HTTPError as exc:
            if exc.code in {401, 403}:
                return False, "API Key 无效、额度不足或没有权限。"
            if exc.code == 404:
                return True, "配置已填写，但该服务不支持 /models 检查；实际调用时会自动验证。"
            return False, f"模型服务返回 HTTP {exc.code}。"
        except (urllib.error.URLError, TimeoutError) as exc:
            return False, f"无法连接模型 API：{exc}。"
        except Exception as exc:  # pragma: no cover - defensive for local service variance
            return False, f"模型状态检查失败：{exc}。"

    def list_models(self) -> list[str]:
        request = urllib.request.Request(
            self.models_url(),
            headers=self._headers(),
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = _loads_response_json(response.read())
        return [item.get("id", "") for item in payload.get("data", []) if item.get("id")]

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        if not self.is_enabled():
            raise LLMError("API 模型未启用或配置不完整。")
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "stream": False,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            self.chat_url(),
            data=data,
            headers=self._headers(),
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = _loads_response_json(response.read())
        except urllib.error.HTTPError as exc:
            detail = _read_http_error(exc)
            raise LLMError(f"调用模型 API 失败：HTTP {exc.code} {detail}") from exc
        except json.JSONDecodeError as exc:
            raise LLMError(f"模型 API 返回了非 JSON 内容：{exc}") from exc
        except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
            detail = str(exc) or exc.__class__.__name__
            if "timed out" in detail.lower() or isinstance(exc, (TimeoutError, socket.timeout)):
                detail = f"请求超时（当前超时 {self.timeout} 秒）。可以调高超时时间，或减少简历/JD 文本长度后重试。"
            raise LLMError(f"调用模型 API 失败：{detail}") from exc
        choices = body.get("choices", [])
        if not choices:
            raise LLMError("模型 API 返回 choices 为空。")
        first = choices[0]
        message = first.get("message", {}) if isinstance(first, dict) else {}
        content = message.get("content") or first.get("text", "")
        if not content:
            raise LLMError("模型 API 返回内容为空。")
        return content.strip()

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        content = self.chat(system_prompt, user_prompt, temperature=temperature, max_tokens=max_tokens)
        return extract_json_object(content)


def extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise LLMError("模型输出不是 JSON 对象。")
    try:
        parsed = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError(f"模型 JSON 解析失败：{exc}") from exc
    if not isinstance(parsed, dict):
        raise LLMError("模型输出 JSON 不是对象。")
    return parsed


def as_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def as_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [as_str(item) for item in value if as_str(item)]
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[，,；;\n]+", value) if item.strip()]
    return []


def _read_http_error(exc: urllib.error.HTTPError) -> str:
    try:
        body = exc.read().decode("utf-8", errors="ignore")
    except Exception:
        return ""
    if not body:
        return ""
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return body[:300]
    error = payload.get("error", payload)
    if isinstance(error, dict):
        message = error.get("message") or error.get("code") or error.get("type")
        return str(message or "")[:300]
    return str(error)[:300]


def _loads_response_json(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8", errors="ignore").strip()
    if not text:
        raise json.JSONDecodeError("empty response body", "", 0)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        preview = text[:160].replace("\n", " ")
        raise json.JSONDecodeError(f"{exc.msg}; response preview: {preview}", text, exc.pos) from exc
    if not isinstance(payload, dict):
        raise json.JSONDecodeError("response JSON is not an object", text, 0)
    return payload
