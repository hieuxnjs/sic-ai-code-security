"""Tách hàm bằng tree-sitter cho Python, Java, JavaScript, TypeScript.

API chính: ``extract_functions(source, language) -> list[FunctionInfo]``.
Mỗi hàm có tên (kèm tên class nếu là method), dòng bắt đầu/kết thúc (đánh số từ 1),
nội dung mã nguồn và mã băm SHA-256 của mã đã chuẩn hóa (dùng làm khóa cache).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, asdict
from functools import lru_cache
from typing import Iterator, Optional

from tree_sitter import Language, Node, Parser

SUPPORTED_LANGUAGES = ("python", "java", "javascript", "typescript")

# Kiểu node được coi là "hàm" theo từng ngôn ngữ
_FUNCTION_NODES = {
    "python": {"function_definition"},
    "java": {"method_declaration", "constructor_declaration", "lambda_expression"},
    "javascript": {
        "function_declaration",
        "generator_function_declaration",
        "method_definition",
        "function_expression",
        "function",
        "arrow_function",
    },
}
_FUNCTION_NODES["typescript"] = set(_FUNCTION_NODES["javascript"])

# Kiểu node "class" để ghép tên dạng Class.method
_CLASS_NODES = {
    "python": {"class_definition"},
    "java": {"class_declaration", "interface_declaration", "enum_declaration", "record_declaration"},
    "javascript": {"class_declaration", "class"},
    "typescript": {"class_declaration", "class", "abstract_class_declaration"},
}


@dataclass
class FunctionInfo:
    name: str
    start_line: int  # đánh số từ 1
    end_line: int  # đánh số từ 1, gồm cả dòng cuối
    code: str
    hash: str

    def to_dict(self) -> dict:
        return asdict(self)


def normalize_code(code: str) -> str:
    """Chuẩn hóa giống bước làm sạch dữ liệu: đổi xuống dòng về \\n và bỏ khoảng trắng hai đầu."""
    return code.replace("\r\n", "\n").replace("\r", "\n").strip()


def code_hash(code: str) -> str:
    return hashlib.sha256(normalize_code(code).encode("utf-8")).hexdigest()


def normalize_language(language: str) -> str:
    lang = (language or "").strip().lower()
    aliases = {"py": "python", "js": "javascript", "jsx": "javascript", "ts": "typescript", "tsx": "typescript"}
    return aliases.get(lang, lang)


def language_from_path(path: str) -> Optional[str]:
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return {
        "py": "python",
        "java": "java",
        "js": "javascript",
        "jsx": "javascript",
        "mjs": "javascript",
        "cjs": "javascript",
        "ts": "typescript",
        "tsx": "typescript",
    }.get(ext)


@lru_cache(maxsize=None)
def _get_parser(language: str, tsx: bool = False) -> Parser:
    if language == "python":
        import tree_sitter_python as mod

        lang = Language(mod.language())
    elif language == "java":
        import tree_sitter_java as mod

        lang = Language(mod.language())
    elif language == "javascript":
        import tree_sitter_javascript as mod

        lang = Language(mod.language())
    elif language == "typescript":
        import tree_sitter_typescript as mod

        lang = Language(mod.language_tsx() if tsx else mod.language_typescript())
    else:
        raise ValueError(f"Ngôn ngữ không hỗ trợ: {language}")
    return Parser(lang)


def _text(node: Optional[Node], source: bytes) -> str:
    if node is None:
        return ""
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _function_name(node: Node, source: bytes) -> str:
    name_node = node.child_by_field_name("name")
    if name_node is not None:
        return _text(name_node, source)
    if node.type == "constructor_declaration":
        return "<init>"
    # Hàm ẩn danh / arrow function: lấy tên từ biến, thuộc tính hoặc phép gán bao ngoài
    parent = node.parent
    if parent is not None:
        if parent.type == "variable_declarator":
            return _text(parent.child_by_field_name("name"), source) or "<anonymous>"
        if parent.type == "pair":
            return _text(parent.child_by_field_name("key"), source).strip("'\"") or "<anonymous>"
        if parent.type == "assignment_expression":
            return _text(parent.child_by_field_name("left"), source) or "<anonymous>"
        if parent.type in {"public_field_definition", "field_definition"}:
            prop = parent.child_by_field_name("name") or parent.child_by_field_name("property")
            return _text(prop, source) or "<anonymous>"
    return "<anonymous>"


def _walk(node: Node) -> Iterator[Node]:
    stack = [node]
    while stack:
        cur = stack.pop()
        yield cur
        stack.extend(reversed(cur.children))


def _enclosing_class(node: Node, language: str, source: bytes) -> str:
    names = []
    cur = node.parent
    while cur is not None:
        if cur.type in _CLASS_NODES[language]:
            n = _text(cur.child_by_field_name("name"), source)
            if n:
                names.append(n)
        cur = cur.parent
    return ".".join(reversed(names))


def extract_functions(source: str, language: str, path: str = "") -> list[FunctionInfo]:
    """Tách toàn bộ hàm/method trong ``source``.

    - Hàm lồng nhau được trả về riêng (cả hàm ngoài lẫn hàm trong).
    - Lambda Java và arrow function JS/TS một dòng ngắn (< 2 dòng) bị bỏ qua để tránh nhiễu.
    - File lỗi cú pháp vẫn được tách phần parse được (tree-sitter chịu lỗi).
    """
    language = normalize_language(language)
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Ngôn ngữ không hỗ trợ: {language}")

    src_bytes = source.encode("utf-8")
    parser = _get_parser(language, tsx=path.lower().endswith(".tsx"))
    tree = parser.parse(src_bytes)

    results: list[FunctionInfo] = []
    for node in _walk(tree.root_node):
        if node.type not in _FUNCTION_NODES[language]:
            continue
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        if node.type in {"lambda_expression", "arrow_function", "function_expression", "function"}:
            if end_line - start_line < 1:
                continue
        # Python: tính cả decorator vào phạm vi hàm
        if language == "python" and node.parent is not None and node.parent.type == "decorated_definition":
            start_line = node.parent.start_point[0] + 1
        code = _text(node, src_bytes)
        name = _function_name(node, src_bytes)
        cls = _enclosing_class(node, language, src_bytes)
        full_name = f"{cls}.{name}" if cls else name
        results.append(FunctionInfo(full_name, start_line, end_line, code, code_hash(code)))

    results.sort(key=lambda f: (f.start_line, -f.end_line))
    return results


def innermost_function(functions: list[FunctionInfo], line: int) -> Optional[FunctionInfo]:
    """Hàm nhỏ nhất chứa dòng ``line`` (dùng để gắn phát hiện Semgrep vào hàm)."""
    best: Optional[FunctionInfo] = None
    for f in functions:
        if f.start_line <= line <= f.end_line:
            if best is None or (f.end_line - f.start_line) < (best.end_line - best.start_line):
                best = f
    return best
