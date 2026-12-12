# Người 3: dữ liệu và baseline JavaScript/TypeScript

Bộ dữ liệu chính thức: `p3_js_ts.parquet`, 11.757 hàm (md5 `1b7b9e26f1f4fe5c9f15fa696ab76595`), chia 80/10/10 theo project.
Đầu vào CVEfixes (do Người 4 cung cấp) đặt tại `data/raw/cvefixes_js_ts.parquet`. Chạy từ thư mục gốc repo:

```bash
# 1. Làm sạch + chia tập (seed 42)
python data/scripts/p3_js/clean_and_split_jsts.py --output data/processed/p3_js_ts.parquet \
    --stats-json data/processed/p3_js_ts_cleaning_stats.json
# 2. E1: Semgrep (luật của sản phẩm) + ESLint security; cần Node.js >= 18, chạy trên Linux/WSL/Colab/Kaggle
python data/scripts/p3_js/run_rule_baselines_js.py --data_path data/processed/p3_js_ts.parquet \
    --semgrep_config ai-service/rules/javascript.yaml
# 3. E2: TF-IDF + Random Forest
python ml/tfidf_baseline.py --data_path data/processed/p3_js_ts.parquet --language js_ts --output_dir outputs/tfidf_jsts
# 4. E3: fine-tune UniXcoder chỉ JS/TS (GPU)
python ml/train.py --data_path data/processed/p3_js_ts.parquet --language js_ts --long_code_strategy head_tail \
    --output_dir checkpoints/unixcoder_jsts
```

Không commit parquet, `outputs/` hay checkpoint. Kết quả ghi vào `reports/week1/p3_js/data_and_baseline.md` và `reports/week2/p3_js/`.

Lịch sử: bản dữ liệu đầu tiên (11.299 hàm, chia 70/15/15) tạo bằng `build_js_dataset.py`, đã xóa khỏi thư mục này; xem lại ở commit `6230969` nếu cần tái lập E3 cũ trong `reports/week2/p3_js/experiment_log.md`.
