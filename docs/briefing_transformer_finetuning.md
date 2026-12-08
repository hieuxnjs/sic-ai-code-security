# Tài liệu Chia sẻ Nội bộ (15 phút): Transformer Encoder & Quy trình Fine-tuning Phát hiện Lỗ hổng

*CHỦ ĐỀ GIẢNG LẠI TUẦN 1 — NGƯỜI 4 (HIẾU)  |  Thời lượng: 15 phút  |  Dành cho: Bằng (P1), Mạnh (P2), Bảo (P3)*

> **Mục tiêu buổi chia sẻ:** Sau 15 phút, cả 4 thành viên đều nắm rõ cách `UniXcoder` đọc mã nguồn để chấm điểm lỗ hổng và tự tay chạy được trọn bộ `ml/tfidf_baseline.py`, `ml/train.py`, `ml/evaluate.py` trên Kaggle GPU cho ngôn ngữ của mình mà không vi phạm kỷ luật chống Data Leakage.

---

## 1. Transformer Encoder đọc mã nguồn như thế nào? (3 phút)

Khác với `Semgrep` (chỉ khớp mẫu biểu thức chính quy / cây cú pháp theo luật cứng) hay `TF-IDF` (chỉ đếm tần suất từ, mất hoàn toàn thứ tự dòng lệnh), **`UniXcoder`** là một mạng **Transformer Encoder 12 tầng** đọc toàn bộ hàm theo cả hai chiều cùng lúc:

```
Mã nguồn 1 hàm  -->  Subword Tokens [<s>, def, login, ..., sql, +, user, </s>]
                -->  12 tầng Self-Attention (Vector 768 chiều cho mỗi token)
                -->  Vector đại diện toàn hàm (tại vị trí <s>)
                -->  Classification Head (Linear 768 -> 2) + Softmax
                -->  Xác suất có lỗ hổng p ∈ [0, 1]
```

- **Cơ chế Self-Attention là chìa khóa:** Ở mỗi tầng, từng token được "nhìn" tới mọi token khác trong hàm và tự tính trọng số chú ý (*attention weights*).
  - *Ví dụ:* Khi hàm có biến `query = "SELECT * FROM users WHERE id=" + req.args.get("id")` ở dòng 5 nhưng đến dòng 18 mới gọi `cursor.execute(query)`, cơ chế **Self-Attention** nối trực tiếp token `execute` ở dòng 18 với phép nối chuỗi `+` và nguồn dữ liệu không tin cậy `req.args.get` ở dòng 5, còn nếu dòng 12 đã có bước ép kiểu `int(user_id)` thì trọng số nguy hiểm sẽ giảm xuống.
- **Lợi thế của `UniXcoder`:** Vì đã được học trước (*pre-train*) trên hàng triệu hàm kèm cấu trúc cây cú pháp **AST**, mô hình đã hiểu sẵn đâu là tên biến, đâu là tham số truyền vào hàm, đâu là nhánh điều kiện `if/else` — chúng ta không phải dạy lại từ đầu mà chỉ **fine-tune** để mô hình phân biệt mẫu an toàn (`0`) và có lỗ hổng (`1`).

---

## 2. Tokenization (BPE / RoBERTa) & Bài toán giới hạn 512 Token (4 phút)

`UniXcoder` và `CodeBERT` dùng bộ tách từ **Byte-Level BPE** (giống RoBERTa) với giới hạn cứng **`max_length = 512` token** (đã tính 2 token đặc biệt mở đầu `<s>` và kết thúc `</s>`, tức còn tối đa **510 token nội dung**):

