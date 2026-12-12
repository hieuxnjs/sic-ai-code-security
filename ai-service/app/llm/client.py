"""Client LLM tối giản (REST, không cần SDK), luôn yêu cầu đầu ra JSON.

Nhà cung cấp chọn bằng ``LLM_PROVIDER``:
- ``gemini`` (mặc định): Google AI Studio, khóa ở ``LLM_API_KEY``, model ở ``LLM_MODEL_NAME``.
- ``openai``: mọi API tương thích OpenAI Chat Completions (OpenAI, Groq, OpenRouter, Ollama...),
  địa chỉ ở ``LLM_BASE_URL`` (mặc định https://api.openai.com/v1).
Khóa API chỉ đọc từ biến môi trường của AI Service, không bao giờ nằm trong plugin.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
from typing import Any, Optional

import httpx

from app.config import settings

log = logging.getLogger(__name__)


class LlmError(Exception):
    """Lỗi gọi LLM; ``status`` là mã HTTP mà AI Service nên trả cho plugin (503 hoặc 429)."""

    def __init__(self, message: str, status: int = 503) -> None:
        super().__init__(message)
        self.status = status


def llm_configured() -> bool:
    key = settings.llm_api_key
    if settings.llm_provider == "openai" and settings.llm_base_url and "localhost" in settings.llm_base_url:
        return True  # Ollama/LM Studio local không cần khóa
    return bool(key) and key != "your_api_key_here"


def _extract_json(text: str) -> Any:
    text = text.strip()
    # Bỏ rào ```json ... ``` nếu mô hình vẫn thêm vào
    m = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", text)
    if m:
        text = m.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


class LlmClient:
    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}
        self._lock = threading.Lock()

    def complete_json(self, system: str, user: str, temperature: float = 0.2, use_cache: bool = True) -> dict:
        if not llm_configured():
            raise LlmError("Chưa cấu hình LLM_API_KEY trên AI Service.", 503)
        key = hashlib.sha256(
            f"{settings.llm_provider}|{settings.llm_model_name}|{system}|{user}|{temperature}".encode()
        ).hexdigest()
        if use_cache:
            with self._lock:
                if key in self._cache:
                    return self._cache[key]

        last_err: Optional[Exception] = None
        for _ in range(2):  # thử lại 1 lần nếu JSON hỏng
            text = self._call(system, user, temperature)
            try:
                data = _extract_json(text)
                if not isinstance(data, dict):
                    raise ValueError("LLM không trả về object JSON")
                break
            except (ValueError, json.JSONDecodeError) as e:
                last_err = e
                log.warning("LLM trả JSON không hợp lệ: %s", text[:300])
        else:
            raise LlmError(f"LLM trả về dữ liệu không đọc được ({last_err}).", 503)

        if use_cache:
            with self._lock:
                if len(self._cache) > 2000:
                    self._cache.clear()
                self._cache[key] = data
        return data

    # ---------- nhà cung cấp ----------
    def _call(self, system: str, user: str, temperature: float) -> str:
        provider = settings.llm_provider.lower()
        try:
            if provider == "gemini":
                return self._gemini(system, user, temperature)
            if provider == "openai":
                return self._openai(system, user, temperature)
        except httpx.TimeoutException as e:
            raise LlmError("LLM phản hồi quá lâu.", 503) from e
        except httpx.HTTPError as e:
            raise LlmError(f"Không kết nối được LLM: {e}", 503) from e
        raise LlmError(f"LLM_PROVIDER không hỗ trợ: {provider}", 503)

    @staticmethod
    def _raise_for_status(r: httpx.Response) -> None:
        if r.status_code == 429:
            raise LlmError("Đã vượt hạn mức gọi LLM.", 429)
        if r.status_code >= 400:
            raise LlmError(f"LLM báo lỗi HTTP {r.status_code}: {r.text[:300]}", 503)

    def _gemini(self, system: str, user: str, temperature: float) -> str:
        model = settings.llm_model_name or "gemini-3.5-flash-lite"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"},
        }
        r = httpx.post(url, json=body, headers={"x-goog-api-key": settings.llm_api_key},
                       timeout=settings.llm_timeout_seconds)
        self._raise_for_status(r)
        data = r.json()
        try:
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError) as e:
            reason = data.get("promptFeedback", {}).get("blockReason") or data.get("candidates", [{}])[0].get("finishReason")
            raise LlmError(f"LLM không trả nội dung (lý do: {reason}).", 503) from e

    def _openai(self, system: str, user: str, temperature: float) -> str:
        base = (settings.llm_base_url or "https://api.openai.com/v1").rstrip("/")
        body = {
            "model": settings.llm_model_name or "gpt-4o-mini",
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
        r = httpx.post(f"{base}/chat/completions", json=body, headers=headers, timeout=settings.llm_timeout_seconds)
        self._raise_for_status(r)
        return r.json()["choices"][0]["message"]["content"]


llm = LlmClient()
