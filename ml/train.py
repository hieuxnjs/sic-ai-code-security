#!/usr/bin/env python3
"""Pipeline Fine-tune Transformer phân loại lỗ hổng bảo mật mức hàm (E3, E4, E5).

Hỗ trợ:
- `microsoft/unixcoder-base` (chính - E3, E4) và `microsoft/codebert-base` (dự phòng - E5).
- Xử lý hàm dài (`head` hoặc `head_tail` giữ nửa đầu + nửa cuối) và thống kê % hàm bị cắt.
- Xử lý mất cân bằng lớp bằng `WeightedTrainer` (`CrossEntropyLoss(weight=class_weights)`).
- Cố định `SEED = 42`, Early Stopping theo `f1` trên `val`, tự động chọn ngưỡng trên `val` và đánh giá `test`.
"""

from __future__ import annotations

import argparse
import inspect
import json
import os
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.utils.class_weight import compute_class_weight
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
    set_seed,
)

# Cho phép chạy từ thư mục gốc repo (`python ml/train.py`) hoặc từ bên trong `ml/`
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import (  # noqa: E402
    evaluate_by_language,
    find_best_threshold,
    load_and_filter_dataset,
    predict_probs_transformer,
    print_metrics_summary,
    resolve_effective_max_length,
    tokenize_codes_with_strategy,
)


def set_all_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    set_seed(seed)


class CodeClassificationDataset(Dataset):
    """Dataset PyTorch nhẹ lưu danh sách `input_ids`, `attention_mask`, `labels`."""

    def __init__(
        self,
        input_ids: List[List[int]],
        attention_mask: List[List[int]],
        labels: List[int],
    ) -> None:
        self.input_ids = input_ids
        self.attention_mask = attention_mask
        self.labels = labels

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        return {
            "input_ids": self.input_ids[idx],
            "attention_mask": self.attention_mask[idx],
            "labels": int(self.labels[idx]),
        }


