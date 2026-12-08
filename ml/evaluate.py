#!/usr/bin/env python3
"""Module đánh giá chuẩn & CLI độc lập cho SIC Code Assistant.

Hỗ trợ:
- Tìm ngưỡng phân loại tối ưu trên tập `val` (ưu tiên Recall).
- Tính đầy đủ: Precision, Recall, F1, ROC-AUC, PR-AUC (Average Precision), Confusion Matrix.
- Báo cáo tổng hợp và tách riêng từng ngôn ngữ khi tập đánh giá có nhiều ngôn ngữ.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

REQUIRED_COLUMNS = [
    "id",
    "language",
    "code",
    "label",
    "cwe",
    "cve_id",
    "project",
    "commit_date",
    "source",
    "split",
]

CORE_COLUMNS = ["language", "code", "label", "split"]


def load_and_filter_dataset(data_path: str, language: str = "all") -> pd.DataFrame:
    """Đọc file `.parquet`, kiểm tra lược đồ và lọc theo ngôn ngữ nếu cần."""
    path = Path(data_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {data_path}")

    df = pd.read_parquet(path)
    missing_core = [c for c in CORE_COLUMNS if c not in df.columns]
    if missing_core:
        raise ValueError(f"Thiếu các cột bắt buộc tối thiểu: {missing_core}")

    missing_schema = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_schema:
        print(f"[Cảnh báo] File thiếu một số cột trong lược đồ 10 cột chuẩn: {missing_schema}")

    df = df.copy()
    df["language"] = df["language"].astype(str).str.strip().str.lower()
    df["split"] = df["split"].astype(str).str.strip().str.lower()
    df["code"] = df["code"].fillna("").astype(str)
    df["label"] = df["label"].astype(int)

    lang_norm = language.strip().lower()
    if lang_norm != "all":
        if lang_norm in {"js_ts", "jsts"}:
            df = df[df["language"].isin(["javascript", "typescript"])].copy()
        else:
            df = df[df["language"] == lang_norm].copy()

    if df.empty:
        raise ValueError(f"Không còn mẫu nào sau khi lọc với language='{language}'.")

    return df.reset_index(drop=True)


def find_best_threshold(
    y_true: Sequence[int],
    y_probs: Sequence[float],
    min_recall: float = 0.75,
) -> Dict[str, Any]:
    """Quét ngưỡng từ 0.05 đến 0.95 trên tập `val` ưu tiên Recall.

    Chọn ngưỡng đạt `recall >= min_recall` có `f1` cao nhất (hòa thì ưu tiên `precision`).
    Nếu không ngưỡng nào đạt `min_recall`, chọn ngưỡng tối đa hóa `f1` (hòa ưu tiên `recall`).
    """
    y_true_arr = np.asarray(y_true, dtype=int)
    y_probs_arr = np.asarray(y_probs, dtype=float)

    thresholds = np.round(np.linspace(0.05, 0.95, 91), 2)
    candidates_meeting_recall: List[Tuple[float, float, float, float]] = []
    all_candidates: List[Tuple[float, float, float, float]] = []

    for thr in thresholds:
        y_pred = (y_probs_arr >= thr).astype(int)
        prec = float(precision_score(y_true_arr, y_pred, zero_division=0))
        rec = float(recall_score(y_true_arr, y_pred, zero_division=0))
        f1 = float(f1_score(y_true_arr, y_pred, zero_division=0))

        all_candidates.append((f1, rec, prec, float(thr)))
        if rec >= min_recall:
            candidates_meeting_recall.append((f1, prec, rec, float(thr)))

    if candidates_meeting_recall:
        # Ưu tiên F1 cao nhất, sau đó Precision cao nhất, sau đó ngưỡng cao hơn để giảm báo nhầm
        candidates_meeting_recall.sort(key=lambda x: (x[0], x[1], x[3]), reverse=True)
        best_f1, best_prec, best_rec, best_thr = candidates_meeting_recall[0]
        met_target = True
    else:
        all_candidates.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
        best_f1, best_rec, best_prec, best_thr = all_candidates[0]
        met_target = False

    return {
        "threshold": round(float(best_thr), 4),
        "val_precision": round(float(best_prec), 4),
        "val_recall": round(float(best_rec), 4),
        "val_f1": round(float(best_f1), 4),
        "min_recall_target": float(min_recall),
        "met_min_recall": met_target,
    }


def compute_metrics_report(
    y_true: Sequence[int],
    y_probs: Sequence[float],
    threshold: float,
) -> Dict[str, Any]:
    """Tính đầy đủ chỉ số đánh giá phân loại nhị phân, an toàn khi dữ liệu chỉ có 1 lớp."""
    y_true_arr = np.asarray(y_true, dtype=int)
    y_probs_arr = np.asarray(y_probs, dtype=float)
    y_pred_arr = (y_probs_arr >= threshold).astype(int)

    precision = float(precision_score(y_true_arr, y_pred_arr, zero_division=0))
    recall = float(recall_score(y_true_arr, y_pred_arr, zero_division=0))
    f1 = float(f1_score(y_true_arr, y_pred_arr, zero_division=0))

    cm = confusion_matrix(y_true_arr, y_pred_arr, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))

    unique_classes = np.unique(y_true_arr)
    if len(unique_classes) >= 2:
        roc_auc: Optional[float] = round(float(roc_auc_score(y_true_arr, y_probs_arr)), 4)
        pr_auc: Optional[float] = round(float(average_precision_score(y_true_arr, y_probs_arr)), 4)
    else:
        roc_auc = None
        pr_auc = None

    return {
        "num_samples": int(len(y_true_arr)),
        "num_positive": int(np.sum(y_true_arr == 1)),
        "num_negative": int(np.sum(y_true_arr == 0)),
        "threshold": round(float(threshold), 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "confusion_matrix": {
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
    }


def evaluate_by_language(
    df_split: pd.DataFrame,
    y_probs: Sequence[float],
    threshold: float,
) -> Dict[str, Any]:
    """Đánh giá tổng hợp và tách riêng từng ngôn ngữ có trong tập dữ liệu."""
    y_probs_arr = np.asarray(y_probs, dtype=float)
    y_true_arr = df_split["label"].to_numpy(dtype=int)

    report: Dict[str, Any] = {
        "overall": compute_metrics_report(y_true_arr, y_probs_arr, threshold),
        "per_language": {},
    }

    languages = sorted(df_split["language"].unique().tolist())
    for lang in languages:
        mask = (df_split["language"] == lang).to_numpy()
        report["per_language"][lang] = compute_metrics_report(
            y_true_arr[mask],
            y_probs_arr[mask],
            threshold,
        )

    return report


def resolve_effective_max_length(model_config: Any, requested_max_length: int) -> int:
    """Đảm bảo `max_length` không vượt quá giới hạn position embeddings của mô hình.

    Với họ RoBERTa (`pad_token_id = 1`), `position_ids` bắt đầu từ `pad_token_id + 1 = 2`,
    nên độ dài tối đa hợp lệ là `max_position_embeddings - (pad_token_id + 1)`.
    """
    max_pos = getattr(model_config, "max_position_embeddings", None)
    if max_pos is None:
        return requested_max_length

    model_type = getattr(model_config, "model_type", "")
    pad_id = getattr(model_config, "pad_token_id", 1)
    if model_type == "roberta" and pad_id is not None:
        safe_max = max(1, int(max_pos) - (int(pad_id) + 1))
    else:
        safe_max = int(max_pos)

    if requested_max_length > safe_max:
        print(
            f"[Cảnh báo] Điều chỉnh max_length từ {requested_max_length} -> {safe_max} "
            f"để khớp giới hạn position embeddings ({max_pos}) của mô hình."
        )
        return safe_max
    return requested_max_length


def tokenize_codes_with_strategy(
    codes: Sequence[str],
    tokenizer: Any,
    max_length: int = 512,
    long_code_strategy: str = "head",
) -> Tuple[List[List[int]], List[List[int]], Dict[str, Any]]:
    """Tokenize danh sách mã nguồn với chiến lược `head` hoặc `head_tail` (256 đầu + 256 cuối).

    Đảm bảo chiều dài cuối cùng luôn <= `max_length` (đã gồm token đặc biệt <s>, </s>).
    Đồng thời trả về thống kê tỉ lệ % hàm vượt quá `max_length` token.
    """
    if long_code_strategy not in {"head", "head_tail"}:
        raise ValueError(f"long_code_strategy không hợp lệ: {long_code_strategy}")

    cls_id = tokenizer.cls_token_id if tokenizer.cls_token_id is not None else tokenizer.bos_token_id
    sep_id = tokenizer.sep_token_id if tokenizer.sep_token_id is not None else tokenizer.eos_token_id

    num_special = int(cls_id is not None) + int(sep_id is not None)
    content_budget = max(1, max_length - num_special)

    input_ids_list: List[List[int]] = []
    attention_mask_list: List[List[int]] = []
    raw_lengths: List[int] = []
    num_over_max = 0

    for code in codes:
        token_ids = tokenizer.encode(code, add_special_tokens=False)
        raw_len = len(token_ids) + num_special
        raw_lengths.append(raw_len)

        if raw_len > max_length:
            num_over_max += 1
            if long_code_strategy == "head":
                token_ids = token_ids[:content_budget]
            else:
                # Giữ nửa đầu + nửa cuối (VD: max_length=512 -> 255 đầu + 255 cuối + 2 special = 512)
                head_len = content_budget // 2
                tail_len = content_budget - head_len
                token_ids = token_ids[:head_len] + token_ids[-tail_len:]

        seq: List[int] = []
        if cls_id is not None:
            seq.append(int(cls_id))
        seq.extend(token_ids)
        if sep_id is not None:
            seq.append(int(sep_id))

        input_ids_list.append(seq)
        attention_mask_list.append([1] * len(seq))

    total = len(codes)
    stats = {
        "total_functions": total,
        "max_length": max_length,
        "long_code_strategy": long_code_strategy,
        "num_exceeding_max_length": num_over_max,
        "pct_exceeding_max_length": round(100.0 * num_over_max / total, 2) if total > 0 else 0.0,
        "median_raw_tokens": float(np.median(raw_lengths)) if raw_lengths else 0.0,
        "p95_raw_tokens": float(np.percentile(raw_lengths, 95)) if raw_lengths else 0.0,
        "max_raw_tokens": int(max(raw_lengths)) if raw_lengths else 0,
    }
    return input_ids_list, attention_mask_list, stats


def predict_probs_transformer(
    model: Any,
    tokenizer: Any,
    codes: Sequence[str],
    max_length: int = 512,
    long_code_strategy: str = "head",
    batch_size: int = 32,
    device: Optional[str] = None,
) -> np.ndarray:
    """Chạy suy luận theo lô cho mô hình Hugging Face, trả về xác suất nhãn 1."""
    import torch

    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    model.eval()
    model.to(device)

    effective_max_length = resolve_effective_max_length(model.config, max_length)
    input_ids_list, attention_mask_list, _ = tokenize_codes_with_strategy(
        codes,
        tokenizer,
        max_length=effective_max_length,
        long_code_strategy=long_code_strategy,
    )

    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else 0
    all_probs: List[np.ndarray] = []

    with torch.no_grad():
        for start in range(0, len(input_ids_list), batch_size):
            batch_ids = input_ids_list[start : start + batch_size]
            batch_masks = attention_mask_list[start : start + batch_size]
            max_b_len = max(len(x) for x in batch_ids)

            padded_ids = [x + [pad_id] * (max_b_len - len(x)) for x in batch_ids]
            padded_masks = [m + [0] * (max_b_len - len(m)) for m in batch_masks]

            input_tensor = torch.tensor(padded_ids, dtype=torch.long, device=device)
            mask_tensor = torch.tensor(padded_masks, dtype=torch.long, device=device)

            outputs = model(input_ids=input_tensor, attention_mask=mask_tensor)
            logits = outputs.logits
            probs = torch.softmax(logits, dim=-1)[:, 1]
            all_probs.append(probs.detach().cpu().numpy())

    return np.concatenate(all_probs, axis=0) if all_probs else np.array([], dtype=float)


def print_metrics_summary(title: str, eval_report: Dict[str, Any]) -> None:
    """In bảng kết quả đánh giá gọn gàng ra terminal."""
    print(f"\n=== {title} ===")
    ov = eval_report["overall"]
    print(
        f"Overall (n={ov['num_samples']}, pos={ov['num_positive']}, thr={ov['threshold']}): "
        f"P={ov['precision']:.4f} | R={ov['recall']:.4f} | F1={ov['f1']:.4f} | "
        f"ROC-AUC={ov['roc_auc']} | PR-AUC={ov['pr_auc']} | CM={ov['confusion_matrix']}"
    )
    if len(eval_report.get("per_language", {})) > 1:
        print("Chi tiết theo ngôn ngữ:")
        for lang, m in eval_report["per_language"].items():
            print(
                f"  - {lang:<10} (n={m['num_samples']:>4}, pos={m['num_positive']:>4}): "
                f"P={m['precision']:.4f} | R={m['recall']:.4f} | F1={m['f1']:.4f} | "
                f"ROC-AUC={m['roc_auc']} | PR-AUC={m['pr_auc']}"
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Đánh giá checkpoint Transformer trên tập val (chọn ngưỡng) và test."
    )
    parser.add_argument("--model_dir", type=str, required=True, help="Thư mục checkpoint đã lưu")
    parser.add_argument("--data_path", type=str, required=True, help="Đường dẫn file .parquet")
    parser.add_argument(
        "--language",
        type=str,
        default="all",
        help="Lọc theo ngôn ngữ (python, java, javascript, typescript, js_ts, hoặc all)",
    )
    parser.add_argument(
        "--min_recall",
        type=float,
        default=0.75,
        help="Ngưỡng Recall tối thiểu khi dò threshold trên tập val (mặc định: 0.75)",
    )
    parser.add_argument("--max_length", type=int, default=512, help="Độ dài token tối đa")
    parser.add_argument(
        "--long_code_strategy",
        type=str,
        default="head",
        choices=["head", "head_tail"],
        help="Chiến lược xử lý hàm dài hơn max_length",
    )
    parser.add_argument("--batch_size", type=int, default=32, help="Batch size khi suy luận")
    parser.add_argument(
        "--output_path",
        type=str,
        default="outputs/eval_report.json",
        help="Đường dẫn file JSON lưu báo cáo đánh giá",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    df = load_and_filter_dataset(args.data_path, language=args.language)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    if df_val.empty:
        raise ValueError("Tập `val` rỗng — cần tập `val` để chọn ngưỡng phân loại.")
    if df_test.empty:
        raise ValueError("Tập `test` rỗng — không có dữ liệu để đánh giá cuối.")

    print(f"Đang nạp model và tokenizer từ: {args.model_dir}")
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(args.model_dir)

    print(f"Đang suy luận trên val ({len(df_val)} mẫu)...")
    val_probs = predict_probs_transformer(
        model,
        tokenizer,
        df_val["code"].tolist(),
        max_length=args.max_length,
        long_code_strategy=args.long_code_strategy,
        batch_size=args.batch_size,
    )
    thr_info = find_best_threshold(
        df_val["label"].to_numpy(),
        val_probs,
        min_recall=args.min_recall,
    )
    best_thr = thr_info["threshold"]
    val_report = evaluate_by_language(df_val, val_probs, threshold=best_thr)

    print(f"Đang suy luận trên test ({len(df_test)} mẫu) với threshold={best_thr}...")
    test_probs = predict_probs_transformer(
        model,
        tokenizer,
        df_test["code"].tolist(),
        max_length=args.max_length,
        long_code_strategy=args.long_code_strategy,
        batch_size=args.batch_size,
    )
    test_report = evaluate_by_language(df_test, test_probs, threshold=best_thr)

    print_metrics_summary("KẾT QUẢ TRÊN VAL (ĐÃ CHỌN NGƯỠNG)", val_report)
    print_metrics_summary("KẾT QUẢ CHÍNH THỨC TRÊN TEST", test_report)

    result = {
        "model_dir": args.model_dir,
        "data_path": args.data_path,
        "language_filter": args.language,
        "max_length": args.max_length,
        "long_code_strategy": args.long_code_strategy,
        "threshold_selection": thr_info,
        "val_metrics": val_report,
        "test_metrics": test_report,
    }

    out_path = Path(args.output_path)
    if out_path.suffix == "":
        out_path = out_path / "eval_report.json"
    os.makedirs(out_path.parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\nĐã lưu báo cáo đánh giá tại: {out_path}")


if __name__ == "__main__":
    main()
