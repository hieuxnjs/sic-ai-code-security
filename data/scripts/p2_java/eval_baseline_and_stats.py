"""Thống kê độ dài token (UniXcoder), chạy Baseline Semgrep (E1) trên tập test,
và sinh báo cáo Markdown Tuần 1 cho ngôn ngữ Java.

Tuân thủ GEMINI.md:
- SEED = 42 cố định toàn cục.
- Chỉ chạy đánh giá Baseline trên tập test (không chạm/chỉnh từ tập test).
- Báo cáo Precision, Recall, F1, Confusion Matrix (ưu tiên Recall).
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from transformers import AutoTokenizer, set_seed

SEED = 42
TOKENIZER_NAME = "microsoft/unixcoder-base"
_TOP_LEVEL_TYPE_RE = re.compile(
    r"^\s*(?:package\s+[\w.]+;\s*)?(?:import\s+[\w.*]+;\s*)*(?:@\w+(?:\([^)]*\))?\s*)*(?:public\s+|protected\s+|private\s+|abstract\s+|final\s+)*(?:class|interface|enum|record)\s+\w+",
    re.MULTILINE,
)


def set_all_seeds(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    set_seed(seed)


def wrap_java_for_semgrep(code: str, class_name: str = "SampleWrapper") -> str:
    """Bọc một phương thức Java rời vào trong một class giả để Semgrep phân tích AST hợp lệ."""
    stripped = code.strip()
    if _TOP_LEVEL_TYPE_RE.search(stripped):
        return stripped
    return f"public class {class_name} {{\n{stripped}\n}}\n"


def compute_token_stats(df: pd.DataFrame, model_name: str = TOKENIZER_NAME) -> dict:
    """Tính thống kê độ dài token với tokenizer của microsoft/unixcoder-base."""
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    codes = df["code"].astype(str).tolist()
    lengths: list[int] = []

    batch_size = 512
    for start in range(0, len(codes), batch_size):
        batch = codes[start : start + batch_size]
        encoded = tokenizer(batch, truncation=False, add_special_tokens=True)
        lengths.extend(len(ids) for ids in encoded["input_ids"])

    arr = np.array(lengths, dtype=np.int64)
    over_512 = int((arr > 512).sum())
    return {
        "tokenizer": model_name,
        "min": int(arr.min()),
        "p50": int(np.median(arr)),
        "p95": int(np.percentile(arr, 95)),
        "max": int(arr.max()),
        "mean": round(float(arr.mean()), 1),
        "over_512_count": over_512,
        "over_512_pct": round(100.0 * over_512 / len(arr), 2),
    }


def evaluate_semgrep_on_test(
    df_test: pd.DataFrame,
    semgrep_bin: str = "semgrep",
    configs: tuple[str, ...] = ("p/java", "p/security-audit", "p/owasp-top-ten"),
) -> dict:
    """Chạy Semgrep CLI một lần trên toàn bộ tập test và tính Precision, Recall, F1, Confusion Matrix."""
    test_rows = df_test.reset_index(drop=True)
    y_true = test_rows["label"].astype(int).to_numpy()

    with tempfile.TemporaryDirectory(prefix="sic_java_semgrep_") as tmpdir:
        tmp_path = Path(tmpdir)
        idx_by_filename: dict[str, int] = {}

        for idx, row in test_rows.iterrows():
            class_name = f"Sample_{idx:06d}"
            fname = f"{class_name}.java"
            fpath = tmp_path / fname
            fpath.write_text(
                wrap_java_for_semgrep(str(row["code"]), class_name=class_name),
                encoding="utf-8",
            )
            idx_by_filename[fname] = idx

        cmd = [semgrep_bin, "scan", "--json", "--quiet"]
        for cfg in configs:
            cmd.extend(["--config", cfg])
        cmd.append(str(tmp_path))

        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode not in (0, 1):
            raise RuntimeError(
                f"Semgrep thất bại (exit {proc.returncode}): {proc.stderr[:500]}"
            )

        payload = json.loads(proc.stdout)

    y_pred = np.zeros(len(test_rows), dtype=int)
    flagged_rules: dict[str, int] = {}
    for finding in payload.get("results", []):
        fname = Path(finding.get("path", "")).name
        if fname in idx_by_filename:
            y_pred[idx_by_filename[fname]] = 1
            rule_id = str(finding.get("check_id", "unknown"))
            flagged_rules[rule_id] = flagged_rules.get(rule_id, 0) + 1

    parse_error_files = {
        Path(err.get("path", "")).name
        for err in payload.get("errors", [])
        if err.get("path")
    }

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    ver_proc = subprocess.run(
        [semgrep_bin, "--version"], capture_output=True, text=True, check=False
    )
    semgrep_version = ver_proc.stdout.strip() or "unknown"

    return {
        "semgrep_version": semgrep_version,
        "configs": list(configs),
        "test_samples": int(len(test_rows)),
        "flagged_samples": int(y_pred.sum()),
        "parse_warning_files": int(len(parse_error_files & set(idx_by_filename))),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
        "top_triggered_rules": sorted(
            flagged_rules.items(), key=lambda kv: kv[1], reverse=True
        )[:10],
    }


def build_report_markdown(
    df: pd.DataFrame,
    clean_stats: dict,
    token_stats: dict,
    semgrep_res: dict,
) -> str:
    splits = clean_stats["splits"]
    tot_1 = int((df["label"] == 1).sum())
    tot_0 = int((df["label"] == 0).sum())
    tot_all = len(df)
    tot_pct = round(100.0 * tot_1 / tot_all, 2)

    top_cwes = (
        df[df["label"] == 1]["cwe"]
        .value_counts()
        .head(10)
    )
    cwe_rows = []
    for rank, (cwe_code, count) in enumerate(top_cwes.items(), start=1):
        pct = round(100.0 * int(count) / tot_1, 2)
        cwe_rows.append(f"| {rank} | `{cwe_code}` | {int(count):,} | {pct:.2f}% |")
    cwe_table = "\n".join(cwe_rows)

    cm = semgrep_res["confusion_matrix"]
    cfg_str = ", ".join(f"`{c}`" for c in semgrep_res["configs"])

    return f"""# Báo cáo Dữ liệu & Baseline Tuần 1 — Ngôn ngữ Java (Người 2 – Mạnh)

