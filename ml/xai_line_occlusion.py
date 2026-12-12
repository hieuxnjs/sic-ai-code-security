#!/usr/bin/env python3
"""XAI Line-Occlusion: che lần lượt từng dòng code để đo mức đóng góp vào xác suất lỗ hổng.

Công thức: delta_prob = base_prob - prob_without_line
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import (  # noqa: E402
    load_and_filter_dataset,
    predict_probs_transformer,
)


def explain_code_line_occlusion(
    model: Any,
    tokenizer: Any,
    code: str,
    top_k: int = 3,
    max_length: int = 512,
    long_code_strategy: str = "head_tail",
    batch_size: int = 16,
    device: str | None = None,
) -> Dict[str, Any]:
    """Tính `base_prob` và lần lượt che từng dòng không rỗng để tìm top-k dòng đáng ngờ nhất."""
    lines = code.splitlines()
    base_prob = float(
        predict_probs_transformer(
            model,
            tokenizer,
            [code],
            max_length=max_length,
            long_code_strategy=long_code_strategy,
            batch_size=1,
            device=device,
        )[0]
    )

    candidate_indices: List[int] = [i for i, line in enumerate(lines) if line.strip()]
    masked_codes: List[str] = []
    for idx in candidate_indices:
        masked_lines = lines[:idx] + [""] + lines[idx + 1 :]
        masked_codes.append("\n".join(masked_lines))

    line_scores: List[Dict[str, Any]] = []
    if masked_codes:
        masked_probs = predict_probs_transformer(
            model,
            tokenizer,
            masked_codes,
            max_length=max_length,
            long_code_strategy=long_code_strategy,
            batch_size=batch_size,
            device=device,
        )
        for idx, p_masked in zip(candidate_indices, masked_probs):
            delta = base_prob - float(p_masked)
            line_scores.append(
                {
                    "line_number": idx + 1,
                    "content": lines[idx],
                    "prob_without_line": round(float(p_masked), 4),
                    "delta_prob": round(float(delta), 4),
                }
            )

    line_scores.sort(key=lambda x: x["delta_prob"], reverse=True)
    return {
        "base_prob": round(base_prob, 4),
        "num_lines": len(lines),
        "top_k_lines": line_scores[:top_k],
        "all_lines": line_scores,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="XAI Line-Occlusion: che từng dòng để tìm dòng code đáng ngờ nhất."
    )
    parser.add_argument("--checkpoint", type=str, required=True, help="Thư mục checkpoint best_model")
    parser.add_argument(
        "--data_path",
        type=str,
        default=None,
        help="File .parquet (nếu không truyền --code_file, sẽ lấy mẫu có lỗi điểm cao từ tập test)",
    )
    parser.add_argument(
        "--code_file",
        type=str,
        default=None,
        help="Đường dẫn file mã nguồn đơn lẻ để test nhanh XAI",
    )
    parser.add_argument(
        "--languages",
        type=str,
        default="python,java,javascript",
        help="Danh sách ngôn ngữ cần lấy ví dụ từ data_path (cách nhau bởi dấu phẩy)",
    )
    parser.add_argument("--top_k", type=int, default=3, help="Số dòng nghi vấn cao nhất cần xuất (mặc định: 3)")
    parser.add_argument("--max_length", type=int, default=512, help="Độ dài token tối đa")
    parser.add_argument(
        "--long_code_strategy",
        type=str,
        default="head_tail",
        choices=["head", "head_tail"],
        help="Chiến lược cắt hàm dài (mặc định: head_tail)",
    )
    parser.add_argument(
        "--output_path",
        type=str,
        default="outputs/xai_line_occlusion_examples.json",
        help="Đường dẫn file JSON lưu kết quả XAI",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.code_file and not args.data_path:
        raise SystemExit("Cần truyền ít nhất một trong hai tham số: --code_file hoặc --data_path.")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(args.checkpoint)
    model = AutoModelForSequenceClassification.from_pretrained(args.checkpoint)

    results: List[Dict[str, Any]] = []

    if args.code_file:
        p = Path(args.code_file)
        if not p.is_file():
            raise FileNotFoundError(f"Không tìm thấy file: {args.code_file}")
        code = p.read_text(encoding="utf-8")
        res = explain_code_line_occlusion(
            model,
            tokenizer,
            code,
            top_k=args.top_k,
            max_length=args.max_length,
            long_code_strategy=args.long_code_strategy,
            device=device,
        )
        results.append({"source": str(p), "code": code, **res})
    else:
        df = load_and_filter_dataset(args.data_path, language="all")
        test_pos = df[(df["split"] == "test") & (df["label"] == 1)].copy()
        target_langs = [x.strip().lower() for x in args.languages.split(",") if x.strip()]

        for lang in target_langs:
            sub = test_pos[test_pos["language"] == lang].head(30)
            if sub.empty:
                continue
            probs = predict_probs_transformer(
                model,
                tokenizer,
                sub["code"].tolist(),
                max_length=args.max_length,
                long_code_strategy=args.long_code_strategy,
                device=device,
            )
            best_idx = int(probs.argmax())
            row = sub.iloc[best_idx]
            res = explain_code_line_occlusion(
                model,
                tokenizer,
                row["code"],
                top_k=args.top_k,
                max_length=args.max_length,
                long_code_strategy=args.long_code_strategy,
                device=device,
            )
            results.append(
                {
                    "id": str(row.get("id", "")),
                    "language": str(row["language"]),
                    "cwe": str(row.get("cwe", "")),
                    "code": str(row["code"]),
                    **res,
                }
            )

    out_path = Path(args.output_path)
    os.makedirs(out_path.parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    for item in results:
        label = item.get("source") or f"{item.get('language')} ({item.get('id')}, {item.get('cwe')})"
        print(f"\n=== XAI: {label} | base_prob={item['base_prob']} ===")
        for hit in item["top_k_lines"]:
            print(f"  Line {hit['line_number']:>2} (delta={hit['delta_prob']:+.4f}): {hit['content']}")
    print(f"\nĐã lưu kết quả XAI tại: {out_path}")


if __name__ == "__main__":
    main()
