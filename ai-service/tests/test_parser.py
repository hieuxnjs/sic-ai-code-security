from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
AI_SERVICE_DIR = REPO_ROOT / "ai-service"
if str(AI_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_DIR))

from app.parser import build_function_context, detect_language, extract_functions  # noqa: E402

SAMPLES_DIR = REPO_ROOT / "samples"
REQUIRED_KEYS = {"function_name", "start_line", "end_line", "code", "code_hash"}


def test_extract_java_sample_handles_utf8_comments_annotations_and_constructors():
    source = (SAMPLES_DIR / "java" / "UserDao.java").read_text(encoding="utf-8")
    funcs = extract_functions(source, "java")

    assert [(f["function_name"], f["start_line"], f["end_line"], f["class_name"]) for f in funcs] == [
        ("UserDao", 12, 14, "UserDao"),
        ("findByNameVulnerable", 17, 21, "UserDao"),
        ("findByNameSafe", 24, 30, "UserDao"),
    ]

    for fn in funcs:
        assert REQUIRED_KEYS.issubset(fn.keys())
        # Verify UTF-8 byte slicing did not shift characters after Vietnamese comments
        assert fn["code"].endswith("}")
        expected_hash = hashlib.sha256(fn["code"].strip().encode("utf-8")).hexdigest()
        assert fn["code_hash"] == expected_hash

    assert funcs[1]["code"].startswith("public ResultSet findByNameVulnerable")
    assert funcs[2]["code"].startswith('@SuppressWarnings("unused")')


def test_extract_java_skips_interface_method_without_body():
    source = (
        "public interface UserRepository {\n"
        "    void deleteById(long id);\n"
        "    default boolean isAlive() {\n"
        "        return true;\n"
        "    }\n"
        "}\n"
    )
    funcs = extract_functions(source, "java")
    assert [f["function_name"] for f in funcs] == ["isAlive"]
    assert funcs[0]["start_line"] == 3
    assert funcs[0]["end_line"] == 5


def test_extract_python_sample_handles_decorators_classes_and_nested_functions():
    source = (SAMPLES_DIR / "python" / "auth_service.py").read_text(encoding="utf-8")
    funcs = extract_functions(source, "python")

    assert [(f["function_name"], f["start_line"], f["end_line"], f["class_name"]) for f in funcs] == [
        ("run_ping_vulnerable", 8, 11, None),
        ("run_ping_safe", 14, 16, None),
        ("__init__", 20, 21, "FileStorage"),
        ("normalize_name", 23, 28, "FileStorage"),
        ("_strip_quotes", 25, 26, "FileStorage"),
        ("read_user_file_safe", 30, 35, "FileStorage"),
    ]
    assert funcs[3]["code"].startswith("@staticmethod\n")


def test_extract_javascript_sample_handles_declarations_arrows_and_ignores_constants():
    source = (SAMPLES_DIR / "javascript" / "user_controller.js").read_text(encoding="utf-8")
    funcs = extract_functions(source, "javascript")

    assert [(f["function_name"], f["start_line"], f["end_line"], f["class_name"]) for f in funcs] == [
        ("renderGreetingVulnerable", 5, 8, None),
        ("renderGreetingSafe", 10, 15, None),
        ("saveToken", 18, 20, "TokenStore"),
    ]


def test_extract_typescript_and_tsx_functions():
    source = (SAMPLES_DIR / "typescript" / "payment_service.ts").read_text(encoding="utf-8")
    funcs = extract_functions(source, "typescript")

    assert [(f["function_name"], f["start_line"], f["end_line"], f["class_name"]) for f in funcs] == [
        ("validateAmount", 8, 10, None),
        ("buildUnsafeEval", 12, 15, None),
        ("constructor", 20, 22, "PaymentService"),
        ("formatReceipt", 24, 29, "PaymentService"),
    ]

    tsx_code = (
        "type Props = { label: string };\n"
        "export const Badge = ({ label }: Props) => {\n"
        "  return <span className='badge'>{label}</span>;\n"
        "};\n"
    )
    tsx_funcs = extract_functions(tsx_code, "tsx")
    assert len(tsx_funcs) == 1
    assert tsx_funcs[0]["function_name"] == "Badge"
    assert tsx_funcs[0]["start_line"] == 2
    assert tsx_funcs[0]["end_line"] == 4


