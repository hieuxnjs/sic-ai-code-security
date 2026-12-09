# Script Xử lý Dữ liệu & Baseline Java (Người 2 – Mạnh)

Thư mục này chứa pipeline tái lập quy trình làm sạch, khử trùng lặp, chia `split` theo `project` và chạy đánh giá Baseline Tuần 1 cho ngôn ngữ **Java** (`CVEfixes v1.0.8`).

## Cách chạy lại từ đầu

Đặt file `cvefixes_java.parquet` vào `data/raw/cvefixes_java.parquet`, kích hoạt `.venv` ở thư mục gốc repo rồi chạy:

```bash
# 1. Chạy bộ unit test kiểm tra pipeline
.venv/bin/pytest data/scripts/p2_java/test_java_pipeline.py -v

# 2. Làm sạch, khử trùng lặp SHA-256 và chia split theo project -> data/processed/java.parquet
.venv/bin/python data/scripts/p2_java/clean_and_split_java.py

# 3. Thống kê token (microsoft/unixcoder-base), chạy Semgrep (E1) trên tập test và xuất báo cáo
.venv/bin/python data/scripts/p2_java/eval_baseline_and_stats.py
```

- **Đầu ra dữ liệu (chỉ lưu local / upload Drive-Kaggle, không commit):** `data/processed/java.parquet` (10 cột chuẩn).
- **Đầu ra báo cáo (commit lên Git):** `reports/week1/p2_java/data_and_baseline.md`.