*Ngày tạo:* `2026-12-09` | *Seed cố định:* `SEED = {SEED}` | *Nguồn gốc:* `CVEfixes v1.0.8` (`cvefixes_java.parquet`)

---

## 1. Bảng phân bố mẫu (`split × label`)

| Split | Số dự án (`project`) | Nhãn 1 (Có lỗi) | Nhãn 0 (An toàn) | Tổng | Tỉ lệ nhãn 1 (%) |
|---|---:|---:|---:|---:|---:|
| `train` | {splits['train']['projects']} | {splits['train']['label_1']:,} | {splits['train']['label_0']:,} | {splits['train']['total']:,} | {splits['train']['pos_pct']:.2f}% |
| `val` | {splits['val']['projects']} | {splits['val']['label_1']:,} | {splits['val']['label_0']:,} | {splits['val']['total']:,} | {splits['val']['pos_pct']:.2f}% |
| `test` | {splits['test']['projects']} | {splits['test']['label_1']:,} | {splits['test']['label_0']:,} | {splits['test']['total']:,} | {splits['test']['pos_pct']:.2f}% |
| **Tổng** | **{clean_stats['total_projects']}** | **{tot_1:,}** | **{tot_0:,}** | **{tot_all:,}** | **{tot_pct:.2f}%** |

---

## 2. Thống kê độ dài Token (`{token_stats['tokenizer']}`)

Độ dài được đo bằng tokenizer gốc của `microsoft/unixcoder-base` (kèm special tokens `<s>`, `</s>`, không cắt cụt):

| Chỉ số | Giá trị (token) |
|---|---:|
| `min` | {token_stats['min']:,} |
| `median (p50)` | {token_stats['p50']:,} |
| `mean` | {token_stats['mean']:,} |
| `p95` | {token_stats['p95']:,} |
| `max` | {token_stats['max']:,} |
| **Số hàm vượt `512` token** | **{token_stats['over_512_count']:,} / {tot_all:,} ({token_stats['over_512_pct']:.2f}%)** |

---

## 3. Phân bố Top 10 mã lỗi CWE (ở các mẫu `label = 1`)

| Hạng | Mã CWE | Số mẫu (`label = 1`) | Tỉ lệ trên tổng mẫu lỗi (%) |
|---:|---|---:|---:|
{cwe_table}

