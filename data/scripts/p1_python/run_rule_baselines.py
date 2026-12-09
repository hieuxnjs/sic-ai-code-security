#!/usr/bin/env python3
"""Thí nghiệm E1: Baseline quét luật (Bandit + Semgrep) trên hàm Python.

Cách làm:
- Mỗi hàm trong `python.parquet` (split val/test) được ghi ra một file `.py` tạm,
  rồi chạy Bandit / Semgrep trên cả thư mục bằng MỘT lệnh (nhanh, không thực thi code).
- Một hàm được coi là "có lỗi" nếu công cụ báo >= 1 cảnh báo ở mức độ nghiêm trọng đã chọn.
- Mức nghiêm trọng quy về thang 0..3 (0 = không cảnh báo;
  Bandit: LOW/MEDIUM/HIGH = 1/2/3; Semgrep: INFO/WARNING/ERROR = 1/2/3).
  Báo cáo 3 ngưỡng: >=1 (mọi cảnh báo), >=2, =3.
- Công cụ luật không có tham số cần huấn luyện/chọn ngưỡng nên không chạm vào train;
  val chỉ để tham khảo, test để so với E2 và mô hình fine-tune.

Chạy (Windows, chỉ Bandit):
    python data\\scripts\\p1_python\\run_rule_baselines.py ^
        --data_path data\\processed\\python.parquet --tools bandit

Chạy Semgrep trong WSL hoặc Kaggle (Semgrep không ổn định trên Windows native):
    python data/scripts/p1_python/run_rule_baselines.py \\
        --data_path data/processed/python.parquet --tools semgrep

Mỗi lần chạy lưu `levels_<tool>.csv`; khi cả hai file có mặt trong `--output_dir`
script tự thêm dòng gộp `bandit_or_semgrep` vào báo cáo.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import random
import re
import shutil
import subprocess
import sys
import textwrap
import time
import warnings
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

SEED = 42
REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "ml"))
from evaluate import compute_metrics_report, load_and_filter_dataset  # noqa: E402

BANDIT_LEVEL = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
SEMGREP_LEVEL = {"INFO": 1, "WARNING": 2, "ERROR": 3}
LEVEL_LABEL = {1: ">=1 (moi canh bao)", 2: ">=2 (MEDIUM/WARNING tro len)", 3: "=3 (HIGH/ERROR)"}
FILE_RE = re.compile(r"f(\d+)\.py$")
CWE_RE = re.compile(r"CWE-\d+", re.IGNORECASE)


# --------------------------------------------------------------------------- #
# Chuẩn bị file tạm
# --------------------------------------------------------------------------- #
def prepare_files(codes: List[str], work_dir: Path) -> List[bool]:
    """Ghi mỗi hàm ra `f{i}.py`; trả về danh sách cờ 'parse được bằng Python 3'."""
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    parse_ok: List[bool] = []
    for i, code in enumerate(codes):
        # Hàm là method trong class thường bị thụt lề -> dedent để Bandit/Semgrep parse được
        src = textwrap.dedent(code).rstrip() + "\n"
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # bỏ SyntaxWarning (escape sequence) của code cũ
                ast.parse(src)
            ok = True
        except (SyntaxError, ValueError, MemoryError, RecursionError):
            ok = False
        with open(work_dir / f"f{i}.py", "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        parse_ok.append(ok)
    return parse_ok


def _index_from_path(path: str) -> Optional[int]:
    m = FILE_RE.search(str(path).replace("\\", "/").split("/")[-1])
    return int(m.group(1)) if m else None


def _empty_findings(n: int) -> List[Dict[str, object]]:
    return [{"level": 0, "n_findings": 0, "cwe": set()} for _ in range(n)]


# --------------------------------------------------------------------------- #
# Bandit
# --------------------------------------------------------------------------- #
def run_bandit(work_dir: Path, n: int, skip: str) -> List[Dict[str, object]]:
    cmd = [sys.executable, "-m", "bandit", "-r", str(work_dir), "-f", "json", "-q"]
    if skip:
        cmd += ["-s", skip]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    # Bandit trả 0 khi không có cảnh báo, 1 khi có cảnh báo
    if proc.returncode not in (0, 1) or not proc.stdout.strip():
        raise RuntimeError(
            f"Bandit lỗi (exit={proc.returncode}). Đã cài chưa? `pip install bandit`\n"
            f"stderr: {proc.stderr[-800:]}"
        )
    data = json.loads(proc.stdout)

    findings = _empty_findings(n)
    for r in data.get("results", []):
        idx = _index_from_path(r.get("filename", ""))
        if idx is None or idx >= n:
            continue
        lvl = BANDIT_LEVEL.get(str(r.get("issue_severity", "")).upper(), 1)
        f = findings[idx]
        f["level"] = max(int(f["level"]), lvl)
        f["n_findings"] = int(f["n_findings"]) + 1
        cwe_id = (r.get("issue_cwe") or {}).get("id")
        if cwe_id:
            f["cwe"].add(f"CWE-{cwe_id}")  # type: ignore[union-attr]
    return findings


# --------------------------------------------------------------------------- #
# Semgrep
# --------------------------------------------------------------------------- #
def run_semgrep(work_dir: Path, n: int, config: str) -> List[Dict[str, object]]:
    exe = shutil.which("semgrep")
    if exe is None:
        raise RuntimeError(
            "Không tìm thấy lệnh `semgrep`. Cài bằng `pip install semgrep` và chạy trong "
            "WSL hoặc Kaggle (Semgrep không ổn định trên Windows native)."
        )
    cmd = [exe, "scan", "--json", "--metrics", "off", "--quiet", "--disable-version-check"]
    for cfg in [c.strip() for c in config.split(",") if c.strip()]:
        cmd += ["--config", cfg]
    cmd.append(str(work_dir))

    env = dict(os.environ, PYTHONUTF8="1")
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode not in (0, 1) or not proc.stdout.strip():
        raise RuntimeError(
            f"Semgrep lỗi (exit={proc.returncode}). Nếu dùng p/python cần có Internet.\n"
            f"stderr: {proc.stderr[-800:]}\nstdout: {proc.stdout[-400:]}"
        )
    data = json.loads(proc.stdout)

    findings = _empty_findings(n)
    for r in data.get("results", []):
        idx = _index_from_path(r.get("path", ""))
        if idx is None or idx >= n:
            continue
        extra = r.get("extra", {}) or {}
        lvl = SEMGREP_LEVEL.get(str(extra.get("severity", "")).upper(), 1)
        f = findings[idx]
        f["level"] = max(int(f["level"]), lvl)
        f["n_findings"] = int(f["n_findings"]) + 1
        cwe_meta = (extra.get("metadata") or {}).get("cwe", [])
        if isinstance(cwe_meta, str):
            cwe_meta = [cwe_meta]
        for c in cwe_meta:
            for m in CWE_RE.findall(str(c)):
                f["cwe"].add(m.upper())  # type: ignore[union-attr]
    n_err = len(data.get("errors", []))
    if n_err:
        print(f"[Semgrep] {n_err} lỗi/cảnh báo parse (thường do code không phải Python 3) — bỏ qua.")
    return findings


# --------------------------------------------------------------------------- #
# Đánh giá
# --------------------------------------------------------------------------- #
def tool_version(tool: str) -> str:
    try:
        if tool == "bandit":
            return metadata.version("bandit")
        out = subprocess.run(
            [shutil.which("semgrep") or "semgrep", "--version", "--disable-version-check"],
            capture_output=True, text=True, errors="replace",
        )
        return out.stdout.strip().splitlines()[-1] if out.stdout.strip() else "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def metrics_for_levels(y: np.ndarray, levels: np.ndarray) -> Dict[str, object]:
    """3 ngưỡng 1/2/3. Điểm = level/3 để ROC-AUC/PR-AUC có nghĩa (thang rời rạc 0..3)."""
    scores = levels.astype(float) / 3.0
    return {
        f"level{lv}": compute_metrics_report(y, scores, threshold=(lv - 0.5) / 3.0)
        for lv in (1, 2, 3)
    }


def print_table(title: str, rows: Dict[str, Dict[str, object]]) -> None:
    print(f"\n=== {title} ===")
    print(f"{'Công cụ / ngưỡng':<48}{'P':>8}{'R':>8}{'F1':>8}{'ROC':>8}{'PR':>8}   CM(tn/fp/fn/tp)")
    for name, m in rows.items():
        cm = m["confusion_matrix"]  # type: ignore[index]
        roc = m["roc_auc"] if m["roc_auc"] is not None else float("nan")
        pr = m["pr_auc"] if m["pr_auc"] is not None else float("nan")
        print(
            f"{name:<48}{m['precision']:>8.4f}{m['recall']:>8.4f}{m['f1']:>8.4f}"
            f"{roc:>8.4f}{pr:>8.4f}   {cm['tn']}/{cm['fp']}/{cm['fn']}/{cm['tp']}"  # type: ignore[index]
        )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="E1: Baseline quét luật Bandit + Semgrep.")
    p.add_argument("--data_path", required=True, help="Đường dẫn python.parquet")
    p.add_argument("--language", default="python")
    p.add_argument("--tools", default="bandit,semgrep", help="bandit, semgrep hoặc bandit,semgrep")
    p.add_argument("--splits", default="val,test", help="Các split cần đánh giá (mặc định: val,test)")
    p.add_argument("--output_dir", default="outputs/rule_baselines")
    p.add_argument("--semgrep_config", default="p/python",
                   help="Ruleset Semgrep, phân tách bằng dấu phẩy; có thể là file .yaml cục bộ")
    p.add_argument("--bandit_skip", default="", help="Test ID Bandit bỏ qua, ví dụ B101 (mặc định: không bỏ)")
    p.add_argument("--keep_work", action="store_true", help="Giữ thư mục file tạm để gỡ lỗi")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(SEED)
    np.random.seed(SEED)

    tools = [t.strip().lower() for t in args.tools.split(",") if t.strip()]
    bad = [t for t in tools if t not in {"bandit", "semgrep"}]
    if bad:
        raise ValueError(f"Công cụ không hợp lệ: {bad}")
    splits = [s.strip().lower() for s in args.splits.split(",") if s.strip()]

    df = load_and_filter_dataset(args.data_path, language=args.language)
    df = df[df["split"].isin(splits)].reset_index(drop=True)
    if df["id"].astype(str).duplicated().any():
        raise ValueError("Cột `id` có giá trị trùng — vi phạm lược đồ chuẩn.")
    df["id"] = df["id"].astype(str)
    print(f"[E1] Dữ liệu ({args.language}): " + ", ".join(f"{s}={int((df['split'] == s).sum())}" for s in splits))

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir = out_dir / "_work"

    parse_ok = prepare_files(df["code"].tolist(), work_dir)
    n_bad = int(len(parse_ok) - sum(parse_ok))
    print(f"[E1] {n_bad}/{len(parse_ok)} hàm KHÔNG parse được bằng Python 3 (tính là không có cảnh báo).")

    runtime: Dict[str, float] = {}
    versions: Dict[str, str] = {}
    try:
        for tool in tools:
            t0 = time.time()
            print(f"[E1] Đang chạy {tool} trên {len(df)} file...")
            if tool == "bandit":
                findings = run_bandit(work_dir, len(df), args.bandit_skip)
            else:
                findings = run_semgrep(work_dir, len(df), args.semgrep_config)
            runtime[tool] = round(time.time() - t0, 1)
            versions[tool] = tool_version(tool)
            lv = pd.DataFrame({
                "id": df["id"],
                "split": df["split"],
                "level": [int(f["level"]) for f in findings],
                "n_findings": [int(f["n_findings"]) for f in findings],
                "cwe": [";".join(sorted(f["cwe"])) for f in findings],  # type: ignore[arg-type]
            })
            lv.to_csv(out_dir / f"levels_{tool}.csv", index=False, encoding="utf-8")
            print(f"[E1] {tool}: {runtime[tool]}s, {int((lv['level'] > 0).sum())} hàm có cảnh báo.")
    finally:
        if not args.keep_work and work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)

    # Gom kết quả của MỌI công cụ đã có file levels_*.csv (kể cả chạy ở lần trước/máy khác)
    level_by_tool: Dict[str, np.ndarray] = {}
    for tool in ("bandit", "semgrep"):
        path = out_dir / f"levels_{tool}.csv"
        if not path.exists():
            continue
        lv = pd.read_csv(path, dtype={"id": str})
        merged = df[["id"]].merge(lv[["id", "level"]], on="id", how="left")
        if merged["level"].isna().any():
            print(f"[Cảnh báo] levels_{tool}.csv không phủ hết dữ liệu hiện tại — bỏ qua {tool}.")
            continue
        level_by_tool[tool] = merged["level"].to_numpy(dtype=int)
    if len(level_by_tool) == 2:
        level_by_tool["bandit_or_semgrep"] = np.maximum(level_by_tool["bandit"], level_by_tool["semgrep"])

    report: Dict[str, object] = {
        "experiment": "E1_rule_baselines",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "data_path": args.data_path,
        "language_filter": args.language,
        "seed": SEED,
        "tool_versions": versions,
        "semgrep_config": args.semgrep_config,
        "bandit_skip": args.bandit_skip,
        "runtime_seconds": runtime,
        "unparseable_python3": {
            s: int(sum(1 for ok, sp in zip(parse_ok, df["split"]) if (not ok) and sp == s)) for s in splits
        },
        "note": "Thang diem roi rac level/3 nen ROC-AUC/PR-AUC chi mang tinh tham khao; so sanh chinh dung P/R/F1.",
        "results": {},
    }
    for split in splits:
        mask = (df["split"] == split).to_numpy()
        y = df.loc[mask, "label"].to_numpy(dtype=int)
        rows: Dict[str, Dict[str, object]] = {}
        split_res: Dict[str, object] = {}
        for tool, lv in level_by_tool.items():
            res = metrics_for_levels(y, lv[mask])
            split_res[tool] = res
            for k, m in res.items():
                rows[f"{tool} {LEVEL_LABEL[int(k[-1])]}"] = m  # type: ignore[assignment]
        report["results"][split] = split_res  # type: ignore[index]
        if rows:
            print_table(f"E1 QUÉT LUẬT — {split.upper()} (n={len(y)}, pos={int(y.sum())})", rows)

    out_file = out_dir / "rule_baselines_metrics.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nĐã lưu kết quả E1 tại: {out_file}")


if __name__ == "__main__":
    main()
