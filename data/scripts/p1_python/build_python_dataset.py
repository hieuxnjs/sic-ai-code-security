#!/usr/bin/env python3
"""Người 1 (Bằng) - Dựng data/processed/python.parquet từ file CVEfixes rút gọn.

Đầu vào : data/raw/cvefixes_python.parquet   (11 cột, do Người 4 xuất)
Đầu ra  : data/processed/python.parquet      (đúng 10 cột chuẩn, docs/04_chuan_output_du_lieu.md)

Thứ tự xử lý (chống data leakage):
  1. Làm sạch có ghi chép  ->  2. Khử trùng lặp SHA-256 (TRƯỚC khi chia split)
  3. Chia split theo project, giữ cặp before/after (cùng commit_hash) cùng một split
  4. Chuẩn hóa cột về đúng chuẩn, bỏ cột commit_hash  ->  5. Tự kiểm tra checklist mục 5

Chạy từ thư mục gốc repo:
  python data/scripts/p1_python/build_python_dataset.py
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import random
import re
import sys
import warnings
from pathlib import Path

import pandas as pd

SEED = 42
MIN_CHARS = 20       # hàm ngắn hơn ngưỡng này bị loại
MAX_CHARS = 20000    # hàm dài hơn ngưỡng này bị loại (file thô của Hiếu đã lọc sẵn mức này)
KEEP_COMMENTS = True  # giữ nguyên comment trong code (ghi vào báo cáo)
TARGET_RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}

RAW_COLUMNS = [
    "id", "language", "code", "label", "cwe", "cve_id",
    "project", "commit_date", "source", "split", "commit_hash",
]
FINAL_COLUMNS = [
    "id", "language", "code", "label", "cwe", "cve_id",
    "project", "commit_date", "source", "split",
]


# ----------------------------------------------------------------------------
# Hàm tiện ích
# ----------------------------------------------------------------------------
def normalize_code(code: object) -> str:
    """Chuẩn hóa ký tự xuống dòng về \\n và cắt khoảng trắng đầu/cuối."""
    if code is None or (isinstance(code, float) and pd.isna(code)):
        return ""
    text = str(code).replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def parses_as_python(code: str) -> bool:
    """Chỉ để thống kê: hàm có phân tích cú pháp được bằng Python 3 hay không."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ast.parse(code)
        return True
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def sha256_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_project(value: object) -> str:
    """'https://github.com/django/django.git' -> 'django/django' (bỏ cả github.com, gitlab.com...)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    text = re.sub(r"^[a-z][a-z0-9+.\-]*://[^/]+/", "", text, flags=re.IGNORECASE)
    text = text.strip("/")
    text = re.sub(r"\.git$", "", text)
    return text.strip("/")


def normalize_date(value: object) -> str:
    """Trả về 'YYYY-MM-DD' hoặc '' nếu không đọc được."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", text)
    if match:
        return match.group(1)
    parsed = pd.to_datetime(text, errors="coerce", utc=True)
    return "" if pd.isna(parsed) else parsed.strftime("%Y-%m-%d")


