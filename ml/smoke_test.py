#!/usr/bin/env python3
"""Smoke test xác minh toàn bộ ML Pipeline (tfidf_baseline.py -> train.py -> evaluate.py).

Tạo 1 file `.parquet` giả lập gồm 60 mẫu đủ 3 tập `train/val/test` và 3 ngôn ngữ
(`python`, `java`, `javascript`) theo đúng lược đồ 10 cột chuẩn, sau đó chạy
thử end-to-end trên terminal để xác nhận không phát sinh lỗi.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
ML_DIR = Path(__file__).resolve().parent


def generate_synthetic_parquet(output_path: Path) -> None:
    """Sinh 60 mẫu dữ liệu giả lập (36 train, 12 val, 12 test; 3 ngôn ngữ; 2 nhãn)."""
    vuln_templates: Dict[str, str] = {
        "python": (
            "def find_user_{i}(cursor, username):\n"
            "    query = 'SELECT * FROM users WHERE name = ' + username\n"
            "    return cursor.execute(query).fetchall()\n"
        ),
        "java": (
            "public List<User> findUser{i}(JdbcTemplate jdbc, String username) {{\n"
            "    String sql = \"SELECT * FROM users WHERE name = '\" + username + \"'\";\n"
            "    return jdbc.query(sql, mapper);\n"
            "}}\n"
        ),
        "javascript": (
            "function renderProfile{i}(el, bio) {{\n"
            "    el.innerHTML = '<div>' + bio + '</div>';\n"
            "    return eval('(' + bio + ')');\n"
            "}}\n"
        ),
    }

    safe_templates: Dict[str, str] = {
        "python": (
            "def find_user_safe_{i}(cursor, username):\n"
            "    query = 'SELECT * FROM users WHERE name = %s'\n"
            "    return cursor.execute(query, (username,)).fetchall()\n"
        ),
        "java": (
            "public List<User> findUserSafe{i}(PreparedStatement stmt, String username) {{\n"
            "    stmt.setString(1, username);\n"
            "    return mapRows(stmt.executeQuery());\n"
            "}}\n"
        ),
        "javascript": (
            "function renderProfileSafe{i}(el, bio) {{\n"
            "    el.textContent = String(bio);\n"
            "    return JSON.parse(bio);\n"
            "}}\n"
        ),
    }

    cwe_by_lang = {"python": "CWE-89", "java": "CWE-89", "javascript": "CWE-79"}

    # 60 mẫu = 36 train + 12 val + 12 test (mỗi split có đủ 3 ngôn ngữ và cả 2 nhãn)
    split_plan = [("train", 36), ("val", 12), ("test", 12)]
    languages = ["python", "java", "javascript"]
    rows: List[Dict[str, object]] = []
    idx = 0

    for split_name, count in split_plan:
        for j in range(count):
            lang = languages[j % len(languages)]
            label = j % 2  # xen kẽ 0 và 1
            if label == 1:
                code = vuln_templates[lang].format(i=idx)
                cwe = cwe_by_lang[lang]
                cve_id = f"CVE-2023-{10000 + idx}"
            else:
                code = safe_templates[lang].format(i=idx)
                cwe = "NONE"
                cve_id = ""

            # Gắn thêm 1 hàm dài > 512 token để kiểm thử nhánh thống kê & cắt token
            if idx == 1:
                code += "\n# padding " + ("token_long_func " * 600)

            rows.append(
                {
                    "id": f"{lang}_smoke_{idx:04d}",
                    "language": lang,
                    "code": code,
                    "label": int(label),
                    "cwe": cwe,
                    "cve_id": cve_id,
                    "project": f"org/{split_name}_proj_{j % 3}",
                    "commit_date": f"2023-0{(idx % 9) + 1}-15",
                    "source": "smoke_test",
                    "split": split_name,
                }
            )
            idx += 1

    df = pd.DataFrame(rows)
    assert len(df) == 60
    df.to_parquet(output_path, index=False)
    print(f"[Smoke Test] Đã tạo file giả lập 60 mẫu tại: {output_path}")


def run_step(cmd: List[str], step_name: str) -> None:
    print(f"\n{'=' * 70}\n[Smoke Test] Đang chạy: {step_name}\nLệnh: {' '.join(cmd)}\n{'=' * 70}")
    subprocess.run(cmd, cwd=str(REPO_ROOT), check=True)


def main() -> None:
    py = sys.executable
    with tempfile.TemporaryDirectory(prefix="sic_ml_smoke_") as tmp_dir:
        tmp = Path(tmp_dir)
        data_path = tmp / "synthetic_60.parquet"
        tfidf_out = tmp / "tfidf_out"
        train_out = tmp / "train_out"
        eval_out = tmp / "standalone_eval.json"

        generate_synthetic_parquet(data_path)

        # 1. Kiểm thử ml/tfidf_baseline.py
        run_step(
            [
                py,
                str(ML_DIR / "tfidf_baseline.py"),
                "--data_path",
                str(data_path),
                "--language",
                "all",
                "--output_dir",
                str(tfidf_out),
                "--seed",
                "42",
            ],
            "Bước 1/3: ml/tfidf_baseline.py",
        )
        tfidf_json = tfidf_out / "tfidf_baseline_metrics.json"
        assert tfidf_json.exists(), "Không thấy file tfidf_baseline_metrics.json"
        tfidf_data = json.loads(tfidf_json.read_text(encoding="utf-8"))
        assert "test_metrics" in tfidf_data and len(tfidf_data["test_metrics"]["per_language"]) == 3

        # 2. Kiểm thử ml/train.py với tiny-random-roberta + head_tail
        run_step(
            [
                py,
                str(ML_DIR / "train.py"),
                "--model_name",
                "hf-internal-testing/tiny-random-roberta",
                "--data_path",
                str(data_path),
                "--language",
                "all",
                "--output_dir",
                str(train_out),
                "--max_length",
                "512",
                "--long_code_strategy",
                "head_tail",
                "--batch_size",
                "8",
                "--grad_accum",
                "1",
                "--epochs",
                "1",
                "--max_samples",
                "60",
                "--seed",
                "42",
            ],
            "Bước 2/3: ml/train.py (tiny-random-roberta, 1 epoch)",
        )
        summary_json = train_out / "metrics_summary.json"
        best_model_dir = train_out / "best_model"
        assert summary_json.exists(), "Không thấy file metrics_summary.json"
        assert best_model_dir.exists(), "Không thấy thư mục best_model"

        # 3. Kiểm thử ml/evaluate.py chạy độc lập trên checkpoint vừa lưu
        run_step(
            [
                py,
                str(ML_DIR / "evaluate.py"),
                "--model_dir",
                str(best_model_dir),
                "--data_path",
                str(data_path),
                "--language",
                "all",
                "--min_recall",
                "0.75",
                "--long_code_strategy",
                "head_tail",
                "--output_path",
                str(eval_out),
            ],
            "Bước 3/3: ml/evaluate.py (chạy độc lập)",
        )
        assert eval_out.exists(), "Không thấy file standalone_eval.json"

    print("\n[SUCCESS] Toàn bộ ML pipeline (tfidf_baseline.py, train.py, evaluate.py) đã chạy thông không lỗi!")


if __name__ == "__main__":
    main()
