# GEMINI.md — Quy tắc bắt buộc cho AI Agent trong dự án SIC Code Assistant

Tài liệu này định nghĩa các quy chuẩn kỹ thuật, lược đồ dữ liệu và nguyên tắc Machine Learning / Bảo mật bắt buộc mà mọi AI Agent phải tuân thủ khi đọc, sinh hoặc sửa code trong repository này.

---

## 1. Bối cảnh & Kiến trúc hệ thống

- **Tên đồ án:** Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu mã nguồn (Đồ án cuối khóa Samsung Innovation Campus - AI).
- **Kiến trúc 2 luồng tách biệt:**
  1. **Luồng quét bảo mật tự động (100% Local):** `VS Code Plugin (TypeScript)` $\leftrightarrow$ `FastAPI AI Service (Python)` sử dụng `tree-sitter` (tách hàm + mã băm) + `Semgrep` (quét luật, trả kết quả đợt 1) + `UniXcoder` fine-tune trên CPU (chấm xác suất lỗ hổng mức hàm tối đa 512 token, trả kết quả đợt 2) + Ensemble & XAI.
  2. **Luồng hỗ trợ theo yêu cầu (On-demand cho 1 hàm):** Giải thích lỗi (`/explain`), sinh unit test (`/tests`), gợi ý tối ưu (`/performance`). Chỉ gọi **LLM API bên ngoài** khi lập trình viên chủ động bấm lệnh, sau khi đã lọc chuỗi giống bí mật. Mọi code/test không tin cậy chỉ được chạy kiểm chứng trong **Docker Sandbox** (`--network none`, giới hạn CPU/RAM/thời gian).

---

## 2. Lược đồ dữ liệu chuẩn (10 cột bắt buộc)

Mọi script xử lý dữ liệu (`data/`), huấn luyện và đánh giá (`ml/`) phải sử dụng thống nhất định dạng **`.parquet`** với **đúng 10 cột chuẩn** sau:

| # | Tên cột | Kiểu dữ liệu | Quy định giá trị |
|---|---|---|---|
| 1 | `id` | `string` | Định danh duy nhất toàn cục cho từng mẫu hàm. |
| 2 | `language` | `string` | Chỉ nhận đúng 1 trong 4 giá trị: `"python"`, `"java"`, `"javascript"`, `"typescript"`. |
| 3 | `code` | `string` | Mã nguồn của **1 hàm** (UTF-8, không rỗng). |
| 4 | `label` | `int64` | Nhãn nhị phân: `1` = có lỗ hổng bảo mật (`before_change`), `0` = an toàn (`after_change` / không lỗi). |
| 5 | `cwe` | `string` | Mã CWE (VD: `"CWE-89"`). Ghi `"NONE"` nếu `label == 0`; ghi `"UNKNOWN"` nếu `label == 1` nhưng thiếu CWE. |
| 6 | `cve_id` | `string` | Mã CVE (VD: `"CVE-2021-12345"`), để `""` nếu không có. |
| 7 | `project` | `string` | Tên hoặc URL kho mã nguồn gốc (dùng để chia `split` theo dự án). |
| 8 | `commit_date` | `string` | Ngày commit chuẩn ISO `"YYYY-MM-DD"` (dùng để chia `split` theo thời gian), `""` nếu thiếu. |
| 9 | `source` | `string` | Nguồn dữ liệu (VD: `"cvefixes"`, `"securityeval"`, `"pysecdb"`, `"vul4j"`, `"owasp_benchmark"`). |
| 10 | `split` | `string` | Chỉ nhận đúng 1 trong 3 giá trị: `"train"`, `"val"`, `"test"`. |

- **Cột phụ trung gian `commit_hash`:** Có mặt trong bộ file CVEfixes rút gọn (`data/raw/`) để đảm bảo **cặp hàm `before/after` của cùng một commit sửa lỗi bắt buộc được gom vào cùng một `split`**. Sau khi chia `split` xong, xuất đúng 10 cột chuẩn ở trên vào `data/processed/`.

---

## 3. Quy tắc Machine Learning nghiêm ngặt (Chống Data Leakage & Tái lập)

Khi viết hoặc chỉnh sửa bất kỳ script dữ liệu / huấn luyện / đánh giá nào, AI Agent **bắt buộc** tuân thủ:

1. **Cố định Seed toàn cục:** Luôn đặt hằng số `SEED = 42` cho `random`, `numpy`, `torch`, `scikit-learn` và `transformers.set_seed(42)`.
2. **Khử trùng lặp TRƯỚC khi chia split:** Chuẩn hóa mã nguồn và loại bỏ các mẫu trùng mã băm (SHA-256) trước khi chia tập `train`/`val`/`test`.
3. **CẤM chia split ngẫu nhiên (`random split`):** Bắt buộc chia `split` theo **`project`** hoặc theo **`commit_date`**, đồng thời giữ cặp hàm trước/sau sửa (`commit_hash`) trong cùng một `split`.
4. **Giữ nguyên phân bố thật của `val` và `test`:** Không oversample/undersample trên `val` và `test`. Xử lý mất cân bằng lớp chỉ thực hiện trên `train` hoặc thông qua `class_weights` / Focal Loss. Vectorizer (như TF-IDF) chỉ được `.fit()` trên `train`.
5. **Kỷ luật tập `test` và chọn ngưỡng (`threshold`):**
   - Mọi siêu tham số, quy tắc ensemble và **ngưỡng phân loại (`threshold`, ưu tiên Recall)** chỉ được chọn trên tập **`val`**.
   - **Tuyệt đối không chạm vào tập `test`** để tinh chỉnh mô hình hay chọn ngưỡng; chỉ đánh giá tập `test` sau khi đã chốt cấu hình.
   - Báo cáo chỉ số riêng cho từng ngôn ngữ (`Precision`, `Recall`, `F1`, `ROC-AUC`, `PR-AUC`, `Confusion Matrix` — ưu tiên `Recall` và `PR-AUC`, không dùng `Accuracy` làm chỉ số chính).

---

## 4. Quy tắc Quản lý Mã nguồn, Bảo mật & Git

- **Nhánh làm việc:** Không push trực tiếp lên `main`. Sử dụng nhánh theo vai trò `feat/p1-*`, `feat/p2-*`, `feat/p3-*`, `feat/p4-*` và mở Pull Request.
- **Không đưa file nặng / bí mật lên Git:** Tuyệt đối không tạo hoặc force-add các file dữ liệu (`*.parquet`, `*.csv`, `*.db`, `*.sqlite`), trọng số mô hình (`*.pt`, `*.bin`, `*.safetensors`, `*.onnx`, `checkpoints/`, `outputs/`), khóa API hay `.env`.
- **Jupyter Notebook (`.ipynb`):** Mỗi thành viên làm trong thư mục riêng và phải xóa sạch output trước khi commit.
- **An toàn thực thi:** Không bao giờ dùng `eval`/`exec`/`subprocess` chạy trực tiếp code không tin cậy trên máy host ngoài Docker Sandbox. Khóa `LLM_API_KEY` chỉ đọc từ biến môi trường ở `ai-service`, không đặt trong `plugin/`.
