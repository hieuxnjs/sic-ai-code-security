"""Run Semgrep E1 on JS/TS validation and test samples without executing code."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
import sys

sys.path.insert(0, str(REPO_ROOT / "ml"))
from evaluate import compute_metrics_report, load_and_filter_dataset  # noqa: E402

_FILE_INDEX = re.compile(r"sample_(\d+)\.(?:js|ts)$")
_SEVERITY = {"INFO": 1, "WARNING": 2, "ERROR": 3}


def _index_from_path(path: str) -> int | None:
    match = _FILE_INDEX.search(Path(path.replace("\\", "/")).name)
    return int(match.group(1)) if match else None


def run_semgrep(
    frame: pd.DataFrame,
    config: Path,
    timeout_seconds: int = 900,
) -> tuple[np.ndarray, dict[str, Any]]:
    executable = shutil.which("semgrep")
    if executable is None:
        raise RuntimeError("Không tìm thấy Semgrep CLI. Chạy trong WSL/Kaggle hoặc cài Semgrep trước.")
    if not config.is_file():
        raise FileNotFoundError(f"Không tìm thấy ruleset Semgrep: {config}")

    levels = np.zeros(len(frame), dtype=int)
    with tempfile.TemporaryDirectory(prefix="sic-jsts-semgrep-") as temp:
        work_dir = Path(temp)
        for index, row in enumerate(frame.itertuples(index=False)):
            suffix = ".ts" if row.language == "typescript" else ".js"
            (work_dir / f"sample_{index:06d}{suffix}").write_text(
                str(row.code).rstrip() + "\n", encoding="utf-8", newline="\n"
            )
        command = [
            executable,
            "scan",
            "--json",
            "--metrics",
            "off",
            "--quiet",
            "--disable-version-check",
            "--config",
            str(config),
            str(work_dir),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
    if completed.returncode not in {0, 1} or not completed.stdout.strip():
        raise RuntimeError(
            f"Semgrep lỗi (exit={completed.returncode}). "
            f"stderr: {completed.stderr[-1000:]}\nstdout: {completed.stdout[-500:]}"
        )

    result = json.loads(completed.stdout)
    for finding in result.get("results", []):
        index = _index_from_path(str(finding.get("path", "")))
        if index is None or index >= len(levels):
            continue
        severity = str((finding.get("extra") or {}).get("severity", "INFO")).upper()
        levels[index] = max(levels[index], _SEVERITY.get(severity, 1))
    return levels, {
        "version": subprocess.run(
            [executable, "--version", "--disable-version-check"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        ).stdout.strip(),
        "finding_count": len(result.get("results", [])),
        "parse_error_count": len(result.get("errors", [])),
        "config": str(config),
    }


def _metrics_by_split(frame: pd.DataFrame, levels: np.ndarray) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for split in ("val", "test"):
        subset = frame[frame["split"] == split]
        indices = subset.index.to_numpy()
        y_true = subset["label"].to_numpy(dtype=int)
        split_levels = levels[indices]
        by_language: dict[str, Any] = {}
        for language in sorted(subset["language"].unique()):
            local = subset["language"].to_numpy() == language
            by_language[language] = {
                f"level_{threshold}": compute_metrics_report(
                    y_true[local],
                    split_levels[local] / 3.0,
                    threshold=(threshold - 0.5) / 3.0,
                )
                for threshold in (1, 2, 3)
            }
        result[split] = {
            "samples": len(subset),
            "by_language": by_language,
            "levels": split_levels.tolist(),
        }
        result[split].pop("levels")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="E1: đánh giá ruleset Semgrep trên dữ liệu JS/TS.")
    parser.add_argument("--data_path", type=Path, default=Path("data/processed/jsts.parquet"))
    parser.add_argument("--config", type=Path, default=Path("ai-service/rules/javascript.yaml"))
    parser.add_argument("--output", type=Path, default=Path("outputs/p3_jsts_semgrep.json"))
    parser.add_argument("--timeout_seconds", type=int, default=900)
    args = parser.parse_args()

    frame = load_and_filter_dataset(str(args.data_path), language="js_ts")
    frame = frame[frame["split"].isin({"val", "test"})].reset_index(drop=True)
    if frame.empty:
        raise ValueError("Không có mẫu val/test để đánh giá Semgrep.")
    levels, tool_info = run_semgrep(frame, args.config, args.timeout_seconds)
    report = {
        "experiment": "E1_semgrep_javascript_typescript",
        "seed": 42,
        "data_path": str(args.data_path),
        "tool": tool_info,
        "results": _metrics_by_split(frame, levels),
        "thresholds": {
            "level_1": "mọi cảnh báo",
            "level_2": "WARNING hoặc ERROR",
            "level_3": "ERROR",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Đã ghi kết quả Semgrep: {args.output}")
    print(json.dumps(report["results"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
