# Báo cáo Tuần 3 — Hybrid Ensemble (E6), XAI, Benchmark CPU & Đối chứng LLM (E7)

*Người phụ trách: Người 4 — Hiếu (ML Pipeline & DevOps) · Ngày tổng hợp: 13/12/2026 · `SEED = 42`*

---

## 1. Mục tiêu Tuần 3

Hoàn thiện tích hợp mô hình **E4 (`microsoft/unixcoder-base` đa ngôn ngữ)** vào `ai-service` và đánh giá 4 khía cạnh triển khai thực tế:
1. **Thí nghiệm E6 (Hybrid Ensemble):** Kết hợp **E4 UniXcoder** với **25 luật Semgrep nội bộ** (`ai-service/rules/`) để vừa giữ độ phủ (Recall) cao vừa tạo tầng cảnh báo độ tin cậy cao (High Confidence).
2. **Benchmark CPU & Lượng tử hóa động (`FP32` vs `Dynamic INT8`):** Đo độ trễ suy luận thuần CPU và kiểm chứng xem có nên nén INT8 trong Docker `ai-service` hay không.
3. **XAI định vị dòng đáng ngờ (`Line-Occlusion`):** Kiểm tra khả năng giải thích dòng nghi ngờ (`suspicious_lines`) trên các ca chuẩn và ca thực tế `CVEfixes`.
4. **Thí nghiệm E7 (LLM Zero-shot):** Đối chứng mô hình cục bộ với LLM API bên ngoài trên mẫu con tập `test`.

---

## 2. Thí nghiệm E6 — Hybrid Ensemble (`E4 UniXcoder` + 25 luật Semgrep nội bộ)

- **Công cụ & dữ liệu:** Chạy bằng `ml/evaluate_ensemble.py` trên Kaggle với `all_3langs_split.parquet` (`val = 3,639` [pos = `1,230`, neg = `2,409`]; `test = 3,629` [pos = `1,331`, neg = `2,298`], `long_code_strategy = head_tail`, `min_recall = 0.75`, `seed = 42`).
- **Checkpoint:** `e4_unixcoder_multilang/best_model` *(trong log JSON của script ghi nhãn `E3_model`, trong báo cáo này ghi rõ là **E4 UniXcoder đa ngôn ngữ**)*.
- **Bộ luật:** `ai-service/rules/` gồm **25 luật cục bộ** (`python.yaml`, `java.yaml`, `javascript.yaml`) — khớp 100% cấu hình Docker triển khai thực tế.
- **Kỷ luật tập `test`:** Mọi ngưỡng và trọng số trộn đều chọn duy nhất trên tập `val`, sau đó đánh giá cố định 1 lần trên `test`.

### 2.1. Kết quả trên tập `val` (dùng để chọn ngưỡng/trọng số)

| Cấu hình | Tham số chọn | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN / FP / FN / TP |
|---|---|---:|---:|---:|---:|---:|---|
| `E1_semgrep` *(25 luật nội bộ)* | — | 0.5517 | 0.0520 | 0.0951 | — | — | 2,357 / 52 / 1,166 / 64 |
| `E4_model` *(UniXcoder đa ngôn ngữ)* | `thr = 0.05` | 0.3741 | 0.8333 | 0.5164 | 0.6206 | 0.4349 | 694 / 1,715 / 205 / 1,025 |
| `E6a_or` *(Model OR Semgrep)* | `model_thr = 0.05` | 0.3730 | **0.8358** | 0.5158 | — | — | 681 / 1,728 / 202 / 1,028 |
| `E6b_and` *(Model AND Semgrep)* | `model_thr = 0.70` | **0.6957** | 0.0260 | 0.0502 | — | — | 2,395 / 14 / 1,198 / 32 |
| `E6c_fusion` *(Trộn tuyến tính)* | `w = 0.1, thr = 0.09` | 0.3843 | 0.7886 | **0.5168** | **0.6218** | **0.4393** | 855 / 1,554 / 260 / 970 |

### 2.2. Kết quả chính thức trên tập `test` (`n = 3,629`, `pos = 1,331`)

