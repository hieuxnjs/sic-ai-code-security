### Author: DinhManH342005
# Nhật ký thí nghiệm tuần 2 — Fine-tune UniXcoder cho Java

*Chạy ngày 12/12/2026 trên Google Colab (GPU Tesla T4). Mọi lựa chọn cấu hình và ngưỡng chỉ dựa trên tập **val**; tập test chỉ đọc một lần cho cấu hình đã chốt.*

## 1. Môi trường và cấu hình

- Dữ liệu: `data/processed/java.parquet` (7.719 hàm; train 4.955 / val 1.387 / test 1.377), chia theo project, không rò rỉ project/commit giữa các split (xem `reports/week1/p2_java/data_and_baseline.md`).
- Mô hình: `microsoft/unixcoder-base`, tối đa 512 token, chiến lược cắt `head_tail`, fp16, batch 8 × grad_accum 2 (= 16), lr 2e-5, tối đa 4 epoch, early stopping theo F1 trên val, seed 42.
- Trọng số lớp tính từ train: `{0: 0.8128, 1: 1.2992}`.
- Cấu hình được giữ **giống hệt cấu hình đã chốt cho Python** (`reports/week2/p1_python/experiment_log.md`) để so sánh giữa hai ngôn ngữ; chưa dò lưới riêng cho Java.
- Thống kê độ dài: 12,01% hàm train và 8,07% hàm val vượt 512 token (trung vị 147 / 111 token, p95 khoảng 850 / 790).
- Mã: `ml/train.py` (không sửa).

## 2. Chọn ngưỡng trên val

Ngưỡng chọn tự động bằng `find_best_threshold` (tối đa F1 với điều kiện Recall ≥ 0,75): **0,43**.

| Tập | Ngưỡng | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| val | 0,43 | 0,3722 | 0,8268 | 0,5133 | 0,5998 | 0,3940 | 295 | 636 | 79 | 377 |

## 3. Kết quả trên test (cấu hình đã chốt, đọc một lần)

| Phương pháp | Ngưỡng | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| E1 Semgrep (`p/java`, `p/security-audit`, `p/owasp-top-ten`) | — | **0,8857** | 0,0680 | 0,1263 | — | — |
| E2 TF-IDF + RF (`ml/tfidf_baseline.py`, seed 42) | 0,15 | 0,3386 | **0,9912** | 0,5047 | 0,6240 | 0,5294 |
| **E3 UniXcoder fine-tune (seed 42)** | 0,43 | 0,4552 | 0,7917 | **0,5781** | **0,7347** | **0,6037** |

Ma trận nhầm lẫn E3 trên test: TN 489, FP 432, FN 95, TP 361 (n = 1.377, 456 dương; tỉ lệ dương 0,331).

### E6 — Ensemble Java (test)

Bảng dưới đây báo cáo kết quả E6 trên test; cấu hình model/ensemble được chọn trên val.

| Cấu hình | Chọn trên val | Precision | Recall | F1 | ROC-AUC | PR-AUC | TP | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E1_semgrep | — | 0,9639 | 0,1754 | 0,2968 | — | — | 80 | 3 | 376 |
| E3_model | threshold=0,43 | 0,4552 | 0,7917 | 0,5781 | 0,7348 | 0,6038 | 361 | 432 | 95 |
| E6a_or | model_threshold=0,43 | 0,4541 | 0,7917 | 0,5771 | — | — | 361 | 434 | 95 |
| E6b_and | model_threshold=0,81 | 1,0000 | 0,1250 | 0,2222 | — | — | 57 | 0 | 399 |
| E6c_fusion | weight=0,0, threshold=0,43 | 0,4552 | 0,7917 | 0,5781 | 0,7348 | 0,6038 | 361 | 432 | 95 |

## 4. Nhận xét

- **So với Semgrep:** mô hình bắt được 361/456 hàm lỗi (Recall 0,79) so với 31/456 của Semgrep (0,07), F1 cao hơn khoảng 4,6 lần. Đổi lại, Precision thấp hơn nhiều (0,46 so với 0,89): mô hình báo nhầm 432 hàm an toàn. Hai phương pháp bổ sung cho nhau, đúng là lý do dùng ensemble (E6): Semgrep cho cảnh báo chắc chắn, mô hình mở rộng độ phủ.
- **So với E2 (TF-IDF + Random Forest):** Để giữ Recall ≥ 0,75 trên val, TF-IDF + RF phải hạ ngưỡng xuống 0,15 (val: P=0,3351, R=0,9452, F1=0,4948, ROC-AUC=0,5529, PR-AUC=0,3823), dẫn đến trên test gần như gắn cờ toàn bộ mẫu (TP=452, FP=883/921 hàm an toàn, Precision chỉ 0,3386 ≈ tỉ lệ dương 0,331). **E3 UniXcoder vượt rõ cả E1 và E2** về F1 (0,5781 so với 0,5047), ROC-AUC (0,7347 so với 0,6240) và PR-AUC (0,6037 so với 0,5294), cắt giảm hơn một nửa số ca báo nhầm (432 so với 883) trong khi vẫn giữ Recall ~0,79.
- **Đạt cổng tuần 2** ("mô hình tốt hơn baseline ở Recall hoặc F1") so với cả E1 và E2.
- **PR-AUC 0,60** trên test, cao hơn mức ngẫu nhiên (0,33) khoảng 0,27; tốt hơn rõ Python (PR-AUC 0,48, mức ngẫu nhiên 0,385).
- **Chênh lệch val và test lớn** (ROC-AUC 0,60 so với 0,73; PR-AUC 0,39 so với 0,60). Mỗi tập chỉ có 39 project, nên kết quả phụ thuộc nhiều vào việc project nào rơi vào tập nào. Con số test có thể lạc quan; không nên trình bày 0,73 như mức chắc chắn. Ngưỡng 0,43 vẫn giữ được Recall ≥ 0,75 trên test (0,79).
- **Giới hạn:** mới có một seed. Với độ lệch chuẩn giữa seed của Python (F1 khoảng 0,019), cần chạy thêm seed 43, 44 để báo cáo trung bình ± độ lệch chuẩn.

