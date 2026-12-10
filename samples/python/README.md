# Bộ code demo Python

- `vulnerable_app.py`: 6 hàm **cố ý có lỗi** (kèm hàm an toàn tương ứng để so sánh) và 1 hàm dùng `eval`.
- `helpers.py`: file an toàn, không được gạch chân.

| Hàm | Lỗi | CWE |
|---|---|---|
| `get_user_by_name` | Nối chuỗi vào câu SQL | CWE-89 |
| `ping_host` | Chạy lệnh shell với dữ liệu người dùng | CWE-78 |
| `load_session` | `pickle.loads` dữ liệu không tin cậy | CWE-502 |
| `read_report` | Path traversal | CWE-22 |
| `hash_password` | Băm mật khẩu bằng MD5 | CWE-327 |
| `calculate` | `eval` dữ liệu người dùng | CWE-95 |

Chỉ dùng để thử công cụ quét và quay video demo.
