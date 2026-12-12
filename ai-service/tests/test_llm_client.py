import io
import json
from types import SimpleNamespace

import pytest

from app.llm import client


def test_chat_client_caches_by_prompt_and_sends_compatible_request(monkeypatch):
    client._CACHE.clear()
    settings = SimpleNamespace(
        llm_provider="openai-compatible",
        llm_api_key="test-key",
        llm_base_url="https://llm.example/v1",
        llm_model_name="test-model",
        llm_timeout_seconds=15,
    )
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request, timeout))
        payload = {"choices": [{"message": {"content": '{"risk":"low"}'}}]}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(client, "settings", settings)
    monkeypatch.setattr(client, "urlopen", fake_urlopen)
    assert client.chat_json("system", "prompt") == {"risk": "low"}
    assert client.chat_json("system", "prompt") == {"risk": "low"}
    assert len(calls) == 1
    assert calls[0][0].full_url == "https://llm.example/v1/chat/completions"
    assert calls[0][0].get_header("Authorization") == "Bearer test-key"
    client._CACHE.clear()


def test_client_refuses_insecure_nonlocal_endpoint(monkeypatch):
    monkeypatch.setattr(client, "settings", SimpleNamespace(
        llm_provider="openai-compatible",
        llm_api_key="test-key",
        llm_base_url="http://llm.example/v1",
        llm_model_name="test-model",
    ))
    with pytest.raises(client.LlmError, match="HTTPS"):
        client._validate_endpoint()
