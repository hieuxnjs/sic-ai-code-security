# Thư mục `samples/` — Mã nguồn mẫu dùng để kiểm thử và Demo

Chứa các đoạn code / project nhỏ tự biên soạn (hoặc đã kiểm tra giấy phép rõ ràng) gồm cả hàm có lỗi bảo mật lẫn hàm an toàn cho 3 ngôn ngữ (**Python, Java, JS/TS**) để:
- Kiểm thử bộ tách hàm `tree-sitter` (Người 2).
- Kiểm thử luồng quét từ Plugin VS Code → AI Service `/scan` (Người 1, 2).
- Kiểm thử sinh unit test & gợi ý tối ưu (Người 3).
- Kịch bản Demo 5–7 phút ở Tuần 4.


## Bộ mẫu demo theo ngôn ngữ

| Thư mục | Lỗi cố ý | Ghi chú |
|---|---|---|
| `python/vulnerable_app.py` | CWE-89, 78, 502, 22, 327, 95 | Mỗi hàm lỗi có bản `_safe` để so sánh |
| `java/UserService.java` | CWE-89, 78, 502, 22, 327, 611 | `applyDiscount` để thử "Sinh unit test" |
| `javascript/server.js` | CWE-798, 89, 78, 79, 22, 95, 1321, 327 | `findDuplicates` (O(n²)) để thử "Gợi ý tối ưu" |

Bộ luật Semgrep offline trong `ai-service/rules` bắt đủ các lỗi trên và không báo các hàm an toàn.