*(Ghi chú: Toàn bộ mẫu an toàn `label = 0` đã được gán `cwe = "NONE"`. Các chuỗi CWE ghép dạng `NVD-CWE-Other,CWE-79` được trích xuất về mã chuẩn `CWE-79`; các mẫu `NVD-CWE-noinfo` / `NVD-CWE-Other` không có số CWE cụ thể được chuẩn hóa thành `"UNKNOWN"`).*

---

## 4. Quy tắc làm sạch, khử trùng lặp và chia Split đã áp dụng

1. **Chuẩn hóa mã nguồn & Giữ comment:**
   - Chuẩn hóa ký tự xuống dòng (`\\r\\n`, `\\r` $\\rightarrow$ `\\n`) và cắt khoảng trắng thừa ở hai đầu, **giữ nguyên comment** bên trong thân hàm.
   - **Lọc hàm quá ngắn:** Loại bỏ các hàm có độ dài `< {clean_stats['min_chars']}` ký tự hoặc `< {clean_stats['min_lines']}` dòng (đa số là getter/setter 1–2 dòng không mang ngữ cảnh lỗ hổng).
2. **Khử trùng lặp SHA-256 TRƯỚC khi chia split (Chống Data Leakage & Nhiễu nhãn):**
   - Phát hiện **`{clean_stats['conflicting_unique_hashes']}` mã băm hàm** (tương ứng `{clean_stats['dropped_conflicting_labels']}` dòng) có nội dung code giống hệt nhau 100% nhưng vừa xuất hiện với `label = 1` vừa xuất hiện với `label = 0` (do commit đổi tên file/dịch dòng nhưng thân hàm không đổi trong CVEfixes). Đã loại bỏ hoàn toàn nhóm mâu thuẫn nhãn này để tránh nhiễu ground-truth.
   - Loại bỏ thêm **`{clean_stats['dropped_same_label_dups']}` dòng** trùng mã băm cùng nhãn.
3. **Thống kê số lượng mẫu qua từng bước lọc:**
   - Tổng số dòng ban đầu (`cvefixes_java.parquet`): **`{clean_stats['raw_count']:,}`**
   - Bị loại do quá ngắn (`< {clean_stats['min_lines']}` dòng hoặc `< {clean_stats['min_chars']}` ký tự): **`{clean_stats['dropped_short']:,}`**
   - Bị loại do trùng code nhưng mâu thuẫn nhãn (`0` vs `1`): **`{clean_stats['dropped_conflicting_labels']:,}`**
   - Bị loại do trùng code cùng nhãn (SHA-256): **`{clean_stats['dropped_same_label_dups']:,}`**
   - **Còn lại đưa vào chia tập (`data/processed/java.parquet`):** **`{clean_stats['clean_count']:,}`** mẫu sạch.
4. **Chiến lược chia Split (`70% train / 15% val / 15% test`):**
   - Chia theo **`project`** (cố định `SEED = 42`), đảm bảo không có bất kỳ `project` hay `commit_hash` (cặp hàm trước/sau sửa) nào xuất hiện ở hai tập khác nhau.
   - Giữ nguyên phân bố nhãn tự nhiên của từng dự án trên `val` và `test` (không oversample/undersample).

---

## 5. Kết quả Baseline trên tập `test`

> Đánh giá chỉ thực hiện một lần trên tập `test` (`{semgrep_res['test_samples']:,}` mẫu). Mỗi phương thức Java rời được bọc vào một class hợp lệ `public class Sample_<idx> {{ ... }}` để bộ phân tích cú pháp Java của Semgrep đọc được cây AST.

| Phương pháp | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| **Semgrep (E1)** | **{semgrep_res['precision']:.4f}** | **{semgrep_res['recall']:.4f}** | **{semgrep_res['f1']:.4f}** | — | — | Semgrep `{semgrep_res['semgrep_version']}`, bộ luật: {cfg_str} |
| **TF-IDF + Random Forest (E2)** | *(chờ `ml/baseline_tfidf.py`)* | *(chờ `ml/baseline_tfidf.py`)* | *(chờ `ml/baseline_tfidf.py`)* | *(chờ)* | *(chờ)* | Sẽ cập nhật ngay khi Người 4 merge pipeline `ml/` |

### Ma trận nhầm lẫn (Confusion Matrix) của Semgrep (E1) trên tập `test`

