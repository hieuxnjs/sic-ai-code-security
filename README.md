# SIC Code Assistant

**Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu mã nguồn** cho **Python, Java, JavaScript/TypeScript** — Đồ án cuối khóa Samsung Innovation Campus (AI).

---

## 1. Kiến trúc hệ thống

```
+------------------------+    HTTP / JSON     +---------------------------------------------+
| VS Code Plugin         | <----------------> | FastAPI AI Service (Local / Docker)         |
| (TypeScript Extension) |                    |  - Parser  : tree-sitter (tách hàm + hash)  |
| - Quét nền cả project  |                    |  - Scanner : Semgrep (quét luật nhanh)      |
| - Diagnostics gạch dòng|                    |  - Model   : UniXcoder fine-tune (CPU)      |
| - Tree View & QuickFix |                    |  - Ensemble + XAI + Cache theo mã băm hàm   |
+------------------------+                    +-----------+----------------------+----------+
                                                          |                      |
                                         Chạy kiểm chứng  | (Local)              | HTTPS (Chỉ khi dev bấm lệnh,
                                         (--network none) v                      v  đã lọc chuỗi bí mật)
                                              +-----------------------+   +-----------------+
                                              | Docker Sandbox        |   | External LLM API|
                                              | (Chạy unit test cô lập|   | (/explain,      |
                                              |  giới hạn RAM/timeout)|   |  /tests, /perf) |
                                              +-----------------------+   +-----------------+
```

- **Luồng quét bảo mật tự động (100% Local):** Plugin gửi các file mã nguồn về AI Service (`POST /scan`). `tree-sitter` tách project thành từng hàm; **Semgrep** trả cảnh báo đợt 1 tức thì; mô hình **UniXcoder** fine-tune trên `CVEfixes` chấm xác suất lỗ hổng mức hàm (tối đa 512 token) trả đợt 2, kết hợp Ensemble & XAI tô sáng dòng đáng ngờ.
- **Luồng hỗ trợ theo yêu cầu (On-demand cho 1 hàm):** Khi lập trình viên bấm chuột phải chọn *Giải thích lỗi*, *Sinh unit test* hoặc *Gợi ý tối ưu*, AI Service dựng gói ngữ cảnh bằng `tree-sitter`, lọc chuỗi bí mật, gọi LLM API phân tích giả định để dev xác nhận rồi sinh và chạy kiểm chứng unit test trong **Docker Sandbox**.

---

## 2. Phân công thành viên & Hướng dẫn thao tác

| Vai trò | Thành viên | Mảng phụ trách xuyên suốt | Hướng dẫn thao tác Repo |
|---|---|---|---|
| **Người 1** | **Bằng** | Dữ liệu & fine-tune **Python**, phát triển **Plugin VS Code** (`.vsix`) | [`docs/guides/huong_dan_nguoi_1_python_plugin.md`](docs/guides/huong_dan_nguoi_1_python_plugin.md) |
| **Người 2** | **Mạnh** | Dữ liệu & fine-tune **Java**, bộ tách hàm **`tree-sitter`**, endpoint **`/scan` & Ensemble** | [`docs/guides/huong_dan_nguoi_2_java_treesitter_scan.md`](docs/guides/huong_dan_nguoi_2_java_treesitter_scan.md) |
| **Người 3** | **Bảo** | Dữ liệu & fine-tune **JS/TS**, hợp đồng **OpenAPI**, **LLM prompts & Docker Sandbox** | [`docs/guides/huong_dan_nguoi_3_jsts_api_llm_sandbox.md`](docs/guides/huong_dan_nguoi_3_jsts_api_llm_sandbox.md) |
| **Người 4** | **Hiếu** | Trích xuất **CVEfixes**, **ML Pipeline (`ml/`)**, mô hình chung, **XAI, tối ưu CPU & Docker DevOps** | [`docs/guides/huong_dan_nguoi_4_model_pipeline_docker.md`](docs/guides/huong_dan_nguoi_4_model_pipeline_docker.md) |

---

## 3. Cấu trúc Repository

```
sic-ai-code-security/
├── GEMINI.md           # Quy tắc chuẩn dữ liệu & kỷ luật ML bắt buộc cho AI Agent
├── data/               # Script trích xuất & thống kê dữ liệu (dữ liệu nặng lưu ngoài Git)
├── ml/                 # Pipeline huấn luyện, baseline TF-IDF và đánh giá mô hình
├── ai-service/         # Backend FastAPI (routers, parser, scanner, model, llm, sandbox)
├── plugin/             # VS Code Extension (TypeScript)
├── docs/               # Tài liệu kiến trúc, kế hoạch 4 tuần, chuẩn dữ liệu, OpenAPI, ghi chú họp
├── notebooks/          # Notebook thí nghiệm riêng theo từng thành viên (p1..p4)
├── reports/            # Báo cáo kết quả & bảng số liệu theo tuần (week1..week4)
├── samples/            # Code mẫu dùng để kiểm thử luồng quét và demo
└── tools/              # Script tiện ích dùng chung
```

### Tài liệu tham chiếu nhanh
- Tổng quan hệ thống: [docs/01_tong_quan_he_thong.md](docs/01_tong_quan_he_thong.md)
- Kế hoạch 4 tuần: [docs/02_ke_hoach_4_tuan.md](docs/02_ke_hoach_4_tuan.md)
- Quy trình luồng xử lý & mô hình: [docs/03_quy_trinh_model_va_luong_xu_ly.md](docs/03_quy_trinh_model_va_luong_xu_ly.md)
- Chuẩn output dữ liệu 10 cột: [docs/04_chuan_output_du_lieu.md](docs/04_chuan_output_du_lieu.md) và [data/README.md](data/README.md)
- Báo cáo tổng hợp & kịch bản slide: [docs/06_bao_cao_tong_hop_slide.md](docs/06_bao_cao_tong_hop_slide.md). Chi tiết tại:  [SLIDES_sic-code-assistant/README.md](SLIDES_sic-code-assistant/README.md)

---

## 4. Quy ước nhánh Git & Làm việc nhóm

Xem hướng dẫn lệnh chi tiết tại [`docs/guides/00_quy_trinh_git_chung.md`](docs/guides/00_quy_trinh_git_chung.md):

1. **Nhánh chính & nhánh tính năng:**
   - Nhánh ổn định: `main` (**không push thẳng lên `main`**).
   - Nhánh làm việc theo thành viên: **`feat/p1-*`** (Bằng), **`feat/p2-*`** (Mạnh), **`feat/p3-*`** (Bảo), **`feat/p4-*`** (Hiếu) — ví dụ: `feat/p1-python-dataset`, `feat/p2-treesitter-parser`, `feat/p3-openapi-mock`, `feat/p4-ml-pipeline`.
   - Hoàn thành mỗi đầu việc → mở **Pull Request** vào `main` và kiểm tra theo mẫu `.github/pull_request_template.md`.
2. **Không đưa lên Git:** File dữ liệu (`*.parquet`, `*.csv`, `*.db`, `*.sqlite`), trọng số mô hình (`checkpoints/`, `outputs/`, `*.pt`, `*.bin`, `*.safetensors`, `*.onnx`), thư mục cài đặt (`node_modules/`, `.venv/`) và biến môi trường chứa khóa bí mật (`.env`).
3. **Jupyter Notebook:** Mỗi người làm trong thư mục con của mình và xóa sạch output trước khi commit.
