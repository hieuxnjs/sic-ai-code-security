# Báo cáo tuần 1 — Dữ liệu Python và baseline (Người 1: Bằng)

*Nhánh: `feat/p1-python-data-baseline` · Ngày chạy E1: 09/12/2026 · Seed cố định: 42*

## 1. Tóm tắt

- Bộ dữ liệu Python gồm **7174 hàm** (2589 có lỗi, 4585 an toàn), đủ 10 cột chuẩn, chia train/val/test **theo project** (không có project nào xuất hiện ở hai split).
- Hai baseline đã chạy: **E1** (quét luật Bandit, Semgrep) và **E2** (TF-IDF + Random Forest).
- Quét luật bỏ sót phần lớn hàm có lỗi (Recall tối đa 0.21 ở tập test). E2 đạt Recall 0.83 nhưng ROC-AUC chỉ 0.56, **gần bằng việc chỉ dùng độ dài hàm** (0.554). Đây là mức nền mà mô hình fine-tune cần vượt qua.

## 2. Nguồn dữ liệu và quy trình xử lý

- **Nguồn:** file CVEfixes rút gọn `data/raw/cvefixes_python.parquet` (7528 dòng). Chưa bổ sung SecurityEval/PySecDB nên cột `source` hiện chỉ có `cvefixes`.
- **Gán nhãn:** hàm trước khi sửa (`before_change`) là nhãn 1, hàm sau khi sửa là nhãn 0. Đây là cách gán nhãn xấp xỉ, có nhiễu.
- **Script:** `data/scripts/p1_python/build_python_dataset.py`.

| Bước | Số dòng loại | Còn lại |
|---|---:|---:|
| Đọc dữ liệu thô | — | 7528 |
| Giữ `language == python` | 0 | 7528 |
| Loại nhãn không phải 0/1 hoặc rỗng | 0 | 7528 |
| Loại thiếu `project` hoặc `commit_hash` | 0 | 7528 |
| Làm sạch độ dài (20–20000 ký tự, giữ comment) | 0 | 7528 |
| Loại mã trùng nhưng nhãn mâu thuẫn (147 mã băm) | 300 | 7228 |
| Khử trùng lặp SHA-256 | 54 | 7174 |
| **Kết quả: `data/processed/python.parquet`** | | **7174** |

Chia split theo `project` (mục tiêu 70/15/15), cặp hàm cùng `commit_hash` luôn nằm cùng một split.

## 3. Thống kê dữ liệu

| Split | Nhãn 1 (có lỗi) | Nhãn 0 (an toàn) | Tổng | Tỉ lệ nhãn 1 (%) | Số project |
|---|---:|---:|---:|---:|---:|
| train | 1850 | 3172 | 5022 | 36.8 | 304 |
| val | 325 | 751 | 1076 | 30.2 | 62 |
| test | 414 | 662 | 1076 | 38.5 | 62 |
| **Tổng** | 2589 | 4585 | 7174 | 36.1 | 428 |

**Top 10 CWE ở nhãn 1:**

| CWE | Số mẫu |
|---|---:|
| UNKNOWN | 475 |
| CWE-918 | 162 |
| CWE-79 | 162 |
| CWE-22 | 155 |
| CWE-601 | 122 |
| CWE-444 | 119 |
| CWE-613 | 99 |
| CWE-94 | 97 |
| CWE-400 | 97 |
| CWE-20 | 92 |

**Lưu ý chất lượng dữ liệu:**

- 143/7174 hàm không parse được bằng Python 3 (code Python 2, đoạn dở dang hoặc không phải Python). Các hàm này được giữ lại.
- Tỉ lệ nhãn 1 lệch giữa các split (val 30.2%, test 38.5%) do chia theo project; vì vậy so sánh PR-AUC phải đối chiếu với tỉ lệ nhãn 1 của từng split.
- Độ dài hàm trung vị: nhãn 0 là 637 ký tự, nhãn 1 là 741 ký tự (hàm có lỗi hơi dài hơn).
- Kiểm tra rò rỉ: số project trùng giữa train–val, train–test, val–test đều bằng 0.

## 4. Baseline

Mốc tham chiếu: đoán ngẫu nhiên cho PR-AUC bằng tỉ lệ nhãn 1 (val 0.302, test 0.385). Ngoài ra, **chỉ dùng độ dài hàm làm điểm số** cho ROC-AUC 0.594 (val) và 0.554 (test).

### 4.1 E1 — Quét luật (Bandit 1.9.4, Semgrep 1.188.0)

