# Hướng dẫn thao tác Repo — NGƯỜI 1: BẰNG (Dữ liệu Python & Plugin VS Code)

> Đọc kèm [`00_quy_trinh_git_chung.md`](./00_quy_trinh_git_chung.md) và [`../04_chuan_output_du_lieu.md`](../04_chuan_output_du_lieu.md).

---

## 1. Bản đồ thư mục của Người 1

| Phân loại | Đường dẫn trong Repo | Quyền thao tác & Lưu ý |
|---|---|---|
| **Thư mục bạn SỞ HỮU (được tạo/sửa)** | `plugin/` | Toàn bộ mã nguồn VS Code Extension (TypeScript). |
| | `data/scripts/p1_python/` | Script lọc, làm sạch, khử trùng lặp, chia split dữ liệu Python + chạy Bandit/Semgrep. |
| | `notebooks/p1_python/` | Notebook khám phá dữ liệu & fine-tune Python (xóa output trước khi commit). |
| | `reports/week1..4/p1_python/` | Báo cáo dữ liệu, baseline và nhật ký thí nghiệm Python hàng tuần. |
| | `samples/` | Bộ code demo Python có lỗi mẫu (phối hợp chung). |
| **Thư mục CHỈ ĐỌC / GỌI DÙNG** | `ml/` | Gọi `baseline_tfidf.py`, `train.py`, `evaluate.py` của Người 4 (không tự sửa code chung). |
| | `docs/openapi/` | Đọc `openapi.yaml` (của Người 3) để gọi đúng API từ Plugin. |
| **Thư mục LOCAL (KHÔNG commit)** | `data/raw/`, `data/processed/` | Lưu file CVEfixes tải về và `data/processed/python.parquet` (upload lên Drive/Kaggle). |
| | `checkpoints/`, `plugin/node_modules/`, `plugin/*.vsix` | Lưu model fine-tune và bản đóng gói `.vsix` ngoài Git. |

---

## 2. Quy ước nhánh Git của Người 1

Luôn tạo nhánh bắt đầu bằng `feat/p1-`:
- Tuần 1: `feat/p1-python-data-baseline`, `feat/p1-plugin-hello-world`
- Tuần 2: `feat/p1-python-finetune-report`, `feat/p1-plugin-workspace-scan`
- Tuần 3: `feat/p1-plugin-treeview-actions`
- Tuần 4: `feat/p1-plugin-polish-docs`

```bash
git checkout main && git pull origin main
git checkout -b feat/p1-python-data-baseline
```

---

## 3. Thao tác cụ thể theo từng tuần

### Tuần 1: Dữ liệu Python + Plugin Hello World
1. **Nhận từ Người 4:** Tải file CVEfixes rút gọn (link trong `data/README.md`) đặt vào `data/raw/`.
2. **Xử lý dữ liệu Python:**
   - Viết script trong `data/scripts/p1_python/` lọc hàm Python + bổ sung SecurityEval/PySecDB, làm sạch, khử trùng lặp trước khi split, chia `train/val/test` theo `project` hoặc `commit_date`.
   - Xuất đúng lược đồ 10 cột ra `data/processed/python.parquet` (và `python_external.parquet` nếu tách tập kiểm tra phụ), upload lên Drive/Kaggle nhóm.
   - Chạy baseline Bandit + Semgrep và `ml/baseline_tfidf.py`, ghi đầy đủ báo cáo vào `reports/week1/p1_python/data_and_baseline.md`.
3. **Khung Plugin VS Code:**
   - Khởi tạo dự án TypeScript VS Code Extension ngay trong thư mục `plugin/`.
   - Cài đặt lệnh `Scan`, gọi `GET /health` tới AI Service giả của Người 3, gạch chân dòng cố định bằng `DiagnosticCollection` (nhấn `F5` trong VS Code để mở Extension Development Host kiểm tra).

### Tuần 2: Fine-tune Python + Quét nhiều file
- Chạy `ml/train.py` & `ml/evaluate.py` cho `python.parquet` trên Kaggle; lưu checkpoint lên Drive/Kaggle và ghi kết quả vào `reports/week2/p1_python/`.
- Cập nhật `plugin/`: dùng `workspace.findFiles` duyệt file (bỏ `node_modules`, `venv`, `.venv`, `target`, `.git`), gửi lô tới `POST /scan` theo `docs/openapi/openapi.yaml`, hiển thị gạch chân trên nhiều file.
- Soạn code Python có lỗi mẫu đặt vào `samples/python/`.

### Tuần 3: Hoàn thiện giao diện & Luồng theo yêu cầu
- Cập nhật `plugin/`: thêm Tree View theo file/mức rủi ro, thanh tiến trình (`withProgress`) + nút Hủy (`DELETE /scan/{id}`), menu chuột phải / Quick Fix gọi `/explain`, `/tests`, `/performance` và hộp thoại xác nhận JSON giả định ngữ cảnh.

### Tuần 4: Đóng gói `.vsix` & Báo cáo
- Tinh chỉnh thông báo lỗi trong `plugin/`, viết hướng dẫn cài đặt vào `plugin/README.md`.
- Đóng gói bằng `npx @vscode/vsce package` để xuất file `.vsix` (lưu lên Drive/GitHub Release, không commit file `.vsix` vào Git).

---

## 4. Điểm phối hợp cần nhớ
- **Với Hiếu (Người 4):** Giao `python.parquet` đúng chuẩn 10 cột trước Ngày 6–7 Tuần 1; nhận bộ script `ml/` để chạy fine-tune.
- **Với Bảo (Người 3):** Bám sát `docs/openapi/openapi.yaml` cho `/health`, `/scan`, `/explain`, `/tests`, `/performance`.
- **Với Mạnh (Người 2):** Kiểm thử hiển thị kết quả `/scan` thật (Semgrep đợt 1 → Mô hình đợt 2).
