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


def test_assist_returns_503_until_implemented():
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


def test_xai_explain_lines_with_tiny_model(tmp_path):
    """Dùng mô hình RoBERTa tí hon sinh ngẫu nhiên để kiểm tra đường đi XAI (không cần checkpoint thật)."""
    pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers

    from app.model.predictor import Predictor

    tok = Tokenizer(models.BPE(unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel()
    tok.train_from_iterator(["def f(x):\n    return eval(x)\n"] * 5,
                            trainers.BpeTrainer(vocab_size=300, special_tokens=["<s>", "<pad>", "</s>", "<unk>"]))
    fast = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, bos_token="<s>", eos_token="</s>",
                                                cls_token="<s>", sep_token="</s>", pad_token="<pad>", unk_token="<unk>")
    cfg = transformers.RobertaConfig(vocab_size=len(fast), hidden_size=16, num_hidden_layers=1, num_attention_heads=2,
                                     intermediate_size=32, max_position_embeddings=514, pad_token_id=1, num_labels=2)
    ckpt = tmp_path / "python"
    transformers.RobertaForSequenceClassification(cfg).save_pretrained(ckpt)
    fast.save_pretrained(ckpt)

    p = Predictor(tmp_path, "head_tail", 512)
    code = "def f(x):\n    y = x\n    z = y + 1\n    return eval(z)\n"
    out = p.explain_lines(code, "python", top_k=2)
    assert out is not None and len(out) <= 2
    assert all(1 <= i <= 3 for i, _ in out)  # không bao giờ chọn dòng chữ ký (0)


def test_threshold_per_language(tmp_path, monkeypatch):
    import json as _json

    from app.config import settings
    from app.model.predictor import Predictor

    (tmp_path / "java").mkdir()
    (tmp_path / "java" / "config.json").write_text("{}")
    (tmp_path / "java" / "metrics_summary.json").write_text(_json.dumps({"threshold_selection": {"threshold": 0.43}}))
    (tmp_path / "python").mkdir()
    (tmp_path / "python" / "config.json").write_text("{}")
    p = Predictor(tmp_path, "head_tail", 512)
    assert p.threshold_for("java") == 0.43
    assert p.threshold_for("python") == settings.model_threshold  # không có metrics -> mặc định
    monkeypatch.setitem(settings.model_thresholds, "python", 0.5)
    assert p.threshold_for("python") == 0.5
