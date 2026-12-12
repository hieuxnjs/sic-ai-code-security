from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.parser import SUPPORTED_LANGUAGES, extract_functions, format_function_name, normalize_language
from app.scanner.jobs import prepare_files, scan_manager
from app.schemas import FunctionInfoOut, ParseRequest, ScanRequest, ScanStarted, ScanStatus

router = APIRouter(tags=["scan"])


@router.post("/scan", response_model=ScanStarted, summary="Bắt đầu quét một lô file (chạy nền)")
def start_scan(req: ScanRequest) -> ScanStarted:
    files, warnings = prepare_files([f.model_dump() for f in req.files])
    if not files:
        raise HTTPException(400, "Không có file nào hợp lệ để quét. " + "; ".join(warnings[:5]))
    job = scan_manager.submit(files, warnings)
    return ScanStarted(scan_id=job.id)


@router.get("/scan/{scan_id}", response_model=ScanStatus, summary="Tiến độ và kết quả (từng phần) của job quét")
def get_scan(scan_id: str) -> dict:
    job = scan_manager.get(scan_id)
    if job is None:
        raise HTTPException(404, "Không tìm thấy scan_id")
    return job.to_dict()


@router.delete("/scan/{scan_id}", response_model=ScanStatus, summary="Hủy job quét")
def cancel_scan(scan_id: str) -> dict:
    job = scan_manager.cancel(scan_id)
    if job is None:
        raise HTTPException(404, "Không tìm thấy scan_id")
    return job.to_dict()


@router.post("/parse", response_model=list[FunctionInfoOut], summary="(Debug) Tách hàm bằng tree-sitter")
def parse(req: ParseRequest) -> list[dict]:
    lang = normalize_language(req.language)
    if lang not in SUPPORTED_LANGUAGES:
        raise HTTPException(400, f"Ngôn ngữ không hỗ trợ: {req.language}")
    return [
        {
            "name": format_function_name(f),
            "start_line": f["start_line"],
            "end_line": f["end_line"],
            "hash": f["code_hash"],
        }
        for f in extract_functions(req.content, lang, req.path)
    ]