def test_code_hash_is_stable_across_line_shifts_and_crlf():
    unix_src = "\n\ndef check(x):\n    return x > 0\n"
    crlf_shifted_src = "# header\r\n# line 2\r\n\r\ndef check(x):\r\n    return x > 0\r\n"

    f1 = extract_functions(unix_src, "python")[0]
    f2 = extract_functions(crlf_shifted_src, "python")[0]

    assert f1["start_line"] == 3
    assert f2["start_line"] == 4
    assert f1["code_hash"] == f2["code_hash"]


def test_graceful_handling_of_empty_and_partial_syntax_error_files():
    assert extract_functions("", "python") == []
    assert extract_functions("   \n\t  ", "java") == []

    broken_py = (
        "def healthy_func(a, b):\n"
        "    return a + b\n\n"
        "def broken_func(\n"
        "    ??? invalid syntax here\n"
    )
    funcs = extract_functions(broken_py, "python")
    names = [f["function_name"] for f in funcs]
    assert "healthy_func" in names


def test_unsupported_language_raises_value_error_and_detect_language_maps_extensions():
    with pytest.raises(ValueError, match="Unsupported language"):
        extract_functions("int main() { return 0; }", "rust")

    assert detect_language("src/app/main.py") == "python"
    assert detect_language("UserDao.JAVA") == "java"
    assert detect_language("web/index.js") == "javascript"
    assert detect_language("web/App.jsx") == "javascript"
    assert detect_language("src/service.ts") == "typescript"
    assert detect_language("src/View.tsx") == "tsx"
    assert detect_language("README.md") is None


def test_build_function_context_extracts_enclosing_class_and_called_functions():
    source = (SAMPLES_DIR / "typescript" / "payment_service.ts").read_text(encoding="utf-8")
    ctx = build_function_context(source, "typescript", target_line=25)

    assert ctx is not None
    assert ctx["function"]["function_name"] == "formatReceipt"
    assert ctx["class_name"] == "PaymentService"
    assert "export class PaymentService" in (ctx["class_code"] or "")
    assert "validateAmount" in ctx["called_functions"]
    assert any(s["function_name"] == "validateAmount" for s in ctx["related_signatures"])


def test_jsts_assignment_exports_class_field_arrows_and_multi_declarators():
    js_src = (
        "exports.login = function(req, res) {\n"
        "    return res.send('ok');\n"
        "};\n"
        "class Counter {\n"
        "    increment = () => {\n"
        "        this.count += 1;\n"
        "    };\n"
        "}\n"
        "const firstFn = () => 1, secondFn = () => 2;\n"
    )
    funcs = extract_functions(js_src, "javascript")
    assert [(f["function_name"], f["start_line"], f["end_line"], f["class_name"]) for f in funcs] == [
        ("login", 1, 3, None),
        ("increment", 5, 7, "Counter"),
        ("firstFn", 9, 9, None),
        ("secondFn", 9, 9, None),
    ]


def test_build_function_context_by_name_for_java_and_python():
    java_src = (SAMPLES_DIR / "java" / "UserDao.java").read_text(encoding="utf-8")
    java_ctx = build_function_context(java_src, "java", function_name="findByNameVulnerable")
    assert java_ctx is not None
    assert java_ctx["class_name"] == "UserDao"
    assert {"createStatement", "executeQuery"}.issubset(set(java_ctx["called_functions"]))

    py_src = (SAMPLES_DIR / "python" / "auth_service.py").read_text(encoding="utf-8")
    py_ctx = build_function_context(py_src, "python", function_name="read_user_file_safe")
    assert py_ctx is not None
    assert py_ctx["class_name"] == "FileStorage"
    assert "normalize_name" in py_ctx["called_functions"]
    assert build_function_context(py_src, "python", function_name="nonexistent") is None

