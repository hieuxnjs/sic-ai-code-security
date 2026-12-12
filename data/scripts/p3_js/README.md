# Người 3 — JavaScript/TypeScript data and baseline

Đầu vào CVEfixes do Người 4 cung cấp cần đặt tại `data/raw/cvefixes_js_ts.parquet`.
Chạy các lệnh từ thư mục gốc repository trong môi trường đã cài `ml/requirements.txt`:

```powershell
python data/scripts/p3_js/clean_and_split_jsts.py
python ml/tfidf_baseline.py --data_path data/processed/jsts.parquet --language js_ts --output_dir outputs/p3_jsts_tfidf
python data/scripts/p3_js/run_semgrep_baseline.py --data_path data/processed/jsts.parquet
python ml/train.py --data_path data/processed/jsts.parquet --language js_ts --long_code_strategy head_tail --output_dir checkpoints/unixcoder_jsts
python ml/evaluate.py --model_dir checkpoints/unixcoder_jsts --data_path data/processed/jsts.parquet --language js_ts --long_code_strategy head_tail --output_path outputs/p3_jsts_eval.json
```

Pipeline loại dữ liệu rỗng/ngắn/quá dài, lọc file minified (dòng đơn trên 1.000 ký tự hoặc trung bình trên 300 ký tự/dòng), khử trùng lặp SHA-256 trước split, và gom theo project/commit để tránh leakage. Nó xuất đúng 10 cột, thống kê độ dài tokenizer UniXcoder và giữ nguyên phân bố nhãn ở `val`/`test`.

Semgrep E1 chỉ chạy trên `val` và `test` vì ruleset không cần fit; có thể cần WSL hoặc Kaggle. Fine-tune cần GPU/thời gian và dữ liệu nguồn; không commit parquet, outputs hay checkpoints. Ghi số liệu thực tế vào `reports/week1/p3_js/` và `reports/week2/p3_js/` sau khi chạy — không thay bằng số liệu ước lượng.
