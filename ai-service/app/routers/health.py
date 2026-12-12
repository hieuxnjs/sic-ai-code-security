from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.llm.client import llm_configured
from app.sandbox.runner import sandbox_status
from app.model.predictor import predictor
from app.scanner.semgrep_runner import semgrep_available
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Trạng thái dịch vụ, mô hình, Semgrep, LLM")
def health() -> HealthResponse:
    sb_ok, sb_err = sandbox_status()
    paths = predictor.loaded_paths()  # không chặn: chỉ báo mô hình đã nạp xong
    loaded = bool(paths)
    return HealthResponse(
        version=settings.version,
        model_loaded=loaded,
        model_path=paths[0] if paths else None,
        model_error=predictor.last_error,
        semgrep_available=semgrep_available(),
        llm_configured=llm_configured(),
        llm_provider=settings.llm_provider,
        sandbox_available=sb_ok,
        sandbox_error=sb_err or None,
        model_thresholds={
            lang: predictor.threshold_for(lang) for lang in ("python", "java", "javascript", "typescript")
            if predictor._checkpoint_for(lang) is not None
        },
    )
