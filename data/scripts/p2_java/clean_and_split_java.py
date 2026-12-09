"""Làm sạch, khử trùng lặp và chia split theo project cho dữ liệu Java (CVEfixes).

Tuân thủ nghiêm ngặt GEMINI.md & docs/04_chuan_output_du_lieu.md:
- Cố định SEED = 42.
- Khử trùng lặp SHA-256 (và loại bỏ mẫu trùng mã băm nhưng mâu thuẫn nhãn 0/1) TRƯỚC khi chia split.
- Chia split theo project (70% train / 15% val / 15% test), giữ cặp before/after cùng commit_hash trong cùng 1 split.
- Giữ nguyên phân bố tự nhiên trên val và test.
- Xuất đúng 10 cột chuẩn ra data/processed/java.parquet.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
EXPECTED_COLUMNS = [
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

_CWE_PATTERN = re.compile(r"CWE-\d+", re.IGNORECASE)
_ISO_DATE_PATTERN = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def set_global_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)


def normalize_code(code: str) -> str:
    if not isinstance(code, str):
        return ""
    return code.replace("\r\n", "\n").replace("\r", "\n").strip()


def compute_sha256(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def normalize_cwe(raw_cwe: object, label: int) -> str:
    if int(label) == 0:
        return "NONE"
    if raw_cwe is None or (isinstance(raw_cwe, float) and np.isnan(raw_cwe)):
        return "UNKNOWN"
    match = _CWE_PATTERN.search(str(raw_cwe))
    if match:
        return match.group(0).upper()
    return "UNKNOWN"


def normalize_commit_date(raw_date: object) -> str:
    if raw_date is None or (isinstance(raw_date, float) and np.isnan(raw_date)):
        return ""
    text = str(raw_date).strip()
    match = _ISO_DATE_PATTERN.match(text)
    return match.group(1) if match else ""


def clean_and_deduplicate(
    df: pd.DataFrame,
    min_chars: int = 20,
    min_lines: int = 3,
) -> tuple[pd.DataFrame, dict]:
    """Làm sạch hàm quá ngắn/rỗng và khử trùng lặp SHA-256 trước khi chia split."""
    raw_count = len(df)
    work = df.copy()

    work["code"] = work["code"].map(normalize_code)
    char_lens = work["code"].str.len()
    line_counts = np.where(char_lens > 0, work["code"].str.count("\n") + 1, 0)

    keep_len_mask = (char_lens >= min_chars) & (line_counts >= min_lines)
    dropped_short = int((~keep_len_mask).sum())
    work = work[keep_len_mask].copy()

    work["_code_hash"] = work["code"].map(compute_sha256)

    # Phát hiện các hàm có code giống hệt nhau nhưng vừa gán nhãn 0 vừa gán nhãn 1
    label_nunique = work.groupby("_code_hash")["label"].nunique()
    conflicting_hashes = set(label_nunique[label_nunique > 1].index)
    conflict_mask = work["_code_hash"].isin(conflicting_hashes)
    dropped_conflicting = int(conflict_mask.sum())
    work = work[~conflict_mask].copy()

    # Khử trùng lặp cùng nhãn một cách tất định theo id
    work = work.sort_values(by=["id"], kind="mergesort")
    before_dedup = len(work)
    work = work.drop_duplicates(subset=["_code_hash"], keep="first").copy()
    dropped_same_label_dups = int(before_dedup - len(work))

    work = work.drop(columns=["_code_hash"]).reset_index(drop=True)
    stats = {
        "raw_count": raw_count,
        "min_chars": min_chars,
        "min_lines": min_lines,
        "keep_comments": True,
        "dropped_short": dropped_short,
        "conflicting_unique_hashes": len(conflicting_hashes),
        "dropped_conflicting_labels": dropped_conflicting,
        "dropped_same_label_dups": dropped_same_label_dups,
        "clean_count": len(work),
    }
    return work, stats


def split_by_project(
    df: pd.DataFrame,
    seed: int = SEED,
    ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
) -> pd.DataFrame:
    """Chia train/val/test theo project (đảm bảo cùng project & cùng commit_hash không tách split)."""
    set_global_seed(seed)
    rng = np.random.RandomState(seed)

    work = df.copy()
    work["project"] = work["project"].fillna("unknown_project").astype(str).str.strip()

    # Thống kê số mẫu & số mẫu lỗi theo từng project
    proj_stats = (
        work.groupby("project", as_index=False)
        .agg(total=("label", "count"), pos=("label", "sum"))
    )
    # Xáo trộn nhẹ tất định với seed=42 để phá hòa giữa các project cùng kích thước,
    # sau đó sắp xếp giảm dần theo kích thước để phân bổ cân bằng các project lớn trước.
    proj_stats["_tie"] = rng.rand(len(proj_stats))
    proj_stats = proj_stats.sort_values(
        by=["total", "_tie", "project"], ascending=[False, True, True], kind="mergesort"
    ).reset_index(drop=True)

    split_names = ["train", "val", "test"]
    total_rows = float(len(work))
    total_pos = float(work["label"].sum())
    n_projs = len(proj_stats)
    target_rows = {s: max(1.0, total_rows * r) for s, r in zip(split_names, ratios)}
    target_pos = {s: max(1.0, total_pos * r) for s, r in zip(split_names, ratios)}
    target_projs = {s: max(1.0, float(n_projs) * r) for s, r in zip(split_names, ratios)}

    cur_rows = {s: 0.0 for s in split_names}
    cur_pos = {s: 0.0 for s in split_names}
    cur_projs = {s: 0 for s in split_names}
    proj_to_split: dict[str, str] = {}

    for idx, row in proj_stats.iterrows():
        remaining = n_projs - idx
        empty_splits = [s for s in split_names if cur_projs[s] == 0]
        g_rows = float(row["total"])
        g_pos = float(row["pos"])

        if len(empty_splits) >= remaining and empty_splits:
            candidates = empty_splits
        elif n_projs >= 10:
            # Không để 1 project khổng lồ chiếm quá 35% tập val hoặc test
            non_monopoly = [
                s
                for s in split_names
                if s == "train" or g_rows <= 0.35 * target_rows[s]
            ]
            candidates = non_monopoly if non_monopoly else split_names
        else:
            candidates = split_names

        best_split = candidates[0]
        best_cost = float("inf")

        for cand in candidates:
            cost = 0.0
            for s in split_names:
                r_after = cur_rows[s] + (g_rows if s == cand else 0.0)
                p_after = cur_pos[s] + (g_pos if s == cand else 0.0)
                c_after = float(cur_projs[s] + (1 if s == cand else 0))
                cost += ((r_after - target_rows[s]) / target_rows[s]) ** 2
                cost += 0.5 * ((p_after - target_pos[s]) / target_pos[s]) ** 2
                cost += 0.12 * ((c_after - target_projs[s]) / target_projs[s]) ** 2
            if cost < best_cost:
                best_cost = cost
                best_split = cand

        proj_name = str(row["project"])
        proj_to_split[proj_name] = best_split
        cur_rows[best_split] += g_rows
        cur_pos[best_split] += g_pos
        cur_projs[best_split] += 1

    work["split"] = work["project"].map(proj_to_split)
    return work


def format_standard_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hóa đúng 10 cột bắt buộc và loại bỏ cột phụ commit_hash."""
    work = df.copy()
    split_order = {"train": 0, "val": 1, "test": 2}
    work["_split_ord"] = work["split"].map(split_order)
    work = work.sort_values(
        by=["_split_ord", "project", "id"], kind="mergesort"
    ).reset_index(drop=True)

    labels = work["label"].astype("int64")
    cwes = [normalize_cwe(c, lbl) for c, lbl in zip(work["cwe"], labels)]
    cve_ids = work["cve_id"].fillna("").astype(str).str.strip()
    commit_dates = [normalize_commit_date(d) for d in work["commit_date"]]

    out = pd.DataFrame(
        {
            "id": [f"java_cvefixes_{i:06d}" for i in range(1, len(work) + 1)],
            "language": "java",
            "code": work["code"].astype(str),
            "label": labels,
            "cwe": pd.Series(cwes, dtype="object").astype(str),
            "cve_id": cve_ids,
            "project": work["project"].astype(str).str.strip(),
            "commit_date": pd.Series(commit_dates, dtype="object").astype(str),
            "source": "cvefixes",
            "split": work["split"].astype(str),
        }
    )
    return out[EXPECTED_COLUMNS]


