"""Bộ tách hàm và dựng ngữ cảnh đa ngôn ngữ bằng py-tree-sitter.

Phụ trách: Người 2 – Mạnh.
Phối hợp:
- Luồng quét (/scan - Người 2 & Plugin - Người 1): cung cấp function_name, start_line, end_line (1-based), code, code_hash.
- Luồng sinh test / giải thích (/explain, /tests - Người 3): cung cấp build_function_context gom class chứa hàm và các hàm được gọi.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Any

import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

SUPPORTED_LANGUAGES = ("python", "java", "javascript", "typescript", "tsx")

_LANGUAGE_ALIASES: dict[str, str] = {
    "python": "python",
    "py": "python",
    "java": "java",
    "javascript": "javascript",
    "js": "javascript",
    "jsx": "javascript",
    "typescript": "typescript",
    "ts": "typescript",
    "tsx": "tsx",
}

_EXTENSION_TO_LANGUAGE: dict[str, str] = {
    ".py": "python",
    ".java": "java",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".tsx": "tsx",
}

_CLASS_NODE_TYPES: dict[str, set[str]] = {
    "python": {"class_definition"},
    "java": {
        "class_declaration",
        "enum_declaration",
        "record_declaration",
        "interface_declaration",
    },
    "javascript": {"class_declaration", "class"},
    "typescript": {"class_declaration", "class", "abstract_class_declaration"},
    "tsx": {"class_declaration", "class", "abstract_class_declaration"},
}


def normalize_language_name(language: str) -> str:
    key = (language or "").strip().lower()
    if key not in _LANGUAGE_ALIASES:
        raise ValueError(
            f"Unsupported language: {language!r}. Supported: {', '.join(SUPPORTED_LANGUAGES)}"
        )
    return _LANGUAGE_ALIASES[key]


def normalize_language(language: str) -> str:
    """Chuẩn hóa tên ngôn ngữ về 4 tên chuẩn schema (python/java/javascript/typescript), không ném lỗi nếu lạ."""
    key = (language or "").strip().lower()
    mapped = _LANGUAGE_ALIASES.get(key, key)
    return "typescript" if mapped == "tsx" else mapped


def detect_language(file_path: str | Path) -> str | None:
    """Nhận diện ngôn ngữ từ phần mở rộng file (.py, .java, .js, .jsx, .ts, .tsx)."""
    suffix = Path(file_path).suffix.lower()
    return _EXTENSION_TO_LANGUAGE.get(suffix)


def language_from_path(file_path: str | Path) -> str | None:
    """Nhận diện ngôn ngữ chuẩn 4 giá trị (gộp .tsx -> typescript) từ đường dẫn file."""
    lang = detect_language(file_path)
    return "typescript" if lang == "tsx" else lang


def format_function_name(func: dict[str, Any]) -> str:
    """Định dạng tên hiển thị của hàm: ``Class.method`` nếu thuộc class, ngược lại ``function_name``."""
    name = str(func["function_name"])
    cls = func.get("class_name")
    return f"{cls}.{name}" if cls else name


def innermost_function(functions: list[dict[str, Any]], line: int) -> dict[str, Any] | None:
    """Hàm nhỏ nhất chứa dòng ``line`` (dùng để gắn phát hiện Semgrep vào đúng hàm)."""
    best: dict[str, Any] | None = None
    for f in functions:
        if f["start_line"] <= line <= f["end_line"]:
            if best is None or (f["end_line"] - f["start_line"]) < (best["end_line"] - best["start_line"]):
                best = f
    return best


@lru_cache(maxsize=8)
def _get_ts_language(canonical_lang: str) -> Language:
    if canonical_lang == "python":
        return Language(tree_sitter_python.language())
    if canonical_lang == "java":
        return Language(tree_sitter_java.language())
    if canonical_lang == "javascript":
        return Language(tree_sitter_javascript.language())
    if canonical_lang == "typescript":
        return Language(tree_sitter_typescript.language_typescript())
    if canonical_lang == "tsx":
        return Language(tree_sitter_typescript.language_tsx())
    raise ValueError(f"Unsupported language: {canonical_lang!r}")


def _make_parser(canonical_lang: str) -> Parser:
    return Parser(_get_ts_language(canonical_lang))


def compute_code_hash(code: str) -> str:
    """Tính mã băm SHA-256 trên nội dung hàm đã chuẩn hóa xuống dòng và khoảng trắng đầu/cuối."""
    normalized = code.replace("\r\n", "\n").replace("\r", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _node_text(node: Node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _node_line_span(node: Node) -> tuple[int, int]:
    start_line = node.start_point.row + 1
    end_row = node.end_point.row
    if node.end_point.column == 0 and end_row > node.start_point.row:
        end_line = end_row
    else:
        end_line = end_row + 1
    return start_line, end_line


def _find_enclosing_class(
    node: Node, canonical_lang: str, source_bytes: bytes
) -> tuple[str | None, Node | None]:
    class_types = _CLASS_NODE_TYPES[canonical_lang]
    curr = node.parent
    while curr is not None:
        if curr.type in class_types:
            name_node = curr.child_by_field_name("name")
            class_name = _node_text(name_node, source_bytes).strip() if name_node else None
            span_node = (
                curr.parent
                if curr.parent is not None
                and curr.parent.type in ("export_statement", "decorated_definition")
                else curr
            )
            return class_name or None, span_node
        curr = curr.parent
    return None, None


def _match_python_function(
    node: Node, source_bytes: bytes
) -> tuple[str, Node] | None:
    if node.type != "function_definition":
        return None
    name_node = node.child_by_field_name("name")
    body_node = node.child_by_field_name("body")
    if name_node is None or name_node.is_missing or body_node is None or body_node.is_missing:
        return None
    if node.has_error and body_node.end_byte <= body_node.start_byte:
        return None
    func_name = _node_text(name_node, source_bytes).strip()
    if not func_name:
        return None
    span_node = (
        node.parent
        if node.parent is not None and node.parent.type == "decorated_definition"
        else node
    )
    return func_name, span_node


def _match_java_function(
    node: Node, source_bytes: bytes
) -> tuple[str, Node] | None:
    if node.type not in ("method_declaration", "constructor_declaration"):
        return None
    body_node = node.child_by_field_name("body")
    # Bỏ qua khai báo hàm trừu tượng / interface không có thân hàm
    if body_node is None or body_node.is_missing:
        return None
    name_node = node.child_by_field_name("name")
    if name_node is None or name_node.is_missing:
        return None
    func_name = _node_text(name_node, source_bytes).strip()
    if not func_name:
        return None
    return func_name, node


def _match_jsts_function(
    node: Node, source_bytes: bytes
) -> tuple[str, Node] | None:
    if node.type in ("function_declaration", "generator_function_declaration"):
        name_node = node.child_by_field_name("name")
        body_node = node.child_by_field_name("body")
        if name_node is None or name_node.is_missing or body_node is None:
            return None
        func_name = _node_text(name_node, source_bytes).strip()
        if not func_name:
            return None
        span_node = (
            node.parent
            if node.parent is not None and node.parent.type == "export_statement"
            else node
        )
        return func_name, span_node

    if node.type == "method_definition":
        name_node = node.child_by_field_name("name")
        body_node = node.child_by_field_name("body")
        if name_node is None or name_node.is_missing or body_node is None:
            return None
        func_name = _node_text(name_node, source_bytes).strip()
        return (func_name, node) if func_name else None

    if node.type in ("arrow_function", "function_expression", "generator_function"):
        parent = node.parent
        if parent is None:
            return None

        # const foo = (...) => { ... }
        if parent.type == "variable_declarator" and parent.child_by_field_name("value") == node:
            name_node = parent.child_by_field_name("name")
            if name_node is None or name_node.type != "identifier":
                return None
            func_name = _node_text(name_node, source_bytes).strip()
            if not func_name:
                return None

            decl = parent.parent
            span_node: Node = parent
            if decl is not None and decl.type in ("lexical_declaration", "variable_declaration"):
                declarators = [c for c in decl.named_children if c.type == "variable_declarator"]
                if len(declarators) == 1:
                    span_node = (
                        decl.parent
                        if decl.parent is not None and decl.parent.type == "export_statement"
                        else decl
                    )
            return func_name, span_node

        # Class field arrow function: handleClick = () => { ... }
        if parent.type in ("public_field_definition", "field_definition"):
            name_node = parent.child_by_field_name("name") or parent.child_by_field_name("property")
            if name_node is None:
                return None
            func_name = _node_text(name_node, source_bytes).strip()
            return (func_name, parent) if func_name else None

        # exports.handler = (req, res) => { ... }
        if parent.type == "assignment_expression" and parent.child_by_field_name("right") == node:
            left = parent.child_by_field_name("left")
            if left is None:
                return None
            if left.type == "identifier":
                func_name = _node_text(left, source_bytes).strip()
            elif left.type == "member_expression":
                prop = left.child_by_field_name("property")
                func_name = _node_text(prop, source_bytes).strip() if prop else ""
            else:
                func_name = ""
            if not func_name:
                return None
            span_node = (
                parent.parent
                if parent.parent is not None and parent.parent.type == "expression_statement"
                else parent
            )
            return func_name, span_node

    return None


def _extract_called_identifiers(func_node: Node, canonical_lang: str, source_bytes: bytes) -> list[str]:
    """Trích xuất tên các hàm/phương thức được gọi bên trong thân hàm để phục vụ dựng ngữ cảnh."""
    called: set[str] = set()
    stack = [func_node]
    while stack:
        curr = stack.pop()
        if canonical_lang == "python" and curr.type == "call":
            fn = curr.child_by_field_name("function")
            if fn is not None:
                if fn.type == "identifier":
                    called.add(_node_text(fn, source_bytes).strip())
                elif fn.type == "attribute":
                    attr = fn.child_by_field_name("attribute")
                    if attr is not None:
                        called.add(_node_text(attr, source_bytes).strip())
        elif canonical_lang == "java" and curr.type == "method_invocation":
            name_node = curr.child_by_field_name("name")
            if name_node is not None:
                called.add(_node_text(name_node, source_bytes).strip())
        elif canonical_lang in ("javascript", "typescript", "tsx") and curr.type == "call_expression":
            fn = curr.child_by_field_name("function")
            if fn is not None:
                if fn.type == "identifier":
                    called.add(_node_text(fn, source_bytes).strip())
                elif fn.type == "member_expression":
                    prop = fn.child_by_field_name("property")
                    if prop is not None:
                        called.add(_node_text(prop, source_bytes).strip())
        stack.extend(curr.named_children)
    called.discard("")
    return sorted(called)


def _walk_and_collect(
    root: Node, canonical_lang: str, source_bytes: bytes
) -> list[tuple[dict[str, Any], Node, Node | None]]:
    collected: list[tuple[dict[str, Any], Node, Node | None]] = []
    seen_spans: set[tuple[int, int, str]] = set()

    stack = [root]
    while stack:
        node = stack.pop()
        # Đẩy con theo thứ tự đảo ngược để duyệt pre-order từ trên xuống dưới
        for child in reversed(node.named_children):
            stack.append(child)

        if canonical_lang == "python":
            matched = _match_python_function(node, source_bytes)
        elif canonical_lang == "java":
            matched = _match_java_function(node, source_bytes)
        else:
            matched = _match_jsts_function(node, source_bytes)

        if matched is None:
            continue

        func_name, span_node = matched
        key = (span_node.start_byte, span_node.end_byte, func_name)
        if key in seen_spans:
            continue
        seen_spans.add(key)

        start_line, end_line = _node_line_span(span_node)
        code_text = _node_text(span_node, source_bytes).strip("\r\n")
        if not code_text.strip():
            continue

        class_name, class_node = _find_enclosing_class(span_node, canonical_lang, source_bytes)
        record: dict[str, Any] = {
            "function_name": func_name,
            "start_line": start_line,
            "end_line": end_line,
            "code": code_text,
            "code_hash": compute_code_hash(code_text),
            "class_name": class_name,
            "language": "typescript" if canonical_lang == "tsx" else canonical_lang,
        }
        collected.append((record, span_node, class_node))

    collected.sort(key=lambda item: (item[0]["start_line"], item[0]["end_line"], item[0]["function_name"]))
    return collected


def extract_functions(source: str, language: str, path: str = "") -> list[dict[str, Any]]:
    """Tách danh sách hàm từ mã nguồn 1 file cho Python, Java, JavaScript, TypeScript/TSX.

    Mỗi phần tử trả về gồm:
    - function_name (str)
    - start_line (int, 1-based)
    - end_line (int, 1-based, inclusive)
    - code (str)
    - code_hash (str, SHA-256)
    - class_name (str | None)
    - language (str)
    """
    canonical_lang = normalize_language_name(language)
    if canonical_lang == "typescript" and path.lower().endswith(".tsx"):
        canonical_lang = "tsx"
    if not isinstance(source, str) or not source.strip():
        return []

    normalized_source = source.replace("\r\n", "\n")
    source_bytes = normalized_source.encode("utf-8")
    parser = _make_parser(canonical_lang)
    tree = parser.parse(source_bytes)

    collected = _walk_and_collect(tree.root_node, canonical_lang, source_bytes)
    return [item[0] for item in collected]


def build_function_context(
    source: str,
    language: str,
    target_line: int | None = None,
    function_name: str | None = None,
) -> dict[str, Any] | None:
    """Dựng gói ngữ cảnh cho 1 hàm (hỗ trợ Người 3 ở luồng /explain, /tests, /performance).

    Tìm hàm chứa `target_line` (ưu tiên hàm trong cùng nếu lồng nhau) hoặc khớp `function_name`,
    trả về thông tin hàm, class chứa hàm, danh sách tên hàm được gọi và chữ ký các hàm liên quan trong cùng file.
    """
    canonical_lang = normalize_language_name(language)
    if not isinstance(source, str) or not source.strip():
        return None

    normalized_source = source.replace("\r\n", "\n")
    source_bytes = normalized_source.encode("utf-8")
    parser = _make_parser(canonical_lang)
    tree = parser.parse(source_bytes)

    collected = _walk_and_collect(tree.root_node, canonical_lang, source_bytes)
    if not collected:
        return None

    chosen: tuple[dict[str, Any], Node, Node | None] | None = None
    if target_line is not None:
        containing = [
            item
            for item in collected
            if item[0]["start_line"] <= target_line <= item[0]["end_line"]
        ]
        if containing:
            # Chọn hàm có phạm vi dòng hẹp nhất (innermost function)
            chosen = min(
                containing,
                key=lambda item: item[0]["end_line"] - item[0]["start_line"],
            )
    if chosen is None and function_name is not None:
        for item in collected:
            if item[0]["function_name"] == function_name:
                chosen = item
                break

    if chosen is None:
        return None

    target_record, target_node, class_node = chosen
    called_names = _extract_called_identifiers(target_node, canonical_lang, source_bytes)
    called_set = set(called_names)

    related_signatures = []
    for rec, _, _ in collected:
        if rec["function_name"] in called_set and rec["start_line"] != target_record["start_line"]:
            first_line = rec["code"].splitlines()[0].strip()
            related_signatures.append(
                {
                    "function_name": rec["function_name"],
                    "start_line": rec["start_line"],
                    "signature": first_line,
                }
            )

    class_code = _node_text(class_node, source_bytes).strip("\r\n") if class_node is not None else None
    return {
        "function": target_record,
        "class_name": target_record["class_name"],
        "class_code": class_code,
        "called_functions": called_names,
        "related_signatures": related_signatures,
    }