1. **1 từ trong code $\neq$ 1 token:** Các định danh kiểu `camelCase` hoặc `snake_case` như `sanitizeUserInputQuery` sẽ bị BPE băm thành nhiều subword (`sanitize`, `User`, `Input`, `Query`), cộng thêm khoảng trắng thụt lề và dấu câu. Một hàm khoảng **60–90 dòng code** đã có thể chạm mốc 512 token.
2. **Rủi ro khi hàm vượt 512 token:** Nếu lỗ hổng nằm ở cuối hàm (dòng 120) mà ta chỉ cắt giữ phần đầu thì mô hình không bao giờ nhìn thấy dòng gây lỗi! Vì vậy báo cáo dữ liệu Tuần 1 của Bằng, Mạnh, Bảo **bắt buộc thống kê % hàm vượt 512 token**.
3. **3 chiến lược xử lý hàm dài (> 510 token nội dung):**
   - **Cách 1 — Cắt giữ phần đầu (`head_only`, mặc định chuẩn):** Giữ 510 token đầu tiên (`truncation=True`). Nhanh nhất, phù hợp khi đa số hàm ngắn `< 512` token.
   - **Cách 2 — Giữ Đầu + Cuối (`head_tail`):** Giữ **128 token đầu** (chứa chữ ký hàm, tham số đầu vào) + **382 token cuối** (nơi thường thực thi truy vấn DB / trả kết quả nhạy cảm). Không tăng thời gian huấn luyện.
   - **Cách 3 — Cửa sổ trượt (`sliding_window`, dùng khi suy luận / thí nghiệm E8):** Trượt cửa sổ 512 token với bước nhảy (*stride*) 256 token qua toàn bộ hàm dài, chấm điểm từng đoạn rồi lấy **điểm xác suất cao nhất** `max(p_i)`. Không bỏ sót lỗi ở giữa/cuối hàm nhưng tốn CPU gấp 2–3 lần trên hàm dài.

---

## 3. Quy trình Fine-tuning Phân loại Nhị phân & Xử lý Mất cân bằng (4 phút)

Khi fine-tune trên `CVEfixes`, cả nhóm sử dụng chung cấu hình chuẩn để đảm bảo công bằng và tái lập (`SEED = 42`):

| Thành phần | Thiết lập chuẩn trong `ml/train.py` | Ý nghĩa thực tế |
|---|---|---|
| **Classification Head** | `AutoModelForSequenceClassification(..., num_labels=2)` | Thêm lớp phân loại tuyến tính (kèm Dropout) lên trên vector `<s>` (768 chiều) ra 2 logit `[logit_0, logit_1]`. |
| **Optimizer & LR** | `AdamW`, `lr = 2e-5`, `weight_decay = 0.01` | Learning rate phải rất nhỏ (`1e-5` đến `3e-5`). Đặt quá lớn (`1e-3`) sẽ phá hỏng tri thức code đã pre-train (*catastrophic forgetting*). |
| **Warmup** | `warmup_ratio = 0.1` (10% số bước đầu) | Tăng dần LR từ `0` lên `2e-5` ở đầu epoch 1 để lớp Classification Head mới khởi tạo ngẫu nhiên ổn định trước khi cập nhật sâu vào 12 tầng Encoder. |
| **Mixed Precision (`fp16`)** | `--fp16` (bật trên GPU T4/P100 Kaggle) | Tính toán 16-bit giúp giảm gần một nửa VRAM và tăng tốc train ~1.8–2 lần mà hầu như không giảm độ chính xác. |
| **Xử lý mất cân bằng (`class_weight`)** | Trọng số nghịch đảo tần suất lớp trên tập `train`: $w_c = \frac{N_{\text{train}}}{2 \cdot N_c}$ truyền vào `CrossEntropyLoss(weight=w)` | Mẫu có lỗ hổng (`label = 1`) thường ít hơn mẫu an toàn (`label = 0`). Phạt nặng hơn khi mô hình đoán sót nhãn `1`, trong khi **vẫn giữ nguyên phân bố thật của `val` và `test`**. |
| **Early Stopping** | Theo dõi `val_pr_auc` / `val_f1` sau mỗi epoch (`patience = 2`) | Fine-tune code thường hội tụ nhanh ở epoch 3–5; dừng sớm giúp tránh học vẹt (*overfitting*) và tự động lưu lại checkpoint tốt nhất. |
| **Chọn ngưỡng (`threshold`)** | Quét ngưỡng trên tập **`val`** (ưu tiên **Recall**) trong `ml/evaluate.py` | Mặc định `0.5` thường bỏ sót lỗ hổng. Hạ ngưỡng hợp lý (VD `0.35–0.45`) chọn trên `val` giúp tăng Recall; **tuyệt đối cấm chọn ngưỡng trên tập `test`**. |

