"""Logic cho /explain, /tests, /performance: lọc bí mật -> LLM -> (sandbox) -> kiểu trả về khớp plugin/src/api.ts."""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.llm import prompts
from app.llm.client import LlmError, llm
from app.llm.secrets_filter import redact_secrets
from app.parser.functions import normalize_language
from app.sandbox.runner import TestRun, run_python_tests

log = logging.getLogger(__name__)

_RISKS = {"high", "medium", "low"}


def _str(x: Any, default: str = "") -> str:
    return x if isinstance(x, str) else default


def _str_list(x: Any) -> list[str]:
    return [str(i) for i in x if str(i).strip()] if isinstance(x, list) else []


def _prepare(language: str, code: str) -> tuple[str, str, list[str]]:
    lang = normalize_language(language)
    clean, found = redact_secrets(code)
    return lang, clean, found


def _secret_note(found: list[str]) -> Optional[str]:
    if not found:
        return None
    return f"Đã ẩn {len(found)} chuỗi giống bí mật ({', '.join(sorted(set(found)))}) trước khi gửi tới LLM."


# ---------------- /explain ----------------
def explain(language: str, function_name: str, code: str, finding: Optional[dict]) -> dict:
    lang, clean, found = _prepare(language, code)
    data = llm.complete_json(prompts.EXPLAIN_SYSTEM, prompts.explain_user(lang, function_name, clean, finding))
    risk = _str(data.get("risk"), "medium").lower()
    cwe = data.get("cwe")
    explanation = _str(data.get("explanation"), "LLM không đưa ra giải thích.")
    note = _secret_note(found)
    if note:
        explanation += f"\n\n({note})"
    return {
        "function": function_name,
        "cwe": cwe if isinstance(cwe, str) and cwe.lower() not in {"", "null", "none"} else None,
        "risk": risk if risk in _RISKS else "medium",
        "explanation": explanation,
        "fix_example": _str(data.get("fix_example")) or None,
    }


# ---------------- /performance ----------------
def performance(language: str, function_name: str, code: str) -> dict:
    lang, clean, _ = _prepare(language, code)
    data = llm.complete_json(prompts.PERFORMANCE_SYSTEM, prompts.performance_user(lang, function_name, clean))
    suggestions = []
    for s in data.get("suggestions") or []:
        if isinstance(s, dict) and s.get("title"):
            suggestions.append({"title": str(s["title"]), "detail": _str(s.get("detail"))})
    complexity = _str(data.get("complexity"))
    if complexity:
        suggestions.insert(0, {"title": "Độ phức tạp hiện tại", "detail": complexity})
    return {"function": function_name, "suggestions": suggestions}


# ---------------- /tests ----------------
def analyze(language: str, function_name: str, code: str, rules: Optional[str]) -> dict:
    """Bước 1: LLM phân tích ngữ cảnh -> giả định (để dev xác nhận)."""
    lang, clean, found = _prepare(language, code)
    data = llm.complete_json(prompts.ANALYZE_SYSTEM, prompts.analyze_user(lang, function_name, clean, rules))
    inputs = []
    for i in data.get("inputs") or []:
        if isinstance(i, dict) and i.get("name"):
            item = {"name": str(i["name"]), "type": _str(i.get("type"), "any")}
            if "example" in i:
                item["example"] = i["example"]
            inputs.append(item)
    return {
        "purpose": _str(data.get("purpose")),
        "inputs": inputs,
        "mocks": _str_list(data.get("mocks")),
        "rules": _str_list(data.get("rules")),
        "questions": _str_list(data.get("questions")),
        "secrets_redacted": found,
    }


def _assumption_notes(a: dict) -> str:
    parts = []
    if a.get("purpose"):
        parts.append(f"Mục đích: {a['purpose']}")
    if a.get("rules"):
        parts.append("Quy tắc suy ra: " + "; ".join(a["rules"]))
    if a.get("questions"):
        parts.append("Cần lập trình viên xác nhận: " + "; ".join(a["questions"]))
    note = _secret_note(a.get("secrets_redacted") or [])
    if note:
        parts.append(note)
    return "\n".join(parts)


def _target_file(support_code: str, code: str) -> str:
    return (support_code.strip() + "\n\n\n" if support_code.strip() else "") + code.strip() + "\n"


def generate_tests(
    language: str,
    function_name: str,
    code: str,
    rules: Optional[str] = None,
    assumptions: Optional[dict] = None,
    max_repairs: int = 1,
) -> dict:
    """Bước 1 (nếu chưa có giả định) + bước 2 sinh test + chạy sandbox (Python) + sửa tối đa ``max_repairs`` lần."""
    lang, clean, _ = _prepare(language, code)
    if assumptions is None:
        assumptions = analyze(language, function_name, code, rules)

    gen_assumptions = {k: assumptions.get(k) for k in ("purpose", "inputs", "mocks", "rules", "questions")}
    data = llm.complete_json(prompts.generate_system(lang),
                             prompts.generate_user(lang, function_name, clean, gen_assumptions))
    support, test_code = _str(data.get("support_code")), _str(data.get("test_code"))
    if not test_code.strip():
        raise LlmError("LLM không sinh được mã test.", 503)

    if lang != "python":
        run = TestRun(output=f"[SIC] Hiện mới chạy kiểm chứng test Python trong sandbox; test {lang} chưa được chạy.")
    else:
        # Chạy với code GỐC của dev (không phải bản đã ẩn bí mật) — vẫn an toàn vì chỉ chạy trong sandbox
        run = run_python_tests({"target.py": _target_file(support, code), "test_target.py": test_code})
        repairs = 0
        while run.executed and (run.errors > 0 or run.total == 0) and not run.timed_out and repairs < max_repairs:
            repairs += 1
            log.info("Test sinh ra lỗi thu thập, nhờ LLM sửa lần %d", repairs)
            fixed = llm.complete_json(
                prompts.generate_system(lang),
                prompts.repair_user(lang, function_name, clean, support, test_code, run.output),
                use_cache=False,
            )
            support = _str(fixed.get("support_code"), support)
            test_code = _str(fixed.get("test_code"), test_code) or test_code
            run = run_python_tests({"target.py": _target_file(support, code), "test_target.py": test_code})
        if repairs:
            run.output = f"[SIC] Test đã được LLM sửa {repairs} lần do lỗi import/cú pháp.\n" + run.output

    full_test = test_code
    if lang == "python" and support.strip():
        full_test = f"# --- support_code (đặt phía trên hàm trong target.py khi chạy) ---\n" \
                    + "\n".join(f"# {ln}" for ln in support.strip().splitlines()) + "\n\n" + test_code
    return {
        "function": function_name,
        "assumptions": {
            "inputs": assumptions.get("inputs", []),
            "mocks": assumptions.get("mocks", []),
            "notes": _assumption_notes(assumptions),
        },
        "test_code": full_test,
        "run_result": run.to_api(),
    }
