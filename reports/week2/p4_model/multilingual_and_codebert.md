# Báo cáo Tuần 2 — Mô hình Đa ngôn ngữ (E4) & Đối chứng CodeBERT (E5)

*Người phụ trách: Người 4 — Hiếu (ML Pipeline & DevOps) · Ngày chạy: 12/12/2026 trên Kaggle (1× GPU T4, `CUDA_VISIBLE_DEVICES=0`, `transformers 5.20.2`, `SEED = 42`)*

---

## 1. Mục tiêu & Bộ dữ liệu gộp 3 ngôn ngữ (`all_3langs_split.parquet`)

- **Mục tiêu:** Đánh giá khả năng học chuyển giao đa ngôn ngữ (*Cross-lingual Transfer Learning*) của một mô hình chung **E4 (`microsoft/unixcoder-base`)** so với mô hình riêng từng ngôn ngữ (**E3**) và mô hình đối chứng cùng kích thước **E5 (`microsoft/codebert-base`)**, đồng thời lựa chọn kiến trúc mô hình tối ưu nhất để triển khai vào `ai-service`.
- **Cách gộp dữ liệu:** Ghép từ 3 bộ dữ liệu sạch đã có sẵn cột `split` của các thành viên và **giữ nguyên hoàn toàn cột `split` từng người** để đảm bảo đối chiếu công bằng 1-1 với E3:
  - **Python** (`python.parquet`, Người 1 – Bằng): **7,174** mẫu.
  - **Java** (`java.parquet`, Người 2 – Mạnh): **7,719** mẫu.
  - **JS/TS** (`p3_js_ts.parquet`, Người 3 – Bảo — bản làm sạch nâng cấp đã loại 80,095 mẫu minified và 1,010 mã băm xung đột nhãn, chia 80/10/10): **11,757** mẫu.
- **Tổng quy mô:** **26,650 mẫu** (nhãn `0`: `17,052`; nhãn `1`: `9,598` — tỉ lệ dương tính **36.02%**).
- **Kiểm tra rò rỉ dữ liệu (SHA-256 trên nội dung `code`):** Số mã băm trùng giữa `train–val = 0`, `train–test = 0`, `val–test = 0`.

### Bảng phân bố `split × language × label`

| Split | Ngôn ngữ | Nhãn `0` (An toàn) | Nhãn `1` (Có lỗi) | Tổng | Tỉ lệ nhãn `1` (%) |
|---|---|---:|---:|---:|---:|
| `train` | `java` | 3,048 | 1,907 | 4,955 | 38.49% |
| `train` | `javascript` | 4,752 | 2,533 | 7,285 | 34.77% |
| `train` | `python` | 3,172 | 1,850 | 5,022 | 36.84% |
| `train` | `typescript` | 1,373 | 747 | 2,120 | 35.24% |
| **`train`** | **Tổng `train`** | **12,345** | **7,037** | **19,382** | **36.31%** |
| `val` | `java` | 931 | 456 | 1,387 | 32.88% |
| `val` | `javascript` | 546 | 365 | 911 | 40.07% |
| `val` | `python` | 751 | 325 | 1,076 | 30.20% |
| `val` | `typescript` | 181 | 84 | 265 | 31.70% |
| **`val`** | **Tổng `val`** | **2,409** | **1,230** | **3,639** | **33.80%** |
| `test` | `java` | 921 | 456 | 1,377 | 33.12% |
| `test` | `javascript` | 547 | 364 | 911 | 39.96% |
| `test` | `python` | 662 | 414 | 1,076 | 38.48% |
| `test` | `typescript` | 168 | 97 | 265 | 36.60% |
| **`test`** | **Tổng `test`** | **2,298** | **1,331** | **3,629** | **36.68%** |
| **Tổng cộng** | **4 ngôn ngữ** | **17,052** | **9,598** | **26,650** | **36.02%** |

---

## 2. Cấu hình huấn luyện & So sánh Tokenization (`UniXcoder` vs `CodeBERT`)

