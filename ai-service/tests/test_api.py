import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scanner.semgrep_runner import semgrep_available
from conftest import REPO_DIR

client = TestClient(app)


def _wait(scan_id, timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = client.get(f"/scan/{scan_id}").json()
        if st["status"] in {"done", "failed", "cancelled"}:
            return st
        time.sleep(0.3)
    raise AssertionError("scan không xong kịp")


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "model_loaded" in body


def test_scan_rejects_empty_and_unknown():
    assert client.post("/scan", json={"files": []}).status_code == 422
    r = client.post("/scan", json={"files": [{"path": "a.txt", "content": "x"}]})
    assert r.status_code == 400


def test_unknown_scan_id():
    assert client.get("/scan/khongco").status_code == 404
    assert client.delete("/scan/khongco").status_code == 404


def test_assist_reports_unconfigured_provider(monkeypatch):
    from app.llm.client import LlmError
    from app.routers import assist

    def unavailable(*_args):
        raise LlmError(503, "Chưa cấu hình LLM_API_KEY trong ai-service/.env.")

    monkeypatch.setattr(assist, "chat_json", unavailable)
    r = client.post("/explain", json={"language": "python", "function_name": "f", "code": "def f(): pass"})
    assert r.status_code == 503


@pytest.mark.skipif(not semgrep_available(), reason="chưa cài semgrep")
def test_scan_sample_python_project():
    sample = REPO_DIR / "samples" / "python" / "vulnerable_app.py"
    r = client.post(
        "/scan",
        json={"files": [{"path": "vulnerable_app.py", "language": "python", "content": sample.read_text("utf-8")}]},
    )
    assert r.status_code == 200
    st = _wait(r.json()["scan_id"])
    assert st["status"] == "done", st
    funcs = {f["function"] for f in st["findings"]}
    # Hàm lỗi phải bị phát hiện, hàm an toàn tương ứng thì không
    for bad in ["get_user_by_name", "ping_host", "load_session", "read_report", "hash_password", "calculate"]:
        assert bad in funcs, (bad, funcs)
    for good in ["get_user_by_name_safe", "ping_host_safe", "load_session_safe", "read_report_safe"]:
        assert good not in funcs, good
    sqli = next(f for f in st["findings"] if f["function"] == "get_user_by_name")
    assert sqli["cwe"] == "CWE-89"
    assert sqli["suspicious_lines"] == [18]
    assert sqli["source"] in {"semgrep", "model+semgrep"}


@pytest.mark.skipif(not semgrep_available(), reason="chưa cài semgrep")
def test_path_traversal_in_file_path_is_ignored():
    r = client.post(
        "/scan",
        json={"files": [
            {"path": "../../etc/evil.py", "content": "eval(x)\n"},
            {"path": "ok.py", "content": "def f(x):\n    return eval(x)\n"},
        ]},
    )
    st = _wait(r.json()["scan_id"])
    assert st["status"] == "done"
    assert {f["file"] for f in st["findings"]} == {"ok.py"}
