# Báo cáo Chi tiết: Dữ liệu, Phương pháp Xây dựng & Tiêu chí So sánh Mô hình

**Dự án:** SIC Code Assistant — Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu mã nguồn  
**Phụ trách báo cáo:** Người 4 — Hiếu (ML Pipeline & DevOps)  
**Ngày lập:** 11/12/2026

---

## Mục lục
1. [Trong Dataset có những gì? (Nguồn dữ liệu, Lược đồ & Thống kê)](#1-trong-dataset-có-những-gì)
2. [Cách làm chi tiết (Quy trình xử lý dữ liệu & Pipeline huấn luyện)](#2-cách-làm-chi-tiết)
3. [Cách so sánh mô hình & Hệ thống chỉ số đánh giá](#3-cách-so-sánh-mô-hình--hệ-thống-chỉ-số-đánh-giá)
4. [Kết quả kiểm thử xác minh Pipeline (`smoke_test.py`)](#4-kết-quả-kiểm-thử-xác-minh-pipeline)

---

## 1. Trong Dataset có những gì?

### 1.1. Nguồn dữ liệu
- **Nguồn chính:** **CVEfixes v1.0.8** (Bhandari et al., PROMISE 2021 — bản phân phối `starsofchance/CVEfixes_v1.0.8`, SQLite DB gốc ~49 GB, giấy phép CC BY 4.0 / MIT). Đây là bộ dữ liệu thu thập từ các **commit sửa lỗi bảo mật thật** trên GitHub có gắn mã CVE và CWE.
  - Hàm **trước khi sửa** (`before_change = True`) được gán nhãn `label = 1` (có lỗ hổng).
  - Hàm **sau khi sửa** (`before_change = False`) được gán nhãn `label = 0` (đã vá lỗi / an toàn).
- **Nguồn bổ sung (chỉ dùng làm tập kiểm tra ngoài — `split = "test"`):** SecurityEval, PySecDB (Python); Vul4J, OWASP Benchmark (Java); bộ mẫu Node.js (JS/TS).

### 1.2. Cấu trúc cột của Dataset
Toàn bộ hệ thống sử dụng định dạng **`.parquet`** với **đúng 10 cột chuẩn** (quy định trong `GEMINI.md` và `docs/04_chuan_output_du_lieu.md`):

| # | Tên cột | Kiểu dữ liệu | Ý nghĩa & Quy ước giá trị |
|---|---|---|---|
| 1 | `id` | `string` | Định danh duy nhất toàn cục cho mỗi mẫu hàm (VD: `cvefixes_12345`). |
| 2 | `language` | `string` | Ngôn ngữ lập trình, chỉ nhận 1 trong 4 giá trị: `"python"`, `"java"`, `"javascript"`, `"typescript"`. |
| 3 | `code` | `string` | Mã nguồn của **1 hàm** (UTF-8, không rỗng). |
| 4 | `label` | `int64` | Nhãn nhị phân: `1` = có lỗ hổng (`before_change`), `0` = an toàn (`after_change`). |
| 5 | `cwe` | `string` | Mã loại lỗi CWE (VD: `"CWE-89"`). Ghi `"NONE"` nếu `label == 0`; `"UNKNOWN"` nếu `label == 1` nhưng thiếu CWE. |
| 6 | `cve_id` | `string` | Mã định danh lỗ hổng CVE (VD: `"CVE-2021-12345"`), `""` nếu không có. |
| 7 | `project` | `string` | URL hoặc tên repository gốc — dùng làm khóa nhóm khi chia `split` theo dự án. |
| 8 | `commit_date` | `string` | Ngày commit chuẩn ISO `"YYYY-MM-DD"` — dùng khi chia `split` theo thời gian. |
| 9 | `source` | `string` | Nguồn dữ liệu (`"cvefixes"`, `"securityeval"`, `"pysecdb"`, `"vul4j"`, `"owasp_benchmark"`...). |
| 10 | `split` | `string` | Tập dữ liệu: `"train"`, `"val"`, hoặc `"test"`. |

- **Cột phụ trung gian `commit_hash`:** Có mặt trong 4 file rút gọn từ CVEfixes (`data/raw/`) để đảm bảo **cặp hàm `before/after` của cùng một commit sửa lỗi luôn nằm chung một `split`**. Sau khi chia tập xong, cột `commit_hash` được bỏ đi để xuất đúng 10 cột chuẩn vào `data/processed/`.

### 1.3. Thống kê dữ liệu thực tế đã trích xuất từ `CVEfixes_v1.0.8`
Quá trình trích xuất chạy trên Kaggle Notebook (`data/scripts/p4_cvefixes/cvefixes-extract-3-langs.ipynb`), lọc 4 ngôn ngữ mục tiêu, bỏ `code` rỗng và **lọc bỏ các mẫu dài `> 20.000` ký tự** (nhằm loại bỏ file JS minified/bundle gây tràn RAM và vượt xa giới hạn `512` token của Transformer):

| Ngôn ngữ | Tổng mẫu gốc | Bị lọc (`> 20.000` ký tự) | Mẫu còn lại | `label = 1` (Có lỗi) | `label = 0` (An toàn) | File `.parquet` đã xuất |
|---|---:|---:|---:|---:|---:|---|
| **Python** | 7,568 | 40 (0.53%) | **7,528** | 2,757 | 4,771 | `cvefixes_python.parquet` (4.1 MB) |
| **Java** | 8,387 | 25 (0.30%) | **8,362** | 3,089 | 5,273 | `cvefixes_java.parquet` (3.3 MB) |
| **JavaScript** | 174,928 | 83,535 (47.75%) | **91,392** | 43,397 | 47,995 | `cvefixes_js_ts.parquet` (82.0 MB, gộp JS+TS) |
| **TypeScript** | 2,948 | 5 (0.17%) | **2,943** | 1,036 | 1,907 | *(chung trong `cvefixes_js_ts.parquet`)* |
| **Tổng cộng** | **193,831** | **83,605 (43.13%)** | **110,225** | **50,279** | **59,946** | `cvefixes_all_3langs.parquet` (89.0 MB) |

---

## 2. Cách làm chi tiết

Quy trình kỹ thuật được thiết kế khép kín qua **5 bước**, tuân thủ nghiêm ngặt nguyên tắc **chống rò rỉ dữ liệu (Data Leakage)** và **tái lập (`SEED = 42`)**:

### Bước 1: Trích xuất & Làm sạch dữ liệu (`data/`)
1. **Rút gọn từ SQLite gốc (Người 4):** Nối các bảng `method_change`, `file_change`, `commits`, `fixes`, `cwe_classification`, tách riêng 4 file `.parquet` cho từng ngôn ngữ và 1 file tổng hợp.
2. **Làm sạch sâu theo từng ngôn ngữ (Người 1, 2, 3):**
   - Loại bỏ hàm quá ngắn (chỉ có chữ ký/không có logic), hàm rỗng, và riêng JS/TS lọc thêm code nén (minified) có độ dài trung bình mỗi dòng quá lớn.
   - Chuẩn hóa khoảng trắng và ký tự xuống dòng `\n`.
3. **Khử trùng lặp TRƯỚC khi chia split:** Tính mã băm SHA-256 của `code` đã chuẩn hóa và loại bỏ các bản ghi trùng lặp để tránh một hàm xuất hiện ở cả `train` và `test`.
4. **Chia tập `train / val / test` chống leakage:**
   - **Cấm chia ngẫu nhiên (`random split`)**. Bắt buộc chia theo **`project`** hoặc **`commit_date`**.
   - Giữ cặp hàm `before/after` cùng `commit_hash` trong cùng một `split`.
   - Giữ nguyên phân bố nhãn thật ở `val` và `test` (không oversample/undersample trên `val` và `test`).

### Bước 2: Xây dựng Baseline đối chứng (E1 & E2)
- **E1 (Phân tích tĩnh theo luật):** Chạy Semgrep (kèm Bandit cho Python, ESLint security cho JS/TS) trên tập `test` để đo độ chính xác của phương pháp luật cứng.
- **E2 (Học máy cổ điển — `ml/tfidf_baseline.py`):**
  - `TfidfVectorizer(ngram_range=(1, 2), max_features=20000, sublinear_tf=True)` — **chỉ `.fit_transform()` trên tập `train`** (tránh rò rỉ từ vựng từ `val`/`test`).
  - Huấn luyện `RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1)`.

### Bước 3: Lựa chọn mô hình nền & Tokenization (`ml/train.py`, `ml/evaluate.py`)
- **Mô hình chính:** `microsoft/unixcoder-base` (~125M tham số) — kiến trúc Encoder hợp nhất được pre-train đồng thời trên mã nguồn, comment và **cây cú pháp AST**, phù hợp nhận diện thay đổi cấu trúc nhỏ giữa bản lỗi và bản vá, đồng thời đủ gọn để chạy local trên CPU.
- **Mô hình dự phòng/đối chứng:** `microsoft/codebert-base` (~125M tham số) — RoBERTa Encoder thuần túy (không pre-train trên AST).
- **Loại `Salesforce/codet5p-220m`:** Do thừa khối Decoder cho bài toán phân loại nhị phân, tốn RAM và chậm trên CPU.
- **Xử lý giới hạn `512` token:** BPE Tokenizer tự động thống kê tỉ lệ `%` hàm vượt `max_length`, hỗ trợ 2 chiến lược để thử nghiệm (E8):
  - `head`: giữ phần đầu hàm (tối đa 510 token nội dung).
  - `head_tail`: giữ nửa đầu + nửa cuối hàm (255 token đầu + 255 token cuối) để không bỏ sót phần thực thi/trả kết quả ở cuối hàm.

### Bước 4: Fine-tuning có kiểm soát mất cân bằng (`ml/train.py`)
- Cố định `SEED = 42` cho `random`, `numpy`, `torch`, `transformers.set_seed`.
- Tự động tính `class_weight` theo công thức `balanced` trên tập `train` và truyền vào `WeightedTrainer` (`CrossEntropyLoss(weight=class_weights)`).
- Siêu tham số chuẩn: `AdamW`, `learning_rate = 2e-5`, `warmup_ratio = 0.1`, `batch_size = 8`, `gradient_accumulation_steps = 2` (effective batch = 16), `fp16 = True` trên GPU, `EarlyStoppingCallback(patience=2)` theo `val_f1`, tự động lưu `best_model/` + tokenizer + `metrics_summary.json`.

### Bước 5: Chọn ngưỡng trên `val` & Đánh giá trên `test` (`ml/evaluate.py`)
- **Kỷ luật tập `test`:** Mọi quyết định chọn ngưỡng phân loại (`threshold`) chỉ thực hiện trên tập **`val`**. Tập `test` chỉ được chấm **1 lần** sau khi chốt cấu hình.
- Hàm `find_best_threshold(y_true, y_probs, min_recall=0.75)` quét ngưỡng từ `0.05` đến `0.95` trên `val`, chọn ngưỡng đạt `Recall >= 0.75` có `F1` (và `Precision`) cao nhất (nếu không ngưỡng nào đạt `0.75` thì lấy ngưỡng tối đa hóa `F1`).

---

## 3. Cách so sánh mô hình & Hệ thống chỉ số đánh giá

### 3.1. Ma trận các thí nghiệm so sánh (E1 → E7)
Để chứng minh giá trị thực sự của mô hình AI trước hội đồng, nhóm thiết kế 7 thí nghiệm trên cùng một tập `test` (báo cáo tách riêng từng ngôn ngữ):

| Mã | Phương pháp | Mục đích so sánh |
|---|---|---|
| **E1** | Semgrep / Bandit / ESLint | Mốc baseline phân tích tĩnh theo luật (nhanh, Precision cao, dễ bỏ sót mẫu biến thể). |
| **E2** | TF-IDF + Random Forest | Mốc baseline học máy cổ điển (chỉ đếm n-gram, không hiểu cấu trúc lệnh). |
| **E3** | `UniXcoder` (riêng từng ngôn ngữ) | Đánh giá hiệu năng mô hình chính trên từng ngôn ngữ độc lập. |
| **E4** | `UniXcoder` (1 mô hình chung 3 ngôn ngữ) | Kiểm chứng khả năng **Transfer Learning** đa ngôn ngữ và tối ưu RAM khi deploy (1 model thay vì 3). |
| **E5** | `CodeBERT` | Đối chứng mô hình nền cùng kích thước 125M để thấy lợi ích của tri thức AST trong UniXcoder. |
| **E6** | **Ensemble (`UniXcoder` + Semgrep)** | Kết hợp thế mạnh: cả 2 cùng báo → rủi ro cao; 1 bên báo → rủi ro vừa. |
| **E7** | LLM Zero-shot *(mẫu con tập test)* | Trả lời câu hỏi *"Khác gì dán code vào ChatGPT?"* về độ chính xác, chi phí và độ trễ. |

### 3.2. Các chỉ số dùng để so sánh và lý do lựa chọn

Dự án sử dụng **2 nhóm chỉ số** được cài đặt thống nhất trong `ml/evaluate.py`:

#### A. Nhóm chỉ số Chất lượng dự đoán (ML Metrics)
1. **PR-AUC (Average Precision) — Chỉ số tổng quát quan trọng nhất:** Đo diện tích dưới đường cong Precision–Recall trên mọi ngưỡng phân loại. Không bị ảo giác bởi số lượng mẫu an toàn (`TN`) lớn như `Accuracy`.
2. **Recall (Độ phủ) — Chỉ số ưu tiên hàng đầu khi chọn ngưỡng:** $\text{Recall} = \frac{TP}{TP + FN}$. Trong bài toán bảo mật, **bỏ sót lỗ hổng (`FN`) gây hậu quả nghiêm trọng hơn báo nhầm (`FP`)**, vì vậy ngưỡng vận hành luôn ưu tiên giữ `Recall >= 0.75` trên `val`.
3. **Precision (Độ chính xác dương):** $\text{Precision} = \frac{TP}{TP + FP}$. Kiểm soát tỉ lệ báo nhầm để lập trình viên không bị quá tải cảnh báo giả (*alert fatigue*).
4. **F1-Score:** Trung bình điều hòa giữa Precision và Recall — dùng làm tiêu chí cho `EarlyStopping` và tối ưu cân bằng tại ngưỡng đạt `min_recall`.
5. **ROC-AUC:** Đo khả năng mô hình xếp hạng xác suất của một hàm có lỗi cao hơn một hàm an toàn bất kỳ.
6. **Confusion Matrix (`TN`, `FP`, `FN`, `TP`):** Cho thấy trực tiếp số lượng ca bắt đúng, báo nhầm và bỏ sót trên tập `test`.
> **Lưu ý:** **Không dùng `Accuracy`** làm chỉ số chính vì trên dữ liệu mất cân bằng, mô hình đoán toàn `0` vẫn có thể đạt Accuracy cao nhưng vô dụng về mặt bảo mật.

#### B. Nhóm chỉ số Triển khai thực tế (System & DevOps Metrics)
- **Độ trễ suy luận trên CPU (`ms/hàm`):** Chứng minh khả năng chạy local mượt mà trong VS Code (so sánh FP32 vs ONNX INT8 vs LLM API).
- **RAM & Dung lượng model (`MB`):** Đảm bảo AI Service chạy ổn định trong Docker trên máy laptop phổ thông.
- **Tỉ lệ hàm vượt 512 token (`%`):** Đánh giá mức độ mất thông tin của từng ngôn ngữ khi cắt chuỗi.

---

## 4. Kết quả kiểm thử xác minh Pipeline

Trước khi chạy chính thức trên Kaggle GPU với dữ liệu sạch của từng thành viên, toàn bộ 3 script trong `ml/` đã được kiểm thử end-to-end bằng `ml/smoke_test.py` trên 60 mẫu giả lập đa ngôn ngữ (`36 train`, `12 val`, `12 test`, gồm cả 1 hàm dài > 512 token):
- **Kết quả:** Chạy thông toàn bộ 3 bước (`tfidf_baseline.py` → `train.py` với `hf-internal-testing/tiny-random-roberta` trong 1 epoch, chiến lược `head_tail` → `evaluate.py` độc lập) với **exit code 0** trong 13 giây trên CPU.
- Đã tự động xử lý an toàn giới hạn `max_position_embeddings` của họ RoBERTa (`resolve_effective_max_length`), thống kê chính xác tỉ lệ hàm vượt ngưỡng token và xuất đầy đủ báo cáo tổng hợp (`overall`) kèm tách riêng từng ngôn ngữ (`per_language`).
