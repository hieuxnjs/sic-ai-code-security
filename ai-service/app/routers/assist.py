"""Lệnh theo yêu cầu: /explain, /tests, /performance (Người 3 – Bảo, tuần 3).

Hiện CHƯA triển khai: trả HTTP 503 để plugin hiện thông báo "Dịch vụ AI (LLM) tạm thời không khả dụng"
và luồng quét vẫn chạy bình thường. Khi làm thật:
  1. app/llm/secrets_filter.py — lọc chuỗi giống bí mật trước khi gửi code ra ngoài.
  2. app/llm/client.py — gọi LLM (khóa đọc từ LLM_API_KEY), yêu cầu đầu ra JSON, cache theo mã băm hàm.
  3. app/sandbox/runner.py — chạy test trong Docker (--network none, giới hạn RAM/CPU/thời gian).
Kiểu trả về phải khớp ExplainResult / TestsResult / PerformanceResult trong plugin/src/api.ts.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas import LlmRequest

router = APIRouter(tags=["assist"])

_NOT_READY = "Chức năng LLM chưa được triển khai trên AI Service (đang phát triển)."


@router.post("/explain", summary="Giải thích lỗi và gợi ý sửa (LLM) — chưa triển khai")
def explain(req: LlmRequest) -> dict:
    raise HTTPException(503, _NOT_READY)


@router.post("/tests", summary="Sinh và chạy unit test trong sandbox — chưa triển khai")
def tests(req: LlmRequest) -> dict:
    raise HTTPException(503, _NOT_READY)


@router.post("/performance", summary="Gợi ý tối ưu hiệu năng — chưa triển khai")
def performance(req: LlmRequest) -> dict:
    raise HTTPException(503, _NOT_READY)
