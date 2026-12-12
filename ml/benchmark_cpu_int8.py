#!/usr/bin/env python3
"""Benchmark độ trễ CPU & chất lượng giữa mô hình FP32 và Dynamic INT8.

Chạy thuần CPU trên mẫu con tập `test` lấy đều theo ngôn ngữ (`seed=42`, `head_tail` 512 token).
Lượng tử hóa động: `torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)`.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import (  # noqa: E402
    compute_metrics_report,
    load_and_filter_dataset,
    resolve_effective_max_length,
    tokenize_codes_with_strategy,
)

SEED = 42


def set_all_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def state_dict_size_mb(model: torch.nn.Module) -> float:
    buf = io.BytesIO()
    torch.save(model.state_dict(), buf)
    return round(buf.tell() / (1024 * 1024), 2)


def sample_balanced_test(df: pd.DataFrame, n_per_lang: int, seed: int) -> pd.DataFrame:
    test_df = df[df["split"] == "test"].copy()
    if test_df.empty:
        raise ValueError("Tập `test` rỗng.")

    parts: List[pd.DataFrame] = []
    for lang in sorted(test_df["language"].unique()):
        sub = test_df[test_df["language"] == lang]
        k = min(n_per_lang, len(sub))
        parts.append(sub.sample(n=k, random_state=seed))

    return pd.concat(parts, ignore_index=True)


def benchmark_model_cpu(
    model: torch.nn.Module,
    tokenizer: Any,
    codes: List[str],
    max_length: int = 512,
    long_code_strategy: str = "head_tail",
    warmup: int = 5,
) -> Dict[str, Any]:
    model.eval()
    model.to("cpu")

    eff_max = resolve_effective_max_length(model.config, max_length)
    input_ids_list, attention_mask_list, _ = tokenize_codes_with_strategy(
        codes,
        tokenizer,
        max_length=eff_max,
        long_code_strategy=long_code_strategy,
    )

    def _infer_one(ids: List[int], mask: List[int]) -> float:
        x = torch.tensor([ids], dtype=torch.long, device="cpu")
        m = torch.tensor([mask], dtype=torch.long, device="cpu")
        with torch.no_grad():
            logits = model(input_ids=x, attention_mask=m).logits
            return float(torch.softmax(logits, dim=-1)[0, 1].item())

    # Warm-up
    for i in range(min(warmup, len(input_ids_list))):
        _infer_one(input_ids_list[i], attention_mask_list[i])

    probs: List[float] = []
    latencies_ms: List[float] = []
    for ids, mask in zip(input_ids_list, attention_mask_list):
        t0 = time.perf_counter()
        p = _infer_one(ids, mask)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        probs.append(p)

    arr = np.asarray(latencies_ms, dtype=float)
    return {
        "probs": np.asarray(probs, dtype=float),
        "latency_ms": {
            "mean": round(float(np.mean(arr)), 2),
            "p50": round(float(np.percentile(arr, 50)), 2),
            "p95": round(float(np.percentile(arr, 95)), 2),
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Benchmark độ trễ CPU và chất lượng giữa mô hình FP32 và Dynamic INT8."
    )
    parser.add_argument("--data_path", type=str, required=True, help="Đường dẫn file .parquet")
    parser.add_argument("--checkpoint", type=str, required=True, help="Thư mục checkpoint best_model")
    parser.add_argument(
        "--n_per_lang",
        type=int,
        default=50,
        help="Số mẫu lấy từ tập test cho mỗi ngôn ngữ (mặc định: 50)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.05,
        help="Ngưỡng phân loại đánh giá P/R/F1 (mặc định: 0.05)",
    )
    parser.add_argument("--max_length", type=int, default=512, help="Độ dài tối đa token")
    parser.add_argument(
        "--long_code_strategy",
        type=str,
        default="head_tail",
        choices=["head", "head_tail"],
        help="Chiến lược cắt hàm dài (mặc định: head_tail)",
    )
    parser.add_argument("--seed", type=int, default=SEED, help="Random seed cố định (mặc định: 42)")
    parser.add_argument(
        "--output_path",
        type=str,
        default="outputs/cpu_quantization_benchmark.json",
        help="Đường dẫn file JSON lưu kết quả benchmark",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_all_seeds(args.seed)

    df = load_and_filter_dataset(args.data_path, language="all")
    sample_df = sample_balanced_test(df, n_per_lang=args.n_per_lang, seed=args.seed)
    codes = sample_df["code"].tolist()
    y_true = sample_df["label"].to_numpy(dtype=int)
    lang_counts = {str(k): int(v) for k, v in sample_df["language"].value_counts().sort_index().items()}
    print(f"[Benchmark CPU] Đã lấy {len(sample_df)} mẫu test: {lang_counts}")

    tokenizer = AutoTokenizer.from_pretrained(args.checkpoint)
    model_fp32 = AutoModelForSequenceClassification.from_pretrained(args.checkpoint)

    fp32_mb = state_dict_size_mb(model_fp32)
    print(f"Đang đo FP32 ({fp32_mb} MB)...")
    fp32_res = benchmark_model_cpu(
        model_fp32,
        tokenizer,
        codes,
        max_length=args.max_length,
        long_code_strategy=args.long_code_strategy,
    )
    fp32_metrics = compute_metrics_report(y_true, fp32_res["probs"], args.threshold)

    print("Đang lượng tử hóa Dynamic INT8...")
    model_int8 = torch.ao.quantization.quantize_dynamic(
        model_fp32,
        {torch.nn.Linear},
        dtype=torch.qint8,
    )
    int8_mb = state_dict_size_mb(model_int8)
    print(f"Đang đo Dynamic INT8 ({int8_mb} MB)...")
    int8_res = benchmark_model_cpu(
        model_int8,
        tokenizer,
        codes,
        max_length=args.max_length,
        long_code_strategy=args.long_code_strategy,
    )
    int8_metrics = compute_metrics_report(y_true, int8_res["probs"], args.threshold)

    diff = np.abs(fp32_res["probs"] - int8_res["probs"])
    size_reduction_pct = round(100.0 * (fp32_mb - int8_mb) / fp32_mb, 2) if fp32_mb > 0 else 0.0
    speedup_x = (
        round(fp32_res["latency_ms"]["mean"] / int8_res["latency_ms"]["mean"], 2)
        if int8_res["latency_ms"]["mean"] > 0
        else 0.0
    )

    result = {
        "checkpoint": args.checkpoint,
        "data_path": args.data_path,
        "seed": args.seed,
        "threshold": args.threshold,
        "num_samples": len(sample_df),
        "language_counts": lang_counts,
        "fp32": {
            "size_mb": fp32_mb,
            "latency_ms": fp32_res["latency_ms"],
            "metrics": fp32_metrics,
        },
        "int8": {
            "size_mb": int8_mb,
            "latency_ms": int8_res["latency_ms"],
            "metrics": int8_metrics,
        },
        "comparison": {
            "size_reduction_pct": size_reduction_pct,
            "speedup_mean_x": speedup_x,
            "mean_abs_prob_diff": round(float(np.mean(diff)), 5),
            "max_abs_prob_diff": round(float(np.max(diff)), 5),
            "roc_auc_diff": (
                round(float(int8_metrics["roc_auc"] - fp32_metrics["roc_auc"]), 4)
                if fp32_metrics["roc_auc"] is not None and int8_metrics["roc_auc"] is not None
                else None
            ),
            "pr_auc_diff": (
                round(float(int8_metrics["pr_auc"] - fp32_metrics["pr_auc"]), 4)
                if fp32_metrics["pr_auc"] is not None and int8_metrics["pr_auc"] is not None
                else None
            ),
        },
    }

    out_path = Path(args.output_path)
    os.makedirs(out_path.parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(
        f"\n[FP32] size={fp32_mb} MB | mean={fp32_res['latency_ms']['mean']} ms | "
        f"ROC-AUC={fp32_metrics['roc_auc']} | PR-AUC={fp32_metrics['pr_auc']} | F1={fp32_metrics['f1']}"
    )
    print(
        f"[INT8] size={int8_mb} MB | mean={int8_res['latency_ms']['mean']} ms | "
        f"ROC-AUC={int8_metrics['roc_auc']} | PR-AUC={int8_metrics['pr_auc']} | F1={int8_metrics['f1']}"
    )
    print(
        f"[So sánh] Giảm dung lượng={size_reduction_pct}% | Tăng tốc={speedup_x}x | "
        f"mean|Δp|={result['comparison']['mean_abs_prob_diff']} | max|Δp|={result['comparison']['max_abs_prob_diff']}"
    )
    print(f"Đã lưu kết quả benchmark tại: {out_path}")


if __name__ == "__main__":
    main()
