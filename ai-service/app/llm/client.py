from __future__ import annotations

import json
import hashlib
import threading
from collections import OrderedDict
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from app.config import settings

_CACHE: OrderedDict[str, dict[str, object]] = OrderedDict()
_CACHE_LOCK = threading.Lock()
_CACHE_LIMIT = 128


class LlmError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code


def _validate_endpoint() -> str:
    if settings.llm_provider != "openai-compatible":
        raise LlmError(503, "LLM_PROVIDER phải là openai-compatible.")
    if not settings.llm_api_key.strip():
        raise LlmError(503, "Chưa cấu hình LLM_API_KEY trong ai-service/.env.")
    try:
        parsed = urlparse(settings.llm_base_url)
    except ValueError as exc:
        raise LlmError(503, "LLM_BASE_URL không hợp lệ.") from exc
    if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise LlmError(503, "LLM_BASE_URL phải dùng HTTPS (ngoại trừ endpoint local).")
    if not parsed.scheme or not parsed.netloc or parsed.query or parsed.fragment:
        raise LlmError(503, "LLM_BASE_URL không hợp lệ.")
    if settings.llm_timeout_seconds <= 0:
        raise LlmError(503, "LLM_TIMEOUT_SECONDS phải lớn hơn 0.")
    if not settings.llm_model_name.strip():
        raise LlmError(503, "Chưa cấu hình LLM_MODEL_NAME.")
    return f"{settings.llm_base_url}/chat/completions"


def chat_json(system_prompt: str, user_prompt: str) -> dict[str, object]:
    endpoint = _validate_endpoint()
    cache_material = json.dumps(
        [
            endpoint,
            settings.llm_model_name,
            hashlib.sha256(settings.llm_api_key.encode("utf-8")).hexdigest(),
            system_prompt,
            user_prompt,
        ],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    cache_key = hashlib.sha256(cache_material).hexdigest()
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
        if cached is not None:
            _CACHE.move_to_end(cache_key)
            return dict(cached)

    result = _request_json(endpoint, system_prompt, user_prompt)
    with _CACHE_LOCK:
        _CACHE[cache_key] = result
        _CACHE.move_to_end(cache_key)
        while len(_CACHE) > _CACHE_LIMIT:
            _CACHE.popitem(last=False)
    return dict(result)


def _request_json(endpoint: str, system_prompt: str, user_prompt: str) -> dict[str, object]:
    body = json.dumps(
        {
            "model": settings.llm_model_name,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
    ).encode("utf-8")
    request = Request(
        endpoint,
        data=body,
        headers={
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=settings.llm_timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        status = 429 if exc.code == 429 else (503 if exc.code in {401, 403} else 502)
        detail = "LLM đã từ chối yêu cầu hoặc hết hạn mức." if status == 429 else "Nhà cung cấp LLM trả lỗi."
        raise LlmError(status, detail) from exc
    except (URLError, TimeoutError) as exc:
        raise LlmError(503, "Không kết nối được nhà cung cấp LLM.") from exc
    except json.JSONDecodeError as exc:
        raise LlmError(502, "Nhà cung cấp LLM trả JSON không hợp lệ.") from exc

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LlmError(502, "Phản hồi LLM không đúng định dạng chat completions.") from exc
    if not isinstance(content, str):
        raise LlmError(502, "Phản hồi LLM không chứa nội dung văn bản.")
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        result = json.loads(content)
    except json.JSONDecodeError as exc:
        raise LlmError(502, "LLM không trả về JSON đúng định dạng.") from exc
    if not isinstance(result, dict):
        raise LlmError(502, "LLM phải trả về một JSON object.")
    return result
