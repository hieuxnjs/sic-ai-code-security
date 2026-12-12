#!/usr/bin/env python3
"""Thí nghiệm E1 cho JavaScript/TypeScript: baseline quét luật Semgrep + ESLint (eslint-plugin-security).

Cách làm (giống E1 Python để có bảng đối chiếu chung):
- Mỗi hàm val/test trong `js_ts.parquet` được ghi ra file tạm `f{i}.js` hoặc `f{i}.ts`.
- Hàm là method tách khỏi class thường không parse được đứng một mình; script thử bọc
  `class __SicWrap { ... }` cho các file ESLint báo lỗi parse rồi chạy lại.
- Một hàm "có lỗi" nếu công cụ báo >= 1 cảnh báo ở mức đã chọn.
  Semgrep: INFO/WARNING/ERROR = 1/2/3. ESLint: warn = 1, error = 2 (các luật lõi no-eval,
  no-implied-eval, no-new-func đặt mức error; luật của eslint-plugin-security ở mức warn).
- Công cụ luật không có tham số huấn luyện nên không dùng train; test chỉ đọc để so sánh.

Chạy trên Colab/Kaggle/WSL (Semgrep không ổn định trên Windows native; ESLint cần Node.js >= 18):
    pip install semgrep
    python data/scripts/p3_js/run_rule_baselines_js.py --data_path data/processed/js_ts.parquet

Script tự cài ESLint vào thư mục `<output_dir>/_eslint` bằng npm ở lần chạy đầu.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

SEED = 42
REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "ml"))
from evaluate import compute_metrics_report, load_and_filter_dataset  # noqa: E402

SEMGREP_LEVEL = {"INFO": 1, "WARNING": 2, "ERROR": 3}
FILE_RE = re.compile(r"f(\d+)\.(?:js|ts)$")
CWE_RE = re.compile(r"CWE-\d+", re.IGNORECASE)
EXT = {"javascript": "js", "typescript": "ts"}
# Hàm tách từ CVEfixes hay là method của class hoặc thuộc tính object (`name: function () {...}`),
# không parse được khi đứng một mình: thử lần lượt các cách bọc dưới đây.
WRAPPERS = [("class __SicWrap {\n", "\n}\n"), ("var __sicObj = {\n", "\n};\n")]

ESLINT_PACKAGES = ["eslint@9", "eslint-plugin-security@3", "@typescript-eslint/parser@8"]
ESLINT_CONFIG = """
import security from "eslint-plugin-security";
import tsParser from "@typescript-eslint/parser";

const rules = {
  ...security.configs.recommended.rules,
  "no-eval": "error",
  "no-implied-eval": "error",
  "no-new-func": "error",
};

