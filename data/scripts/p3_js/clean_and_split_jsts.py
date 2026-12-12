"""Clean CVEfixes JavaScript/TypeScript samples and export the shared 10-column schema."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from transformers import AutoTokenizer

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
_DATE_PATTERN = re.compile(r"^(\d{4}-\d{2}-\d{2})")
_LANGUAGES = {"js": "javascript", "javascript": "javascript", "ts": "typescript", "typescript": "typescript"}


def normalize_code(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.replace("\r\n", "\n").replace("\r", "\n").strip()


def code_hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _normalize_cwe(value: object, label: int) -> str:
    if label == 0:
        return "NONE"
    text = str(value).strip() if value is not None else ""
    match = _CWE_PATTERN.search(text)
    if match:
        return match.group(0).upper()
    return f"CWE-{text}" if text.isdigit() else "UNKNOWN"


def _normalize_date(value: object) -> str:
    match = _DATE_PATTERN.match(str(value).strip()) if value is not None else None
    return match.group(1) if match else ""


def clean_and_deduplicate(
    frame: pd.DataFrame,
    min_chars: int = 20,
    max_chars: int = 20000,
    max_line_chars: int = 1000,
    max_average_line_chars: int = 300,
) -> tuple[pd.DataFrame, dict[str, int]]:
    required = {"language", "code", "label", "project"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc trong dữ liệu đầu vào: {missing}")

    work = frame.copy()
    work["code"] = work["code"].map(normalize_code)
    work["language"] = work["language"].astype(str).str.strip().str.lower().map(_LANGUAGES)
    work["label"] = pd.to_numeric(work["label"], errors="coerce")
    candidate_mask = (
        work["language"].isin({"javascript", "typescript"})
        & work["label"].isin({0, 1})
        & work["code"].str.len().between(min_chars, max_chars)
    )
    valid_count = int(candidate_mask.sum())
    work = work[candidate_mask].copy()
    work["label"] = work["label"].astype("int64")

    line_lengths = work["code"].map(lambda code: [len(line) for line in code.splitlines()] or [0])
    keep_readable = line_lengths.map(
        lambda lengths: max(lengths) <= max_line_chars
        and sum(lengths) / max(1, len(lengths)) <= max_average_line_chars
    )
    dropped_minified = int((~keep_readable).sum())
    work = work[keep_readable].copy()
    work["_hash"] = work["code"].map(code_hash)

    conflicting = set(work.groupby("_hash")["label"].nunique().loc[lambda values: values > 1].index)
    dropped_conflicting = int(work["_hash"].isin(conflicting).sum())
    work = work[~work["_hash"].isin(conflicting)].copy()
    if "id" not in work:
        work["id"] = work["_hash"]
    work = work.sort_values(["id", "_hash"], kind="mergesort")
    before_dedup = len(work)
    work = work.drop_duplicates("_hash", keep="first").drop(columns="_hash").reset_index(drop=True)

    return work, {
        "input_count": len(frame),
        "dropped_invalid_or_out_of_length": int(len(frame) - valid_count),
        "min_chars": min_chars,
        "max_chars": max_chars,
        "max_line_chars": max_line_chars,
        "max_average_line_chars": max_average_line_chars,
        "readable_count": int(valid_count - dropped_minified),
        "dropped_minified": dropped_minified,
        "dropped_conflicting_label_rows": dropped_conflicting,
        "dropped_duplicate_rows": int(before_dedup - len(work)),
        "clean_count": len(work),
    }


class _UnionFind:
    def __init__(self, size: int):
        self.parents = list(range(size))

    def find(self, item: int) -> int:
        while self.parents[item] != item:
            self.parents[item] = self.parents[self.parents[item]]
            item = self.parents[item]
        return item

    def union(self, left: int, right: int) -> None:
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            self.parents[right_root] = left_root


def split_by_project(
    frame: pd.DataFrame,
    seed: int = SEED,
    ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
) -> pd.DataFrame:
    """Split by project while keeping any shared commit_hash in the same partition."""
    if len(frame) < 3 or any(ratio <= 0 for ratio in ratios) or not np.isclose(sum(ratios), 1.0):
        raise ValueError("Cần ít nhất 3 mẫu và tỷ lệ split dương có tổng bằng 1.")
    if "project" not in frame or "label" not in frame:
        raise ValueError("Cần có cột project và label để chia split.")

    work = frame.reset_index(drop=True).copy()
    projects = work["project"].fillna("unknown_project").astype(str).str.strip()
    projects = projects.mask(projects.eq(""), "unknown_project")
    groups = _UnionFind(len(work))
    key_owner: dict[tuple[str, str], int] = {}
    for index, project in enumerate(projects):
        keys = [("project", project)]
        if "commit_hash" in work:
            commit_hash = str(work.at[index, "commit_hash"] or "").strip()
            if commit_hash and commit_hash.lower() != "nan":
                keys.append(("commit", commit_hash))
        for key in keys:
            owner = key_owner.setdefault(key, index)
            groups.union(index, owner)

    work["_group"] = [groups.find(index) for index in range(len(work))]
    stats = work.groupby("_group", as_index=False).agg(total=("label", "size"), positives=("label", "sum"))
    if len(stats) < 3:
        raise ValueError("Sau khi gom theo project/commit_hash cần tối thiểu 3 nhóm độc lập để tạo train/val/test.")

    rng = np.random.RandomState(seed)
    stats["_tie"] = rng.rand(len(stats))
    stats = stats.sort_values(
        ["total", "_tie", "_group"], ascending=[False, True, True], kind="mergesort"
    )
    names = ("train", "val", "test")
    targets = {name: max(1.0, len(work) * ratio) for name, ratio in zip(names, ratios)}
    positive_targets = {name: max(1.0, float(work["label"].sum()) * ratio) for name, ratio in zip(names, ratios)}
    row_counts = dict.fromkeys(names, 0.0)
    positive_counts = dict.fromkeys(names, 0.0)
    group_counts = dict.fromkeys(names, 0)
    assignment: dict[int, str] = {}

    for position, row in enumerate(stats.itertuples(index=False, name=None)):
        group_id, total, positives, _tie = row
        remaining = len(stats) - position
        empty = [name for name in names if group_counts[name] == 0]
        candidates = empty if len(empty) >= remaining else list(names)
        best_name, best_cost = candidates[0], float("inf")
        for candidate in candidates:
            cost = 0.0
            for name in names:
                add_rows = float(total) if name == candidate else 0.0
                add_pos = float(positives) if name == candidate else 0.0
                cost += ((row_counts[name] + add_rows - targets[name]) / targets[name]) ** 2
                cost += 0.5 * (
                    (positive_counts[name] + add_pos - positive_targets[name]) / positive_targets[name]
                ) ** 2
            if cost < best_cost:
                best_name, best_cost = candidate, cost
        assignment[int(group_id)] = best_name
        row_counts[best_name] += float(total)
        positive_counts[best_name] += float(positives)
        group_counts[best_name] += 1

    work["split"] = work["_group"].map(assignment)
    work = work.drop(columns="_group")
    if "commit_hash" in work:
        if (work.groupby("commit_hash")["split"].nunique() > 1).any():
            raise AssertionError("Có commit_hash bị chia sang nhiều split.")
    return work


def _token_statistics(frame: pd.DataFrame, tokenizer_name: str) -> dict[str, Any]:
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_name)
    counts = [len(tokenizer.encode(code, add_special_tokens=True, truncation=False)) for code in frame["code"]]
    data = frame[["language"]].copy()
    data["tokens"] = counts
    result: dict[str, Any] = {"tokenizer": tokenizer_name, "max_length": 512, "by_language": {}}
    for language, subset in data.groupby("language"):
        lengths = subset["tokens"]
        result["by_language"][language] = {
            "samples": int(len(subset)),
            "min_tokens": int(lengths.min()),
            "over_512": int((lengths > 512).sum()),
            "over_512_pct": round(float((lengths > 512).mean() * 100), 2),
            "median_tokens": int(lengths.median()),
            "p95_tokens": int(lengths.quantile(0.95)),
            "max_tokens": int(lengths.max()),
        }
    return result


def format_standard_schema(frame: pd.DataFrame) -> pd.DataFrame:
    work = frame.copy()
    work["project"] = work["project"].fillna("unknown_project").astype(str).str.strip()
    if "cwe" not in work:
        work["cwe"] = ""
    if "cve_id" not in work:
        work["cve_id"] = ""
    if "commit_date" not in work:
        work["commit_date"] = ""
    split_order = {"train": 0, "val": 1, "test": 2}
    work["_split_order"] = work["split"].map(split_order)
    work["_code_hash"] = work["code"].map(code_hash)
    work = work.sort_values(
        ["_split_order", "project", "language", "_code_hash"], kind="mergesort"
    ).reset_index(drop=True)
    labels = work["label"].astype("int64")
    counters = dict.fromkeys(("javascript", "typescript"), 0)
    ids = []
    for language in work["language"]:
        counters[language] += 1
        ids.append(f"{language}_cvefixes_{counters[language]:06d}")
    output = pd.DataFrame(
        {
            "id": ids,
            "language": work["language"].astype(str),
            "code": work["code"].astype(str),
            "label": labels,
            "cwe": [_normalize_cwe(value, label) for value, label in zip(work["cwe"], labels)],
            "cve_id": work["cve_id"].fillna("").astype(str).str.strip(),
            "project": work["project"].replace("", "unknown_project"),
            "commit_date": work["commit_date"].map(_normalize_date),
            "source": "cvefixes",
            "split": work["split"].astype(str),
        }
    )
    output = output[EXPECTED_COLUMNS]
    validate_standard_schema(output)
    return output


def validate_standard_schema(frame: pd.DataFrame) -> None:
    if list(frame.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Sai lược đồ 10 cột: {list(frame.columns)}")
    if frame.isna().any().any():
        raise ValueError("Dữ liệu đầu ra có giá trị null.")
    if frame["label"].dtype != "int64" or not set(frame["label"]).issubset({0, 1}):
        raise ValueError("label phải là int64 và chỉ nhận 0/1.")
    if set(frame["language"]) - {"javascript", "typescript"}:
        raise ValueError("Có giá trị language không thuộc JavaScript/TypeScript.")
    if set(frame["split"]) != {"train", "val", "test"}:
        raise ValueError("Cần có đủ train, val và test.")
    if frame["id"].duplicated().any() or frame["code"].map(code_hash).duplicated().any():
        raise ValueError("ID hoặc mã nguồn bị trùng sau chuẩn hóa.")
    if not (frame.loc[frame["label"] == 0, "cwe"] == "NONE").all():
        raise ValueError("Mẫu label=0 phải có cwe='NONE'.")
    projects = {
        split: set(frame.loc[frame["split"] == split, "project"])
        for split in ("train", "val", "test")
    }
    if (
        projects["train"] & projects["val"]
        or projects["train"] & projects["test"]
        or projects["val"] & projects["test"]
    ):
        raise ValueError("Phát hiện project bị chia qua nhiều split.")


def run_pipeline(
    input_path: Path,
    output_path: Path,
    stats_path: Path,
    tokenizer_name: str = "microsoft/unixcoder-base",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    random.seed(SEED)
    np.random.seed(SEED)
    raw = pd.read_parquet(input_path)
    clean, cleaning_stats = clean_and_deduplicate(raw)
    split = split_by_project(clean)
    final = format_standard_schema(split)
    token_stats = _token_statistics(final, tokenizer_name)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    final.to_parquet(output_path, index=False)
    stats: dict[str, Any] = {
        **cleaning_stats,
        "seed": SEED,
        "split_counts": final["split"].value_counts().to_dict(),
        "split_label_counts": {},
        "top_vulnerability_cwes": final.loc[final["label"] == 1, "cwe"].value_counts().head(10).to_dict(),
        "token_statistics": token_stats,
    }
    for (split_name, label), count in final.groupby(["split", "label"]).size().items():
        stats["split_label_counts"].setdefault(split_name, {})[str(label)] = int(count)
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    stats_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    return final, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Làm sạch và chia split dữ liệu CVEfixes JS/TS.")
    parser.add_argument("--input", type=Path, default=Path("data/raw/cvefixes_js_ts.parquet"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/jsts.parquet"))
    parser.add_argument("--stats-json", type=Path, default=Path("data/processed/jsts_cleaning_stats.json"))
    parser.add_argument("--tokenizer", default="microsoft/unixcoder-base")
    args = parser.parse_args()
    result, stats = run_pipeline(args.input, args.output, args.stats_json, args.tokenizer)
    print(f"Đã lưu {len(result)} mẫu JS/TS vào {args.output}")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    random.seed(SEED)
    np.random.seed(SEED)
    main()
