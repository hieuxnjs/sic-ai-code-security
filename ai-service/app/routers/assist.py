"""On-demand LLM operations for a single source function."""

from __future__ import annotations

import ast
from typing import Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from fastapi import APIRouter, HTTPException

from app.llm.client import LlmError, chat_json
from app.llm.prompts import (
    assumptions_prompt,
    explain_prompt,
    performance_prompt,
    tests_fix_prompt,
    tests_prompt,
)
from app.parser.functions import extract_functions
from app.sandbox.runner import SandboxError, run_python_tests
from app.schemas import (
    ExplainResult,
    LlmRequest,
    PerformanceResult,
    TestAssumptions,
    TestsResult,
)

router = APIRouter(tags=["assist"])
ResponseModel = TypeVar("ResponseModel", bound=BaseModel)
MAX_TEST_FIX_ATTEMPTS = 2
_COLLECTION_ERROR_MARKERS = (
    "SyntaxError",
    "IndentationError",
    "ImportError",
    "ModuleNotFoundError",
    "pytest exit code: 2",
)


class _GeneratedTestCode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    test_code: str = Field(min_length=1, max_length=20000)


def _call_json(prompt: tuple[str, str]) -> dict[str, object]:
    try:
        return chat_json(*prompt)
    except LlmError as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc


def _validate_response(model: type[ResponseModel], payload: dict[str, object]) -> ResponseModel:
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(502, "LLM trả dữ liệu không đúng schema.") from exc


def _extract_context(req: LlmRequest) -> Optional[dict[str, object]]:
    if not req.file_content:
        return None
    imports = [
        line.strip()
        for line in req.file_content.splitlines()
        if line.lstrip().startswith(("import ", "from "))
    ][:20]
    sibling_signatures: list[str] = []
    try:
        functions = extract_functions(req.file_content, req.language)
    except Exception:
        functions = []
    for fn in functions:
        if fn.name == req.function_name:
            continue
        first_line = fn.code.splitlines()[0].strip() if fn.code else ""
        if first_line:
            sibling_signatures.append(f"{fn.name}: {first_line[:160]}")
        if len(sibling_signatures) >= 20:
            break
    if not imports and not sibling_signatures:
        return None
    return {
        "imports": imports,
        "sibling_functions": sibling_signatures,
    }


def _check_python_syntax(test_code: str) -> Optional[str]:
    try:
        ast.parse(test_code)
    except SyntaxError as exc:
        return f"SyntaxError at line {exc.lineno}: {exc.msg}"
    return None


def _needs_sandbox_retry(run_result: dict[str, object]) -> bool:
    if int(run_result.get("total", 0) or 0) > 0:
        return False
    output = str(run_result.get("output", ""))
    return any(marker in output for marker in _COLLECTION_ERROR_MARKERS)


@router.post(
    "/explain",
    response_model=ExplainResult,
    summary="Giải thích lỗi và gợi ý sửa",
    responses={
        429: {"description": "Hết hạn mức LLM"},
        502: {"description": "Phản hồi LLM không hợp lệ"},
        503: {"description": "LLM chưa khả dụng"},
    },
)
def explain(req: LlmRequest) -> ExplainResult:
    context = _extract_context(req)
    payload = _call_json(explain_prompt(req, context))
    payload["function"] = req.function_name
    return _validate_response(ExplainResult, payload)


@router.post(
    "/tests",
    response_model=TestsResult,
    summary="Sinh và chạy unit test trong Docker sandbox",
    responses={
        400: {"description": "Ngôn ngữ không được hỗ trợ bởi sandbox"},
        429: {"description": "Hết hạn mức LLM"},
        502: {"description": "Phản hồi LLM không hợp lệ"},
        503: {"description": "LLM hoặc Docker sandbox chưa khả dụng"},
    },
)
def tests(req: LlmRequest) -> TestsResult:
    if req.language != "python":
        raise HTTPException(400, "Sandbox hiện chỉ chạy pytest cho Python.")
    context = _extract_context(req)
    assumptions_payload = _call_json(assumptions_prompt(req, context))
    assumptions = _validate_response(TestAssumptions, assumptions_payload)
    assert isinstance(assumptions, TestAssumptions)
    assumptions_dict = assumptions.model_dump()

    generated = _validate_response(
        _GeneratedTestCode,
        _call_json(tests_prompt(req, assumptions_dict, context)),
    )
    assert isinstance(generated, _GeneratedTestCode)
    test_code = generated.test_code

    run_result: Optional[dict[str, object]] = None
    for attempt in range(MAX_TEST_FIX_ATTEMPTS + 1):
        syntax_error = _check_python_syntax(test_code)
        if syntax_error is not None:
            if attempt >= MAX_TEST_FIX_ATTEMPTS:
                raise HTTPException(502, "LLM sinh unit test sai cú pháp Python.")
            repaired = _validate_response(
                _GeneratedTestCode,
                _call_json(tests_fix_prompt(req, assumptions_dict, test_code, syntax_error, context)),
            )
            assert isinstance(repaired, _GeneratedTestCode)
            test_code = repaired.test_code
            continue

        try:
            run_result = run_python_tests(req.code, test_code)
        except SandboxError as exc:
            raise HTTPException(503, str(exc)) from exc

        if not _needs_sandbox_retry(run_result) or attempt >= MAX_TEST_FIX_ATTEMPTS:
            break

        repaired = _validate_response(
            _GeneratedTestCode,
            _call_json(
                tests_fix_prompt(
                    req,
                    assumptions_dict,
                    test_code,
                    str(run_result.get("output", "")),
                    context,
                )
            ),
        )
        assert isinstance(repaired, _GeneratedTestCode)
        test_code = repaired.test_code

    assert run_result is not None
    return TestsResult(
        function=req.function_name,
        assumptions=assumptions,
        test_code=test_code,
        run_result=run_result,
    )


@router.post(
    "/performance",
    response_model=PerformanceResult,
    summary="Gợi ý tối ưu hiệu năng",
    responses={
        429: {"description": "Hết hạn mức LLM"},
        502: {"description": "Phản hồi LLM không hợp lệ"},
        503: {"description": "LLM chưa khả dụng"},
    },
)
def performance(req: LlmRequest) -> PerformanceResult:
    context = _extract_context(req)
    payload = _call_json(performance_prompt(req, context))
    payload["function"] = req.function_name
    return _validate_response(PerformanceResult, payload)