- Mỗi hàm được ghi ra một file `.py` tạm (có `dedent`), công cụ chạy một lệnh trên cả thư mục. Hàm được coi là có lỗi nếu có ít nhất một cảnh báo ở mức nghiêm trọng đã chọn.
- Bộ luật Semgrep: `p/python`. Bandit: bộ kiểm tra mặc định, không bỏ test nào.
- Chỉ đánh giá trên val và test (công cụ luật không có tham số cần huấn luyện). Hàm không parse được tính là không có cảnh báo (val 25, test 16 hàm).
- Script: `data/scripts/p1_python/run_rule_baselines.py`. Chạy trên Kaggle (CPU): Bandit 8.5 giây, Semgrep 14.6 giây. Semgrep ghi nhận 29 lỗi parse.
- ROC-AUC và PR-AUC của E1 tính từ thang điểm rời rạc (mức nghiêm trọng 0–3), chỉ mang tính tham khảo; so sánh chính dùng Precision, Recall, F1.

**Tập test (n = 1076, dương = 414):**

| Công cụ / ngưỡng | Precision | Recall | F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---|
| Bandit ≥ LOW | 0.3905 | 0.1981 | 0.2628 | 534 / 128 / 332 / 82 |
| Bandit ≥ MEDIUM | 0.5833 | 0.0507 | 0.0933 | 647 / 15 / 393 / 21 |
| Bandit HIGH | 0.5000 | 0.0024 | 0.0048 | 661 / 1 / 413 / 1 |
| Semgrep ≥ INFO | 0.5385 | 0.0169 | 0.0328 | 656 / 6 / 407 / 7 |
| Semgrep ≥ WARNING | 0.5385 | 0.0169 | 0.0328 | 656 / 6 / 407 / 7 |
| Semgrep ERROR | 0.5000 | 0.0048 | 0.0096 | 660 / 2 / 412 / 2 |
| Bandit hoặc Semgrep ≥ 1 | 0.3982 | 0.2126 | 0.2772 | 529 / 133 / 326 / 88 |
| Bandit hoặc Semgrep ≥ 2 | 0.5745 | 0.0652 | 0.1171 | 642 / 20 / 387 / 27 |
| Bandit hoặc Semgrep = 3 | 0.5000 | 0.0072 | 0.0143 | 659 / 3 / 411 / 3 |

**Tập val (n = 1076, dương = 325):**

| Công cụ / ngưỡng | Precision | Recall | F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---|
| Bandit ≥ LOW | 0.3506 | 0.2492 | 0.2914 | 601 / 150 / 244 / 81 |
| Bandit ≥ MEDIUM | 0.5333 | 0.0738 | 0.1297 | 730 / 21 / 301 / 24 |
| Bandit HIGH | 0.8571 | 0.0185 | 0.0361 | 750 / 1 / 319 / 6 |
| Semgrep ≥ INFO | 0.6429 | 0.0277 | 0.0531 | 746 / 5 / 316 / 9 |
| Semgrep ≥ WARNING | 0.6667 | 0.0246 | 0.0475 | 747 / 4 / 317 / 8 |
| Semgrep ERROR | 1.0000 | 0.0123 | 0.0243 | 751 / 0 / 321 / 4 |
| Bandit hoặc Semgrep ≥ 1 | 0.3544 | 0.2585 | 0.2989 | 598 / 153 / 241 / 84 |
| Bandit hoặc Semgrep ≥ 2 | 0.5294 | 0.0831 | 0.1436 | 727 / 24 / 298 / 27 |
| Bandit hoặc Semgrep = 3 | 0.8571 | 0.0185 | 0.0361 | 750 / 1 / 319 / 6 |

**Nhận xét E1:**

- Ở ngưỡng rộng nhất, Bandit bỏ sót khoảng 80% hàm có lỗi; Semgrep gần như không báo gì (chỉ 27/2152 hàm có cảnh báo, bỏ sót hơn 98%). Gộp hai công cụ chỉ nâng Recall lên 0.213.
- Nhiều CWE phổ biến trong tập (SSRF CWE-918, XSS CWE-79, path traversal CWE-22, CWE-444...) là lỗi logic tầng web, ít có luật tương ứng.
- Hạn chế của cách đánh giá: hàm bị tách khỏi file gốc nên không còn `import` và ngữ cảnh; luật phụ thuộc ngữ cảnh (framework, luồng dữ liệu) bị bất lợi. Kết quả phản ánh khả năng quét luật ở mức hàm, không phải hiệu năng của công cụ trên project đầy đủ.

