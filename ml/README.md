# Thư mục `ml/` — Pipeline huấn luyện và đánh giá mô hình

- **Chủ sở hữu chính:** **Người 4 – Hiếu** (viết và bảo trì khung huấn luyện/đánh giá).
- **Người sử dụng:** **Bằng (Người 1), Mạnh (Người 2), Bảo (Người 3)** (gọi script để chạy baseline TF-IDF và fine-tune trên dữ liệu ngôn ngữ của mình ở local hoặc Kaggle/Colab).
- **Quy tắc tránh xung đột:** Bằng, Mạnh, Bảo không tự ý sửa logic chung trong `ml/` trên nhánh của mình; nếu cần thêm tham số hãy báo Hiếu hoặc truyền qua file cấu hình trong `ml/configs/`.

## Các script chính
- `tfidf_baseline.py` — Baseline học máy cổ điển (E2: TF-IDF + Random Forest).
- `train.py` — Fine-tune UniXcoder / CodeBERT (E3, E4, E5) với `class_weight`, cố định `SEED = 42`, `max_length = 512`, hỗ trợ `head` / `head_tail` và Early Stopping.
- `evaluate.py` — Chọn ngưỡng ưu tiên Recall trên `val` và xuất báo cáo chỉ số (Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix) trên `test`.
- `evaluate_ensemble.py` — Đánh giá Hybrid Ensemble (E6: `E4/E3 + Semgrep` theo OR, AND, Fusion).
- `llm_zero_shot.py` — Đánh giá đối chứng LLM Zero-shot (E7) trên mẫu con tập `test`.
- `benchmark_cpu_int8.py` — Đo độ trễ suy luận thuần CPU và so sánh chất lượng giữa **FP32** và **Dynamic INT8**.
- `xai_line_occlusion.py` — Giải thích dòng đáng ngờ bằng phương pháp che từng dòng (*Line-Occlusion*).
- `smoke_test.py` — Kiểm thử nhanh end-to-end trên dữ liệu giả lập 60 mẫu.

## Cách chạy 2 script Tuần 3 mới
```bash
# 1. Benchmark CPU FP32 vs Dynamic INT8 (mặc định 50 mẫu/ngôn ngữ, ngưỡng 0.05)
python ml/benchmark_cpu_int8.py \
    --data_path data/processed/all_3langs_split.parquet \
    --checkpoint checkpoints/unixcoder_best \
    --n_per_lang 50 \
    --threshold 0.05 \
    --output_path outputs/cpu_quantization_benchmark.json

# 2. XAI Line-Occlusion (trích mẫu lỗi điểm cao từ tập test hoặc test 1 file code bất kỳ)
python ml/xai_line_occlusion.py \
    --checkpoint checkpoints/unixcoder_best \
    --data_path data/processed/all_3langs_split.parquet \
    --languages python,java,javascript \
    --top_k 3 \
    --output_path outputs/xai_line_occlusion_examples.json
```

## Chuẩn bị Checkpoint trước khi chạy `docker compose up`
- Tải thư mục `e4_unixcoder_multilang/best_model` (gồm `config.json`, `model.safetensors`, `tokenizer.json`, `vocab.json`, `merges.txt` và `metrics_summary.json`) từ Kaggle Output / kho checkpoint dùng chung của nhóm.
- Đặt toàn bộ nội dung của `best_model/` vào thư mục local **`checkpoints/unixcoder_best/`** (giữ nguyên định dạng **FP32** theo kết quả benchmark Tuần 3), sau đó chạy `docker compose up --build`.
- **Tuyệt đối không commit** file trọng số (`.safetensors`, `.pt`, `.bin`, `.onnx`, `.pkl`) hay file dữ liệu (`.parquet`, `.csv`) lên Git.
