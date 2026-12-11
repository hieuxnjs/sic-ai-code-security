"""Kiểm thử luồng LLM bằng LLM giả (không gọi mạng). Test sandbox chỉ chạy khi có Docker + image sandbox."""

import pytest
from fastapi.testclient import TestClient

from app.llm import client as llm_client
from app.llm.secrets_filter import REDACTED, redact_secrets
from app.main import app
from app.sandbox.runner import run_python_tests, sandbox_status

client = TestClient(app)

VULN = 'def calculate(expression):\n    return eval(expression)\n'
REQ = {"language": "python", "function_name": "calculate", "code": VULN}


class FakeLlm:
    def __init__(self, answers):
        self.answers = list(answers)
        self.prompts = []

    def complete_json(self, system, user, temperature=0.2, use_cache=True):
        self.prompts.append(user)
        return self.answers.pop(0)


@pytest.fixture
def fake(monkeypatch):
    def install(*answers):
        f = FakeLlm(answers)
        monkeypatch.setattr("app.llm.service.llm", f)
        return f
    return install


def test_redact_secrets():
    code = 'API_KEY = "sk-abcdef1234567890abcd"\npassword = "hunter2hunter"\nurl = "postgres://u:pw123@db/x"\n'
    out, found = redact_secrets(code)
    assert "sk-abcdef" not in out and "hunter2" not in out and "pw123" not in out
    assert out.count(REDACTED) == 3
    assert "openai_like_key" in found


def test_llm_not_configured_returns_503(monkeypatch):
    monkeypatch.setattr(llm_client, "llm_configured", lambda: False)
    r = client.post("/explain", json=REQ)
    assert r.status_code == 503


def test_explain(fake):
    f = fake({"cwe": "CWE-95", "risk": "HIGH", "explanation": "eval nguy hiểm", "fix_example": "ast.literal_eval"})
    r = client.post("/explain", json={**REQ, "code": VULN + '# token = "ghp_' + "a" * 36 + '"\n'})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["risk"] == "high" and body["cwe"] == "CWE-95" and body["function"] == "calculate"
    assert "ghp_aaaa" not in f.prompts[0]  # bí mật đã bị ẩn trước khi gửi
    assert "Đã ẩn" in body["explanation"]


def test_performance(fake):
    fake({"complexity": "O(n^2)", "suggestions": [{"title": "Dùng set", "detail": "O(n)"}, {"bad": 1}]})
    r = client.post("/performance", json=REQ)
    assert r.status_code == 200
    s = r.json()["suggestions"]
    assert [x["title"] for x in s] == ["Độ phức tạp hiện tại", "Dùng set"]


def test_llm_rate_limit_maps_to_429(monkeypatch):
    def boom(*a, **k):
        raise llm_client.LlmError("quota", 429)
    monkeypatch.setattr("app.llm.service.llm.complete_json", boom)
    assert client.post("/performance", json=REQ).status_code == 429


ANALYSIS = {"purpose": "tính biểu thức", "inputs": [{"name": "expression", "type": "str", "example": "1+2"}],
            "mocks": [], "rules": ["trả về kết quả số"], "questions": ["có cho phép biến?"]}

SANDBOX_OK = sandbox_status()[0]


@pytest.mark.skipif(not SANDBOX_OK, reason="cần Docker và image sic-sandbox-python")
def test_tests_full_flow_with_sandbox(fake):
    test_code = (
        "from target import calculate\n\n"
        "def test_add():\n    assert calculate('1+2') == 3\n\n"
        "def test_rejects_code():\n    import pytest\n"
        "    with pytest.raises(Exception):\n        calculate('__import__(\"os\").system(\"id\")')\n"
    )
    fake(ANALYSIS, {"support_code": "", "test_code": test_code})
    r = client.post("/tests", json=REQ)
    assert r.status_code == 200, r.text
    body = r.json()
    run = body["run_result"]
    assert run["executed"] and run["total"] == 2
    assert run["passed"] == 1 and run["failed"] == 1  # hàm dùng eval -> test bảo mật thất bại đúng như mong đợi
    assert "Cần lập trình viên xác nhận" in body["assumptions"]["notes"]


@pytest.mark.skipif(not SANDBOX_OK, reason="cần Docker và image sic-sandbox-python")
def test_tests_repairs_broken_test_once(fake):
    broken = "from target import calculat\n\ndef test_x():\n    assert True\n"
    good = "from target import calculate\n\ndef test_x():\n    assert calculate('2*3') == 6\n"
    f = fake(ANALYSIS, {"support_code": "", "test_code": broken}, {"support_code": "", "test_code": good})
    r = client.post("/tests", json=REQ)
    run = r.json()["run_result"]
    assert run["passed"] == 1 and run["failed"] == 0, run
    assert "đã được LLM sửa 1 lần" in run["output"]
    assert len(f.prompts) == 3


@pytest.mark.skipif(not SANDBOX_OK, reason="cần Docker và image sic-sandbox-python")
def test_sandbox_has_no_network_and_times_out():
    net = run_python_tests({"test_n.py": (
        "import socket, pytest\n\ndef test_net():\n"
        "    with pytest.raises(OSError):\n        socket.create_connection(('1.1.1.1', 53), timeout=2)\n")})
    assert net.passed == 1, net.output
    slow = run_python_tests({"test_s.py": "import time\n\ndef test_s():\n    time.sleep(60)\n"})
    assert slow.timed_out


def test_tests_with_given_assumptions_skips_analysis(fake, monkeypatch):
    monkeypatch.setattr("app.llm.service.run_python_tests",
                        lambda files: __import__("app.sandbox.runner", fromlist=["TestRun"]).TestRun(
                            total=1, passed=1, executed=True, output="1 passed"))
    f = fake({"support_code": "import os", "test_code": "def test_a():\n    pass\n"})
    r = client.post("/tests", json={**REQ, "assumptions": ANALYSIS})
    assert r.status_code == 200, r.text
    assert len(f.prompts) == 1
    assert r.json()["test_code"].startswith("# --- support_code")
