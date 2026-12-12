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
    llm_provider: Optional[str] = None
    sandbox_available: bool = False
    sandbox_error: Optional[str] = None
    model_thresholds: dict[str, float] = Field(default_factory=dict, description="Ngưỡng đang dùng cho từng ngôn ngữ có checkpoint")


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
    xai_lines: Optional[list[int]] = Field(None, description="Dòng ảnh hưởng nhiều nhất tới dự đoán của mô hình (XAI)")


class Progress(BaseModel):
    done: int
    total: int


class ScanStatus(BaseModel):
    scan_id: str
    status: Literal["queued", "running", "done", "cancelled", "failed"]
    phase: Literal["queued", "parsing", "semgrep", "model", "xai", "done"]
    progress: Progress
    findings: list[Finding]
    model_used: bool = False
    functions: int = 0
    timings_ms: dict[str, int] = Field(default_factory=dict, description="Thời gian từng pha (parse, semgrep, model, xai)")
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
    code: str = Field(min_length=1, max_length=20000)
    finding: Optional[Finding] = None
    rules: Optional[str] = Field(None, max_length=8000, description="Nội dung .assistant/rules.md (tùy chọn)")


class TestInput(BaseModel):
    name: str
    type: str
    example: Optional[object] = None


class Assumptions(BaseModel):
    purpose: str = ""
    inputs: list[TestInput] = Field(default_factory=list)
    mocks: list[str] = Field(default_factory=list)
    rules: list[str] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)
    secrets_redacted: list[str] = Field(default_factory=list)


class TestsRequest(LlmRequest):
    assumptions: Optional[Assumptions] = Field(
        None, description="Giả định dev đã xác nhận/sửa (từ /tests/analyze). Bỏ trống thì service tự phân tích."
    )


class ExplainResult(BaseModel):
    function: str
    cwe: Optional[str] = None
    risk: Literal["high", "medium", "low"]
    explanation: str
    fix_example: Optional[str] = None


class TestAssumptionsOut(BaseModel):
    inputs: list[TestInput]
    mocks: list[str]
    notes: Optional[str] = None


class TestRunResult(BaseModel):
    total: int
    passed: int
    failed: int
    duration_ms: int
    output: str
    executed: bool = Field(description="False nếu test không được chạy (thiếu Docker, ngôn ngữ chưa hỗ trợ)")
    timed_out: bool = False


class TestsResult(BaseModel):
    function: str
    assumptions: TestAssumptionsOut
    test_code: str
    run_result: TestRunResult


class PerformanceSuggestion(BaseModel):
    title: str
    detail: str


class PerformanceResult(BaseModel):
    function: str
    suggestions: list[PerformanceSuggestion]
