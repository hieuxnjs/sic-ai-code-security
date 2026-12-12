from __future__ import annotations

import json
import subprocess
import time
import uuid

from app.config import settings

_BOOTSTRAP = r"""
import json, os, pathlib, subprocess, sys, tempfile, time, xml.etree.ElementTree as ET
payload = json.load(sys.stdin)
with tempfile.TemporaryDirectory(prefix="sic-test-", dir="/tmp") as work:
    root = pathlib.Path(work)
    (root / "candidate.py").write_text(payload["code"], encoding="utf-8")
    (root / "test_candidate.py").write_text(payload["test_code"], encoding="utf-8")
    report = root / "junit.xml"
    started = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--disable-warnings", "-p", "no:cacheprovider",
             f"--junitxml={report}", str(root / "test_candidate.py")],
            cwd=root, capture_output=True, text=True, timeout=payload["timeout_seconds"],
            env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1",
                 "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "HOME": "/tmp"},
        )
    except subprocess.TimeoutExpired:
        print(json.dumps({"total": 0, "passed": 0, "failed": 1,
                          "duration_ms": int((time.monotonic() - started) * 1000),
                          "output": "Test vượt thời gian giới hạn."}))
        sys.exit(0)
    output = (proc.stdout + proc.stderr)[-12000:]
    total = failed = skipped = 0
    if report.exists():
        try:
            suite = ET.parse(report).getroot()
            if suite.tag == "testsuites":
                total = sum(int(s.get("tests", 0)) for s in suite.findall("testsuite"))
                failed = sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suite.findall("testsuite"))
                skipped = sum(int(s.get("skipped", 0)) for s in suite.findall("testsuite"))
            else:
                total = int(suite.get("tests", 0))
                failed = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
                skipped = int(suite.get("skipped", 0))
        except (ET.ParseError, ValueError):
            pass
    print(json.dumps({"total": total, "passed": max(0, total - failed - skipped),
                      "failed": failed, "duration_ms": int((time.monotonic() - started) * 1000),
                      "output": output or f"pytest exit code: {proc.returncode}"}))
"""


class SandboxError(Exception):
    pass


def run_python_tests(code: str, test_code: str) -> dict[str, object]:
    timeout = max(1, min(settings.sandbox_timeout_seconds, 60))
    name = f"sic-test-{uuid.uuid4().hex}"
    command = [
        "docker", "run", "--rm", "--pull=never", "--interactive", "--name", name,
        "--network=none", "--read-only", "--memory", settings.sandbox_memory_limit,
        "--cpus=1", "--pids-limit=64", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--user=65534:65534", "--tmpfs=/tmp:rw,noexec,nosuid,size=64m,uid=65534,gid=65534",
        "--env", "PYTHONDONTWRITEBYTECODE=1", settings.sandbox_image,
        "python", "-c", _BOOTSTRAP,
    ]
    payload = json.dumps(
        {"code": code, "test_code": test_code, "timeout_seconds": timeout},
    ).encode("utf-8")
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            input=payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout + 20,
            check=False,
        )
    except FileNotFoundError as exc:
        raise SandboxError("Không tìm thấy Docker CLI trên host.") from exc
    except subprocess.TimeoutExpired as exc:
        cleanup_failed = False
        try:
            cleanup = subprocess.run(
                ["docker", "rm", "-f", name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
            cleanup_failed = cleanup.returncode != 0
        except (FileNotFoundError, subprocess.TimeoutExpired, PermissionError):
            cleanup_failed = True
        detail = "Docker sandbox vượt thời gian khởi chạy hoặc thực thi."
        if cleanup_failed:
            detail += " Không xác nhận được việc dọn container; kiểm tra Docker host."
        raise SandboxError(detail) from exc
    except PermissionError as exc:
        raise SandboxError("Không có quyền chạy Docker CLI trên host.") from exc

    output = completed.stdout.decode("utf-8", errors="replace")[-12000:]
    if completed.returncode != 0:
        detail = output.strip()[-1000:]
        raise SandboxError(
            "Không chạy được sandbox. Hãy kiểm tra Docker daemon và build image bằng "
            "`docker build -t sic-python-sandbox:latest -f ai-service/sandbox/Dockerfile ai-service/sandbox`."
            + (f" Docker: {detail}" if detail else "")
        )
    try:
        result = json.loads(output.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError) as exc:
        raise SandboxError("Sandbox trả kết quả không hợp lệ.") from exc
    if not isinstance(result, dict):
        raise SandboxError("Sandbox trả kết quả không hợp lệ.")
    result["duration_ms"] = max(int(result.get("duration_ms", 0)), int((time.monotonic() - started) * 1000))
    return result
