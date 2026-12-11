"""Làm sạch, khử trùng lặp và chia split theo project cho dữ liệu JavaScript/TypeScript (CVEfixes).

Dùng lại đúng quy trình đã duyệt của Java (data/scripts/p2_java/clean_and_split_java.py):
khử trùng lặp SHA-256 + loại nhãn mâu thuẫn TRƯỚC khi chia, chia theo project 70/15/15, giữ cặp
before/after (commit_hash) cùng split, SEED = 42, xuất đúng 10 cột chuẩn.

Bổ sung riêng cho JS/TS:
- Loại code minified/bundle (dòng trung bình quá dài hoặc quá nhiều dòng) — chiếm phần lớn dữ liệu JS thô.
- ``language`` giữ đúng "javascript" / "typescript" theo từng mẫu.
- Tùy chọn ``--max-train-rows``: lấy mẫu con tập TRAIN theo nhóm commit (không đụng val/test) để vừa
  thời gian GPU Kaggle. Val/test giữ nguyên phân bố tự nhiên.

Chạy (từ thư mục gốc repo):
    python data/scripts/p3_js/build_js_dataset.py --input data/raw/cvefixes_js_ts.parquet \
        --output data/processed/js_ts.parquet --max-train-rows 15000
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "p2_java"))
from clean_and_split_java import (  # noqa: E402
    EXPECTED_COLUMNS,
    SEED,
    clean_and_deduplicate,
    compute_sha256,
    normalize_code,
    normalize_commit_date,
    normalize_cwe,
    set_global_seed,
    split_by_project,
)

LANGS = {"javascript", "typescript"}


def normalize_language(raw: object) -> str:
    s = str(raw or "").strip().lower()
    return {"js": "javascript", "ts": "typescript"}.get(s, s)


def drop_minified(df: pd.DataFrame, max_avg_line_len: int, max_lines: int) -> tuple[pd.DataFrame, int]:
    code = df["code"].map(normalize_code)
    n_lines = code.str.count("\n") + 1
    avg_len = code.str.len() / n_lines
    keep = (avg_len <= max_avg_line_len) & (n_lines <= max_lines)
    return df[keep].copy(), int((~keep).sum())


def subsample_train(df: pd.DataFrame, max_rows: int, seed: int = SEED) -> tuple[pd.DataFrame, int]:
    """Giảm số mẫu train bằng cách bỏ nguyên nhóm commit (giữ cặp before/after đi cùng nhau)."""
    train = df[df["split"] == "train"]
    if max_rows <= 0 or len(train) <= max_rows:
        return df, 0
    key = train["commit_hash"] if "commit_hash" in train.columns else train["project"]
    groups = np.array(sorted(key.fillna("").astype(str).unique()), dtype=object)
    rng = np.random.RandomState(seed)
    rng.shuffle(groups)
    sizes = key.value_counts()
    chosen, total = set(), 0
    for g in groups:
        if total >= max_rows:
            break
        chosen.add(g)
        total += int(sizes[g])
    keep_mask = (df["split"] != "train") | key.reindex(df.index).fillna("").astype(str).isin(chosen)
    return df[keep_mask].copy(), int((~keep_mask).sum())


def format_standard_schema(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["_split_ord"] = work["split"].map({"train": 0, "val": 1, "test": 2})
    work = work.sort_values(by=["_split_ord", "project", "id"], kind="mergesort").reset_index(drop=True)
    labels = work["label"].astype("int64")
    return pd.DataFrame(
        {
            "id": [f"js_cvefixes_{i:06d}" for i in range(1, len(work) + 1)],
            "language": work["language"].map(normalize_language),
            "code": work["code"].astype(str),
            "label": labels,
            "cwe": [normalize_cwe(c, lbl) for c, lbl in zip(work["cwe"], labels)],
            "cve_id": work["cve_id"].fillna("").astype(str).str.strip(),
            "project": work["project"].astype(str).str.strip(),
            "commit_date": [normalize_commit_date(d) for d in work["commit_date"]],
            "source": "cvefixes",
            "split": work["split"].astype(str),
        }
    )[EXPECTED_COLUMNS]


def validate(df: pd.DataFrame) -> None:
    assert list(df.columns) == EXPECTED_COLUMNS
    assert df["label"].dtype == "int64"
    for col in EXPECTED_COLUMNS:
        assert not df[col].isna().any(), f"{col} có NaN"
    for col in ["id", "language", "code", "cwe", "project", "source", "split"]:
        assert not (df[col].astype(str).str.strip() == "").any(), f"{col} có chuỗi rỗng"
    assert df["id"].is_unique
    assert set(df["language"]).issubset(LANGS), set(df["language"])
    assert set(df["label"]).issubset({0, 1})
    assert set(df["split"]) == {"train", "val", "test"}, set(df["split"])
    assert set(df.loc[df["label"] == 0, "cwe"]) == {"NONE"}
    assert df["code"].map(compute_sha256).is_unique, "Trùng mã băm code"
    p = {s: set(df.loc[df["split"] == s, "project"]) for s in ("train", "val", "test")}
    assert p["train"].isdisjoint(p["val"]) and p["train"].isdisjoint(p["test"]) and p["val"].isdisjoint(p["test"]), \
        "Rò rỉ project giữa các split"


def run(args: argparse.Namespace) -> dict:
    set_global_seed(SEED)
    raw = pd.read_parquet(args.input)
    raw["language"] = raw["language"].map(normalize_language)
    raw = raw[raw["language"].isin(LANGS)].copy()
    stats: dict = {"seed": SEED, "raw_rows": len(raw)}

    raw, stats["dropped_minified"] = drop_minified(raw, args.max_avg_line_len, args.max_lines)
    clean, clean_stats = clean_and_deduplicate(raw, min_chars=20, min_lines=3)
    stats.update(clean_stats)

    split = split_by_project(clean, seed=SEED, ratios=(0.70, 0.15, 0.15))
    if "commit_hash" in split.columns:
        assert (split.groupby("commit_hash")["split"].nunique() == 1).all(), "commit_hash bị tách split"
    split, stats["dropped_train_subsample"] = subsample_train(split, args.max_train_rows)

    final = format_standard_schema(split)
    validate(final)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    final.to_parquet(args.output, index=False)

    stats["splits"] = {
        s: {
            "total": int((final["split"] == s).sum()),
            "label_1": int(((final["split"] == s) & (final["label"] == 1)).sum()),
            "projects": int(final.loc[final["split"] == s, "project"].nunique()),
            "typescript": int(((final["split"] == s) & (final["language"] == "typescript")).sum()),
        }
        for s in ("train", "val", "test")
    }
    if args.stats_json:
        args.stats_json.parent.mkdir(parents=True, exist_ok=True)
        args.stats_json.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    return stats


def main() -> None:
    p = argparse.ArgumentParser(description="Dữ liệu JS/TS CVEfixes -> 10 cột chuẩn")
    p.add_argument("--input", type=Path, default=Path("data/raw/cvefixes_js_ts.parquet"))
    p.add_argument("--output", type=Path, default=Path("data/processed/js_ts.parquet"))
    p.add_argument("--stats-json", type=Path, default=Path("data/processed/js_ts_cleaning_stats.json"))
    p.add_argument("--max-avg-line-len", type=int, default=200, help="Bỏ code có độ dài dòng trung bình lớn hơn (minified)")
    p.add_argument("--max-lines", type=int, default=400, help="Bỏ hàm dài hơn số dòng này")
    p.add_argument("--max-train-rows", type=int, default=0, help="0 = giữ toàn bộ train")
    stats = run(p.parse_args())
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
