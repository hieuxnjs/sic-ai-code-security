from fastapi.testclient import TestClient

from app.main import app
from app.routers import assist

client = TestClient(app)


def test_explain_uses_secret_filtered_prompt(monkeypatch):
    captured = []

    def fake_chat(system, prompt):
        captured.append(prompt)
        return {
            "cwe": "CWE-89",
            "risk": "high",
            "explanation": "User input is concatenated into SQL.",
            "fix_example": "Use a parameterized query.",
        }

    monkeypatch.setattr(assist, "chat_json", fake_chat)
    response = client.post(
        "/explain",
        json={
            "language": "python",
            "function_name": "lookup",
            "code": "def lookup():\n    password = 'supersecret123'\n    return password",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["function"] == "lookup"
    assert "supersecret123" not in captured[0]
    assert "[REDACTED]" in captured[0]


def test_tests_runs_two_phase_generation_in_sandbox(monkeypatch):
    prompts = []
    responses = iter(
        [
            {"inputs": [{"name": "value", "type": "str", "example": "ok"}], "mocks": [], "notes": "Pure function."},
            {"test_code": "from candidate import normalize\n\ndef test_normalize():\n    assert normalize(' A ') == 'a'\n"},
        ]
    )

    def fake_chat(system, prompt):
        prompts.append(prompt)
        return next(responses)

    monkeypatch.setattr(assist, "chat_json", fake_chat)
    monkeypatch.setattr(
        assist,
        "run_python_tests",
        lambda code, test_code: {
            "total": 1,
            "passed": 1,
            "failed": 0,
            "duration_ms": 42,
            "output": "1 passed",
        },
    )
    response = client.post(
        "/tests",
        json={
            "language": "python",
            "function_name": "normalize",
            "code": "def normalize(value):\n    return value.strip().lower()",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["assumptions"]["inputs"][0]["name"] == "value"
    assert result["run_result"]["passed"] == 1
    assert len(prompts) == 2


def test_tests_rejects_non_python_without_calling_llm(monkeypatch):
    monkeypatch.setattr(assist, "chat_json", lambda *_args: (_ for _ in ()).throw(AssertionError("unexpected call")))
    response = client.post(
        "/tests",
        json={"language": "javascript", "function_name": "f", "code": "function f() { return 1; }"},
    )
    assert response.status_code == 400


def test_assist_returns_502_for_invalid_llm_json_shape(monkeypatch):
    monkeypatch.setattr(assist, "chat_json", lambda *_args: {"risk": "critical"})
    response = client.post(
        "/explain",
        json={"language": "python", "function_name": "f", "code": "def f(): return 1"},
    )
    assert response.status_code == 502


def test_sandbox_unavailable_is_reported(monkeypatch):
    from app.sandbox.runner import SandboxError

    monkeypatch.setattr(assist, "chat_json", lambda *_args: {"inputs": [], "mocks": [], "notes": ""})
    monkeypatch.setattr(
        assist,
        "run_python_tests",
        lambda *_args: (_ for _ in ()).throw(SandboxError("Docker CLI unavailable")),
    )
    monkeypatch.setattr(
        assist,
        "_call_json",
        lambda prompt: {"inputs": [], "mocks": [], "notes": ""}
        if "assumptions" in prompt[0]
        else {"test_code": "def test_example(): assert True"},
    )
    response = client.post(
        "/tests",
        json={"language": "python", "function_name": "f", "code": "def f(): return 1"},
    )
    assert response.status_code == 503
    assert "Docker CLI unavailable" in response.json()["detail"]


def test_tests_retries_syntax_error_before_running_sandbox(monkeypatch):
    prompts = []
    responses = iter(
        [
            {"inputs": [{"name": "x", "type": "int", "example": 1}], "mocks": [], "notes": ""},
            {"test_code": "def test_broken(:\n    assert True\n"},
            {"test_code": "from candidate import inc\n\ndef test_inc():\n    assert inc(1) == 2\n"},
        ]
    )
    sandbox_calls = []

    def fake_chat(_system, prompt):
        prompts.append(prompt)
        return next(responses)

    def fake_sandbox(code, test_code):
        sandbox_calls.append(test_code)
        return {"total": 1, "passed": 1, "failed": 0, "duration_ms": 10, "output": "1 passed"}

    monkeypatch.setattr(assist, "chat_json", fake_chat)
    monkeypatch.setattr(assist, "run_python_tests", fake_sandbox)
    response = client.post(
        "/tests",
        json={"language": "python", "function_name": "inc", "code": "def inc(x):\n    return x + 1"},
    )

    assert response.status_code == 200
    assert len(prompts) == 3
    assert "broken_test_code" in prompts[2]
    assert len(sandbox_calls) == 1
    assert "test_inc" in response.json()["test_code"]


def test_explain_extracts_file_context_and_redacts_secrets(monkeypatch):
    captured = []

    def fake_chat(_system, prompt):
        captured.append(prompt)
        return {"cwe": None, "risk": "low", "explanation": "Safe helper.", "fix_example": None}

    monkeypatch.setattr(assist, "chat_json", fake_chat)
    file_content = (
        "import os\n"
        "API_KEY = 'secret-token-value-999'\n"
        "def helper(x):\n    return x * 2\n\n"
        "def target(x):\n    return helper(x)\n"
    )
    response = client.post(
        "/explain",
        json={
            "language": "python",
            "function_name": "target",
            "code": "def target(x):\n    return helper(x)",
            "file_content": file_content,
        },
    )

    assert response.status_code == 200
    assert "helper: def helper(x):" in captured[0]
    assert "import os" in captured[0]
    assert "secret-token-value-999" not in captured[0]
