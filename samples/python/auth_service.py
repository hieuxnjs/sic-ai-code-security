"""File mẫu Python có cả hàm lỗi bảo mật và hàm an toàn để kiểm thử parser & scanner."""

import os
import subprocess
from pathlib import Path


def run_ping_vulnerable(host: str) -> int:
    # Lỗ hổng Command Injection (CWE-78)
    cmd = f"ping -c 1 {host}"
    return os.system(cmd)


def run_ping_safe(host: str) -> int:
    completed = subprocess.run(["ping", "-c", "1", host], check=False)
    return completed.returncode


class FileStorage:
    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir).resolve()

    @staticmethod
    def normalize_name(filename: str) -> str:
        def _strip_quotes(raw: str) -> str:
            return raw.strip().strip("'\"")

        return _strip_quotes(filename)

    def read_user_file_safe(self, relative_name: str) -> str:
        cleaned = self.normalize_name(relative_name)
        target = (self.base_dir / cleaned).resolve()
        if not str(target).startswith(str(self.base_dir)):
            raise ValueError("Path traversal blocked")
        return target.read_text(encoding="utf-8")
