"""Cấu hình AI Service, đọc từ biến môi trường (hoặc file .env cạnh thư mục app/)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent.parent  # .../ai-service


def _load_dotenv(path: Path) -> None:
    """Nạp file .env đơn giản (KEY=VALUE), không ghi đè biến đã có trong môi trường."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(SERVICE_DIR / ".env")


def _resolve(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else (SERVICE_DIR / p).resolve()


def _semgrep_config(value: str) -> str:
    """Gói registry (p/..., r/..., auto, URL) giữ nguyên; đường dẫn tương đối tính từ thư mục ai-service/."""
    if value == "auto" or value.startswith(("p/", "r/", "s/", "http://", "https://")):
        return value
    return str(_resolve(value))


@dataclass(frozen=True)
class Settings:
    version: str = "0.1.0"

    # Mô hình
    model_checkpoint_dir: Path = field(
        default_factory=lambda: _resolve(os.getenv("MODEL_CHECKPOINT_DIR", "../checkpoints/unixcoder_best"))
    )
    model_threshold: float = float(os.getenv("MODEL_THRESHOLD_DEFAULT", "0.46"))
    model_max_length: int = int(os.getenv("MODEL_MAX_LENGTH", "512"))
    model_long_code_strategy: str = os.getenv("MODEL_LONG_CODE_STRATEGY", "head_tail")
    model_enabled: bool = os.getenv("MODEL_ENABLED", "1") not in {"0", "false", "False"}

    # Semgrep: danh sách config cách nhau bởi dấu phẩy. Mặc định dùng bộ luật local trong ai-service/rules
    # (chạy offline). Có thể thêm gói registry như "p/python,p/java" nếu máy có mạng.
    semgrep_configs: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            _semgrep_config(c.strip())
            for c in os.getenv("SEMGREP_CONFIG", "rules").split(",")
            if c.strip()
        )
    )
    semgrep_timeout_seconds: int = int(os.getenv("SEMGREP_TIMEOUT_SECONDS", "120"))

    # Giới hạn đầu vào
    max_files_per_scan: int = int(os.getenv("MAX_FILES_PER_SCAN", "500"))
    max_file_bytes: int = int(os.getenv("MAX_FILE_BYTES", str(400 * 1024)))

    # LLM (OpenAI-compatible chat completions)
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai-compatible")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    llm_model_name: str = os.getenv("LLM_MODEL_NAME", "gpt-4o-mini")
    llm_timeout_seconds: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "60"))

    # Sandbox chỉ gọi Docker CLI trên host; không mount Docker socket vào AI Service.
    sandbox_image: str = os.getenv("SANDBOX_IMAGE", "sic-python-sandbox:latest")
    sandbox_timeout_seconds: int = int(os.getenv("SANDBOX_TIMEOUT_SECONDS", "10"))
    sandbox_memory_limit: str = os.getenv("SANDBOX_MEMORY_LIMIT", "256m")


settings = Settings()
