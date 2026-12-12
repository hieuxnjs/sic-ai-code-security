# Báo cáo Cuối khóa (Tuần 4) — Kiến trúc Hệ thống, Triển khai & Hướng phát triển

*Người phụ trách: Người 4 — Hiếu (ML Pipeline & DevOps) · Dự án: SIC Code Assistant · Ngày cập nhật: 13/12/2026*

---

## 1. Tổng quan Kiến trúc Hệ thống

Hệ thống **SIC Code Assistant** được thiết kế theo kiến trúc **2 luồng tách biệt hoàn toàn** giữa **Quét bảo mật tự động (100% Local)** và **Hỗ trợ theo yêu cầu (On-demand LLM + Docker Sandbox)**:

```
+------------------------+    HTTP / JSON     +---------------------------------------------+
| VS Code Plugin         | <----------------> | FastAPI AI Service (Docker, 127.0.0.1:8000) |
| (TypeScript Extension) |                    |  1. Parser  : tree-sitter (tách hàm + hash) |
| - Quét nền workspace   |                    |  2. Cache   : ProbCache theo mã băm hàm     |
| - Diagnostics gạch dòng|                    |  3. Scanner : Semgrep (25 luật cục bộ)      |
| - Tree View & QuickFix |                    |  4. Model   : E4 UniXcoder (CPU FP32)       |
| - Xác nhận giả định    |                    |  5. Ensemble: Cảnh báo 2 tầng (E6b / E6c)   |
+------------------------+                    |  6. XAI     : Line-Occlusion (top-N hàm)    |
                                              +-----------+----------------------+----------+
                                                          |                      |
                                         Chạy kiểm chứng  | (Local)              | HTTPS (Chỉ khi dev bấm lệnh,
                                         (--network none) v                      v  đã lọc chuỗi bí mật)
                                              +-----------------------+   +-----------------+
                                              | Docker Sandbox        |   | External LLM API|
                                              | (sic-sandbox-python:  |   | (Gemini Flash:  |
                                              |  RAM 256m, 0.5 CPU,   |   |  /explain,      |
                                              |  timeout 10s)         |   |  /tests, /perf) |
                                              +-----------------------+   +-----------------+
```

### Nguyên tắc thiết kế cốt lõi
1. **Riêng tư & Chạy Offline cho luồng quét:** Khi lập trình viên bấm *Scan Workspace*, toàn bộ quá trình tách hàm (`tree-sitter`), quét luật (`Semgrep` 25 luật nội bộ) và chấm điểm lỗ hổng (`E4 UniXcoder` FP32 trên CPU) chạy **100% local**, không gửi mã nguồn ra Internet.
2. **Trả kết quả 2 đợt (Progressive Results):** Đợt 1 trả cảnh báo nhanh từ `Semgrep` ngay lập tức; đợt 2 trả kết quả chấm điểm của `UniXcoder` + `Ensemble` + `XAI` (tính cho top-N hàm có điểm cao nhất) và hỗ trợ hủy giữa chừng (`DELETE /scan/{id}`).
3. **An toàn thực thi & Lọc bí mật:** Lệnh `/explain`, `/tests`, `/performance` chỉ gọi External LLM API khi dev chủ động bấm và đã đi qua bộ lọc chuỗi bí mật (`secrets_filter.py`). Unit test do LLM sinh ra chỉ được chạy kiểm chứng trong **Docker Sandbox** cô lập (`--network none`, giới hạn `256m` RAM, `0.5` CPU, timeout `10s`).

---

## 2. Tổng hợp Kết quả Thực nghiệm Toàn Dự án (E1 – E7)

*(Tổng hợp từ `reports/week1`, `reports/week2` và `reports/week3` của cả 4 thành viên; toàn bộ tuân thủ `SEED = 42`, khử trùng lặp SHA-256 trước khi chia `split` theo `project`, chỉ chọn ngưỡng trên `val`.)*

