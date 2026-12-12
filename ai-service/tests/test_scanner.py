"""Kiểm thử tích hợp parser tree-sitter mới với luồng /parse, /scan, cache code_hash và ensemble."""

from __future__ import annotations

import threading
import time

from fastapi.testclient import TestClient

from app.main import app
from app.scanner import jobs as jobs_mod
from app.scanner.semgrep_runner import SemgrepHit

client = TestClient(app)


def _wait_done(scan_id: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = client.get(f"/scan/{scan_id}").json()
        if st["status"] in {"done", "failed", "cancelled"}:
            return st
        time.sleep(0.05)
    raise AssertionError(f"scan {scan_id} did not finish within {timeout}s")


def test_parse_endpoint_java_skips_interface_and_formats_class_method():
    java_src = (
        "public interface Repo {\n"
        "    void abstractQuery(String id);\n"
        "}\n\n"
        "public class UserDao {\n"
        "    public String findUser(String name) {\n"
        "        return \"SELECT * FROM users WHERE name='\" + name + \"'\";\n"
        "    }\n"
        "}\n"
    )
    r = client.post("/parse", json={"language": "java", "content": java_src, "path": "UserDao.java"})
    assert r.status_code == 200
    funcs = r.json()
    assert len(funcs) == 1
    assert funcs[0]["name"] == "UserDao.findUser"
    assert funcs[0]["start_line"] == 6
    assert funcs[0]["end_line"] == 8
    assert len(funcs[0]["hash"]) == 64


def test_parse_endpoint_tsx_path_autodetects_jsx_grammar():
    tsx_src = "export const Card = ({ title }: { title: string }) => {\n  return <div>{title}</div>;\n};\n"
    r = client.post("/parse", json={"language": "typescript", "content": tsx_src, "path": "Card.tsx"})
    assert r.status_code == 200
    funcs = r.json()
    assert [f["name"] for f in funcs] == ["Card"]
    assert funcs[0]["start_line"] == 1
    assert funcs[0]["end_line"] == 3


def test_scan_integrates_treesitter_and_semgrep_for_java_and_python(monkeypatch):
    java_src = (
        "public class UserDao {\n"
        "    public String findUser(String name) {\n"
        "        return \"SELECT * FROM users WHERE name='\" + name + \"'\";\n"
        "    }\n"
        "}\n"
    )
    py_src = (
        "@app.route('/eval')\n"
        "def run_eval(expr):\n"
        "    return eval(expr)\n"
    )

    def fake_run_semgrep(files, configs=None):
        return [
            SemgrepHit(
                path="UserDao.java",
                start_line=3,
                end_line=3,
                rule_id="java-sqli",
                message="SQL injection",
                severity="ERROR",
                cwe="CWE-89",
            ),
            SemgrepHit(
                path="app.py",
                start_line=3,
                end_line=3,
                rule_id="py-eval",
                message="Dangerous eval",
                severity="WARNING",
                cwe="CWE-95",
            ),
        ]

    monkeypatch.setattr(jobs_mod, "run_semgrep", fake_run_semgrep)
    monkeypatch.setattr(jobs_mod.predictor, "is_available", lambda lang: False)

    r = client.post(
        "/scan",
        json={
            "files": [
                {"path": "UserDao.java", "language": "java", "content": java_src},
                {"path": "app.py", "language": "python", "content": py_src},
            ]
        },
    )
    assert r.status_code == 200
    st = _wait_done(r.json()["scan_id"])
    assert st["status"] == "done", st
    assert st["functions"] == 2
    by_file = {f["file"]: f for f in st["findings"]}

    assert by_file["UserDao.java"]["function"] == "UserDao.findUser"
    assert by_file["UserDao.java"]["start_line"] == 2
    assert by_file["UserDao.java"]["end_line"] == 4
    assert by_file["UserDao.java"]["cwe"] == "CWE-89"
    assert by_file["UserDao.java"]["source"] == "semgrep"
    assert by_file["UserDao.java"]["suspicious_lines"] == [3]

    assert by_file["app.py"]["function"] == "run_eval"
    assert by_file["app.py"]["start_line"] == 1
    assert by_file["app.py"]["end_line"] == 3
    assert by_file["app.py"]["cwe"] == "CWE-95"


def test_scan_caches_model_predictions_by_code_hash_and_runs_ensemble(monkeypatch):
    predict_calls: list[list[str]] = []

    def fake_run_semgrep(files, configs=None):
        return [
            SemgrepHit(
                path="UserDao.java",
                start_line=3,
                end_line=3,
                rule_id="java-sqli",
                message="SQL injection",
                severity="WARNING",
                cwe="CWE-89",
            )
        ]

    def fake_predict(codes, lang):
        predict_calls.append(list(codes))
        return [0.85 for _ in codes]

    def fake_explain(code, lang):
        return [(1, 0.42)]

    monkeypatch.setattr(jobs_mod, "run_semgrep", fake_run_semgrep)
    monkeypatch.setattr(jobs_mod.predictor, "is_available", lambda lang: lang == "java")
    monkeypatch.setattr(jobs_mod.predictor, "threshold_for", lambda lang: 0.43)
    monkeypatch.setattr(jobs_mod.predictor, "predict", fake_predict)
    monkeypatch.setattr(jobs_mod.predictor, "explain_lines", fake_explain)

    # Dùng ScanManager riêng hoặc xóa cache để không bị ảnh hưởng giữa các test
    jobs_mod.scan_manager.cache._d.clear()
    jobs_mod.scan_manager.xai_cache.clear()

    java_v1 = (
        "public class UserDao {\n"
        "    public String findUser(String name) {\n"
        "        return \"SELECT * FROM users WHERE name='\" + name + \"'\";\n"
        "    }\n"
        "}\n"
    )
    # Cùng nội dung hàm nhưng thêm dòng trống ở đầu và đổi CRLF -> cùng code_hash
    java_v2 = "\r\n\r\n" + java_v1.replace("\n", "\r\n")

    r1 = client.post("/scan", json={"files": [{"path": "UserDao.java", "language": "java", "content": java_v1}]})
    st1 = _wait_done(r1.json()["scan_id"])
    assert st1["status"] == "done"
    assert st1["model_used"] is True
    assert len(predict_calls) == 1
    assert st1["findings"][0]["source"] == "model+semgrep"
    assert st1["findings"][0]["score"] > 0.7

    r2 = client.post("/scan", json={"files": [{"path": "UserDao.java", "language": "java", "content": java_v2}]})
    st2 = _wait_done(r2.json()["scan_id"])
    assert st2["status"] == "done"
    # Lần 2 trúng cache theo code_hash nên không gọi predictor.predict thêm lần nào
    assert len(predict_calls) == 1


def test_scan_cancel_marks_job_cancelled(monkeypatch):
    gate = threading.Event()
    started = threading.Event()

    def slow_semgrep(files, configs=None):
        started.set()
        gate.wait(timeout=5.0)
        return []

    monkeypatch.setattr(jobs_mod, "run_semgrep", slow_semgrep)
    monkeypatch.setattr(jobs_mod.predictor, "is_available", lambda lang: False)

    r = client.post(
        "/scan",
        json={"files": [{"path": "a.py", "language": "python", "content": "def f(x):\n    return x\n"}]},
    )
    scan_id = r.json()["scan_id"]
    assert started.wait(timeout=3.0)

    cancel_resp = client.delete(f"/scan/{scan_id}")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"
    gate.set()


def test_ensemble_two_tier_e6_thresholds():
    from app.scanner import ensemble

    funcs = [
        {"function_name": "high_fn", "start_line": 1, "end_line": 3, "code_hash": "h_high"},
        {"function_name": "med_fn", "start_line": 5, "end_line": 7, "code_hash": "h_med"},
        {"function_name": "low_fn", "start_line": 9, "end_line": 11, "code_hash": "h_low"},
    ]
    hits = [
        SemgrepHit(path="a.py", start_line=2, end_line=2, rule_id="py-sqli", message="sqli", severity="WARNING", cwe="CWE-89"),
    ]
    probs = {"h_high": 0.72, "h_med": 0.10, "h_low": 0.04}
    findings = ensemble.combine("a.py", funcs, hits, probs, threshold=0.05)

    by_fn = {f["function"]: f for f in findings}
    assert "high_fn" in by_fn and by_fn["high_fn"]["source"] == "model+semgrep"
    assert "[HIGH/CRITICAL]" in by_fn["high_fn"]["message"]
    assert "med_fn" in by_fn and by_fn["med_fn"]["source"] == "model"
    assert "[MEDIUM/REVIEW]" in by_fn["med_fn"]["message"]
    assert "low_fn" not in by_fn