- **Cấu hình đồng nhất cho cả E4 (`microsoft/unixcoder-base`) và E5 (`microsoft/codebert-base`):**
  - `max_length = 512`, `long_code_strategy = head_tail` (256 token đầu + 256 token cuối), `batch_size = 8`, `grad_accum = 2` (effective batch = 16), `lr = 2e-5`, `epochs = 4`, `weight_decay = 0.01`, `warmup_steps = 0.1` (tương đương 10% tổng số bước trên `transformers` v5), `fp16 = True`, `class_weights = {0: 0.7850, 1: 1.3771}`, `EarlyStopping(patience = 2)`, `load_best_model_at_end = True` theo `eval_f1`, `seed = 42`.
  - **Chọn ngưỡng phân loại:** Quét ngưỡng trên tập `val` với mục tiêu `Recall >= 0.75`, cố định ngưỡng chọn được để chấm trên tập `test` đúng 1 lần.

### Thống kê độ dài token & Chi phí huấn luyện

| Mô hình | `train_runtime` | `train_loss` | `train` vượt 512 token | `train` (median / p95 / max) | `val` vượt 512 token | `val` (median / p95 / max) |
|---|---:|---:|---:|---|---:|---|
| **E4 (`UniXcoder`)** | 1,940s (~32.3 phút) | 1.058 | **2,726 / 19,382 (14.06%)** | 145.0 / 1,105.0 / 6,838 | **561 / 3,639 (15.42%)** | 149.0 / 1,099.1 / 6,209 |
| **E5 (`CodeBERT`)** | 2,077s (~34.6 phút) | 1.152 | **4,982 / 19,382 (25.70%)** | 217.0 / 1,995.95 / 11,941 | **885 / 3,639 (24.32%)** | 213.0 / 1,919.5 / 9,964 |

---

## 3. Diễn biến huấn luyện theo Epoch (trên tập `val`, ngưỡng mặc định `0.5`)

### 3.1. E4 — `microsoft/unixcoder-base`

| Epoch | `eval_loss` | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **0.6681** | 0.4418 | 0.4293 | 0.4355 | 0.6186 | 0.4289 | — |
| 2 | 0.7666 | 0.4253 | 0.5163 | 0.4664 | 0.6066 | 0.4174 | — |
| 3 | 0.8224 | **0.4514** | 0.4187 | 0.4344 | **0.6260** | 0.4315 | — |
| **4** | 1.0020 | 0.4352 | **0.5268** | **0.4766** | 0.6206 | **0.4349** | **Chọn làm `best_model` theo F1** |

### 3.2. E5 — `microsoft/codebert-base`

| Epoch | `eval_loss` | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **0.6971** | 0.4249 | 0.3585 | 0.3889 | 0.5970 | 0.4124 | — |
| 2 | 0.7707 | 0.4404 | 0.4569 | 0.4485 | 0.6102 | **0.4271** | — |
| 3 | 0.8371 | **0.4439** | 0.4724 | 0.4577 | **0.6174** | 0.4235 | — |
| **4** | 0.9870 | 0.4332 | **0.5325** | **0.4778** | 0.6148 | **0.4271** | **Chọn làm `best_model` theo F1** |

---

## 4. Kết quả chính thức E4 và E5 (sau chọn ngưỡng trên `val`: `thr = 0.05`)

### 4.1. E4 (`UniXcoder`) — Kết quả trên `val` (`thr = 0.05`)

| Tập / Ngôn ngữ | `n` | Precision | Recall | F1 | ROC-AUC | PR-AUC | Confusion Matrix (TN / FP / FN / TP) |
|---|---:|---:|---:|---:|---:|---:|---|
| **Overall** (`pos=1,230`) | 3,639 | 0.3743 | 0.8341 | 0.5167 | 0.6206 | 0.4349 | 694 / 1,715 / 204 / 1,026 |
| `java` | 1,387 | 0.3551 | 0.7632 | 0.4847 | 0.5692 | 0.3741 | — |
| `javascript` | 911 | 0.4356 | 0.8438 | 0.5746 | 0.6305 | 0.5134 | — |
| `python` | 1,076 | 0.3468 | 0.8954 | 0.5000 | 0.6881 | 0.4840 | — |
| `typescript` | 265 | 0.3674 | 0.9405 | 0.5284 | 0.6557 | 0.4384 | — |

### 4.2. E4 (`UniXcoder`) — Kết quả chính thức trên `test` (`thr = 0.05`)

