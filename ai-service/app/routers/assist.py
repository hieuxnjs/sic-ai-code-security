"""Lệnh theo yêu cầu: /explain, /tests (+ /tests/analyze), /performance.

Chỉ gọi LLM khi dev bấm lệnh. Code được lọc chuỗi giống bí mật trước khi gửi đi; test sinh ra chỉ chạy
trong Docker sandbox. Khi LLM lỗi/hết hạn mức: trả 503/429 để plugin báo "tạm thời không khả dụng",
luồng quét không bị ảnh hưởng.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.llm import service
from app.llm.client import LlmError
from app.schemas import Assumptions, ExplainResult, LlmRequest, PerformanceResult, TestsRequest, TestsResult

router = APIRouter(tags=["assist"])


async def _call(fn, *args):
    try:
        return await run_in_threadpool(fn, *args)
    except LlmError as e:
        raise HTTPException(e.status, str(e)) from e


@router.post("/explain", response_model=ExplainResult, summary="Giải thích lỗi và gợi ý sửa (LLM)")
async def explain(req: LlmRequest) -> dict:
    finding = req.finding.model_dump() if req.finding else None
    return await _call(service.explain, req.language, req.function_name, req.code, finding)


@router.post("/tests/analyze", response_model=Assumptions,
             summary="Bước 1: LLM phân tích ngữ cảnh, trả giả định để dev xác nhận")
async def analyze(req: LlmRequest) -> dict:
    return await _call(service.analyze, req.language, req.function_name, req.code, req.rules)


@router.post("/tests", response_model=TestsResult,
             summary="Sinh unit test (dựa trên giả định) và chạy kiểm chứng trong Docker sandbox")
async def tests(req: TestsRequest) -> dict:
    assumptions = req.assumptions.model_dump() if req.assumptions else None
    return await _call(service.generate_tests, req.language, req.function_name, req.code, req.rules, assumptions)


@router.post("/performance", response_model=PerformanceResult, summary="Gợi ý tối ưu hiệu năng (LLM)")
async def performance(req: LlmRequest) -> dict:
    return await _call(service.performance, req.language, req.function_name, req.code)