| Thí nghiệm | Phạm vi / Mô hình | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú triển khai |
|---|---|---:|---:|---:|---:|---:|---|
| **E1 (Luật tĩnh)** | Python (Bandit \| Semgrep) *(n=1,076)* | 0.3905 \| 0.5385 | 0.1981 \| 0.0169 | 0.2628 \| 0.0328 | — | — | Precision ổn nhưng bỏ sót >80–98% lỗi |
| **E1 (Luật tĩnh)** | Java (Semgrep registry \| local) *(n=1,377)* | 0.8857 \| 0.9639 | 0.0680 \| 0.1754 | 0.1263 \| 0.2968 | — | — | Rất ít báo nhầm nhưng Recall thấp |
| **E1 (Luật tĩnh)** | JS/TS (Semgrep \| ESLint) *(n=1,176)* | 0.522 \| 0.441 | 0.078 \| 0.243 | 0.136 \| 0.313 | — | — | Bộ luật offline JS bắt 7.8% |
| **E2 (TF-IDF + RF)** | Python \| Java \| JS/TS | 0.399 \| 0.339 \| 0.400 | 0.831 \| 0.991 \| 0.974 | 0.539 \| 0.505 \| 0.567 | 0.561 \| 0.624 \| 0.557 | 0.432 \| 0.529 \| 0.439 | Phải hạ ngưỡng rất thấp, báo nhầm nhiều |
| **E3 (UniXcoder riêng)** | Python (`thr=0.46`) \| Java (`thr=0.43`) | 0.4559 \| 0.4552 | 0.7367 \| 0.7917 | 0.5633 \| 0.5781 | 0.6209 \| 0.7347 | 0.4778 \| 0.6037 | Vượt E1 & E2 trên Python và Java |
| **E4 (UniXcoder chung)** | **Đa ngôn ngữ 4 langs (`thr=0.05`, n=3,629)** | **0.4239** | **0.8542** | **0.5667** | **0.6615** | **0.5192** | **Chốt triển khai chính** (JS ROC=0.6213, Java ROC=0.7406) |
| **E5 (CodeBERT chung)** | Đối chứng đa ngôn ngữ (`thr=0.05`, n=3,629) | 0.4244 | 0.8745 | 0.5714 | 0.6496 | 0.5113 | Cắt >512 token nhiều gấp 1.83× E4 (`25.7%` vs `14.1%`) |
| **E6b_and (Ensemble)** | `Semgrep` AND `E4 >= 0.70` *(n=3,629)* | **0.8909** | 0.0736 | 0.1360 | — | — | **Tầng `HIGH/CRITICAL`** (chỉ 12 FP, giảm 70.7% FP) |
| **E6c_fusion (Ensemble)** | `E4 + 0.1 * Semgrep >= 0.09` *(n=3,629)* | 0.4292 | 0.8152 | 0.5623 | **0.6633** | **0.5391** | **Tầng `MEDIUM/REVIEW`** (PR-AUC cao nhất, giảm 102 FP) |
| **E7 (LLM Zero-shot)** | `gemini-2.5-flash` *(mẫu con n=150)* | 0.6190 | 0.2364 | 0.3421 | 0.6191 | 0.4977 | Bỏ sót 76.4% lỗi, chậm (~610 ms + rate limit), gửi cloud |

---

## 3. Triển khai & Đóng gói (`ai-service/` + Docker)