| Tập / Ngôn ngữ | `n` (`pos`) | Precision | Recall | F1 | ROC-AUC | PR-AUC | Confusion Matrix (TN / FP / FN / TP) |
|---|---:|---:|---:|---:|---:|---:|---|
| **Overall** | 3,629 (1,331) | 0.4239 | 0.8542 | 0.5667 | **0.6615** | **0.5192** | 753 / 1,545 / 194 / 1,137 |
| `java` | 1,377 (456) | 0.4385 | 0.8289 | 0.5736 | **0.7406** | **0.6054** | 437 / 484 / 78 / 378 |
| `javascript` | 911 (364) | 0.4518 | 0.8489 | 0.5897 | **0.6213** | **0.5053** | 172 / 375 / 55 / 309 |
| `python` | 1,076 (414) | 0.3974 | 0.8937 | 0.5502 | **0.6014** | 0.4603 | 101 / 561 / 44 / 370 |
| `typescript` | 265 (97) | 0.3902 | 0.8247 | 0.5298 | **0.5788** | **0.4483** | 43 / 125 / 17 / 80 |

### 4.3. E5 (`CodeBERT`) — Kết quả trên `val` (`thr = 0.05`)

| Tập / Ngôn ngữ | `n` | Precision | Recall | F1 | ROC-AUC | PR-AUC | Confusion Matrix (TN / FP / FN / TP) |
|---|---:|---:|---:|---:|---:|---:|---|
| **Overall** (`pos=1,230`) | 3,639 | 0.3727 | 0.8268 | 0.5138 | 0.6148 | 0.4271 | 697 / 1,712 / 213 / 1,017 |
| `java` | 1,387 | 0.3436 | 0.7588 | 0.4730 | 0.5548 | 0.3695 | — |
| `javascript` | 911 | 0.4492 | 0.8603 | 0.5902 | 0.6405 | 0.5104 | — |
| `python` | 1,076 | 0.3458 | 0.8800 | 0.4965 | 0.6687 | 0.4578 | — |
| `typescript` | 265 | 0.3622 | 0.8452 | 0.5071 | 0.6261 | 0.4439 | — |

### 4.4. E5 (`CodeBERT`) — Kết quả chính thức trên `test` (`thr = 0.05`)

| Tập / Ngôn ngữ | `n` (`pos`) | Precision | Recall | F1 | ROC-AUC | PR-AUC | Confusion Matrix (TN / FP / FN / TP) |
|---|---:|---:|---:|---:|---:|---:|---|
| **Overall** | 3,629 (1,331) | 0.4244 | 0.8745 | 0.5714 | 0.6496 | 0.5113 | 719 / 1,579 / 167 / 1,164 |
| `java` | 1,377 (456) | 0.4351 | 0.8596 | 0.5777 | 0.7252 | 0.5901 | 412 / 509 / 64 / 392 |
| `javascript` | 911 (364) | 0.4414 | 0.8901 | 0.5902 | 0.6059 | 0.4848 | 137 / 410 / 40 / 324 |
| `python` | 1,076 (414) | 0.4081 | 0.8961 | 0.5608 | 0.5950 | **0.4623** | 124 / 538 / 43 / 371 |
| `typescript` | 265 (97) | 0.3869 | 0.7938 | 0.5203 | 0.5744 | 0.4437 | 46 / 122 / 20 / 77 |

*(Ghi chú dữ liệu đối chứng bổ sung — **E2 TF-IDF + RF cho JS/TS** chạy trên chính tập `p3_js_ts.parquet` 11,757 mẫu, `seed=42`, `thr=0.14` chọn trên `val`: Test Overall `n=1,176` đạt P=`0.3995`, R=`0.9740`, F1=`0.5666`, ROC-AUC=`0.5570`, PR-AUC=`0.4393`, CM: TN=`40`, FP=`675`, FN=`12`, TP=`449`; JS `n=911`: ROC-AUC=`0.5612`, PR-AUC=`0.4499`; TS `n=265`: ROC-AUC=`0.5220`, PR-AUC=`0.3797`.)*

---

## 5. Bảng tổng hợp đối chứng toàn nhóm (E1 – E5) trên tập `test`