---

## 4. Hướng dẫn chạy thực hành trên Kaggle GPU (4 phút)

Sau khi Bằng (`python.parquet`), Mạnh (`java.parquet`), Bảo (`jsts.parquet`) đã xuất xong file dữ liệu 10 cột chuẩn (đã khử trùng lặp và chia `split` theo `project` / `commit_date`), mở Kaggle Notebook (bật **Accelerator: GPU T4 x2** hoặc **GPU P100**), clone repo và chạy đúng 3 lệnh sau:

### Bước 1: Chạy Baseline học máy cổ điển (Thí nghiệm E2 — TF-IDF + Random Forest)
*(Có thể chạy trên CPU, mất khoảng 1–3 phút)*

```bash
python ml/tfidf_baseline.py \
    --data_path /kaggle/input/<dataset-cua-ban>/python.parquet \
    --output_dir outputs/e2_tfidf_python \
    --seed 42
```

### Bước 2: Fine-tune `UniXcoder` (Thí nghiệm E3 — Mô hình riêng từng ngôn ngữ)
*(Tuần 1 chạy thử trước `--epochs 1` trên mẫu con để kiểm tra thông luồng; Tuần 2 chạy full `--epochs 5`)*

```bash
python ml/train.py \
    --data_path /kaggle/input/<dataset-cua-ban>/python.parquet \
    --model_name microsoft/unixcoder-base \
    --language python \
    --output_dir checkpoints/unixcoder_python \
    --max_length 512 \
    --long_code_strategy head \
    --batch_size 8 \
    --grad_accum 2 \
    --lr 2e-5 \
    --epochs 4 \
    --seed 42
```

*(Để chạy đối chứng **CodeBERT — Thí nghiệm E5**, giữ nguyên mọi tham số và chỉ đổi `--model_name microsoft/codebert-base` và `--output_dir checkpoints/codebert_python`).*

### Bước 3: Chọn ngưỡng trên `val` & Đánh giá chính thức trên `test`

```bash
python ml/evaluate.py \
    --model_dir checkpoints/unixcoder_python/best_model \
    --data_path /kaggle/input/<dataset-cua-ban>/python.parquet \
    --language python \
    --min_recall 0.75 \
    --output_path outputs/eval_unixcoder_python.json
```

- Lệnh `evaluate.py` sẽ:
  1. Chấm xác suất trên tập `val` để tìm `best_threshold` ưu tiên **Recall** (nhưng không dùng tập `test` để dò ngưỡng).
  2. Đóng băng `best_threshold` đó, chấm **đúng 1 lần** trên tập `test` và xuất bảng **Precision, Recall, F1, ROC-AUC, PR-AUC, Confusion Matrix** (tổng thể và tách riêng từng ngôn ngữ) ra file Markdown/JSON để các bạn dán thẳng vào thư mục `reports/`.

---

### Checklist 4 câu hỏi tự kiểm tra trước khi bấm Train
1. File `.parquet` của bạn đã khử trùng lặp mã băm **trước** khi chia `split` chưa?
2. Cặp hàm `before/after` cùng `commit_hash` đã nằm chung trong một `split` chưa?
3. Có bật `--seed 42` và lưu lại `best_model` ra Kaggle Output / Google Drive để nộp checkpoint chưa?
4. Tuyệt đối không chỉnh sửa siêu tham số dựa trên điểm tập `test` — mọi thử nghiệm chỉ nhìn điểm tập `val`!
