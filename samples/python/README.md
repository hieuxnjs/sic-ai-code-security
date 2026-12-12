# Bộ code demo Python

- `vulnerable_app.py`: 6 hàm **cố ý có lỗi** (kèm hàm an toàn tương ứng để so sánh) và 1 hàm dùng `eval`.
- `helpers.py`: file an toàn, không được gạch chân.
- `pricing.py`: hàm nghiệp vụ để demo **Sinh unit test** (`apply_discount` vi phạm quy tắc trong `samples/.assistant/rules.md`, test sẽ báo FAIL) và **Gợi ý tối ưu** (`find_duplicates` O(n²)).

| Hàm | Lỗi | CWE |
|---|---|---|
| `get_user_by_name` | Nối chuỗi vào câu SQL | CWE-89 |
| `ping_host` | Chạy lệnh shell với dữ liệu người dùng | CWE-78 |
| `load_session` | `pickle.loads` dữ liệu không tin cậy | CWE-502 |
| `read_report` | Path traversal | CWE-22 |
| `hash_password` | Băm mật khẩu bằng MD5 | CWE-327 |
| `calculate` | `eval` dữ liệu người dùng | CWE-95 |

Chỉ dùng để thử công cụ quét và quay video demo.