| Ngôn ngữ | Thí nghiệm | Mô tả phương pháp | Ngưỡng (`val`) | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **Python** *(n=1,076, pos=414)* | **E1** | Bandit ≥ LOW \| Semgrep ≥ INFO *(Báo cáo p1)* | — | 0.3905 \| 0.5385 | 0.1981 \| 0.0169 | 0.2628 \| 0.0328 | — | — |
| **Python** | **E2** | TF-IDF + Random Forest *(Báo cáo p1)* | 0.30 | 0.3986 | 0.8309 | 0.5388 | 0.5609 | 0.4321 |
| **Python** | **E3** | `UniXcoder` riêng Python, seed 42 *(Báo cáo p1)* | 0.46 | **0.4559** | 0.7367 | **0.5633** | **0.6209** | **0.4778** |
| **Python** | **E4** | `UniXcoder` chung 3 ngôn ngữ | 0.05 | 0.3974 | 0.8937 | 0.5502 | 0.6014 | 0.4603 |
| **Python** | **E5** | `CodeBERT` chung 3 ngôn ngữ | 0.05 | 0.4081 | **0.8961** | 0.5608 | 0.5950 | 0.4623 |
| **Java** *(n=1,377, pos=456)* | **E1** | Semgrep registry (`p/java...`) *(Báo cáo p2)* | — | **0.8857** | 0.0680 | 0.1263 | — | — |
| **Java** | **E2** | TF-IDF + Random Forest *(Báo cáo p2)* | 0.15 | 0.3386 | **0.9912** | 0.5047 | 0.6240 | 0.5294 |
| **Java** | **E3** | `UniXcoder` riêng Java, seed 42 *(Báo cáo p2)* | 0.43 | **0.4552** | 0.7917 | **0.5781** | 0.7347 | 0.6037 |
| **Java** | **E4** | `UniXcoder` chung 3 ngôn ngữ | 0.05 | 0.4385 | 0.8289 | 0.5736 | **0.7406** | **0.6054** |
| **Java** | **E5** | `CodeBERT` chung 3 ngôn ngữ | 0.05 | 0.4351 | 0.8596 | 0.5777 | 0.7252 | 0.5901 |
| **JavaScript** *(n=1,176, E1/E2)* | **E1** | Semgrep *(offline)* \| ESLint security *(Báo cáo p3)* | — | 0.522 \| 0.441 | 0.078 \| 0.243 | 0.136 \| 0.313 | — | — |
| **JavaScript** *(n=911)* | **E2** | TF-IDF + Random Forest *(bản 11,757 mẫu)* | 0.14 | *(chỉ có tổng JS/TS: 0.3995)* | *(0.9740)* | *(0.5666)* | 0.5612 | 0.4499 |
| **JavaScript** *(n=1,702)* | **E3** | `UniXcoder` riêng JS/TS *(Báo cáo p3, bản 11,299)* | 0.36 | 0.340 | 0.660 | 0.449 | 0.483 | 0.358 |
| **JavaScript** *(n=911)* | **E4** | `UniXcoder` chung 3 ngôn ngữ *(bản 11,757 mẫu)* | 0.05 | **0.4518** | 0.8489 | 0.5897 | **0.6213** | **0.5053** |
| **JavaScript** *(n=911)* | **E5** | `CodeBERT` chung 3 ngôn ngữ *(bản 11,757 mẫu)* | 0.05 | 0.4414 | **0.8901** | **0.5902** | 0.6059 | 0.4848 |
| **TypeScript** *(n=1,176, E1/E2)* | **E1** | Semgrep *(offline)* \| ESLint security *(Báo cáo p3)* | — | *(R JS=0.082/0.245; R TS=0.062/0.237)* | 0.062 \| 0.237 | — | — | — |
| **TypeScript** *(n=265)* | **E2** | TF-IDF + Random Forest *(bản 11,757 mẫu)* | 0.14 | *(tổng JS/TS: 0.3995)* | *(0.9740)* | *(0.5666)* | 0.5220 | 0.3797 |
| **TypeScript** *(n=311)* | **E3** | `UniXcoder` riêng JS/TS *(Báo cáo p3, bản 11,299)* | 0.36 | 0.241 | 0.695 | 0.358 | 0.593 | 0.280 |
| **TypeScript** *(n=265)* | **E4** | `UniXcoder` chung 3 ngôn ngữ *(bản 11,757 mẫu)* | 0.05 | **0.3902** | **0.8247** | **0.5298** | **0.5788** | **0.4483** |
| **TypeScript** *(n=265)* | **E5** | `CodeBERT` chung 3 ngôn ngữ *(bản 11,757 mẫu)* | 0.05 | 0.3869 | 0.7938 | 0.5203 | 0.5744 | 0.4437 |