class WeightedTrainer(Trainer):
    """Trainer tùy biến truyền `class_weights` vào `CrossEntropyLoss` để xử lý mất cân bằng nhãn."""

    def __init__(self, *args: Any, class_weights: Optional[torch.Tensor] = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.class_weights = class_weights

    def compute_loss(
        self,
        model: torch.nn.Module,
        inputs: Dict[str, Any],
        return_outputs: bool = False,
        **kwargs: Any,
    ) -> Any:
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits

        if self.class_weights is not None:
            weights = self.class_weights.to(device=logits.device, dtype=logits.dtype)
            loss_fn = torch.nn.CrossEntropyLoss(weight=weights)
        else:
            loss_fn = torch.nn.CrossEntropyLoss()

        loss = loss_fn(logits.view(-1, logits.size(-1)), labels.view(-1))
        return (loss, outputs) if return_outputs else loss


def subsample_preserving_splits(df: pd.DataFrame, max_samples: int, seed: int) -> pd.DataFrame:
    """Lấy mẫu con giữ nguyên đủ 3 tập `train`, `val`, `test` theo tỉ lệ để chạy thử nhanh."""
    if max_samples <= 0 or len(df) <= max_samples:
        return df

    sampled_parts: List[pd.DataFrame] = []
    total = len(df)
    for split_name in ["train", "val", "test"]:
        part = df[df["split"] == split_name]
        if part.empty:
            continue
        n_part = max(2, int(round(max_samples * len(part) / total)))
        n_part = min(n_part, len(part))
        sampled_parts.append(part.sample(n=n_part, random_state=seed))

    return pd.concat(sampled_parts, ignore_index=True)


def compute_epoch_metrics(eval_pred: Any) -> Dict[str, float]:
    """Tính chỉ số theo dõi sau mỗi epoch trên tập `val` (dùng cho EarlyStopping & chọn best model)."""
    logits, labels = eval_pred
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exp_logits = np.exp(shifted)
    probs = (exp_logits / np.sum(exp_logits, axis=-1, keepdims=True))[:, 1]
    preds = (probs >= 0.5).astype(int)

    metrics: Dict[str, float] = {
        "precision": float(precision_score(labels, preds, zero_division=0)),
        "recall": float(recall_score(labels, preds, zero_division=0)),
        "f1": float(f1_score(labels, preds, zero_division=0)),
    }
    if len(np.unique(labels)) >= 2:
        metrics["roc_auc"] = float(roc_auc_score(labels, probs))
        metrics["pr_auc"] = float(average_precision_score(labels, probs))
    return metrics


def compute_balanced_class_weights(y_train: np.ndarray) -> List[float]:
    unique = np.unique(y_train)
    if len(unique) < 2:
        return [1.0, 1.0]
    weights = compute_class_weight(class_weight="balanced", classes=np.array([0, 1]), y=y_train)
    return [float(weights[0]), float(weights[1])]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fine-tune UniXcoder/CodeBERT phát hiện lỗ hổng bảo mật mức hàm."
    )
    parser.add_argument(
        "--model_name",
        type=str,
        default="microsoft/unixcoder-base",
        help="Tên mô hình Hugging Face hoặc đường dẫn local (mặc định: microsoft/unixcoder-base)",
    )
    parser.add_argument("--data_path", type=str, required=True, help="Đường dẫn file .parquet")
    parser.add_argument(
        "--language",
        type=str,
        default="all",
        help="Lọc theo ngôn ngữ (python, java, javascript, typescript, js_ts, hoặc all)",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="checkpoints/unixcoder",
        help="Thư mục lưu checkpoint và metrics_summary.json",
    )
    parser.add_argument("--max_length", type=int, default=512, help="Độ dài tối đa theo token")
    parser.add_argument(
        "--long_code_strategy",
        type=str,
        default="head",
        choices=["head", "head_tail"],
        help="Chiến lược xử lý hàm dài: 'head' hoặc 'head_tail' (256 đầu + 256 cuối)",
    )
    parser.add_argument("--batch_size", type=int, default=8, help="Per-device batch size (mặc định: 8)")
    parser.add_argument(
        "--grad_accum",
        type=int,
        default=2,
        help="Gradient accumulation steps (mặc định: 2)",
    )
    parser.add_argument("--lr", type=float, default=2e-5, help="Learning rate (mặc định: 2e-5)")
    parser.add_argument("--epochs", type=int, default=4, help="Số epoch huấn luyện (mặc định: 4)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed cố định (mặc định: 42)")
    parser.add_argument(
        "--max_samples",
        type=int,
        default=None,
        help="Tùy chọn lấy mẫu con (giữ đủ train/val/test) để chạy thử 1 epoch nhanh",
    )
    parser.add_argument(
        "--min_recall",
        type=float,
        default=0.75,
        help="Mục tiêu Recall tối thiểu khi chọn ngưỡng trên val sau khi train (mặc định: 0.75)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_all_seeds(args.seed)

    df = load_and_filter_dataset(args.data_path, language=args.language)
    if args.max_samples is not None:
        df = subsample_preserving_splits(df, max_samples=args.max_samples, seed=args.seed)
        print(f"[Chế độ chạy thử] Đã lấy mẫu con {len(df)} dòng (seed={args.seed}).")

    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    if df_train.empty or df_val.empty or df_test.empty:
        raise ValueError(
            f"Các tập split không được rỗng: train={len(df_train)}, val={len(df_val)}, test={len(df_test)}"
        )

    print(
        f"[Fine-tune] Model={args.model_name} | lang={args.language} | "
        f"train={len(df_train)}, val={len(df_val)}, test={len(df_test)} | "
        f"strategy={args.long_code_strategy} | seed={args.seed}"
    )

    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name,
        num_labels=2,
    )
    effective_max_length = resolve_effective_max_length(model.config, args.max_length)

    train_ids, train_masks, train_tok_stats = tokenize_codes_with_strategy(
        df_train["code"].tolist(),
        tokenizer,
        max_length=effective_max_length,
        long_code_strategy=args.long_code_strategy,
    )
    val_ids, val_masks, val_tok_stats = tokenize_codes_with_strategy(
        df_val["code"].tolist(),
        tokenizer,
        max_length=effective_max_length,
        long_code_strategy=args.long_code_strategy,
    )

    total_funcs = train_tok_stats["total_functions"] + val_tok_stats["total_functions"]
    total_over = (
        train_tok_stats["num_exceeding_max_length"] + val_tok_stats["num_exceeding_max_length"]
    )
    pct_over = round(100.0 * total_over / total_funcs, 2) if total_funcs > 0 else 0.0
    print(
        f"[Thống kê độ dài token] Vượt {effective_max_length} token: "
        f"train={train_tok_stats['num_exceeding_max_length']}/{train_tok_stats['total_functions']} "
        f"({train_tok_stats['pct_exceeding_max_length']}%), "
        f"val={val_tok_stats['num_exceeding_max_length']}/{val_tok_stats['total_functions']} "
        f"({val_tok_stats['pct_exceeding_max_length']}%), "
        f"tổng={total_over}/{total_funcs} ({pct_over}%)"
    )

    train_dataset = CodeClassificationDataset(
        train_ids, train_masks, df_train["label"].tolist()
    )
    val_dataset = CodeClassificationDataset(
        val_ids, val_masks, df_val["label"].tolist()
    )

    class_weights_list = compute_balanced_class_weights(df_train["label"].to_numpy(dtype=int))
    class_weights_tensor = torch.tensor(class_weights_list, dtype=torch.float32)
    print(f"[Class Weights từ tập train] label=0: {class_weights_list[0]:.4f}, label=1: {class_weights_list[1]:.4f}")

    os.makedirs(args.output_dir, exist_ok=True)

    # Tương thích các phiên bản transformers (eval_strategy từ >=4.41; warmup_ratio bỏ từ >=5.0)
    ta_params = inspect.signature(TrainingArguments.__init__).parameters
    eval_key = "eval_strategy" if "eval_strategy" in ta_params else "evaluation_strategy"
    warmup_key = "warmup_ratio" if "warmup_ratio" in ta_params else "warmup_steps"

    training_kwargs: Dict[str, Any] = {
        "output_dir": args.output_dir,
        eval_key: "epoch",
        "save_strategy": "epoch",
        "load_best_model_at_end": True,
        "metric_for_best_model": "f1",
        "greater_is_better": True,
        "learning_rate": args.lr,
        "per_device_train_batch_size": args.batch_size,
        "per_device_eval_batch_size": max(args.batch_size * 2, 16),
        "gradient_accumulation_steps": args.grad_accum,
        "num_train_epochs": args.epochs,
        "weight_decay": 0.01,
        warmup_key: 0.1,
        "fp16": torch.cuda.is_available(),
        "save_total_limit": 2,
        "seed": args.seed,
        "data_seed": args.seed,
        "logging_steps": 10,
        "report_to": "none",
    }
    training_args = TrainingArguments(**training_kwargs)

    data_collator = DataCollatorWithPadding(tokenizer=tokenizer)

    trainer_kwargs: Dict[str, Any] = {
        "model": model,
        "args": training_args,
        "train_dataset": train_dataset,
        "eval_dataset": val_dataset,
        "data_collator": data_collator,
        "compute_metrics": compute_epoch_metrics,
        "callbacks": [EarlyStoppingCallback(early_stopping_patience=2)],
        "class_weights": class_weights_tensor,
    }
    # Truyền processing_class (transformers>=4.46) hoặc tokenizer (phiên bản cũ hơn)
    trainer_sig = inspect.signature(Trainer.__init__).parameters
    if "processing_class" in trainer_sig:
        trainer_kwargs["processing_class"] = tokenizer
    else:
        trainer_kwargs["tokenizer"] = tokenizer

    trainer = WeightedTrainer(**trainer_kwargs)
    trainer.train()

    best_model_dir = Path(args.output_dir) / "best_model"
    os.makedirs(best_model_dir, exist_ok=True)
    trainer.save_model(str(best_model_dir))
    tokenizer.save_pretrained(str(best_model_dir))
    print(f"\nĐã lưu checkpoint tốt nhất và tokenizer tại: {best_model_dir}")

    # Chọn ngưỡng tối ưu CHỈ trên tập val (ưu tiên Recall), rồi đánh giá tập test
    val_probs = predict_probs_transformer(
        trainer.model,
        tokenizer,
        df_val["code"].tolist(),
        max_length=args.max_length,
        long_code_strategy=args.long_code_strategy,
        batch_size=max(args.batch_size * 2, 16),
    )
    thr_info = find_best_threshold(
        df_val["label"].to_numpy(dtype=int),
        val_probs,
        min_recall=args.min_recall,
    )
    best_thr = thr_info["threshold"]
    val_report = evaluate_by_language(df_val, val_probs, threshold=best_thr)

    test_probs = predict_probs_transformer(
        trainer.model,
        tokenizer,
        df_test["code"].tolist(),
        max_length=args.max_length,
        long_code_strategy=args.long_code_strategy,
        batch_size=max(args.batch_size * 2, 16),
    )
    test_report = evaluate_by_language(df_test, test_probs, threshold=best_thr)

    print_metrics_summary("FINE-TUNE — KẾT QUẢ TRÊN VAL (ĐÃ CHỌN NGƯỠNG)", val_report)
    print_metrics_summary("FINE-TUNE — KẾT QUẢ CHÍNH THỨC TRÊN TEST", test_report)

    summary = {
        "model_name": args.model_name,
        "best_model_dir": str(best_model_dir),
        "data_path": args.data_path,
        "language_filter": args.language,
        "config": {
            "max_length": args.max_length,
            "long_code_strategy": args.long_code_strategy,
            "batch_size": args.batch_size,
            "grad_accum": args.grad_accum,
            "lr": args.lr,
            "epochs": args.epochs,
            "seed": args.seed,
            "max_samples": args.max_samples,
            "fp16": torch.cuda.is_available(),
            "class_weights": {"0": round(class_weights_list[0], 4), "1": round(class_weights_list[1], 4)},
        },
        "tokenization_stats": {
            "train": train_tok_stats,
            "val": val_tok_stats,
        },
        "threshold_selection": thr_info,
        "val_metrics": val_report,
        "test_metrics": test_report,
    }

    summary_path = Path(args.output_dir) / "metrics_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"Đã lưu tổng kết huấn luyện tại: {summary_path}")


if __name__ == "__main__":
    main()
