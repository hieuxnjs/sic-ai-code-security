"""Chạy unit test KHÔNG tin cậy trong Docker sandbox (không bao giờ chạy trên máy host).

Container: --network none, --read-only (chỉ /tmp là tmpfs), giới hạn RAM/CPU/số tiến trình,
bỏ mọi capability, chạy bằng user nobody. Code được truyền qua stdin nên không cần mount thư mục
(chạy được cả khi AI Service nằm trong Docker và dùng Docker socket của host).
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass, asdict

from app.config import settings

log = logging.getLogger(__name__)


@dataclass
class TestRun:
    total: int = 0
    passed: int = 0
    failed: int = 0
    duration_ms: int = 0
    output: str = ""
    executed: bool = False  # False = không chạy được (thiếu Docker, ngôn ngữ chưa hỗ trợ...)
    timed_out: bool = False
    errors: int = 0  # lỗi thu thập/import (thường do test sinh sai)

    def to_api(self) -> dict:
        d = asdict(self)
        return {k: d[k] for k in ("total", "passed", "failed", "duration_ms", "output", "executed", "timed_out")}


_status_cache: tuple[float, tuple[bool, str]] | None = None


def sandbox_status(max_age: float = 60.0) -> tuple[bool, str]:
    """(có dùng được không, lý do nếu không) — cache 60 giây để /health luôn nhanh."""
    global _status_cache
    now = time.time()
    if _status_cache is not None and now - _status_cache[0] < max_age:
        return _status_cache[1]
    result = _check_sandbox()
    _status_cache = (now, result)
    return result


def _check_sandbox() -> tuple[bool, str]:
    if not settings.sandbox_enabled:
        return False, "Sandbox đang tắt (SANDBOX_ENABLED=0)."
    if shutil.which("docker") is None:
        return False, "Không tìm thấy lệnh docker trong môi trường AI Service."
    try:
        r = subprocess.run(["docker", "image", "inspect", settings.sandbox_image],
                           capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"Không gọi được Docker: {e}"
    if r.returncode != 0:
        if "Cannot connect" in r.stderr or "permission denied" in r.stderr.lower():
            return False, "AI Service không kết nối được Docker daemon (kiểm tra mount /var/run/docker.sock)."
        return False, (f"Chưa có image sandbox '{settings.sandbox_image}'. "
                       "Build: docker build -t sic-sandbox-python:latest ai-service/sandbox_image")
    return True, ""


def run_python_tests(files: dict[str, str]) -> TestRun:
    ok, reason = sandbox_status()
    if not ok:
        return TestRun(output=f"[SIC] Không chạy test: {reason}")

    name = f"sic-sbx-{uuid.uuid4().hex[:12]}"
    cmd = [
        "docker", "run", "-i", "--rm", "--name", name,
        "--network", "none",
        "--memory", settings.sandbox_memory_limit, "--memory-swap", settings.sandbox_memory_limit,
        "--cpus", settings.sandbox_cpus,
        "--pids-limit", "64",
        "--read-only", "--tmpfs", "/tmp:rw,exec,size=64m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        settings.sandbox_image,
    ]
    payload = json.dumps({"files": files, "timeout": settings.sandbox_timeout_seconds})
    try:
        proc = subprocess.run(cmd, input=payload, capture_output=True, text=True,
                              timeout=settings.sandbox_timeout_seconds + 30)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        return TestRun(executed=True, timed_out=True,
                       output=f"[SIC] Sandbox quá thời gian ({settings.sandbox_timeout_seconds}s), đã dừng container.")

    line = next((ln for ln in proc.stdout.splitlines() if ln.startswith("SIC_RESULT=")), None)
    if line is None:
        detail = (proc.stderr or proc.stdout).strip()[-1500:]
        if proc.returncode == 137:
            detail = f"Container bị dừng do vượt giới hạn bộ nhớ ({settings.sandbox_memory_limit}). " + detail
        return TestRun(executed=True, output=f"[SIC] Sandbox lỗi (mã {proc.returncode}): {detail}")
    data = json.loads(line[len("SIC_RESULT="):])
    return TestRun(
        total=data["total"], passed=data["passed"], failed=data["failed"], errors=data.get("errors", 0),
        duration_ms=data["duration_ms"], output=data["output"], executed=True, timed_out=data["timed_out"],
    )
