# Báo cáo baseline JS/TS: E1 (Semgrep, ESLint) và E2 (TF-IDF + Random Forest)

*Người thực hiện: [tên] · Ngày chạy: [dd/12/2026] · Môi trường: [Colab/Kaggle, CPU] · Seed: 42*

## 1. Dữ liệu

- File: `data/processed/js_ts.parquet` (11.299 hàm sau làm sạch; 81.181 hàm minified đã loại).
- Chia theo project: train 7.272 / val 2.014 / test 2.013. Không project nào nằm ở hai tập.
- Tỉ lệ nhãn 1 (có lỗi): val [..]%, test [..]% (lấy từ dòng `[E1-JS] Dữ liệu:` của script).

## 2. Cách chạy

```bash
# E1: Semgrep (p/javascript, p/typescript) + ESLint 9 với eslint-plugin-security
pip install semgrep
python data/scripts/p3_js/run_rule_baselines_js.py --data_path data/processed/js_ts.parquet
# E2: TF-IDF (n-gram 1-2) + Random Forest, ngưỡng chọn trên val với Recall >= 0,75
python ml/tfidf_baseline.py --data_path data/processed/js_ts.parquet --language js_ts --output_dir outputs/tfidf_js
```

- E1: mỗi hàm ghi ra một file `.js`/`.ts`. Method đứng một mình được bọc tạm trong `class` để parse được.
  Hàm vẫn lỗi parse sau khi bọc: [..] hàm (`parse_stats` trong `rule_baselines_js_metrics.json`). Hàm lỗi parse tính là không có cảnh báo.
- ESLint: mức 1 = mọi cảnh báo của eslint-plugin-security, mức 2 = luật lõi `no-eval`, `no-implied-eval`, `no-new-func`.
- Công cụ luật không có tham số huấn luyện nên không dùng tập train; ROC/PR-AUC của E1 chỉ tham khảo vì điểm rời rạc.

## 3. Kết quả trên test (n = 2.013, dương = [..])

| Thí nghiệm | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---|
| E1 Semgrep ≥ INFO | | | | – | – | |
| E1 Semgrep ≥ WARNING | | | | – | – | |
| E1 ESLint security (mọi cảnh báo) | | | | – | – | |
| E1 ESLint lõi (eval, new Function) | | | | – | – | |
| E1 Semgrep hoặc ESLint | | | | – | – | |
| E2 TF-IDF + RF (ngưỡng [..] từ val) | | | | | | |
| E3 UniXcoder fine-tune (đã có, thử nghiệm thất bại) | 0,327 | 0,663 | 0,438 | 0,503 | 0,346 | |

Theo ngôn ngữ (test):

| Thí nghiệm | JavaScript P / R / F1 | TypeScript P / R / F1 |
|---|---|---|
| E1 Semgrep ≥ INFO | | |
| E1 ESLint security | | |
| E2 TF-IDF + RF | | |

## 4. Bảng đối chiếu chung ba ngôn ngữ (test)

| Ngôn ngữ | E1 luật tốt nhất (P / R) | E2 TF-IDF + RF (F1 / ROC-AUC) | E3 fine-tune (F1 / ROC-AUC / PR-AUC) | Mức ngẫu nhiên PR-AUC |
|---|---|---|---|---:|
| Python | Bandit ≥ LOW: 0,391 / 0,198 | 0,539 / 0,561 | 0,563 / 0,621 / 0,478 | 0,385 |
| Java | Semgrep: 0,886 / 0,068 | [lấy từ báo cáo P2] | 0,578 / 0,735 / 0,604 | 0,331 |
| JS/TS | [..] | [..] | 0,438 / 0,503 / 0,346 | [..] |

## 5. Nhận xét

- [Recall của luật trên JS/TS so với Python, Java.]
- [E2 có hơn mức ngẫu nhiên không? So sánh với E3 để kết luận vì sao JS/TS chỉ dùng Semgrep trong sản phẩm.]
- [CWE nào luật bắt được, CWE nào bỏ sót (cột `cwe` trong `levels_semgrep.csv`).]

## 6. File kết quả (không commit, nằm trong `outputs/`)

- `outputs/rule_baselines_js/rule_baselines_js_metrics.json`, `levels_semgrep.csv`, `levels_eslint.csv`
- `outputs/tfidf_js/tfidf_baseline_metrics.json`