| Cấu hình | Tham số (từ `val`) | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN / FP / FN / TP |
|---|---|---:|---:|---:|---:|---:|---|
| `E1_semgrep` *(25 luật nội bộ)* | — | 0.7545 | 0.0947 | 0.1682 | — | — | 2,257 / 41 / 1,205 / 126 |
| `E4_model` *(UniXcoder đa ngôn ngữ)* | `thr = 0.05` | 0.4239 | 0.8542 | **0.5667** | 0.6615 | 0.5192 | 753 / 1,545 / 194 / 1,137 |
| `E6a_or` *(Model OR Semgrep)* | `model_thr = 0.05` | 0.4231 | **0.8573** | 0.5665 | — | — | 742 / 1,556 / 190 / 1,141 |
| `E6b_and` *(Model AND Semgrep)* | `model_thr = 0.70` | **0.8909** | 0.0736 | 0.1360 | — | — | **2,286 / 12** / 1,233 / 98 |
| `E6c_fusion` *(Trộn tuyến tính)* | `w = 0.1, thr = 0.09` | 0.4292 | 0.8152 | 0.5623 | **0.6633** | **0.5391** | 855 / 1,443 / 246 / 1,085 |

### 2.3. Phân tích kỹ thuật & Thiết kế cảnh báo 2 tầng
1. **`E6b_and` nâng Precision lên `89.09%` và giảm `70.7%` báo nhầm so với Semgrep đơn lẻ:** Số `FP` giảm mạnh từ `41` (`E1_semgrep`) xuống chỉ còn `12` (`E6b_and`). Đây là cơ sở định lượng để triển khai cơ chế **cảnh báo 2 tầng** trong `ai-service/app/scanner/ensemble.py` và hiển thị trên VS Code Extension:
   - **Tầng 1 (`HIGH / CRITICAL`):** Các hàm được cả `Semgrep` và `UniXcoder` đồng thuận gắn cờ (`E6b_and` / `source = "model+semgrep"`), được ưu tiên đẩy lên đầu danh sách Tree View.
   - **Tầng 2 (`MEDIUM / REVIEW`):** Các hàm vượt ngưỡng `E6c_fusion` / mô hình để lập trình viên rà soát mở rộng.
2. **`E6c_fusion` cải thiện rõ khả năng xếp hạng (`PR-AUC +0.0199`):** Khi kết hợp `p + 0.1 * semgrep` với ngưỡng `0.09`, `PR-AUC` tăng từ `0.5192` lên **`0.5391`** (`ROC-AUC` tăng từ `0.6615` lên `0.6633`), cắt giảm được **`102` cảnh báo nhầm** (`1,545 → 1,443` FP) trong khi vẫn giữ vững `Recall = 81.52% > 75%`.

---

## 3. Benchmark CPU & Đánh giá Lượng tử hóa động (`FP32` vs `Dynamic INT8`)

- **Thiết lập đo:** `200` mẫu `test` lấy đều 4 ngôn ngữ (`50` java, `50` javascript, `50` python, `50` typescript; `seed = 42`, `thr = 0.05`), warm-up `5` mẫu trước khi bấm giờ, chạy thuần **CPU**.
- **Phương pháp nén thử nghiệm:** `torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)`.

| Phiên bản (CPU) | Dung lượng | Latency Mean | Latency p50 | Latency p95 | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **FP32 (Chuẩn)** | 480.47 MB | 256.95 ms/hàm | 196.51 ms | 515.83 ms | **0.4013** | 0.8592 | **0.5471** | **0.6549** | **0.5142** |
| **Dynamic INT8** | **235.83 MB** | **199.04 ms/hàm** | **151.34 ms** | **421.80 ms** | 0.3550 | 1.0000 | 0.5240 | 0.5883 | 0.4035 |
| **Chênh lệch** | **-50.92%** | **Nhanh hơn 1.29×** | -45.17 ms | -94.03 ms | -0.0463 | +0.1408 | -0.0231 | **-0.0666** | **-0.1107** |