def validate_standard_df(df: pd.DataFrame) -> None:
    """Kiểm tra toàn bộ 7 tiêu chí bàn giao trong docs/04_chuan_output_du_lieu.md."""
    assert list(df.columns) == EXPECTED_COLUMNS, f"Sai cột: {list(df.columns)}"
    assert df["label"].dtype == "int64", f"label phải là int64, hiện là {df['label'].dtype}"

    mandatory_non_empty = ["id", "language", "code", "cwe", "project", "source", "split"]
    for col in EXPECTED_COLUMNS:
        assert not df[col].isna().any(), f"Cột {col} chứa giá trị null/NaN"
    for col in mandatory_non_empty:
        assert not (df[col].astype(str).str.strip() == "").any(), f"Cột {col} chứa chuỗi rỗng"

    assert df["id"].is_unique, "Cột id bị trùng lặp"
    assert set(df["language"].unique()) == {"java"}, f"Ngôn ngữ lạ: {df['language'].unique()}"
    assert set(df["label"].unique()).issubset({0, 1}), f"Nhãn lạ: {df['label'].unique()}"
    assert set(df["split"].unique()) == {"train", "val", "test"}, f"Split lạ: {df['split'].unique()}"
    assert set(df[df["label"] == 0]["cwe"].unique()) == {"NONE"}, "Mẫu label=0 phải có cwe='NONE'"

    # Không trùng mã băm code trên toàn bộ dataset và giữa các split
    hashes = df["code"].map(compute_sha256)
    assert hashes.is_unique, "Phát hiện trùng mã băm SHA-256 của code!"

    # Không rò rỉ project giữa train / val / test
    train_p = set(df[df["split"] == "train"]["project"])
    val_p = set(df[df["split"] == "val"]["project"])
    test_p = set(df[df["split"] == "test"]["project"])
    assert train_p.isdisjoint(val_p), "Rò rỉ project giữa train và val"
    assert train_p.isdisjoint(test_p), "Rò rỉ project giữa train và test"
    assert val_p.isdisjoint(test_p), "Rò rỉ project giữa val và test"


