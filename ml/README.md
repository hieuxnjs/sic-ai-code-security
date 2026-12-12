# Thư mục `ml/` — Pipeline huấn luyện và đánh giá mô hình

- **Chủ sở hữu chính:** **Người 4 – Hiếu** (viết và bảo trì khung huấn luyện/đánh giá).
- **Người sử dụng:** **Bằng (Người 1), Mạnh (Người 2), Bảo (Người 3)** (gọi script để chạy baseline TF-IDF và fine-tune trên dữ liệu ngôn ngữ của mình ở local hoặc Kaggle/Colab).
- **Quy tắc tránh xung đột:** Bằng, Mạnh, Bảo không tự ý sửa logic chung trong `ml/` trên nhánh của mình; nếu cần thêm tham số hãy báo Hiếu hoặc truyền qua file cấu hình trong `ml/configs/`.

## Dự kiến các file chính
- `tfidf_baseline.py` — Baseline học máy cổ điển (E2: TF-IDF + Random Forest).
- `train.py` — Fine-tune UniXcoder / CodeBERT (E3, E4, E5) với class weights / focal loss, cố định `seed`, `max_length=512`, early stopping.
- `evaluate.py` — Chọn ngưỡng ưu tiên Recall trên `val` và xuất báo cáo chỉ số (Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix) trên `test`.
- `evaluate_ensemble.py` — **E6**: ensemble mô hình + Semgrep (OR / AND / fusion), chọn cấu hình trên val, báo cáo test; so sánh cùng E1, E3.
- `llm_zero_shot.py` — **E7**: LLM zero-shot trên mẫu con phân tầng của test (dùng client LLM của AI Service), đo chỉ số và độ trễ; chạy tiếp được nếu bị ngắt.
- `configs/` — Cấu hình siêu tham số cho từng thí nghiệm.

> **Lưu ý:** Mọi checkpoint sinh ra lưu vào thư mục gốc `checkpoints/` (hoặc ổ đĩa Kaggle/Drive), **tuyệt đối không commit** file `.pt`, `.bin`, `.safetensors`, `.onnx`, `.pkl` lên Git.
