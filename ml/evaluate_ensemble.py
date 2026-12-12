"""E6 — Đánh giá ensemble mô hình fine-tune + Semgrep ở mức hàm (so với E1 Semgrep, E3 mô hình).

Kỷ luật tập test (GEMINI.md §3.5): mọi ngưỡng/trọng số ensemble chỉ chọn trên VAL; TEST chỉ dùng để báo cáo.

Các cấu hình so sánh:
- E1  Semgrep: hàm bị gắn cờ nếu có ít nhất 1 phát hiện.
- E3  Mô hình: xác suất >= ngưỡng (chọn lại trên val bằng find_best_threshold).
- E6a OR      : Semgrep gắn cờ HOẶC mô hình >= ngưỡng (ngưỡng chọn lại trên val cho tổ hợp).
- E6b AND     : Semgrep gắn cờ VÀ mô hình >= ngưỡng — chế độ "độ tin cậy cao" (ưu tiên Precision).
- E6c Fusion  : điểm = p + w * semgrep (w và ngưỡng chọn trên val), có ROC-AUC/PR-AUC vì là điểm liên tục.

Chạy (CPU được, GPU nhanh hơn), từ thư mục gốc repo:
    python ml/evaluate_ensemble.py --data_path data/processed/python.parquet --language python \
        --checkpoint checkpoints/unixcoder_best/python --output_dir outputs/e6_python
Xác suất mô hình được lưu cache (probs.parquet) để chạy lại nhanh; Semgrep cần cài sẵn (`pip install semgrep`,
trên Windows hãy chạy trong WSL/Docker hoặc trên Colab).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import (  # noqa: E402
    compute_metrics_report,
    find_best_threshold,
    load_and_filter_dataset,
    predict_probs_transformer,
)

SEED = 42
EXT = {"python": ".py", "java": ".java", "javascript": ".js", "typescript": ".ts"}
SEVERITY = {"ERROR": 0.9, "WARNING": 0.7, "INFO": 0.5}
REPO = Path(__file__).resolve().parent.parent


# ---------------- Semgrep ----------------
def semgrep_scores(df: pd.DataFrame, configs: list[str], timeout: int) -> np.ndarray:
    """Điểm Semgrep mỗi hàm = mức nghiêm trọng cao nhất trong các phát hiện (0 nếu không có)."""
    if shutil.which("semgrep") is None:
        raise SystemExit("Không tìm thấy lệnh semgrep. Cài: pip install semgrep (Linux/macOS/WSL/Colab).")
    with tempfile.TemporaryDirectory(prefix="e6_") as tmp:
        root = Path(tmp)
        for i, (code, lang) in enumerate(zip(df["code"], df["language"])):
            body = code
            if lang == "java":  # phương thức Java rời phải bọc trong class để Semgrep parse được
                body = f"public class Sample_{i} {{\n{code}\n}}\n"
            (root / f"s_{i}{EXT.get(lang, '.txt')}").write_text(body, encoding="utf-8")
        cmd = ["semgrep", "scan", "--json", "--quiet", "--metrics=off", "--disable-version-check",
               "--no-git-ignore", "--timeout", "30", "--jobs", "4"]
        for c in configs:
            cmd += ["--config", c]
        cmd.append(".")
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout)
        if proc.returncode not in (0, 1):
            raise SystemExit(f"Semgrep lỗi: {proc.stderr[-800:]}")
        data = json.loads(proc.stdout)

    scores = np.zeros(len(df), dtype=float)
    for r in data.get("results", []):
        name = Path(r["path"]).stem  # s_<i>
        try:
            i = int(name.split("_", 1)[1])
        except (IndexError, ValueError):
            continue
        sev = SEVERITY.get(str(r.get("extra", {}).get("severity", "WARNING")).upper(), 0.7)
        scores[i] = max(scores[i], sev)
    return scores


# ---------------- Mô hình ----------------
def model_probs(df: pd.DataFrame, checkpoint: str, strategy: str, batch_size: int) -> np.ndarray:
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(checkpoint)
    model = AutoModelForSequenceClassification.from_pretrained(checkpoint)
    return predict_probs_transformer(model, tok, df["code"].tolist(), max_length=512,
                                     long_code_strategy=strategy, batch_size=batch_size)


def get_probs(df: pd.DataFrame, args: argparse.Namespace, cache: Path) -> np.ndarray:
    if cache.is_file():
        c = pd.read_parquet(cache)
        if len(c) == len(df) and (c["id"].to_numpy() == df["id"].to_numpy()).all():
            print(f"Dùng xác suất đã cache: {cache}")
            return c["prob"].to_numpy()
    probs = model_probs(df, args.checkpoint, args.long_code_strategy, args.batch_size)
    pd.DataFrame({"id": df["id"], "prob": probs}).to_parquet(cache, index=False)
    return probs


# ---------------- Đánh giá ----------------
def binary_report(y: np.ndarray, pred: np.ndarray) -> dict:
    r = compute_metrics_report(y, pred.astype(float), 0.5)
    r["roc_auc"] = r["pr_auc"] = None  # dự đoán nhị phân: không có đường cong
    r["threshold"] = None
    return r


def run(args: argparse.Namespace) -> dict:
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    df = load_and_filter_dataset(args.data_path, args.language)
    df = df[df["split"].isin(["val", "test"])].reset_index(drop=True)
    print(f"Số hàm: val {int((df.split == 'val').sum())}, test {int((df.split == 'test').sum())}")

    probs = get_probs(df, args, out / "probs.parquet")
    print("Đang chạy Semgrep ...")
    sem = semgrep_scores(df, args.semgrep_config.split(","), args.semgrep_timeout)
    y = df["label"].to_numpy(dtype=int)
    val, test = (df["split"] == "val").to_numpy(), (df["split"] == "test").to_numpy()
    flag = sem > 0

    results: dict = {"data_path": args.data_path, "language": args.language, "checkpoint": args.checkpoint,
                     "semgrep_config": args.semgrep_config, "seed": SEED, "configs": {}}

    def add(name: str, val_rep: dict, test_rep: dict, chosen: dict) -> None:
        results["configs"][name] = {"chosen_on_val": chosen, "val": val_rep, "test": test_rep}

    # E1
    add("E1_semgrep", binary_report(y[val], flag[val]), binary_report(y[test], flag[test]), {})

    # E3
    t3 = find_best_threshold(y[val], probs[val], args.min_recall)
    add("E3_model", compute_metrics_report(y[val], probs[val], t3["threshold"]),
        compute_metrics_report(y[test], probs[test], t3["threshold"]), t3)

    # E6a OR / E6b AND: chọn ngưỡng mô hình trên val cho từng tổ hợp
    def best_combo(fn, prefer_precision: bool) -> float:
        best, best_key = 0.5, None
        for thr in np.round(np.linspace(0.05, 0.95, 91), 2):
            r = binary_report(y[val], fn(probs[val] >= thr, flag[val]))
            ok = r["recall"] >= args.min_recall or prefer_precision
            key = (ok, r["precision"] if prefer_precision else r["f1"], r["f1"])
            if best_key is None or key > best_key:
                best, best_key = float(thr), key
        return best

    t_or = best_combo(np.logical_or, prefer_precision=False)
    add("E6a_or", binary_report(y[val], (probs[val] >= t_or) | flag[val]),
        binary_report(y[test], (probs[test] >= t_or) | flag[test]), {"model_threshold": t_or})

    t_and = best_combo(np.logical_and, prefer_precision=True)
    add("E6b_and", binary_report(y[val], (probs[val] >= t_and) & flag[val]),
        binary_report(y[test], (probs[test] >= t_and) & flag[test]), {"model_threshold": t_and})

    # E6c fusion: điểm = p + w * sem, chuẩn hóa về [0,1]
    best = None
    for w in [0.0, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0]:
        s_val = (probs[val] + w * sem[val]) / (1 + w * 0.9)
        t = find_best_threshold(y[val], s_val, args.min_recall)
        key = (t["met_min_recall"], t["val_f1"])
        if best is None or key > best[0]:
            best = (key, w, t)
    _, w, t = best
    fuse = (probs + w * sem) / (1 + w * 0.9)
    add("E6c_fusion", compute_metrics_report(y[val], fuse[val], t["threshold"]),
        compute_metrics_report(y[test], fuse[test], t["threshold"]), {"weight": w, **t})

    (out / "e6_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    md = to_markdown(results)
    (out / "e6_results.md").write_text(md, encoding="utf-8")
    print(md)
    return results


def to_markdown(res: dict) -> str:
    def f(x):
        return "—" if x is None else f"{x:.4f}"

    lines = [f"### E6 — Ensemble ({res['language']}), báo cáo trên TEST (cấu hình chọn trên val)", "",
             "| Cấu hình | Chọn trên val | Precision | Recall | F1 | ROC-AUC | PR-AUC | TP | FP | FN |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, c in res["configs"].items():
        t, ch = c["test"], c["chosen_on_val"]
        chosen = ", ".join(f"{k}={v}" for k, v in ch.items() if k in {"threshold", "model_threshold", "weight"}) or "—"
        cm = t["confusion_matrix"]
        lines.append(f"| {name} | {chosen} | {f(t['precision'])} | {f(t['recall'])} | {f(t['f1'])} | "
                     f"{f(t['roc_auc'])} | {f(t['pr_auc'])} | {cm['tp']} | {cm['fp']} | {cm['fn']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="E6: ensemble mô hình + Semgrep")
    p.add_argument("--data_path", required=True)
    p.add_argument("--language", default="all")
    p.add_argument("--checkpoint", required=True, help="Thư mục best_model")
    p.add_argument("--long_code_strategy", default="head_tail", choices=["head", "head_tail"])
    p.add_argument("--semgrep_config", default=str(REPO / "ai-service" / "rules"),
                   help="Danh sách config cách nhau bởi dấu phẩy, ví dụ: ai-service/rules,p/python")
    p.add_argument("--semgrep_timeout", type=int, default=1800)
    p.add_argument("--batch_size", type=int, default=16)
    p.add_argument("--min_recall", type=float, default=0.75)
    p.add_argument("--output_dir", default="outputs/e6")
    run(p.parse_args())


if __name__ == "__main__":
    main()
