# SIC Code Assistant

Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu mã nguồn (**Python, Java, JavaScript/TypeScript**). Dự án cuối khóa Samsung Innovation Campus (AI).

---

## 1. Tài liệu cốt lõi
- [`docs/01_tong_quan_he_thong.md`](docs/01_tong_quan_he_thong.md) — Tổng quan hệ thống, yêu cầu và kiến trúc.
- [`docs/02_ke_hoach_4_tuan.md`](docs/02_ke_hoach_4_tuan.md) — Kế hoạch 4 tuần và phân công chi tiết.
- [`docs/03_quy_trinh_model_va_luong_xu_ly.md`](docs/03_quy_trinh_model_va_luong_xu_ly.md) — Luồng xử lý VS Code ↔ AI Service và quy trình huấn luyện mô hình.
- [`docs/04_chuan_output_du_lieu.md`](docs/04_chuan_output_du_lieu.md) — Chuẩn lược đồ 10 cột `.parquet` và mẫu báo cáo dữ liệu/baseline.
- [`docs/openapi/`](docs/openapi/README.md) — Hợp đồng OpenAPI giữa Plugin và AI Service.

---

## 2. Hướng dẫn thao tác Repo cho từng thành viên
- **Quy trình Git chung (đọc đầu tiên):** [`docs/guides/00_quy_trinh_git_chung.md`](docs/guides/00_quy_trinh_git_chung.md)
- **Người 1 – Bằng** (Dữ liệu Python & Plugin VS Code): [`docs/guides/huong_dan_nguoi_1_python_plugin.md`](docs/guides/huong_dan_nguoi_1_python_plugin.md)
- **Người 2 – Mạnh** (Dữ liệu Java, `tree-sitter` & `/scan`): [`docs/guides/huong_dan_nguoi_2_java_treesitter_scan.md`](docs/guides/huong_dan_nguoi_2_java_treesitter_scan.md)
- **Người 3 – Bảo** (Dữ liệu JS/TS, API, LLM & Sandbox): [`docs/guides/huong_dan_nguoi_3_jsts_api_llm_sandbox.md`](docs/guides/huong_dan_nguoi_3_jsts_api_llm_sandbox.md)
- **Người 4 – Hiếu** (Pipeline mô hình, XAI & Đóng gói Docker): [`docs/guides/huong_dan_nguoi_4_model_pipeline_docker.md`](docs/guides/huong_dan_nguoi_4_model_pipeline_docker.md)

---

## 3. Cấu trúc thư mục
```
sic-ai-code-security/
├── data/               # Script xử lý dữ liệu theo người (data/raw & data/processed lưu local, KHÔNG lên Git)
├── checkpoints/        # Nơi đặt checkpoint mô hình ở local (KHÔNG lên Git)
├── ml/                 # Pipeline huấn luyện & đánh giá dùng chung (baseline_tfidf.py, train.py, evaluate.py)
├── notebooks/          # Notebook thí nghiệm (tách riêng p1_python, p2_java, p3_js, p4_model)
├── ai-service/         # Backend FastAPI (routers, parser, scanner, model, llm, sandbox)
├── plugin/             # VS Code Extension (TypeScript)
├── samples/            # Code mẫu có lỗi / an toàn để kiểm thử và demo
├── docs/               # Tài liệu thiết kế, chuẩn dữ liệu, OpenAPI và hướng dẫn thành viên
├── reports/            # Báo cáo kết quả hàng tuần (week1..week4 / p1..p4)
└── tools/              # Script tiện ích dùng chung
```

---

## 4. Quy ước làm việc bắt buộc
- **Không push thẳng lên `main`:** Tạo nhánh theo vai trò `p1/...`, `p2/...`, `p3/...`, `p4/...` rồi mở Pull Request.
- **Commit nhỏ, thông điệp rõ ràng**, làm đúng trong thư mục mình phụ trách để tránh xung đột code.
- **Không đưa lên Git:** dữ liệu lớn (`.parquet`, `.sqlite`, `.db`), checkpoint mô hình (`.pt`, `.bin`, `.safetensors`, `.onnx`), khóa API, file `.env`, `node_modules/`, file `.vsix`. Xem [`data/README.md`](data/README.md) để lấy link lưu trữ ngoài Git.
- **Jupyter Notebook:** Mỗi người chỉ sửa trong thư mục con của mình và xóa sạch output trước khi commit.