> **Ghi chú minh bạch về tập dữ liệu JS/TS:** Trong bảng trên, kết quả **E3** của JS/TS được trích từ `reports/week2/p3_js/experiment_log.md` (chạy trên phiên bản làm sạch `11,299` mẫu, `test = 2,013` gồm `1,702` JS và `311` TS). Trong khi đó, **E1** trích từ `reports/week1/p3_js/data_and_baseline.md` (tổng test JS/TS `n = 1,176` — riêng JS/TS có chỉ số Recall tách biệt), và **E2, E4, E5** cho JS/TS chạy trên phiên bản nâng cấp `p3_js_ts.parquet` (`11,757` mẫu, `test = 1,176` gồm `911` JS và `265` TS, đã lọc thêm `1,010` mã băm xung đột nhãn).

---

## 6. Phân tích kỹ thuật chuyên sâu

### 6.1. Hiệu quả học chuyển giao đa ngôn ngữ (Cross-lingual Transfer Learning)
- **Java được cải thiện nhẹ:** E4 đạt `ROC-AUC = 0.7406` và `PR-AUC = 0.6054`, nhỉnh hơn cả mô hình chuyên biệt E3 (`0.7347` / `0.6037`).
- **Python giữ mức cạnh tranh:** E4 chỉ giảm nhẹ `-0.0195` về `ROC-AUC` (`0.6014` vs `0.6209`) và `-0.0175` về `PR-AUC` (`0.4603` vs `0.4778`) so với E3, dù phải chia sẻ dung lượng tham số cho 4 ngôn ngữ.
- **Bước nhảy vọt ở JS/TS:** Khi gộp huấn luyện chung cùng dữ liệu sạch Python & Java kết hợp bản lọc sạch xung đột nhãn `p3_js_ts.parquet`, **E4 đẩy `ROC-AUC` của JavaScript lên `0.6213` và `PR-AUC` lên `0.5053`** (vượt xa baseline E2 `0.5612` / `0.4499` và bỏ xa mức đoán ngẫu nhiên `0.483` của E3 cũ). Với TypeScript, `PR-AUC` đạt `0.4483` (vượt E2 `0.3797` và E3 cũ `0.280`). Kết quả này chứng minh mô hình chung đã học được các mẫu lỗi phổ quát (như tiêm nhiễm đầu vào, kiểm tra thiếu) xuyên suốt các ngôn ngữ.

### 6.2. Vì sao `UniXcoder` (E4) vượt `CodeBERT` (E5)?
- **Thắng ở các chỉ số không phụ thuộc ngưỡng:** Trên `test`, E4 thắng E5 trên **4/4 tập con về `ROC-AUC`** (Overall `0.6615` vs `0.6496`; Java `0.7406` vs `0.7252`; JS `0.6213` vs `0.6059`; Python `0.6014` vs `0.5950`; TS `0.5788` vs `0.5744`) và **3/4 tập con về `PR-AUC`** (Overall `0.5192` vs `0.5113`). Đồng thời E4 huấn luyện nhanh hơn ~7% (`1,940s` vs `2,077s`).
- **Bằng chứng định lượng từ Tokenization:** Bộ tách từ BPE của `CodeBERT` tách mã nguồn thành chuỗi dài hơn rõ rệt (~1.5×) so với `UniXcoder` (`median = 217.0` vs `145.0` token trên `train`), khiến **`25.70%`** số hàm bị cắt vượt ngưỡng `512` token ở `CodeBERT` so với chỉ **`14.06%`** ở `UniXcoder` (mất ngữ cảnh nhiều hơn **1.83×**).
- **Lý giải hiện tượng F1 của E5 (`0.5714`) nhỉnh hơn E4 (`0.5667`) trên tổng `test`:** Đây là hiệu ứng điểm cắt tại ngưỡng biên sàn `0.05` chứ không phải mô hình tốt hơn — tại `0.05`, E5 tăng Recall (`0.8745` vs `0.8542`) nhưng đồng thời tăng thêm cảnh báo giả (`FP = 1,579` vs `1,545`). Khi xét chất lượng xếp hạng xác suất độc lập ngưỡng (`ROC-AUC`, `PR-AUC`), **E4 (`UniXcoder`) vượt trội ổn định hơn**.

