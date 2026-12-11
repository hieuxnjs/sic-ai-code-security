"""Điểm vào FastAPI của AI Service.

Chạy local (từ thư mục gốc repo):
    uvicorn app.main:app --reload --app-dir ai-service
"""

from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.model.predictor import predictor
from app.routers import assist, health, scan

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Nạp mô hình nền để /health trả lời ngay, không chặn khởi động
    threading.Thread(target=predictor.warmup, daemon=True).start()
    yield


app = FastAPI(
    title="SIC Code Assistant — AI Service",
    version=settings.version,
    description="API giữa plugin VS Code và AI Service: quét bảo mật (tree-sitter + Semgrep + UniXcoder) "
    "và các lệnh theo yêu cầu (LLM).",
    lifespan=lifespan,
)

# Plugin gọi từ extension host (không phải trình duyệt) nên CORS chỉ cần cho công cụ thử nghiệm local
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(scan.router)
app.include_router(assist.router)