def run_pipeline(
    input_path: Path,
    output_path: Path,
    stats_output_path: Path | None = None,
    min_chars: int = 20,
    min_lines: int = 3,
) -> tuple[pd.DataFrame, dict]:
    set_global_seed(SEED)
    df_raw = pd.read_parquet(input_path)
    df_clean, clean_stats = clean_and_deduplicate(
        df_raw, min_chars=min_chars, min_lines=min_lines
    )
    df_split = split_by_project(df_clean, seed=SEED, ratios=(0.70, 0.15, 0.15))

    # Kiểm tra cặp commit_hash trước khi bỏ cột commit_hash
    if "commit_hash" in df_split.columns:
        commit_splits = df_split.groupby("commit_hash")["split"].nunique()
        assert (commit_splits == 1).all(), "Có commit_hash bị tách sang nhiều split!"

    df_final = format_standard_schema(df_split)
    validate_standard_df(df_final)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_final.to_parquet(output_path, index=False)

    split_summary = {}
    for s in ["train", "val", "test"]:
        sub = df_final[df_final["split"] == s]
        pos = int((sub["label"] == 1).sum())
        neg = int((sub["label"] == 0).sum())
        tot = len(sub)
        split_summary[s] = {
            "label_1": pos,
            "label_0": neg,
            "total": tot,
            "pos_pct": round(100.0 * pos / tot, 2) if tot else 0.0,
            "projects": int(sub["project"].nunique()),
        }

    clean_stats["seed"] = SEED
    clean_stats["total_projects"] = int(df_final["project"].nunique())
    clean_stats["splits"] = split_summary

    if stats_output_path is not None:
        stats_output_path.parent.mkdir(parents=True, exist_ok=True)
        stats_output_path.write_text(
            json.dumps(clean_stats, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    return df_final, clean_stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Làm sạch và chia split dữ liệu Java CVEfixes.")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/cvefixes_java.parquet"),
        help="Đường dẫn file parquet thô",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/java.parquet"),
        help="Đường dẫn xuất file parquet 10 cột chuẩn",
    )
    parser.add_argument(
        "--stats-json",
        type=Path,
        default=Path("data/processed/java_cleaning_stats.json"),
        help="Đường dẫn lưu thống kê quá trình làm sạch (local, git-ignored)",
    )
    args = parser.parse_args()

    df_final, stats = run_pipeline(
        input_path=args.input,
        output_path=args.output,
        stats_output_path=args.stats_json,
    )
    print(f"Hoàn tất! Đã lưu {len(df_final)} dòng vào {args.output}")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