### 4.2 E2 — TF-IDF + Random Forest

- TF-IDF (n-gram 1–2, tối đa 20000 đặc trưng, `sublinear_tf`) chỉ `fit` trên train; Random Forest 200 cây, `class_weight="balanced"`, seed 42.
- Ngưỡng chọn trên val với mục tiêu Recall tối thiểu 0.75: **0.3**. Test chỉ được đánh giá sau khi chốt ngưỡng.
- Script: `ml/tfidf_baseline.py`.

| Tập | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---|
| val | 0.3562 | 0.8308 | 0.4986 | 0.6375 | 0.4056 | 263 / 488 / 55 / 270 |
| test | 0.3986 | 0.8309 | 0.5388 | 0.5609 | 0.4321 | 143 / 519 / 70 / 344 |

**Nhận xét E2:**

- Recall cao (0.83) đạt được nhờ ngưỡng thấp, kèm theo nhiều báo nhầm (519 FP trên test, Precision 0.40).
- ROC-AUC test 0.561 chỉ nhỉnh hơn mức chỉ dùng độ dài hàm (0.554); PR-AUC 0.432 chỉ cao hơn tỉ lệ nhãn 1 của test (0.385) khoảng 0.05. ROC-AUC giảm từ 0.64 (val) xuống 0.56 (test).
- Lý giải khả dĩ (chưa kiểm chứng): cặp hàm trước/sau khi sửa có từ vựng gần như giống nhau, nên đặc trưng bag-of-words khó phân biệt hai lớp; chia theo project cũng khiến phân phối từ vựng khác nhau giữa các split.

## 5. So sánh nhanh (tập test)

| Phương pháp | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Đoán ngẫu nhiên (tham chiếu) | — | — | — | 0.50 | 0.385 |
| Chỉ dùng độ dài hàm | — | — | — | 0.554 | — |
| E1 Bandit ≥ LOW | 0.3905 | 0.1981 | 0.2628 | (0.5050) | (0.3955) |
| E1 Semgrep ≥ INFO | 0.5385 | 0.0169 | 0.0328 | (0.5039) | (0.3872) |
| E1 Bandit hoặc Semgrep ≥ 1 | 0.3982 | 0.2126 | 0.2772 | (0.5091) | (0.3986) |
| **E2 TF-IDF + RF** (ngưỡng 0.3) | 0.3986 | 0.8309 | 0.5388 | 0.5609 | 0.4321 |

*Giá trị trong ngoặc tính từ thang điểm rời rạc, chỉ tham khảo.*

## 6. Hạn chế

- Nhãn trước/sau sửa là nhãn xấp xỉ: hàm "trước khi sửa" có thể còn chứa phần không liên quan đến lỗ hổng.
- 475 mẫu nhãn 1 có CWE `UNKNOWN`, nên chưa phân tích tốt theo từng loại lỗi.
- Chỉ có một nguồn dữ liệu (CVEfixes); chưa có tập kiểm tra phụ độc lập (SecurityEval/PySecDB).
- Tỉ lệ nhãn 1 khác nhau giữa các split, và split theo project chỉ có 62 project mỗi tập val/test, nên số liệu có thể dao động.
- E1 chỉ mô phỏng quét luật mức hàm, không phản ánh quét cả project.

## 7. Tái lập kết quả

```bat
:: E2 (Windows, trong .venv)
python ml\tfidf_baseline.py --data_path data\processed\python.parquet --language python --output_dir outputs\tfidf_baseline

:: E1 - Bandit (Windows, trong .venv)
python -m pip install bandit
python data\scripts\p1_python\run_rule_baselines.py --data_path data\processed\python.parquet --tools bandit
```

```python
# E1 - Bandit + Semgrep (Kaggle, bật Internet)
!pip install -q semgrep bandit
!python sic-ai-code-security/data/scripts/p1_python/run_rule_baselines.py --data_path /kaggle/input/datasets/bangxinchao05/sic-python-parquet/python.parquet --tools bandit,semgrep --output_dir /kaggle/working/rule_baselines
```

## 8. Bước tiếp theo (tuần 2)

- Fine-tune UniXcoder cho Python trên Kaggle bằng `ml/train.py`; chọn cấu hình và ngưỡng chỉ trên val, đọc test một lần.
- Ngưỡng để so sánh: Recall hoặc F1 tốt hơn E2 (Recall 0.83, F1 0.54), kèm PR-AUC cao hơn 0.432.
- Plugin VS Code: hoàn thiện hello world, sau đó quét nhiều file.