## 5. Việc tiếp theo

- [x] Chạy E2: `python ml/tfidf_baseline.py --data_path data/processed/java.parquet --language java` (đã hoàn tất và cập nhật bảng kết quả).
- [x] Chạy thêm seed 43, 44 (cùng cấu hình, trên Kaggle/Colab) để ước lượng độ dao động.
- [ ] Phân tích lỗi: xem 20 ca FP có điểm cao nhất và 20 ca FN, nhóm theo CWE (làm cùng E6 ở Tuần 3).
- [x] Bàn giao: `best_model` + `metrics_summary.json` đặt ở `checkpoints/unixcoder_best/java/`; AI Service tự đọc ngưỡng 0,43 từ `metrics_summary.json`.

---

## Cập nhật Thí nghiệm E6 — Ensemble (UniXcoder + Semgrep) trên tập `test` Java

*Cấu hình chọn trên tập `val` (1.387 hàm), đánh giá chính thức 1 lần trên tập `test` (1.377 hàm).*

| Cấu hình | Chọn trên `val` | Precision | Recall | F1 | ROC-AUC | PR-AUC | TP | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `E1_semgrep` (rules local) | — | 0.9639 | 0.1754 | 0.2968 | — | — | 80 | 3 | 376 |
| `E3_model` (UniXcoder) | `threshold=0.43` | 0.4552 | 0.7917 | **0.5781** | **0.7348** | **0.6038** | 361 | 432 | 95 |
| `E6a_or` | `model_threshold=0.43` | 0.4541 | 0.7917 | 0.5771 | — | — | 361 | 434 | 95 |
| `E6b_and` | `model_threshold=0.81` | **1.0000** | 0.1250 | 0.2222 | — | — | 57 | **0** | 399 |
| `E6c_fusion` | `weight=0.0, threshold=0.43` | 0.4552 | 0.7917 | **0.5781** | **0.7348** | **0.6038** | 361 | 432 | 95 |

*Xem phân tích lỗi chi tiết (Top 20 FP / Top 20 FN theo CWE) tại [`reports/week3/p2_java/ensemble_and_error_analysis.md`](../../week3/p2_java/ensemble_and_error_analysis.md).*

## 6. Độ ổn định 3 seed (42, 43, 44)

Chạy seed 43/44 trên Kaggle với cùng cấu hình `head_tail`, 512 token, batch 8 × grad_accum 2, lr 2e-5, tối đa 4 epoch. Ngưỡng được chọn riêng trên tập val cho từng seed; test chỉ đánh giá sau khi chốt ngưỡng.

| Seed | Ngưỡng val | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---:|---:|---:|---:|---:|---:|---:|
| 42 | 0.43 | 0.4552 | 0.7917 | 0.5781 | 0.7347 | 0.6037 |
| 43 | 0.40 | 0.3616 | 0.8509 | 0.5075 | 0.6231 | 0.4197 |
| 44 | 0.07 | 0.3987 | 0.9364 | 0.5593 | 0.7428 | 0.5978 |
| **Mean ± std** | — | **0.4052 ± 0.0471** | **0.8597 ± 0.0727** | **0.5483 ± 0.0366** | **0.7002 ± 0.0669** | **0.5404 ± 0.1046** |

Độ lệch chuẩn là **sample standard deviation** (`ddof=1`, `n=3`) để phù hợp với báo cáo tổng hợp trên Kaggle.

- Seed 43 và 44 đều có Recall test cao hơn seed 42, nhưng Precision/F1 biến động rõ; seed 43 có PR-AUC thấp nhất (`0.4197`).
- Seed 44 chọn ngưỡng rất thấp (`0.07`) trên val để đạt Recall cao, dẫn Recall test `0.9364` nhưng Precision chỉ `0.3987`.
- Với 3 seed, F1 trung bình `0.5483 ± 0.0366` và PR-AUC trung bình `0.5404 ± 0.1046`. Kết quả vẫn có độ dao động lớn nên không nên trình bày một seed duy nhất là mức hiệu năng chắc chắn.