export default [
  {
    files: ["**/*.js"],
    languageOptions: { ecmaVersion: "latest", sourceType: "script",
                       parserOptions: { ecmaFeatures: { jsx: true, globalReturn: true } } },
    plugins: { security },
    linterOptions: { reportUnusedDisableDirectives: "off", noInlineConfig: true },
    rules,
  },
  {
    files: ["**/*.ts"],
    languageOptions: { parser: tsParser },
    plugins: { security },
    linterOptions: { reportUnusedDisableDirectives: "off", noInlineConfig: true },
    rules,
  },
];
"""


def _index(path: str) -> Optional[int]:
    m = FILE_RE.search(str(path).replace("\\", "/").split("/")[-1])
    return int(m.group(1)) if m else None


def _empty(n: int) -> List[Dict[str, object]]:
    return [{"level": 0, "n_findings": 0, "cwe": set()} for _ in range(n)]


def write_files(df: pd.DataFrame, work_dir: Path) -> List[Path]:
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True)
    paths = []
    for i, (code, lang) in enumerate(zip(df["code"], df["language"])):
        p = work_dir / f"f{i}.{EXT.get(lang, 'js')}"
        p.write_text(code.rstrip() + "\n", encoding="utf-8", newline="\n")
        paths.append(p)
    return paths


# --------------------------------------------------------------------------- #
# ESLint
# --------------------------------------------------------------------------- #
def ensure_eslint(tool_dir: Path) -> Path:
    npm = shutil.which("npm")
    if npm is None:
        raise RuntimeError("Không tìm thấy npm. Cài Node.js >= 18 (Colab/Kaggle đã có sẵn).")
    eslint_bin = tool_dir / "node_modules" / ".bin" / "eslint"
    if not eslint_bin.exists():
        tool_dir.mkdir(parents=True, exist_ok=True)
        (tool_dir / "package.json").write_text('{"name":"sic-e1-js","private":true,"type":"module"}', encoding="utf-8")
        print(f"[E1-JS] Cài {' '.join(ESLINT_PACKAGES)} ...")
        subprocess.run([npm, "install", "--no-audit", "--no-fund", "--silent", *ESLINT_PACKAGES],
                       cwd=tool_dir, check=True)
    (tool_dir / "eslint.config.mjs").write_text(ESLINT_CONFIG, encoding="utf-8")
    return eslint_bin


def _eslint_json(eslint_bin: Path, tool_dir: Path, targets: List[Path]) -> list:
    results: list = []
    for start in range(0, len(targets), 400):  # tránh dòng lệnh quá dài
        chunk = [str(p) for p in targets[start:start + 400]]
        cmd = [str(eslint_bin), "--config", str(tool_dir / "eslint.config.mjs"), "--format", "json",
               "--no-warn-ignored", *chunk]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tool_dir)
        if proc.returncode not in (0, 1) or not proc.stdout.strip():
            raise RuntimeError(f"ESLint lỗi (exit={proc.returncode}): {proc.stderr[-800:]}")
        results.extend(json.loads(proc.stdout))
    return results


def run_eslint(paths: List[Path], tool_dir: Path) -> tuple[List[Dict[str, object]], Dict[str, int]]:
    eslint_bin = ensure_eslint(tool_dir)
    n = len(paths)

    def fatal_set(results: list) -> set:
        return {_index(r["filePath"]) for r in results
                if any(m.get("fatal") for m in r.get("messages", []))} - {None}

    results = _eslint_json(eslint_bin, tool_dir, paths)
    by_idx = {_index(r["filePath"]): r for r in results}
    fatal = fatal_set(results)
    originals = {i: paths[i].read_text(encoding="utf-8") for i in fatal}
    wrapped = 0
    for head, tail in WRAPPERS:
        if not fatal:
            break
        for i in fatal:
            paths[i].write_text(head + originals[i] + tail, encoding="utf-8", newline="\n")
        retry = _eslint_json(eslint_bin, tool_dir, [paths[i] for i in sorted(fatal)])
        still = fatal_set(retry)
        wrapped += len(fatal - still)
        by_idx.update({_index(r["filePath"]): r for r in retry if _index(r["filePath"]) not in still})
        fatal = still
    for i in fatal:  # vẫn lỗi: trả bản gốc để Semgrep quét như cũ
        paths[i].write_text(originals[i], encoding="utf-8", newline="\n")
    results = list(by_idx.values())

    findings = _empty(n)
    for r in results:
        i = _index(r.get("filePath", ""))
        if i is None or i >= n or i in fatal:
            continue
        for m in r.get("messages", []):
            if m.get("fatal") or not m.get("ruleId"):
                continue
            f = findings[i]
            f["level"] = max(int(f["level"]), 2 if m.get("severity") == 2 else 1)
            f["n_findings"] = int(f["n_findings"]) + 1
    stats = {"parse_error_after_wrap": len(fatal), "parsed_only_when_wrapped": wrapped}
    return findings, stats


# --------------------------------------------------------------------------- #
# Semgrep
# --------------------------------------------------------------------------- #
def run_semgrep(work_dir: Path, n: int, config: str) -> List[Dict[str, object]]:
    exe = shutil.which("semgrep")
    if exe is None:
        raise RuntimeError("Không tìm thấy `semgrep`. Cài bằng `pip install semgrep` (chạy trên Linux/WSL/Colab).")
    cmd = [exe, "scan", "--json", "--metrics", "off", "--quiet", "--disable-version-check"]
    for cfg in [c.strip() for c in config.split(",") if c.strip()]:
        cmd += ["--config", cfg]
    cmd.append(str(work_dir))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env=dict(os.environ, PYTHONUTF8="1"))
    if proc.returncode not in (0, 1) or not proc.stdout.strip():
        raise RuntimeError(f"Semgrep lỗi (exit={proc.returncode}). p/javascript cần Internet.\n{proc.stderr[-800:]}")
    data = json.loads(proc.stdout)
    findings = _empty(n)
    for r in data.get("results", []):
        i = _index(r.get("path", ""))
        if i is None or i >= n:
            continue
        extra = r.get("extra", {}) or {}
        f = findings[i]
        f["level"] = max(int(f["level"]), SEMGREP_LEVEL.get(str(extra.get("severity", "")).upper(), 1))
        f["n_findings"] = int(f["n_findings"]) + 1
        cwe = (extra.get("metadata") or {}).get("cwe", [])
        for c in [cwe] if isinstance(cwe, str) else cwe:
            for m in CWE_RE.findall(str(c)):
                f["cwe"].add(m.upper())  # type: ignore[union-attr]
    n_err = len(data.get("errors", []))
    if n_err:
        print(f"[Semgrep] {n_err} lỗi parse/cảnh báo — bỏ qua.")
    return findings


# --------------------------------------------------------------------------- #
# Đánh giá
# --------------------------------------------------------------------------- #
LEVEL_LABEL = {1: ">=1 (mọi cảnh báo)", 2: ">=2", 3: "=3 (ERROR)"}


def metrics_for_levels(y: np.ndarray, levels: np.ndarray, max_level: int) -> Dict[str, object]:
    scores = levels.astype(float) / 3.0
    return {f"level{lv}": compute_metrics_report(y, scores, threshold=(lv - 0.5) / 3.0)
            for lv in range(1, max_level + 1)}


def print_table(title: str, rows: Dict[str, Dict[str, object]]) -> None:
    print(f"\n=== {title} ===")
    print(f"{'Công cụ / ngưỡng':<40}{'P':>8}{'R':>8}{'F1':>8}   tn/fp/fn/tp")
    for name, m in rows.items():
        cm = m["confusion_matrix"]  # type: ignore[index]
        print(f"{name:<40}{m['precision']:>8.4f}{m['recall']:>8.4f}{m['f1']:>8.4f}   "
              f"{cm['tn']}/{cm['fp']}/{cm['fn']}/{cm['tp']}")  # type: ignore[index]


def main() -> None:
    p = argparse.ArgumentParser(description="E1 JS/TS: Semgrep + ESLint security.")
    p.add_argument("--data_path", required=True, help="Đường dẫn js_ts.parquet")
    p.add_argument("--tools", default="semgrep,eslint")
    p.add_argument("--splits", default="val,test")
    p.add_argument("--output_dir", default="outputs/rule_baselines_js")
    p.add_argument("--semgrep_config", default="p/javascript,p/typescript",
                   help="Bộ luật Semgrep; offline thì dùng ai-service/rules")
    p.add_argument("--keep_work", action="store_true")
    args = p.parse_args()
    np.random.seed(SEED)

    tools = [t.strip().lower() for t in args.tools.split(",") if t.strip()]
    splits = [s.strip().lower() for s in args.splits.split(",") if s.strip()]
    df = load_and_filter_dataset(args.data_path, language="js_ts")
    df = df[df["split"].isin(splits)].reset_index(drop=True)
    print("[E1-JS] Dữ liệu: " + ", ".join(
        f"{s}={int((df['split'] == s).sum())} (pos {int(df.loc[df['split'] == s, 'label'].sum())})" for s in splits))

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tool_dir = out_dir / "_eslint"
    # ESLint 9 bỏ qua file nằm ngoài thư mục chứa eslint.config.mjs, nên file tạm đặt bên trong tool_dir
    work_dir = tool_dir / "work"
    paths = write_files(df, work_dir)

    runtime: Dict[str, float] = {}
    level_by_tool: Dict[str, np.ndarray] = {}
    extra_stats: Dict[str, object] = {}
    try:
        # ESLint chạy trước vì nó quyết định file nào cần bọc class; Semgrep quét cùng bộ file đó.
        for tool in sorted(tools, key=lambda t: t != "eslint"):
            t0 = time.time()
            print(f"[E1-JS] Đang chạy {tool} trên {len(df)} file...")
            if tool == "eslint":
                findings, extra_stats["eslint"] = run_eslint(paths, tool_dir)
            elif tool == "semgrep":
                findings = run_semgrep(work_dir, len(df), args.semgrep_config)
            else:
                raise ValueError(f"Công cụ không hợp lệ: {tool}")
            runtime[tool] = round(time.time() - t0, 1)
            lv = np.array([int(f["level"]) for f in findings])
            level_by_tool[tool] = lv
            pd.DataFrame({"id": df["id"].astype(str), "split": df["split"], "language": df["language"],
                          "level": lv, "n_findings": [int(f["n_findings"]) for f in findings],
                          "cwe": [";".join(sorted(f["cwe"])) for f in findings]}).to_csv(  # type: ignore[arg-type]
                out_dir / f"levels_{tool}.csv", index=False, encoding="utf-8")
            print(f"[E1-JS] {tool}: {runtime[tool]}s, {int((lv > 0).sum())} hàm có cảnh báo.")
    finally:
        if not args.keep_work:
            shutil.rmtree(work_dir, ignore_errors=True)

    if {"semgrep", "eslint"} <= set(level_by_tool):
        level_by_tool["semgrep_or_eslint"] = np.maximum(np.minimum(level_by_tool["semgrep"], 1),
                                                        np.minimum(level_by_tool["eslint"], 1))
    max_level = {"semgrep": 3, "eslint": 2, "semgrep_or_eslint": 1}

    report: Dict[str, object] = {
        "experiment": "E1_rule_baselines_js_ts",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "data_path": args.data_path, "seed": SEED, "semgrep_config": args.semgrep_config,
        "eslint_packages": ESLINT_PACKAGES, "runtime_seconds": runtime, "parse_stats": extra_stats,
        "note": "Điểm rời rạc level/3 nên ROC/PR-AUC chỉ tham khảo; so sánh chính dùng P/R/F1.",
        "results": {},
    }
    for split in splits:
        for lang_name, lang_mask in [("js_ts", None), ("javascript", "javascript"), ("typescript", "typescript")]:
            mask = (df["split"] == split).to_numpy().copy()
            if lang_mask:
                mask &= (df["language"] == lang_mask).to_numpy()
            if mask.sum() == 0:
                continue
            y = df.loc[mask, "label"].to_numpy(dtype=int)
            rows, res = {}, {}
            for tool, lv in level_by_tool.items():
                r = metrics_for_levels(y, lv[mask], max_level[tool])
                res[tool] = r
                for k, m in r.items():
                    rows[f"{tool} {LEVEL_LABEL[int(k[-1])]}"] = m
            report["results"].setdefault(split, {})[lang_name] = res  # type: ignore[union-attr]
            print_table(f"E1 JS/TS — {split.upper()} — {lang_name} (n={len(y)}, pos={int(y.sum())})", rows)

    out_file = out_dir / "rule_baselines_js_metrics.json"
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nĐã lưu: {out_file}")


if __name__ == "__main__":
    main()
