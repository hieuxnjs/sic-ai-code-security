"""Kiểu dữ liệu request/response — nguồn sinh ra docs/openapi/openapi.yaml.

Giữ khớp với plugin/src/api.ts. Sau khi đóng băng v1.0 chỉ THÊM trường tùy chọn, không đổi tên trường.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Language = Literal["python", "java", "javascript", "typescript"]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str
    model_loaded: bool = Field(description="Đã nạp được checkpoint mô hình (ít nhất cho Python)")
    model_path: Optional[str] = None
    model_error: Optional[str] = None
    semgrep_available: bool
    llm_configured: bool


class ScanFile(BaseModel):
    path: str = Field(description="Đường dẫn tương đối so với workspace, dùng '/'", examples=["src/app.py"])
    language: Optional[str] = Field(None, description="python | java | javascript | typescript; bỏ trống thì đoán theo đuôi file")
    content: str


class ScanRequest(BaseModel):
    files: list[ScanFile] = Field(min_length=1)


class ScanStarted(BaseModel):
    scan_id: str


class Finding(BaseModel):
    file: str
    function: Optional[str] = None
    start_line: int = Field(description="Đánh số từ 1")
    end_line: int
    cwe: Optional[str] = None
    score: float = Field(ge=0, le=1, description="0–1; 0.5 tương ứng ngưỡng mô hình đã chọn trên val")
    source: Literal["semgrep", "model", "model+semgrep"]
    suspicious_lines: list[int] = Field(default_factory=list, description="Đánh số từ 1")
    message: str = ""
    model_probability: Optional[float] = Field(None, description="Xác suất thô của mô hình (nếu có)")


class Progress(BaseModel):
    done: int
    total: int


class ScanStatus(BaseModel):
    scan_id: str
    status: Literal["queued", "running", "done", "cancelled", "failed"]
    phase: Literal["queued", "parsing", "semgrep", "model", "done"]
    progress: Progress
    findings: list[Finding]
    model_used: bool = False
    warnings: list[str] = Field(default_factory=list)
    error: Optional[str] = None


class FunctionInfoOut(BaseModel):
    name: str
    start_line: int
    end_line: int
    hash: str


class ParseRequest(BaseModel):
    language: str
    content: str
    path: str = ""


# ---- Lệnh theo yêu cầu (LLM) — khớp đề xuất trong plugin/src/api.ts, chờ chốt ở họp 14/12 ----


class LlmRequest(BaseModel):
    language: str
    function_name: str
    code: str
    finding: Optional[Finding] = None
