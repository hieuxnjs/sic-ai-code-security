# Hướng dẫn thao tác Repo — NGƯỜI 2: MẠNH (Dữ liệu Java, tree-sitter & `/scan`)

> Đọc kèm [`00_quy_trinh_git_chung.md`](./00_quy_trinh_git_chung.md) và [`../04_chuan_output_du_lieu.md`](../04_chuan_output_du_lieu.md).

---

## 1. Bản đồ thư mục của Người 2

| Phân loại | Đường dẫn trong Repo | Quyền thao tác & Lưu ý |
|---|---|---|
| **Thư mục bạn SỞ HỮU (được tạo/sửa)** | `ai-service/app/parser/` | Module `tree-sitter` tách hàm (`extract_functions`) cho Python, Java, JS/TS. |
| | `ai-service/app/scanner/` | Bao bọc Semgrep CLI, cache theo mã băm hàm, logic ensemble mô hình + Semgrep. |
| | `ai-service/app/routers/scan.py` | Endpoint `/scan`, `/scan/{id}` thật từ Tuần 2–3 (nhận bàn giao từ bản mock Tuần 1 của Người 3). |
| | `ai-service/tests/` | File kiểm thử `test_parser.py`, `test_scanner.py`. |
| | `data/scripts/p2_java/` | Script lọc, làm sạch, khử trùng lặp, chia split dữ liệu Java + chạy Semgrep/SpotBugs. |
| | `notebooks/p2_java/` | Notebook khám phá dữ liệu & fine-tune Java (xóa output trước khi commit). |
| | `reports/week1..4/p2_java/` | Báo cáo dữ liệu Java, nhật ký fine-tune, bảng ensemble E6, đánh giá cuối E1–E8 & model card. |
| **Thư mục CHỈ ĐỌC / GỌI DÙNG** | `ml/` | Gọi `baseline_tfidf.py`, `train.py`, `evaluate.py` của Người 4. |
| | `ai-service/app/model/` | Gọi hàm `predict(code, language)` và `explain_lines()` do Người 4 cung cấp ở Tuần 3. |
| | `docs/openapi/` | Tuân thủ đúng schema response của `/scan` trong `openapi.yaml`. |
| **Thư mục LOCAL (KHÔNG commit)** | `data/raw/`, `data/processed/` | Lưu CVEfixes tải về và `data/processed/java.parquet` (upload lên Drive/Kaggle). |
| | `checkpoints/`, `target/`, `*.jar` | Trọng số mô hình Java và thư mục build khi chạy thử project Java. |

---

## 2. Quy ước nhánh Git của Người 2

Luôn tạo nhánh bắt đầu bằng `feat/p2-`:
- Tuần 1: `feat/p2-java-data-baseline`, `feat/p2-treesitter-extractor`
- Tuần 2: `feat/p2-java-finetune-report`, `feat/p2-scan-semgrep-endpoint`
- Tuần 3: `feat/p2-scan-model-ensemble`
- Tuần 4: `feat/p2-final-evaluation-reports`

```bash
git checkout main && git pull origin main
git checkout -b feat/p2-treesitter-extractor
```

---

## 3. Thao tác cụ thể theo từng tuần

### Tuần 1: Dữ liệu Java + Bộ tách hàm `tree-sitter`
1. **Nhận từ Người 4:** Tải file CVEfixes rút gọn đặt vào `data/raw/`.
2. **Xử lý dữ liệu Java:**
   - Viết script trong `data/scripts/p2_java/` lọc hàm Java (+ tham khảo Vul4J / OWASP Benchmark làm `java_external.parquet`), làm sạch, khử trùng lặp trước khi split, chia split theo `project` hoặc `commit_date`.
   - Xuất đúng lược đồ 10 cột ra `data/processed/java.parquet`, upload lên Drive/Kaggle.
   - Chạy baseline Semgrep (+ SpotBugs nếu có) và `ml/baseline_tfidf.py`, nộp báo cáo tại `reports/week1/p2_java/data_and_baseline.md`.
3. **Module `tree-sitter`:**
   - Cài đặt trong `ai-service/app/parser/` hàm `extract_functions(source, language)` hỗ trợ Python, Java, JS/TS, trả về danh sách hàm gồm: `function_name`, `start_line`, `end_line`, `code`, `code_hash`.
   - Viết unit test trong `ai-service/tests/test_parser.py` chạy trên file mẫu ở `samples/`.

### Tuần 2: Fine-tune Java + `/scan` thật với Semgrep
- Chạy `ml/train.py` & `ml/evaluate.py` cho Java trên Kaggle; ghi kết quả vào `reports/week2/p2_java/`.
- Thay logic giả trong `ai-service/app/routers/scan.py` và `ai-service/app/scanner/` bằng luồng thật: tạo `scan_id` chạy nền, gọi `extract_functions`, tra cache theo `code_hash`, gọi Semgrep CLI và trả kết quả đúng chuẩn `docs/openapi/openapi.yaml`.

### Tuần 3: Ghép mô hình vào `/scan` & Ensemble (E6)
- Nối `predict(code, language)` và `explain_lines()` từ `ai-service/app/model/` (của Người 4) vào `/scan` (trả Semgrep đợt 1, mô hình đợt 2, hỗ trợ hủy job `DELETE /scan/{id}`).
- Cài đặt logic Ensemble (mô hình + Semgrep), đánh giá thí nghiệm E6 và phân tích lỗi báo nhầm / bỏ sót vào `reports/week3/p2_java/`.

### Tuần 4: Quét dự án thật & Tổng hợp đánh giá cuối
- Quét thử các dự án thật, kiểm tra thủ công top-20 cảnh báo mỗi dự án, hoàn thiện bảng biểu E1–E8 và model card trong `reports/week4/p2_java/`.

---

## 4. Điểm phối hợp cần nhớ
- **Với Bảo (Người 3):** Thống nhất cấu trúc dữ liệu của `ai-service/app/parser/` từ cuối Tuần 1 để Bảo tái sử dụng `tree-sitter` dựng gói ngữ cảnh sinh unit test; bám sát `openapi.yaml` khi nâng cấp `scan.py` từ bản mock lên bản thật.
- **Với Hiếu (Người 4):** Giao `java.parquet` đúng chuẩn 10 cột ở Tuần 1; phối hợp ghép `predict()` vào `scanner/` ở đầu Tuần 3.
- **Với Bằng (Người 1):** Đảm bảo `/scan/{id}` trả đúng số dòng `start_line`, `end_line`, `suspicious_lines` để Plugin gạch chân chính xác.