- **Phân tích sai số:** Lượng tử hóa động INT8 gây sai số xác suất đầu ra rất lớn (`mean |Δp| = 0.26841`, `max |Δp| = 0.68918`), làm tụt `ROC-AUC = -0.0666` và `PR-AUC = -0.1107`, đồng thời phá vỡ hoàn toàn ngưỡng vận hành `0.05` (gắn cờ dương tính `100%` số mẫu).
- **Quyết định kỹ thuật cho Docker `ai-service`:** **Giữ nguyên mô hình `FP32`**, vì dung lượng `480.47 MB` và độ trễ `~257 ms/hàm` (~`1.3–2.5` giây cho một file 5–10 hàm) hoàn toàn đáp ứng mượt trải nghiệm VS Code mà không phải đánh đổi gần 7% `ROC-AUC` / 11% `PR-AUC`. Hướng tối ưu tương lai nếu cần tăng tốc CPU thêm: xuất **ONNX Runtime FP32** hoặc áp dụng **Quantization-Aware Training (QAT)** (loại trừ tầng `classifier`).

---

## 4. XAI Định vị dòng đáng ngờ (`Line-Occlusion`)

Phương pháp đang chạy trong `ai-service/app/model/predictor.py` (`explain_lines`): lần lượt che từng dòng $i$ trong hàm và đo độ sụt giảm xác suất lỗ hổng $\Delta p_i = p_{\text{base}} - p_{\text{masked}}(i)$ để xếp hạng các dòng ảnh hưởng lớn nhất (`suspicious_lines`).

### 4.1. Tổng hợp 4 ca kiểm chứng (1 ca chuẩn hóa + 3 ca thực tế `CVEfixes`)

| # | Ca kiểm thử | `base_prob` | Top dòng ảnh hưởng cao nhất ($\Delta p$) | Nhận xét |
|---|---|---:|---|---|
| **1** | **SQL Injection Python (minh họa chuẩn)** | `0.9677` | **Line 3** `query = "SELECT * FROM users WHERE name = '" + username + "'"` (`+0.1538`, $p=0.8139$)<br>Line 4 `cursor.execute(query)` (`+0.0076`)<br>Line 1 (`+0.0040`), Line 2 (`+0.0025`), Line 5 (`-0.0030`) | **Định vị rất chính xác:** Line 3 (nối chuỗi SQL) có $\Delta p$ cao gấp **> 20×** dòng đứng thứ hai. |
| **2** | **CVEfixes Python** (`p1_py_python_cvefixes_000701`, CWE=`UNKNOWN`) | `0.8552` | **Line 13** `data['modified'] = 1` (`+0.0489`)<br>**Line 15** `return JsonResponse(model_to_dict(Task.objects.get(id=task_id)))` (`+0.0286`)<br>**Line 8** `if request.method == 'POST':` (`+0.0244`) | Hàm `task_update` nhận `request.body` và cập nhật `task.update(**data)` không kiểm tra trường/quyền. XAI đánh dấu các dòng cuối hàm và nhánh `POST` đặc trưng của API update. |
| **3** | **CVEfixes Java** (`p2_java_java_cvefixes_006384`, `CWE-287`) | `0.8544` | **Line 10** `session.sendUpstreamPacket(serverSettingsResponsePacket);` (`+0.0394`)<br>**Line 6** `session.getConnector().getGeneralThreadPool().schedule(() -> {` (`+0.0145`)<br>**Line 11** `}, 1, TimeUnit.SECONDS);` (`+0.0121`) | Hàm `translate(ServerSettingsRequestPacket, GeyserSession)`: XAI tập trung vào lời gọi gửi gói tin `sendUpstreamPacket` và khối luồng bất đồng bộ liên quan. |
| **4** | **CVEfixes JS** (`p3_js_cvefixes_149885368511144`, `CWE-79`) | `0.9997` | **Line 1** `exports.plain = function(req, res, files){` (`+0.2046`)<br>**Line 2** `files = files.join('\n') + '\n';` (`+0.0000`)<br>**Line 3** `res.setHeader('Content-Type', 'text/plain');` (`+0.0000`) | Lộ rõ hạn chế **bão hòa Softmax** & **shortcut cue** (xem phân tích mục 4.2). |

