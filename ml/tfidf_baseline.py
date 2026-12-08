#!/usr/bin/env python3
"""Thí nghiệm E2: Baseline học máy cổ điển (TF-IDF + Random Forest).

Quy tắc chống Data Leakage:
- TfidfVectorizer chỉ gọi `.fit_transform()` trên tập `train`.
- Chọn ngưỡng phân loại ưu tiên Recall trên tập `val`.
- Đánh giá tập `test` sau khi đã chốt ngưỡng.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer

# Cho phép chạy từ thư mục gốc repo (`python ml/tfidf_baseline.py`) hoặc từ bên trong `ml/`
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import (  # noqa: E402
    evaluate_by_language,
    find_best_threshold,
    load_and_filter_dataset,
    print_metrics_summary,
)


def set_all_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)


def _extract_positive_probs(clf: RandomForestClassifier, X: object) -> np.ndarray:
    probs = clf.predict_proba(X)
    classes = list(clf.classes_)
    if 1 in classes:
        return probs[:, classes.index(1)]
    return np.zeros(probs.shape[0], dtype=float)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Baseline E2: TF-IDF (ngram 1-2) + Random Forest (balanced)."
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
        default="outputs/tfidf_baseline",
        help="Thư mục lưu file JSON kết quả đánh giá",
    )
    parser.add_argument(
        "--min_recall",
        type=float,
        default=0.75,
        help="Mục tiêu Recall tối thiểu khi chọn ngưỡng trên tập val (mặc định: 0.75)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed cố định (mặc định: 42)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_all_seeds(args.seed)

    df = load_and_filter_dataset(args.data_path, language=args.language)
    df_train = df[df["split"] == "train"].reset_index(drop=True)
    df_val = df[df["split"] == "val"].reset_index(drop=True)
    df_test = df[df["split"] == "test"].reset_index(drop=True)

    if df_train.empty or df_val.empty or df_test.empty:
        raise ValueError(
            f"Các tập split không được rỗng: train={len(df_train)}, val={len(df_val)}, test={len(df_test)}"
        )

    print(
        f"[E2 TF-IDF + RF] Dữ liệu ({args.language}): "
        f"train={len(df_train)}, val={len(df_val)}, test={len(df_test)} | seed={args.seed}"
    )

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=20000,
        sublinear_tf=True,
    )
    X_train = vectorizer.fit_transform(df_train["code"].tolist())
    X_val = vectorizer.transform(df_val["code"].tolist())
    X_test = vectorizer.transform(df_test["code"].tolist())

    y_train = df_train["label"].to_numpy(dtype=int)
    y_val = df_val["label"].to_numpy(dtype=int)

    clf = RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        random_state=args.seed,
        n_jobs=-1,
    )
    print("Đang huấn luyện RandomForestClassifier (n_estimators=200)...")
    clf.fit(X_train, y_train)

    val_probs = _extract_positive_probs(clf, X_val)
    test_probs = _extract_positive_probs(clf, X_test)

    thr_info = find_best_threshold(y_val, val_probs, min_recall=args.min_recall)
    best_thr = thr_info["threshold"]

    val_report = evaluate_by_language(df_val, val_probs, threshold=best_thr)
    test_report = evaluate_by_language(df_test, test_probs, threshold=best_thr)

    print_metrics_summary("E2 TF-IDF + RF — KẾT QUẢ TRÊN VAL", val_report)
    print_metrics_summary("E2 TF-IDF + RF — KẾT QUẢ TRÊN TEST", test_report)

    os.makedirs(args.output_dir, exist_ok=True)
    out_file = Path(args.output_dir) / "tfidf_baseline_metrics.json"
    summary = {
        "experiment": "E2_tfidf_random_forest",
        "data_path": args.data_path,
        "language_filter": args.language,
        "seed": args.seed,
        "vectorizer": {
            "ngram_range": [1, 2],
            "max_features": 20000,
            "sublinear_tf": True,
            "vocab_size": int(len(vectorizer.vocabulary_)),
        },
        "classifier": {
            "type": "RandomForestClassifier",
            "n_estimators": 200,
            "class_weight": "balanced",
        },
        "split_sizes": {
            "train": len(df_train),
            "val": len(df_val),
            "test": len(df_test),
        },
        "threshold_selection": thr_info,
        "val_metrics": val_report,
        "test_metrics": test_report,
    }
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\nĐã lưu kết quả baseline E2 tại: {out_file}")


if __name__ == "__main__":
    main()