def normalize_cve(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    return "" if text.lower() in {"", "none", "nan", "null"} else text


def normalize_cwe(raw: object, label: int) -> str:
    """label 0 -> 'NONE'; label 1 -> 'CWE-<số>' nhỏ nhất tìm được, không có -> 'UNKNOWN'."""
    if label == 0:
        return "NONE"
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return "UNKNOWN"
    text = str(raw).strip()
    numbers = [int(n) for n in re.findall(r"CWE-(\d+)", text, flags=re.IGNORECASE)]
    if not numbers and re.fullmatch(r"\d+", text):
        numbers = [int(text)]
    return f"CWE-{min(numbers)}" if numbers else "UNKNOWN"


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def assign_splits(df: pd.DataFrame, seed: int) -> tuple[pd.Series, dict[str, str]]:
    """Gom (project, commit_hash) thành nhóm rồi chia nhóm vào train/val/test.

    Mỗi project và mỗi commit chỉ thuộc đúng một nhóm => không project nào nằm ở
    2 split và cặp before/after của cùng commit luôn nằm cùng split.
    Trả về (nhóm của từng dòng, dict {group_id: split}).
    """
    uf = UnionFind()
    for project, commit in zip(df["project"], df["commit_hash"]):
        uf.union(f"p:{project}", f"c:{commit}")
    groups = df["project"].map(lambda p: uf.find(f"p:{p}"))
    sizes = groups.value_counts().to_dict()

    group_ids = sorted(sizes)
    random.Random(seed).shuffle(group_ids)
    group_ids.sort(key=lambda g: -sizes[g])  # sort ổn định: nhóm lớn trước, hòa thì giữ thứ tự ngẫu nhiên

    total = len(df)
    current = {name: 0 for name in TARGET_RATIOS}
    assignment: dict[str, str] = {}
    for gid in group_ids:
        # chọn split còn thiếu nhiều nhất so với mục tiêu
        best = max(
            TARGET_RATIOS,
            key=lambda name: (TARGET_RATIOS[name] * total - current[name]) / (TARGET_RATIOS[name] * total),
        )
        assignment[gid] = best
        current[best] += sizes[gid]
    return groups, assignment


# ----------------------------------------------------------------------------
# Quy trình chính
# ----------------------------------------------------------------------------
def build(raw_path: Path, out_path: Path, seed: int) -> tuple[pd.DataFrame, list[str], list[str]]:
    log: list[str] = []

    def note(msg: str) -> None:
        print(msg)
        log.append(msg)

    df = pd.read_parquet(raw_path)
    missing = [c for c in RAW_COLUMNS if c not in df.columns]
    if missing:
        raise SystemExit(f"File thô thiếu cột: {missing}. Cột hiện có: {list(df.columns)}")
    note(f"- Đọc {raw_path}: {len(df)} dòng")

    # --- 1. Làm sạch -------------------------------------------------------
    df = df.copy()
    df["language"] = df["language"].astype(str).str.strip().str.lower()
    n = len(df)
    df = df[df["language"] == "python"].copy()
    note(f"- Giữ language == python: loại {n - len(df)} dòng, còn {len(df)}")

    n = len(df)
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype("int64")
    note(f"- Loại label không phải 0/1 hoặc rỗng: {n - len(df)} dòng, còn {len(df)}")

    df["code"] = df["code"].map(normalize_code)
    df["project"] = df["project"].map(normalize_project)
    df["commit_hash"] = df["commit_hash"].map(lambda v: "" if pd.isna(v) else str(v).strip())
    n = len(df)
    df = df[(df["project"] != "") & (df["commit_hash"] != "")].copy()
    note(f"- Loại dòng thiếu project hoặc commit_hash: {n - len(df)} dòng, còn {len(df)}")

    n = len(df)
    length = df["code"].str.len()
    df = df[(length >= MIN_CHARS) & (length <= MAX_CHARS)].copy()
    note(
        f"- Làm sạch độ dài (giữ {MIN_CHARS} <= số ký tự <= {MAX_CHARS}; "
        f"{'giữ' if KEEP_COMMENTS else 'bỏ'} comment): loại {n - len(df)} dòng, còn {len(df)}"
    )

    # --- 2. Khử trùng lặp (TRƯỚC khi chia split) ----------------------------
    df = df.sort_values("id", kind="stable").reset_index(drop=True)
    df["code_hash"] = df["code"].map(sha256_of)

    label_per_hash = df.groupby("code_hash")["label"].nunique()
    conflict_hashes = set(label_per_hash[label_per_hash > 1].index)
    n = len(df)
    df = df[~df["code_hash"].isin(conflict_hashes)].copy()
    note(
        f"- Loại mã trùng nhưng nhãn mâu thuẫn (vừa 0 vừa 1): {len(conflict_hashes)} mã băm, "
        f"{n - len(df)} dòng, còn {len(df)}"
    )

    n = len(df)
    df = df.drop_duplicates("code_hash", keep="first").reset_index(drop=True)
    note(f"- Khử trùng lặp SHA-256 của code: loại {n - len(df)} dòng, còn {len(df)}")

    bad_syntax = int((~df["code"].map(parses_as_python)).sum())
    note(
        f"- Thống kê (không loại bỏ): {bad_syntax} / {len(df)} hàm KHÔNG parse được bằng Python 3 "
        f"(code Python 2, đoạn dở dang hoặc không phải Python)"
    )

    # --- 3. Chia split theo project, giữ cặp commit cùng split ---------------
    groups, assignment = assign_splits(df, seed)
    df["split"] = groups.map(assignment)
    note(f"- Chia split theo project (seed={seed}, mục tiêu 70/15/15), cặp cùng commit_hash luôn cùng split")

    # --- 4. Chuẩn hóa cột về đúng chuẩn -------------------------------------
    df["cwe"] = [normalize_cwe(c, int(l)) for c, l in zip(df["cwe"], df["label"])]
    df["cve_id"] = df["cve_id"].map(normalize_cve)
    df["commit_date"] = df["commit_date"].map(normalize_date)
    df["language"] = "python"
    df["source"] = "cvefixes"
    df = df.sort_values("id", kind="stable").reset_index(drop=True)
    df["id"] = [f"python_cvefixes_{i:06d}" for i in range(len(df))]

    errors = self_check(df)
    note(f"- Tự kiểm tra checklist mục 5: {'ĐẠT' if not errors else 'CÓ LỖI'}")
    for e in errors:
        note(f"  ! {e}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df[FINAL_COLUMNS].to_parquet(out_path, index=False)
    note(f"- Đã ghi {out_path}: {len(df)} dòng, {len(FINAL_COLUMNS)} cột")
    return df, errors, log


def self_check(df: pd.DataFrame) -> list[str]:
    """Kiểm tra theo checklist mục 5 của docs/04_chuan_output_du_lieu.md."""
    errors: list[str] = []
    required = ["id", "language", "code", "label", "cwe", "project", "source", "split"]
    for col in required:
        if df[col].isna().any():
            errors.append(f"Cột {col} có giá trị null")
    if df["id"].duplicated().any():
        errors.append("id bị trùng")
    if not set(df["label"].unique()) <= {0, 1}:
        errors.append("label có giá trị ngoài {0,1}")
    if not set(df["split"].unique()) <= {"train", "val", "test"}:
        errors.append("split có giá trị ngoài {train,val,test}")
    if (df["code"].str.len() == 0).any():
        errors.append("có code rỗng")
    hash_splits = df.groupby("code_hash")["split"].nunique()
    if (hash_splits > 1).any():
        errors.append("có mã băm code xuất hiện ở nhiều split")
    project_splits = df.groupby("project")["split"].nunique()
    if (project_splits > 1).any():
        errors.append(f"có {(project_splits > 1).sum()} project nằm ở nhiều split")
    commit_splits = df.groupby("commit_hash")["split"].nunique()
    if (commit_splits > 1).any():
        errors.append(f"có {(commit_splits > 1).sum()} commit có cặp before/after nằm ở nhiều split")
    for name in ("train", "val", "test"):
        sub = df[df["split"] == name]
        if sub.empty:
            errors.append(f"split {name} rỗng")
        elif sub["label"].nunique() < 2:
            errors.append(f"split {name} chỉ có một lớp nhãn")
    return errors


def print_report_tables(df: pd.DataFrame, log: list[str], out_md: Path) -> None:
    lines: list[str] = ["## Nhật ký xử lý", *log, "", "## Bảng split x label", ""]
    lines.append("| Split | Nhãn 1 (Có lỗi) | Nhãn 0 (An toàn) | Tổng | Tỉ lệ nhãn 1 (%) | Số project |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for name in ("train", "val", "test"):
        sub = df[df["split"] == name]
        pos, neg = int((sub["label"] == 1).sum()), int((sub["label"] == 0).sum())
        lines.append(
            f"| {name} | {pos} | {neg} | {pos + neg} | {100 * pos / max(pos + neg, 1):.1f} | {sub['project'].nunique()} |"
        )
    pos, neg = int((df["label"] == 1).sum()), int((df["label"] == 0).sum())
    lines.append(f"| **Tổng** | {pos} | {neg} | {pos + neg} | {100 * pos / max(pos + neg, 1):.1f} | {df['project'].nunique()} |")

    lines += ["", "## Top 10 CWE ở nhãn 1", "", "| CWE | Số mẫu |", "|---|---:|"]
    top = df[df["label"] == 1]["cwe"].value_counts().head(10)
    for cwe, count in top.items():
        lines.append(f"| {cwe} | {count} |")

    text = "\n".join(lines)
    print("\n" + text)
    out_md.write_text(text + "\n", encoding="utf-8")
    print(f"\nĐã lưu bản nháp bảng cho báo cáo tại: {out_md}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Dựng python.parquet đúng chuẩn 10 cột.")
    parser.add_argument("--raw", default="data/raw/cvefixes_python.parquet")
    parser.add_argument("--out", default="data/processed/python.parquet")
    parser.add_argument("--log", default="data/processed/python_build_log.md")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    random.seed(args.seed)
    df, errors, log = build(Path(args.raw), Path(args.out), args.seed)
    print_report_tables(df, log, Path(args.log))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()