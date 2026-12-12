# Báo cáo tuần 1: dữ liệu JS/TS và baseline E1, E2 (Người 3)

*Dữ liệu: `p3_js_ts.parquet` (md5 `1b7b9e26f1f4fe5c9f15fa696ab76595`) · Chạy ngày 13/12/2026 · Seed 42 · scikit-learn 1.10.0, Semgrep 1.189.0, ESLint 9 + eslint-plugin-security 3*

## 1. Tóm tắt

- Bộ dữ liệu JS/TS chính thức có **11.757 hàm** (4.190 có lỗi, 35,6%), tạo bằng `data/scripts/p3_js/clean_and_split_jsts.py`, chia train/val/test 80/10/10 **theo project**, không project nào nằm ở hai tập.
- **E1 (luật)** bỏ sót phần lớn lỗi: Semgrep (bộ luật của sản phẩm) Recall 0,078; ESLint security Recall 0,243; gộp cả hai Recall 0,286 với Precision 0,451 trên test.
- **E2 (TF-IDF + Random Forest)** chỉ đạt Recall ≥ 0,75 khi hạ ngưỡng xuống 0,20, gần như gắn nhãn "có lỗi" cho mọi hàm; ROC-AUC 0,563, PR-AUC 0,446 so với mức ngẫu nhiên 0,392. Đây là mức nền mà E3/E4 phải vượt.
- Bộ này thay cho bản 11.299 hàm (`build_js_dataset.py`) đã dùng trong nhật ký tuần 2; E3 cũ vì vậy không so trực tiếp được với E1, E2 ở đây.

## 2. Quy trình làm sạch

| Bước | Trước | Sau | Loại |
|---|---:|---:|---:|
| Giữ ngôn ngữ JS/TS | 94.335 | 94.335 | 0 |
| Nhãn hợp lệ {0, 1} | 94.335 | 94.335 | 0 |
| Bỏ code rỗng/NULL | 94.335 | 94.335 | 0 |
| Độ dài 20–20.000 ký tự | 94.335 | 94.303 | 32 |
| Số dòng ≤ 800 | 94.303 | 94.303 | 0 |
| Bỏ code minified (trung bình > 300 hoặc dòng dài nhất > 1.000 ký tự) | 94.303 | 14.208 | 80.095 |
| Bỏ file bundle/generated/packed | 14.208 | 14.182 | 26 |
| Giữ đoạn giống hàm (có `(` và `{` hoặc `=>`) | 14.182 | 13.840 | 342 |
| Loại mã trùng nhưng nhãn mâu thuẫn | 13.840 | 12.830 | 1.010 |
| Khử trùng lặp SHA-256 | 12.830 | **11.757** | 1.073 |

85% dữ liệu thô là code minified, nên bước lọc này quyết định chất lượng tập JS/TS. 324 commit chỉ còn một phía (trước hoặc sau khi vá) sau khi lọc.

## 3. Thống kê dữ liệu

| Split | Ngôn ngữ | Có lỗi | An toàn | Tổng | Tỉ lệ có lỗi | Số project |
|---|---|---:|---:|---:|---:|---:|
| train | JavaScript | 2.533 | 4.752 | 7.285 | 34,8% | 311 (cả hai ngôn ngữ) |
| train | TypeScript | 747 | 1.373 | 2.120 | 35,2% | |
| val | JavaScript | 365 | 546 | 911 | 40,1% | 216 |
| val | TypeScript | 84 | 181 | 265 | 31,7% | |
| test | JavaScript | 364 | 547 | 911 | 40,0% | 216 |
| test | TypeScript | 97 | 168 | 265 | 36,6% | |
| **Tổng** | | **4.190** | **7.567** | **11.757** | **35,6%** | 743 |

- Kiểm tra rò rỉ: số project trùng giữa train–val, train–test, val–test đều bằng 0; không còn mã trùng (SHA-256).
- CWE phổ biến ở hàm có lỗi: CWE-79 (XSS) 955, CWE-89 (SQL injection) 612, CWE-78 (command injection) 285, CWE-1321 (prototype pollution) 253; 396 hàm có lỗi không rõ CWE.

## 4. E1: quét luật

- Script: `data/scripts/p3_js/run_rule_baselines_js.py`. Mỗi hàm ghi ra một file `.js`/`.ts`.
- Hàm tách khỏi class hoặc object (`name: function () {...}`) không parse được khi đứng một mình. Script thử bọc trong `class` rồi trong object literal: 455 hàm parse được nhờ bọc, 469/2.352 hàm (19,9%) vẫn lỗi parse và được tính là không có cảnh báo.
- Semgrep dùng `ai-service/rules/javascript.yaml`, tức đúng bộ luật offline mà sản phẩm dùng. ESLint mức 1 = mọi cảnh báo của eslint-plugin-security; mức 2 = luật lõi `no-eval`, `no-implied-eval`, `no-new-func`.
- Thời gian: ESLint 16 s, Semgrep 11 s cho 2.352 hàm (CPU).

**Tập test (n = 1.176, có lỗi = 461):**

