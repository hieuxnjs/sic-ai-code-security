# Module `app.parser` — Bộ tách hàm & dựng ngữ cảnh `tree-sitter`

Phụ trách: **Người 2 – Mạnh**. Hỗ trợ **Python, Java, JavaScript, TypeScript / TSX**.

## 1. Tách danh sách hàm cho luồng `/scan`

```python
from app.parser import detect_language, extract_functions

lang = detect_language("src/UserDao.java")  # -> "java"
functions = extract_functions(source_code, lang)
```

Mỗi phần tử trong `functions` là `dict` gồm:

| Trường | Kiểu | Mô tả |
|---|---|---|
| `function_name` | `str` | Tên hàm / method / constructor / biến gán arrow function. |
| `start_line` | `int` | Dòng bắt đầu (**1-based**, bao gồm cả decorator/annotation). |
| `end_line` | `int` | Dòng kết thúc (**1-based, inclusive**). |
| `code` | `str` | Toàn bộ mã nguồn của hàm (UTF-8, chuẩn hóa `\n`). |
| `code_hash` | `str` | Mã băm SHA-256 của `code.strip()` dùng để tra cache. |
| `class_name` | `str \| None` | Tên class bao ngoài hàm (hoặc `None` nếu là hàm độc lập). |
| `language` | `str` | `"python"`, `"java"`, `"javascript"`, hoặc `"typescript"`. |

## 2. Dựng gói ngữ cảnh 1 hàm cho luồng `/explain`, `/tests`, `/performance` (Phối hợp Người 3)

```python
from app.parser import build_function_context

ctx = build_function_context(source_code, "typescript", target_line=25)
# Trả về: function, class_name, class_code, called_functions, related_signatures
```

## 3. Chạy kiểm thử

```bash
.venv/bin/pytest ai-service/tests/test_parser.py -v
```