### 4.2. Phân tích hạn chế của XAI Line-Occlusion
- Ở ca #4 (`JavaScript`, `base_prob = 0.9997`), do hiện tượng **overconfidence** (xác suất bị đẩy sát `1.0`) và việc mô hình bám vào *shortcut cue* ở chữ ký hàm `(req, res)`, khi che riêng lẻ 1 dòng trong thân hàm (`Line 2`, `Line 3`) xác suất sau che vẫn giữ nguyên ở mức bão hòa nên $\Delta p = 0.0000$.
- **Giải pháp thực tế:** Vì vậy giải thích dòng bằng `Line-Occlusion` chỉ đóng vai trò **gợi ý tham khảo** cho top-N hàm; trong sản phẩm luôn **kết hợp Semgrep** (chỉ chính xác dòng *sink* theo luật cú pháp) và định hướng áp dụng **Temperature Scaling** để làm mượt xác suất đầu ra trước khi tính occlusion.

---

## 5. Thí nghiệm E7 — Đối chứng LLM Zero-shot (`ml/llm_zero_shot.py`)

- **Thiết lập:** Lấy mẫu phân tầng `n = 150` hàm từ tập `test` của `all_3langs_split.parquet` (`55` có lỗi / `95` an toàn; `SEED = 42`), gọi `gemini-2.5-flash` ở chế độ zero-shot (đã lọc chuỗi giống bí mật qua `redact_secrets`), lưu kết quả tại `outputs/e7_multilang/`.
- **Kết quả E7 (`n_answered = 150`, `n_errors = 0`):** `Precision = 0.6190`, `Recall = 0.2364`, `F1 = 0.3421`, `ROC-AUC = 0.6191`, `PR-AUC = 0.4977` | Confusion Matrix: `TN = 87, FP = 8, FN = 42, TP = 13` | Độ trễ: `mean = 0.61s` (`610 ms/hàm`), `p95 = 0.83s` (`830 ms/hàm`).

| Phương pháp | Precision | Recall | F1 | ROC-AUC | PR-AUC | Độ trễ / hàm | Chi phí API | Chạy Offline | Bảo mật mã nguồn |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| **E4 UniXcoder (CPU FP32)** *(toàn test, n=3,629)* | 0.4239 | **0.8542** | **0.5667** | 0.6615 | 0.5192 | **~257 ms** | 0 đ | Có (100% Local) | Tuyệt đối (không rời máy) |
| **E6 Hybrid (`E6c_fusion` \| `E6b_and`)** *(n=3,629)* | 0.4292 \| **0.8909** | 0.8152 \| 0.0736 | 0.5623 \| 0.1360 | **0.6633** | **0.5391** | **~260 ms** | 0 đ | Có (100% Local) | Tuyệt đối (không rời máy) |
| **E7 LLM Zero-shot (`gemini-2.5-flash`, n=150)** | 0.6190 | 0.2364 | 0.3421 | 0.6191 | 0.4977 | 610 ms *(p95: 830 ms)* | Có (token & rate limit) | Không | Phải gửi code lên cloud (đã lọc chuỗi bí mật) |

### Nhận xét so sánh (Trả lời câu hỏi *"Khác gì dán code vào ChatGPT?"*)
1. **Độ phủ & F1 vượt trội ở mô hình cục bộ:** LLM zero-shot khá dè dặt (Precision `0.6190`) nhưng **bỏ sót tới 76.4% lỗ hổng thật** (`Recall = 0.2364`, `FN = 42/55`, `F1 = 0.3421`), thấp hơn hẳn **E4** (`Recall = 0.8542`, `F1 = 0.5667`) và **E6 Hybrid** (`Recall = 0.8152`, `F1 = 0.5623`, `PR-AUC = 0.5391`). Ở tầng độ tin cậy cao `E6b_and`, Precision cũng vượt xa LLM (`89.09%` vs `61.90%`).
2. **Độ trễ, chi phí & giới hạn quét toàn project:** LLM tốn `~610 ms/hàm` (gấp ~2.4× CPU FP32) và chịu giới hạn *rate limit* (~15 request/phút ở gói miễn phí, 150 hàm mất ~13 phút), không khả thi để quét nền cả workspace hàng trăm hàm.
3. **Bảo mật mã nguồn:** E4/E6 chạy **100% local**, không gửi mã nguồn doanh nghiệp ra ngoài; LLM API chỉ nên dùng **on-demand** cho 1 hàm khi lập trình viên chủ động bấm `/explain`, `/tests`, `/performance` (sau khi đã lọc chuỗi bí mật).
