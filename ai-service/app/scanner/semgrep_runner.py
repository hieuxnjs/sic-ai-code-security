"""Chạy Semgrep CLI trên một lô file (ghi tạm ra thư mục riêng) và trả kết quả đã chuẩn hóa."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Optional, Sequence

from app.config import settings

log = logging.getLogger(__name__)

_SEVERITY_SCORE = {"ERROR": 0.9, "WARNING": 0.7, "INFO": 0.5}


@dataclass
class SemgrepHit:
    path: str  # đường dẫn tương đối như plugin gửi lên
    start_line: int
    end_line: int
    rule_id: str
    message: str
    severity: str
    cwe: Optional[str]

    @property
    def score(self) -> float:
        return _SEVERITY_SCORE.get(self.severity.upper(), 0.5)


def semgrep_available() -> bool:
    return shutil.which("semgrep") is not None


def _safe_rel_path(path: str) -> Optional[PurePosixPath]:
    """Chặn đường dẫn tuyệt đối hoặc chứa '..' để không ghi file ra ngoài thư mục tạm."""
    p = PurePosixPath(path.replace("\\", "/"))
    if p.is_absolute() or any(part in {"..", ""} for part in p.parts) or ":" in p.parts[0]:
        return None
    return p


def _extract_cwe(metadata: dict) -> Optional[str]:
    cwe = metadata.get("cwe")
    if isinstance(cwe, list):
        cwe = cwe[0] if cwe else None
    if not cwe:
        return None
    # Registry hay ghi "CWE-89: Improper Neutralization..." -> chỉ giữ mã
    return str(cwe).split(":", 1)[0].strip()


def run_semgrep(files: Sequence[tuple[str, str]], configs: Sequence[str] | None = None) -> list[SemgrepHit]:
    """``files`` là danh sách (đường dẫn tương đối, nội dung). Trả về danh sách phát hiện.

    Ném RuntimeError nếu không có semgrep hoặc semgrep lỗi nặng.
    """
    exe = shutil.which("semgrep")
    if exe is None:
        raise RuntimeError("Không tìm thấy lệnh `semgrep`. Cài bằng `pip install semgrep`.")
    configs = list(configs or settings.semgrep_configs)

    with tempfile.TemporaryDirectory(prefix="sic_scan_") as tmp:
        root = Path(tmp)
        written: dict[str, str] = {}
        for rel, content in files:
            safe = _safe_rel_path(rel)
            if safe is None:
                log.warning("Bỏ qua đường dẫn không hợp lệ: %s", rel)
                continue
            target = root.joinpath(*safe.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            written[str(safe)] = rel
        if not written:
            return []

        cmd = [exe, "scan", "--json", "--quiet", "--metrics=off", "--disable-version-check", "--no-git-ignore"]
        for c in configs:
            cmd += ["--config", c]
        cmd.append(".")
        try:
            proc = subprocess.run(
                cmd,
                cwd=root,
                capture_output=True,
                text=True,
                timeout=settings.semgrep_timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as e:
            raise RuntimeError(f"Semgrep chạy quá {settings.semgrep_timeout_seconds}s") from e

        # Mã thoát 0 = không lỗi, 1 = có phát hiện; các mã khác là lỗi thật
        if proc.returncode not in (0, 1) or not proc.stdout.strip():
            raise RuntimeError(f"Semgrep lỗi (mã {proc.returncode}): {proc.stderr.strip()[-500:]}")
        data = json.loads(proc.stdout)

    for err in data.get("errors", []):
        if err.get("level") == "error":
            log.warning("Semgrep báo lỗi: %s", err.get("message") or err.get("short_msg"))

    hits: list[SemgrepHit] = []
    for r in data.get("results", []):
        rel = str(PurePosixPath(r["path"].replace("\\", "/")))
        original = written.get(rel)
        if original is None:
            continue
        extra = r.get("extra", {})
        hits.append(
            SemgrepHit(
                path=original,
                start_line=int(r["start"]["line"]),
                end_line=int(r["end"]["line"]),
                rule_id=str(r.get("check_id", "")).rsplit(".", 1)[-1] if r.get("check_id") else "",
                message=str(extra.get("message", "")).strip(),
                severity=str(extra.get("severity", "WARNING")),
                cwe=_extract_cwe(extra.get("metadata", {}) or {}),
            )
        )
    return hits
