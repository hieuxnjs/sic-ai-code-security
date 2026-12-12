from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.model.predictor import predictor
from app.scanner.semgrep_runner import semgrep_available
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Trạng thái dịch vụ, mô hình, Semgrep, LLM")
def health() -> HealthResponse:
    paths = predictor.loaded_paths()  # không chặn: chỉ báo mô hình đã nạp xong
    loaded = bool(paths)
    return HealthResponse(
        version=settings.version,
        model_loaded=loaded,
        model_path=paths[0] if paths else None,
        model_error=predictor.last_error,
        semgrep_available=semgrep_available(),
        llm_configured=bool(
            settings.llm_provider == "openai-compatible"
            and settings.llm_api_key
            and settings.llm_api_key != "your_api_key_here"
            and settings.llm_base_url
            and settings.llm_model_name
        ),
    )