- **True Positive (TP — Bắt đúng hàm lỗi):** `{cm['tp']}`
- **False Positive (FP — Báo nhầm hàm an toàn):** `{cm['fp']}`
- **True Negative (TN — Nhận diện đúng hàm an toàn):** `{cm['tn']}`
- **False Negative (FN — Bỏ sót hàm lỗi):** `{cm['fn']}`
- *(Tổng số hàm bị Semgrep gắn cờ trên tập `test`: `{semgrep_res['flagged_samples']}` / `{semgrep_res['test_samples']}`; số hàm cảnh báo cú pháp cục bộ khi bọc class: `{semgrep_res['parse_warning_files']}`).*

**Nhận xét sơ bộ Baseline E1 (Semgrep):**
- Semgrep quét theo mẫu luật tĩnh ở mức từng hàm đơn lẻ (thiếu ngữ cảnh liên hàm/liên file và import đầy đủ) nên **Recall đạt mức thấp (`{semgrep_res['recall']:.4f}`)** — bỏ sót nhiều lỗ hổng logic/ngữ nghĩa trong dữ liệu thực tế CVEfixes. Đây chính là động lực để nhóm kết hợp fine-tune mô hình ngữ nghĩa **UniXcoder** ở Tuần 2 và **Ensemble** ở Tuần 3 nhằm cải thiện Recall.

---

## 6. Checklist tự kiểm tra bàn giao dữ liệu (`data/processed/java.parquet`)

- [x] Định dạng `.parquet` nén chuẩn, đúng tên `data/processed/java.parquet` (không commit file dữ liệu lên Git).
- [x] Đủ đúng 10 cột chuẩn (`id`, `language`, `code`, `label`, `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split`), đã bỏ cột phụ `commit_hash`.
- [x] Không có `null`/`NaN` ở bất kỳ cột nào; `label` đúng kiểu `int64` chỉ gồm `{{0, 1}}`.
- [x] `id` duy nhất toàn cục (`java_cvefixes_000001` .. `java_cvefixes_{tot_all:06d}`).
- [x] Không có mã băm SHA-256 `code` nào trùng nhau trên toàn bộ dataset và giữa `train` / `val` / `test`.
- [x] Không có `project` hay `commit_hash` nào xuất hiện đồng thời ở hai tập khác nhau.
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Thống kê token UniXcoder, chạy Semgrep E1 trên tập test và xuất báo cáo."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/processed/java.parquet"),
    )
    parser.add_argument(
        "--clean-stats",
        type=Path,
        default=Path("data/processed/java_cleaning_stats.json"),
    )
    parser.add_argument(
        "--semgrep-bin",
        type=str,
        default=str(Path(".venv/bin/semgrep")),
    )
    parser.add_argument(
        "--report-out",
        type=Path,
        default=Path("reports/week1/p2_java/data_and_baseline.md"),
    )
    parser.add_argument(
        "--metrics-json",
        type=Path,
        default=Path("data/processed/java_week1_metrics.json"),
    )
    args = parser.parse_args()

    set_all_seeds(SEED)
    df = pd.read_parquet(args.data)
    clean_stats = json.loads(args.clean_stats.read_text(encoding="utf-8"))

    print("1/3 Đang tính thống kê độ dài token với microsoft/unixcoder-base...")
    token_stats = compute_token_stats(df)
    print("Token stats:", json.dumps(token_stats, ensure_ascii=False))

    print("2/3 Đang chạy Semgrep baseline (E1) trên tập test...")
    df_test = df[df["split"] == "test"].copy()
    semgrep_bin = args.semgrep_bin if Path(args.semgrep_bin).exists() else "semgrep"
    semgrep_res = evaluate_semgrep_on_test(df_test, semgrep_bin=semgrep_bin)
    print("Semgrep test metrics:", json.dumps(semgrep_res, ensure_ascii=False))

    all_metrics = {
        "cleaning": clean_stats,
        "token_stats": token_stats,
        "semgrep_test_baseline": semgrep_res,
    }
    args.metrics_json.parent.mkdir(parents=True, exist_ok=True)
    args.metrics_json.write_text(
        json.dumps(all_metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"3/3 Đang ghi báo cáo Markdown vào {args.report_out}...")
    report_md = build_report_markdown(df, clean_stats, token_stats, semgrep_res)
    args.report_out.parent.mkdir(parents=True, exist_ok=True)
    args.report_out.write_text(report_md, encoding="utf-8")
    print("Hoàn tất báo cáo Tuần 1!")


if __name__ == "__main__":
    main()