| Công cụ / mức | Precision | Recall | F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---|
| Semgrep, mọi cảnh báo | 0,522 | 0,078 | 0,136 | 682 / 33 / 425 / 36 |
| Semgrep, mức ERROR | 0,700 | 0,015 | 0,030 | 712 / 3 / 454 / 7 |
| ESLint security, mọi cảnh báo | 0,441 | 0,243 | 0,313 | 573 / 142 / 349 / 112 |
| ESLint lõi (eval, new Function) | 0,750 | 0,013 | 0,026 | 713 / 2 / 455 / 6 |
| Semgrep hoặc ESLint | 0,451 | 0,286 | 0,350 | 554 / 161 / 329 / 132 |

Theo ngôn ngữ (test, mọi cảnh báo): JavaScript Semgrep R 0,082, ESLint R 0,245; TypeScript Semgrep R 0,062, ESLint R 0,237.

Số hàm có lỗi bị phát hiện theo CWE (test):

| CWE | Số hàm có lỗi | Semgrep bắt | ESLint bắt |
|---|---:|---:|---:|
| CWE-79 XSS | 150 | 14 | 28 |
| CWE-1321 Prototype pollution | 36 | 3 | 25 |
| CWE-22 Path traversal | 22 | 0 | 5 |
| CWE-89 SQL injection | 18 | 4 | 1 |
| CWE-918 SSRF | 18 | 0 | 2 |
| CWE-78 Command injection | 13 | 1 | 0 |

ESLint bắt được nhiều prototype pollution nhờ luật `detect-object-injection`, nhưng luật này cũng báo trên mọi truy cập `obj[key]` nên tạo nhiều báo nhầm (142 FP).

## 5. E2: TF-IDF + Random Forest

`python ml/tfidf_baseline.py --data_path data/processed/p3_js_ts.parquet --language js_ts`: TF-IDF n-gram 1–2, 20.000 đặc trưng, chỉ fit trên train; Random Forest 200 cây, class_weight balanced; ngưỡng chọn trên val (tối đa F1 với Recall ≥ 0,75).

| Tập | Ngưỡng | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---|
| Test (tổng) | 0,20 | 0,402 | 0,965 | 0,568 | 0,563 | 0,446 | 53 / 662 / 16 / 445 |
| Test JavaScript | 0,20 | 0,409 | 0,967 | 0,575 | 0,569 | 0,457 | |
| Test TypeScript | 0,20 | 0,377 | 0,959 | 0,541 | 0,521 | 0,383 | |

- Ngưỡng thấp (0,20) cho thấy xác suất của mô hình dồn về một khoảng hẹp: chỉ 53/715 hàm an toàn được nhận đúng, nên Recall cao không có giá trị thực tế.
- Kết quả E2 thay đổi nhẹ giữa các môi trường (ROC-AUC 0,557–0,563, ngưỡng 0,14–0,21 trên Kaggle và máy khác) do khác phiên bản scikit-learn; bảng trên dùng scikit-learn 1.10.0.

## 6. Bảng đối chiếu chung (test)

| Ngôn ngữ | E1 luật tốt nhất (P / R) | E2 TF-IDF + RF (F1 / ROC-AUC / PR-AUC) | Mức ngẫu nhiên PR-AUC |
|---|---|---|---:|
| Python | Bandit ≥ LOW: 0,391 / 0,198 | 0,539 / 0,561 / 0,432 | 0,385 |
| Java | Semgrep: 0,886 / 0,068 | [lấy từ báo cáo P2] | 0,331 |
| JS/TS | Semgrep hoặc ESLint: 0,451 / 0,286 | 0,568 / 0,563 / 0,446 | 0,392 |

## 7. Nhận xét

- Như Python và Java, quét luật trên JS/TS bỏ sót hơn 70% hàm có lỗi; bộ luật offline của sản phẩm chỉ bắt 7,8%. Lỗi XSS, path traversal, SSRF phụ thuộc luồng dữ liệu nên khó bắt bằng mẫu trong một hàm.
- E2 trên JS/TS chỉ nhỉnh hơn ngẫu nhiên, TypeScript gần như ngẫu nhiên (ROC-AUC 0,521). Nhãn "trước/sau khi vá" ở mức hàm nhiễu, và 20% hàm là đoạn method/thuộc tính bị cắt khỏi ngữ cảnh.
- Việc tiếp theo: chạy lại E3 chỉ JS/TS trên đúng bộ dữ liệu này để so với E4 (mô hình chung 3 ngôn ngữ) và tách được hiệu quả của học chuyển giao khỏi hiệu quả của bước làm sạch dữ liệu.

## 8. Tái lập

```bash
python data/scripts/p3_js/clean_and_split_jsts.py ...          # tạo p3_js_ts.parquet (xem README trong thư mục)
python data/scripts/p3_js/run_rule_baselines_js.py --data_path data/processed/p3_js_ts.parquet --semgrep_config ai-service/rules/javascript.yaml
python ml/tfidf_baseline.py --data_path data/processed/p3_js_ts.parquet --language js_ts --output_dir outputs/tfidf_jsts
```
Kết quả chi tiết nằm trong `outputs/` (không commit).
