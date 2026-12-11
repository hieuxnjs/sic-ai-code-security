"""Chạy BÊN TRONG container sandbox.

Đọc JSON từ stdin: {"files": {"target.py": "...", "test_target.py": "..."}, "timeout": 10}
Ghi file vào /tmp/work (tmpfs), chạy pytest có giới hạn thời gian, in đúng 1 dòng JSON kết quả
bắt đầu bằng "SIC_RESULT=".
"""
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

MAX_OUTPUT = 8000


def main() -> None:
    req = json.load(sys.stdin)
    timeout = int(req.get("timeout", 10))
    work = "/tmp/work"
    os.makedirs(work, exist_ok=True)
    for name, content in req["files"].items():
        if "/" in name or "\\" in name or name.startswith("."):
            continue
        with open(os.path.join(work, name), "w", encoding="utf-8") as f:
            f.write(content)

    report = "/tmp/report.xml"
    start = time.time()
    timed_out = False
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
             f"--junitxml={report}", "."],
            cwd=work, capture_output=True, text=True, timeout=timeout,
        )
        output = proc.stdout + proc.stderr
    except subprocess.TimeoutExpired as e:
        timed_out = True
        output = (e.stdout or "") + (e.stderr or "") if isinstance(e.stdout, str) else ""
        output += f"\n[SIC] Hết thời gian chạy test ({timeout}s)."
    duration_ms = int((time.time() - start) * 1000)

    total = failed = errors = skipped = 0
    if os.path.exists(report) and not timed_out:
        root = ET.parse(report).getroot()
        suites = [root] if root.tag == "testsuite" else list(root)
        for s in suites:
            total += int(s.get("tests", 0))
            failed += int(s.get("failures", 0))
            errors += int(s.get("errors", 0))
            skipped += int(s.get("skipped", 0))
    passed = max(0, total - failed - errors - skipped)
    result = {
        "total": total,
        "passed": passed,
        "failed": failed + errors,
        "errors": errors,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
        "output": output[-MAX_OUTPUT:],
    }
    print("SIC_RESULT=" + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