### 3.1. Cấu hình triển khai đã chuẩn hóa
- **Mô hình đóng gói:** 1 checkpoint duy nhất **E4 (`microsoft/unixcoder-base` đa ngôn ngữ)** ở định dạng **FP32** (`480.47 MB`, độ trễ trung bình `256.95 ms/hàm` trên CPU). Không dùng Dynamic INT8 mặc định vì thử nghiệm Tuần 3 cho thấy INT8 làm tụt `ROC-AUC = -0.0666` và `PR-AUC = -0.1107`.
- **Hybrid Ensemble 2 tầng (`ai-service/app/scanner/ensemble.py`):**
  - `HIGH/CRITICAL` (`E6b_and`): Semgrep phát hiện **VÀ** `ai_prob >= 0.70` → đẩy lên đầu Tree View.
  - `MEDIUM/REVIEW` (`E6c_fusion`): `ai_prob + 0.1 * semgrep_score >= 0.09` (hoặc ngưỡng riêng từng ngôn ngữ nếu nạp checkpoint riêng).
- **Lệnh triển khai chuẩn từ thư mục gốc repo:**
  1. Đặt nội dung `e4_unixcoder_multilang/best_model/` vào `checkpoints/unixcoder_best/`.
  2. Tạo `ai-service/.env` từ `ai-service/.env.example` và điền `LLM_API_KEY`.
  3. Build image sandbox (1 lần): `docker build -t sic-sandbox-python:latest ai-service/sandbox_image`.
  4. Khởi chạy AI Service: `docker compose up --build` (chỉ bind `127.0.0.1:8000`, giới hạn `mem_limit: 4g`).

### 3.2. Trạng thái kiểm thử đóng gói
- Unit test tự động (`ai-service/tests/`): **`29 passed, 5 skipped`** (kiểm tra `/health`, `/parse`, `/scan`, cache `code_hash`, E6 2 tầng, `/explain`, `/tests`, `/performance`, lọc bí mật).
- Kiểm thử end-to-end Docker Compose + `.vsix` trên máy sạch với checkpoint thật: `[PENDING — chờ chép checkpoint e4_unixcoder_multilang/best_model vào checkpoints/unixcoder_best/ để chạy xác minh trực tiếp]`.

---

## 4. Hạn chế hiện tại & Hướng phát triển

### Hạn chế đã ghi nhận trung thực
1. **Phạm vi mức hàm & giới hạn `512` token:** Mô hình chỉ phân tích từng hàm đơn lẻ (tối đa 512 token, `head_tail` 256+256), nên chưa bắt được lỗi phụ thuộc luồng dữ liệu qua nhiều hàm hoặc nhiều file (*inter-procedural / cross-file taint analysis*).
2. **Độ nhiễu nhãn từ `CVEfixes` & hiện tượng *overconfidence*:** Nhãn `before_change`/`after_change` là nhãn xấp xỉ, và `eval_loss` tăng qua các epoch làm xác suất bị đẩy sát `0`/`1` (buộc phải dùng ngưỡng `0.05` trên tập `val`), đồng thời khiến XAI *Line-Occlusion* kém nhạy ở các hàm bão hòa (`p ≈ 0.9997`).
3. **Chạy test kiểm chứng tự động:** Sandbox hiện hỗ trợ đầy đủ cho Python (`pytest`); Java (`JUnit`) và JS/TS (`Jest`) mới dừng ở mức sinh test và gợi ý.

### Hướng phát triển tiếp theo
1. **Hiệu chuẩn xác suất & Tối ưu CPU không mất độ chính xác:** Áp dụng **Temperature Scaling** trên tập `val` để xử lý *overconfidence*, và xuất sang **ONNX Runtime FP32** hoặc **Quantization-Aware Training (QAT)** (giữ nguyên tầng `classifier` ở FP32) để giảm dung lượng và độ trễ CPU.
2. **Phân tích ngữ cảnh rộng hơn:** Bổ sung đồ thị gọi hàm (*Call Graph*) từ `tree-sitter` hoặc tích hợp Semgrep Pro / Joern để theo dõi luồng dữ liệu liên hàm.
3. **Mở rộng Sandbox & IDE:** Thêm Docker sandbox chạy `Jest` và `JUnit`, tự động vòng lặp sửa test lỗi cú pháp và đo độ bao phủ (*coverage*).
