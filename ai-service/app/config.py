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
    model_threshold: float = float(os.getenv("MODEL_THRESHOLD_DEFAULT", "0.05"))
    # Ngưỡng riêng từng ngôn ngữ, ví dụ "python=0.46,java=0.43". Không đặt thì đọc metrics_summary.json
    # trong thư mục checkpoint của ngôn ngữ đó, cuối cùng mới dùng MODEL_THRESHOLD_DEFAULT (E4 FP32 = 0.05).
    model_thresholds: dict = field(
        default_factory=lambda: {
            k.strip().lower(): float(v)
            for k, v in (item.split("=", 1) for item in os.getenv("MODEL_THRESHOLDS", "").split(",") if "=" in item)
        }
    )
    model_max_length: int = int(os.getenv("MODEL_MAX_LENGTH", "512"))
    model_long_code_strategy: str = os.getenv("MODEL_LONG_CODE_STRATEGY", "head_tail")
    model_quantization: str = os.getenv("MODEL_QUANTIZATION", "fp32")  # giữ FP32 theo benchmark Tuần 3
    model_enabled: bool = os.getenv("MODEL_ENABLED", "1") not in {"0", "false", "False"}
    # Cấu hình Hybrid Ensemble 2 tầng từ thí nghiệm E6:
    # - Tầng HIGH/CRITICAL (E6b_and): Semgrep hit VÀ ai_prob >= 0.70 (Precision 89.09%)
    # - Tầng MEDIUM/REVIEW (E6c_fusion): ai_prob + 0.1 * semgrep_score >= 0.09 (Recall 81.52%, PR-AUC 0.5391)
    ensemble_high_model_threshold: float = float(os.getenv("ENSEMBLE_HIGH_MODEL_THRESHOLD", "0.70"))
    ensemble_fusion_weight: float = float(os.getenv("ENSEMBLE_FUSION_WEIGHT", "0.1"))
    ensemble_fusion_threshold: float = float(os.getenv("ENSEMBLE_FUSION_THRESHOLD", "0.09"))
    # Số phát hiện (điểm cao nhất, có mô hình tham gia) được tính XAI che-từng-dòng; 0 = tắt
    xai_top_n: int = int(os.getenv("XAI_TOP_N", "5"))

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

    # LLM (dùng cho /explain, /tests, /performance)
    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    llm_api_key: str = os.getenv("LLM_API_KEY", "").strip()
    llm_model_name: str = os.getenv("LLM_MODEL_NAME", "").strip()
    llm_base_url: str = os.getenv("LLM_BASE_URL", "").strip()
    llm_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "60"))

    # Docker sandbox chạy unit test
    sandbox_enabled: bool = os.getenv("SANDBOX_ENABLED", "1") not in {"0", "false", "False"}
    sandbox_image: str = os.getenv("SANDBOX_IMAGE", "sic-sandbox-python:latest")
    sandbox_timeout_seconds: int = int(os.getenv("SANDBOX_TIMEOUT_SECONDS", "10"))
    sandbox_memory_limit: str = os.getenv("SANDBOX_MEMORY_LIMIT", "256m")
    sandbox_cpus: str = os.getenv("SANDBOX_CPUS", "0.5")


settings = Settings()
