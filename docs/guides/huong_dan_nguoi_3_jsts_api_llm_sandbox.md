# Hướng dẫn thao tác Repo — NGƯỜI 3: BẢO (Dữ liệu JS/TS, API, LLM & Sandbox)

> Đọc kèm [`00_quy_trinh_git_chung.md`](./00_quy_trinh_git_chung.md) và [`../04_chuan_output_du_lieu.md`](../04_chuan_output_du_lieu.md).

---

## 1. Bản đồ thư mục của Người 3

| Phân loại | Đường dẫn trong Repo | Quyền thao tác & Lưu ý |
|---|---|---|
| **Thư mục bạn SỞ HỮU (được tạo/sửa)** | `docs/openapi/` | Hợp đồng API `openapi.yaml` (nháp `v0.1` Tuần 1 → đóng băng `v1.0` cuối Tuần 2). |
| | `ai-service/app/main.py` & `routers/` | Khung FastAPI, `/health`, `/scan` giả (Tuần 1 — bàn giao `scan.py` cho Người 2 ở Tuần 2), và `routers/assist.py` (`/explain`, `/tests`, `/performance` ở Tuần 3). |
| | `ai-service/app/llm/` | Gọi LLM API, prompt templates, bộ lọc chuỗi bí mật (regex token/password/API key). |
| | `ai-service/app/sandbox/` | Docker sandbox chạy kiểm chứng unit test (`--network none`, giới hạn RAM/CPU/timeout). |
| | `ai-service/tests/` | File kiểm thử `test_api_mock.py`, `test_llm_filter.py`, `test_sandbox.py`. |
| | `data/scripts/p3_js/` | Script lọc, làm sạch, chia split dữ liệu JS/TS, thống kê token 512 + chạy Semgrep/ESLint. |
| | `notebooks/p3_js/` | Notebook khám phá dữ liệu, thống kê token & fine-tune JS/TS (xóa output trước khi commit). |
| | `reports/week1..4/p3_js/` | Báo cáo dữ liệu JS/TS, nhật ký fine-tune, kiểm thử hệ thống và độ trễ. |
| **Thư mục CHỈ ĐỌC / GỌI DÙNG** | `ml/` | Gọi `baseline_tfidf.py`, `train.py`, `evaluate.py` của Người 4. |
| | `ai-service/app/parser/` | Dùng `tree-sitter` của Người 2 để gom ngữ cảnh (class, chữ ký hàm được gọi, test có sẵn). |
| **Thư mục LOCAL (KHÔNG commit)** | `ai-service/.env` | Chứa `LLM_API_KEY` thật (chỉ sửa `.env.example` nếu thêm tên biến mới, TUYỆT ĐỐI không commit `.env`). |
| | `data/raw/`, `data/processed/`, `checkpoints/` | Lưu CVEfixes tải về, `data/processed/jsts.parquet` và model checkpoint. |

---

## 2. Quy ước nhánh Git của Người 3

Luôn tạo nhánh bắt đầu bằng `feat/p3-`:
- Tuần 1: `feat/p3-jsts-data-baseline`, `feat/p3-mock-ai-service-openapi`
- Tuần 2: `feat/p3-jsts-finetune-report`, `feat/p3-prompts-and-sandbox`, `feat/p3-openapi-v1`
- Tuần 3: `feat/p3-ondemand-endpoints-llm`
- Tuần 4: `feat/p3-system-testing-report`

```bash
git checkout main && git pull origin main
git checkout -b feat/p3-mock-ai-service-openapi
```

---

## 3. Thao tác cụ thể theo từng tuần

### Tuần 1: Dữ liệu JS/TS + AI Service giả & OpenAPI v0.1
1. **Nhận từ Người 4:** Tải file CVEfixes rút gọn đặt vào `data/raw/`.
2. **Xử lý dữ liệu JS/TS:**
   - Viết script trong `data/scripts/p3_js/` lọc hàm JavaScript & TypeScript, làm sạch, khử trùng lặp trước khi split, chia split theo `project` hoặc `commit_date`.
   - Thống kê tỉ lệ % hàm vượt quá 512 token (theo tokenizer UniXcoder).
   - Xuất đúng lược đồ 10 cột ra `data/processed/jsts.parquet`, upload lên Drive/Kaggle.
   - Chạy baseline Semgrep + ESLint security và `ml/baseline_tfidf.py`, nộp báo cáo tại `reports/week1/p3_js/data_and_baseline.md`.
3. **AI Service giả & Hợp đồng API:**
   - Viết `docs/openapi/openapi.yaml` bản `v0.1`.
   - Dựng FastAPI trong `ai-service/app/` với `GET /health`, `POST /scan`, `GET /scan/{id}` trả dữ liệu giả để Người 1 nối Plugin hello world vào Ngày 7.

### Tuần 2: Fine-tune JS/TS + Prompt, Sandbox & OpenAPI v1.0
- Chạy `ml/train.py` & `ml/evaluate.py` cho JS/TS trên Kaggle (thử nghiệm xử lý hàm dài); ghi kết quả vào `reports/week2/p3_js/`.
- Bàn giao `ai-service/app/routers/scan.py` sang cho Người 2 gắn Semgrep thật (tránh 2 người cùng sửa `scan.py`).
- Viết prompt bản đầu trong `ai-service/app/llm/` (phân tích ngữ cảnh ra JSON + sinh test) và dựng Docker sandbox chạy `pytest` trong `ai-service/app/sandbox/`.
- Cùng Người 4, 1, 2 chốt và đóng băng `docs/openapi/openapi.yaml` bản `v1.0`.

### Tuần 3: Hoàn thiện `/explain`, `/tests`, `/performance`
- Cài đặt 3 endpoint trong `ai-service/app/routers/assist.py`: gom ngữ cảnh bằng `parser/` + `.assistant/rules.md`, lọc chuỗi bí mật trước khi gọi LLM, gọi LLM 2 bước, chạy test trong sandbox (tự sửa lỗi cú pháp 1–2 lần), cache kết quả theo mã băm.

### Tuần 4: Kiểm thử hệ thống & Báo cáo an toàn AI
- Kiểm thử các tình huống biên (hết hạn mức LLM, file lỗi cú pháp, project lớn, hủy quét giữa chừng), đo độ trễ và ghi báo cáo vào `reports/week4/p3_js/`.

---

## 4. Điểm phối hợp cần nhớ
- **Bảo mật khóa API:** Luôn đặt khóa LLM trong `ai-service/.env` (đã gitignore). Trước mọi `git commit`, kiểm tra chắc chắn không lộ API key trong code hoặc notebook.
- **Với Mạnh (Người 2):** Bàn giao rõ `routers/scan.py` cuối Tuần 1 và dùng chung `app/parser/` ở Tuần 3.
- **Với Bằng (Người 1) & Hiếu (Người 4):** Mọi thay đổi trên `docs/openapi/openapi.yaml` phải thông báo cho cả nhóm trước khi merge.
