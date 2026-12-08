# Hướng dẫn thao tác Repo — NGƯỜI 4: HIẾU (Pipeline mô hình, XAI & Đóng gói Docker)

> Đọc kèm [`00_quy_trinh_git_chung.md`](./00_quy_trinh_git_chung.md) và [`../04_chuan_output_du_lieu.md`](../04_chuan_output_du_lieu.md).

---

## 1. Bản đồ thư mục của Người 4

| Phân loại | Đường dẫn trong Repo | Quyền thao tác & Lưu ý |
|---|---|---|
| **Thư mục bạn SỞ HỮU (được tạo/sửa)** | `ml/` | Toàn bộ pipeline `baseline_tfidf.py`, `train.py`, `evaluate.py` và `ml/configs/`. |
| | `data/scripts/p4_cvefixes/` | Script tải/trích xuất CVEfixes rút gọn, kiểm tra schema & gộp `all_languages.parquet`. |
| | `data/README.md` | Quản lý danh mục link Drive/Kaggle chứa dữ liệu rút gọn, dữ liệu sạch và checkpoint. |
| | `ai-service/app/model/` | Hàm `predict(code, language)`, XAI `explain_lines()`, tối ưu suy luận CPU / ONNX. |
| | `Dockerfile`, `docker-compose.yml` | Cấu hình đóng gói AI Service chạy ổn định trên máy demo và máy sạch (Tuần 3–4). |
| | `tools/` | Script tiện ích cho cả nhóm (VD: `validate_dataset.py` kiểm tra file `.parquet` 10 cột). |
| | `notebooks/p4_model/` | Notebook khảo sát CVEfixes, mô hình chung E4, CodeBERT E5, XAI, LLM zero-shot E7. |
| | `reports/week1..4/p4_model/` | Ghi chú chọn mô hình, bảng tổng hợp E1–E5, kết quả XAI/độ trễ CPU/E7. |
| **Thư mục PHỐI HỢP** | `ai-service/app/main.py` & `routers/health.py` | Phối hợp với Người 3 để nạp mô hình 1 lần khi startup và báo trạng thái model ở `/health`. |
| | `docs/openapi/` | Cùng Người 3 chốt và đóng băng `openapi.yaml` bản `v1.0` cuối Tuần 2. |
| **Thư mục LOCAL (KHÔNG commit)** | `data/raw/`, `data/processed/`, `checkpoints/` | Lưu DB gốc CVEfixes, các file `.parquet` và toàn bộ trọng số mô hình (`.pt`, `.safetensors`, `.onnx`). |

---

## 2. Quy ước nhánh Git của Người 4

Luôn tạo nhánh bắt đầu bằng `feat/p4-`:
- Tuần 1: `feat/p4-repo-setup-and-guides`, `feat/p4-cvefixes-extract`, `feat/p4-ml-training-pipeline`
- Tuần 2: `feat/p4-multilang-model-predict`
- Tuần 3: `feat/p4-xai-cpu-docker`
- Tuần 4: `feat/p4-clean-deploy-and-slides`

```bash
git checkout main && git pull origin main
git checkout -b feat/p4-ml-training-pipeline
```

---

## 3. Thao tác cụ thể theo từng tuần

### Tuần 1: CVEfixes rút gọn (Đường găng) + Khung Pipeline `ml/`
1. **Xuất CVEfixes rút gọn (Hạn hết Ngày 2):**
   - Viết script trong `data/scripts/p4_cvefixes/` trích xuất hàm Python, Java, JS/TS kèm CVE/CWE/project/commit_date từ CVEfixes.
   - Upload file rút gọn lên Drive/Kaggle và cập nhật link + giấy phép vào `data/README.md` để Người 1, 2, 3 tải về.
2. **Chốt mô hình & Viết bộ script `ml/` (Ngày 3–5):**
   - Ghi chú so sánh CodeBERT, UniXcoder, CodeT5+ vào `reports/week1/p4_model/model_selection_and_pipeline.md`.
   - Hoàn thiện `ml/baseline_tfidf.py`, `ml/train.py`, `ml/evaluate.py` (đọc đúng 10 cột chuẩn trong `docs/04_chuan_output_du_lieu.md`) và viết thêm `tools/validate_dataset.py` nếu cần kiểm tra nhanh dữ liệu của 3 bạn.
   - Tự test chạy thông bằng dữ liệu mẫu nhỏ trước Ngày 6.
3. **Ghép dữ liệu cuối tuần (Ngày 6–7):**
   - Hỗ trợ 3 bạn chạy TF-IDF và fine-tune thử 1 epoch; gộp 3 file thành `data/processed/all_languages.parquet` và chạy kiểm tra toàn pipeline.

### Tuần 2: Mô hình chung (E4), CodeBERT (E5) & Hàm `predict()`
- Huấn luyện mô hình chung 3 ngôn ngữ (E4) và thử CodeBERT (E5); tổng hợp bảng so sánh E1–E5 vào `reports/week2/p4_model/`.
- Đóng gói hàm `predict(code, language)` trong `ai-service/app/model/` bọc checkpoint + tokenizer; cùng Người 3 khóa `openapi.yaml` v1.0.

### Tuần 3: XAI, Tối ưu CPU, Thí nghiệm E7 & Docker
- Viết `explain_lines()` trong `ai-service/app/model/` xác định dòng đáng ngờ (attention hoặc SHAP/LIME) để Người 2 nối vào `/scan`.
- Đo độ trễ suy luận trên CPU; áp dụng lượng tử hóa động hoặc xuất ONNX nếu chậm.
- Chạy thí nghiệm E7 (LLM zero-shot trên mẫu con tập `test`).
- Viết `Dockerfile` và `docker-compose.yml` cho AI Service, tích hợp nạp model khi khởi động và kiểm tra `/health` trên máy demo.

### Tuần 4: Kiểm tra cài đặt trên máy sạch & Slide bảo vệ
- Thử dựng toàn bộ Docker AI Service + model checkpoint trên một máy sạch (kết hợp bản `.vsix` của Người 1), điều phối sửa lỗi tích hợp, hoàn thiện slide và phần báo cáo kiến trúc/triển khai.

---

## 4. Điểm phối hợp cần nhớ
- **Vai trò điều phối kỹ thuật:** Bạn giữ chuẩn đầu vào dữ liệu (`docs/04_chuan_output_du_lieu.md`), chuẩn script `ml/` và bản đóng gói Docker cuối cùng — nên review kỹ các PR đụng vào `ai-service/` và `reports/`.
- **Với Bằng, Mạnh, Bảo (Người 1, 2, 3 - Tuần 1):** Giao file CVEfixes rút gọn sớm nhất có thể và chốt rõ cách gọi CLI của `ml/train.py`, `ml/evaluate.py`.
- **Với Mạnh (Người 2 - Tuần 3):** Thống nhất chữ ký hàm `predict(code, language)` và `explain_lines(code, language)` trước khi Mạnh gắn vào `/scan`.