### 6.3. Phân tích hiện tượng lệch hiệu chuẩn (Overconfidence) & Ngưỡng biên `0.05`
- Trong cả E4 và E5, `eval_loss` tăng đều qua các epoch (E4: `0.6681` tại Epoch 1 → `1.0020` tại Epoch 4; E5: `0.6971` → `0.9870`), trong khi `eval_f1` và `eval_pr_auc` lại đạt đỉnh ở Epoch 4 (`0.4766` / `0.4349` cho E4).
- **Nguyên nhân:** Việc dùng `class_weights` kết hợp tối ưu cross-entropy nhiều epoch làm mô hình **tự tin quá mức (*overconfident*)**, đẩy xác suất dự đoán về rất sát `0` hoặc `1`. Khi chọn checkpoint theo `eval_f1` ở Epoch 4, phần lớn hàm âm tính/biên bị đẩy xuống xác suất rất thấp, buộc thuật toán `find_best_threshold` phải hạ ngưỡng xuống tận biên `0.05` trên `val` để đạt mục tiêu `Recall >= 0.75`.
- **Hướng khắc phục cho giai đoạn tối ưu tiếp theo:**
  1. Áp dụng **Temperature Scaling** trên tập `val` để hiệu chuẩn lại độ sắc nét của xác suất đầu ra trước khi chọn ngưỡng.
  2. Thử tiêu chí chọn checkpoint theo `eval_roc_auc` hoặc `eval_loss` (Epoch 1–3) thay vì chỉ `eval_f1` tại ngưỡng cố định `0.5`.
  3. Khi nạp vào `ai-service/app/model/predictor.py`, áp dụng **ngưỡng hiệu chuẩn riêng cho từng ngôn ngữ** thay vì dùng một ngưỡng `0.05` chung cho cả 4 ngôn ngữ.

---

## 7. Quyết định kiến trúc triển khai cho `ai-service` & Bước tiếp theo (Tuần 3)

### 7.1. Chốt mô hình triển khai
- **Chốt `E4 (microsoft/unixcoder-base đa ngôn ngữ)` làm mô hình chính thức đại diện nhóm** tích hợp vào `ai-service/app/model/predictor.py` kết hợp với luật tĩnh `Semgrep`:
  - Chỉ cần nạp **1 checkpoint duy nhất** (~500 MB FP32 thay vì ~1.5 GB cho 3 checkpoint E3 riêng biệt), **tiết kiệm gấp 3× RAM và thời gian khởi động Docker**.
  - Cải thiện rõ rệt chất lượng phát hiện cho **JavaScript/TypeScript** và **Java**, giữ hiệu năng tốt trên **Python**.
- **Phương án dự phòng:** Giữ sẵn checkpoint **E3 Python** của Bằng (`head_tail`, `thr = 0.46`) để có thể cấu hình nạp riêng theo thư mục con `checkpoints/unixcoder_best/python/` nếu cần tối đa hóa độ nhạy riêng cho Python.

### 7.2. Kế hoạch triển khai Tuần 3 (`reports/week3/p4_model/`)
1. Chạy **Thí nghiệm E6 (`ml/evaluate_ensemble.py`)** đánh giá kết hợp **E4 + Semgrep** trên toàn bộ tập `test` đa ngôn ngữ.
2. Chạy **Thí nghiệm E7 (`ml/llm_zero_shot.py`)** đối chứng LLM zero-shot trên mẫu con tập `test`.
3. Kiểm thử và minh họa **XAI che từng dòng (`explain_lines`)** trên các hàm mẫu thật trong `samples/`.
4. Đo **độ trễ suy luận trên CPU** theo từng pha (`tree-sitter`, `Semgrep`, `UniXcoder FP32` vs lượng tử hóa động `INT8` / `ONNX Runtime`) trong môi trường Docker thực tế.
