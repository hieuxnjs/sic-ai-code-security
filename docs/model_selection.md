# Phân tích & Lựa chọn Mô hình Tiền huấn luyện (Pre-trained Code Models)

*TÀI LIỆU KỸ THUẬT TUẦN 1 — NGƯỜI 4 (HIẾU)  |  Phiên bản 1.0  |  09/12/2026*

---

## 1. Đặt vấn đề & Yêu cầu của hệ thống

Trong kiến trúc **SIC Code Assistant**, mô hình học sâu đảm nhận bài toán **phân loại nhị phân lỗ hổng bảo mật ở mức hàm (Function-level Vulnerability Detection)**:
- **Đầu vào:** Mã nguồn của một hàm đơn lẻ thuộc 1 trong 4 ngôn ngữ mục tiêu (`python`, `java`, `javascript`, `typescript`), được tách tự động bởi `tree-sitter`.
- **Đầu ra:** Xác suất hàm chứa lỗ hổng bảo mật $p \in [0, 1]$ (nhãn `1` = có lỗ hổng, nhãn `0` = an toàn), kết hợp với ngưỡng phân loại tối ưu trên tập `val` (ưu tiên **Recall**) và hợp nhất (Ensemble) cùng `Semgrep`.
- **Ràng buộc triển khai thực tế:**
  1. **Huấn luyện (Training):** Phải fine-tune vừa vặn trên tài nguyên GPU miễn phí của Kaggle (`T4 16GB` hoặc `P100 16GB`, giới hạn ~30 giờ/tuần) với `SEED = 42`.
  2. **Suy luận (Inference):** Phải chạy **100% local trên CPU** bên trong `FastAPI AI Service` (Docker) với độ trễ thấp khi quét hàng chục đến hàng trăm hàm trong một workspace VS Code, đồng thời dễ dàng xuất sang **ONNX Runtime** hoặc lượng tử hóa động **INT8**.

---

## 2. Phân tích chi tiết 3 ứng viên mô hình nền

### 2.1. `microsoft/unixcoder-base` (~125M tham số)
- **Kiến trúc:** Mô hình **Unified Cross-Modal Pre-trained Model** dựa trên khung Transformer 12 tầng (`hidden_size = 768`, 12 attention heads, RoBERTa backbone), có khả năng hoạt động linh hoạt ở chế độ Encoder-only, Decoder-only hoặc Encoder-Decoder thông qua cơ chế mask tiền tố. Với bài toán phân loại lỗ hổng, mô hình chạy hoàn toàn ở chế độ **Bidirectional Encoder**.
- **Dữ liệu & Mục tiêu tiền huấn luyện:** Được pre-train đồng thời trên **3 nguồn thông tin**: mã nguồn (source code), chú thích ngôn ngữ tự nhiên (comment/docstring) và **chuỗi hóa cây cú pháp trừu tượng (flattened AST — Abstract Syntax Tree)** trên bộ dữ liệu đa ngôn ngữ (bao gồm Python, Java, JavaScript...). Sử dụng kết hợp Masked Language Modeling, Multi-modal Contrastive Learning (SimCSE) và Cross-modal Generation.
- **Ưu điểm nổi bật:** Nhờ học trực tiếp biểu diễn phẳng của **AST**, UniXcoder nắm bắt quan hệ cú pháp (phạm vi khối lệnh, luồng gán biến vào lời gọi hàm nhạy cảm như nối chuỗi SQL, `eval`, DOM sink) vượt trội hơn các mô hình chỉ coi code là chuỗi văn bản thuần túy.

### 2.2. `microsoft/codebert-base` (~125M tham số)
- **Kiến trúc:** Mô hình **Encoder hai chiều thuần túy** dựa trên `RoBERTa-base` (12 tầng, `hidden_size = 768`, ~125M tham số), giới hạn độ dài `512` token.
- **Dữ liệu & Mục tiêu tiền huấn luyện:** Pre-train trên tập **CodeSearchNet** (6 ngôn ngữ: Python, Java, JavaScript, PHP, Ruby, Go) gồm cả cặp song ngữ `(Natural Language, Programming Language)` và mã nguồn đơn ngữ, với 2 hàm mục tiêu: Masked Language Modeling (MLM) và Replaced Token Detection (RTD).
- **Ưu điểm & Hạn chế:** Rất ổn định, cộng đồng sử dụng rộng rãi làm chuẩn đối chiếu (benchmark) trong nghiên cứu phát hiện lỗ hổng phần mềm và dùng chung cấu trúc `AutoModelForSequenceClassification` với UniXcoder. Tuy nhiên, CodeBERT xử lý mã nguồn như chuỗi token phẳng, **không được pre-train trực tiếp trên cấu trúc AST**, nên khả năng phân biệt hai nhánh cú pháp gần giống nhau (trước và sau bản vá `before/after` trong `CVEfixes`) thường kém hơn UniXcoder.

### 2.3. `Salesforce/codet5p-220m` (CodeT5+ — ~220M tham số)
- **Kiến trúc:** Mô hình **Encoder-Decoder** (dựa trên T5, gồm 12 tầng Encoder + 12 tầng Decoder, tổng ~220M tham số; các biến thể lớn hơn từ 770M đến 16B).
- **Dữ liệu & Mục tiêu tiền huấn luyện:** Pre-train đa tác vụ (Span Denoising, Causal LM, Contrastive Learning, Text-Code Matching) hướng mạnh tới bài toán **sinh mã (code generation), tóm tắt hàm và sửa code (program repair)**.
- **Ưu điểm & Hạn chế:** Rất mạnh nếu bài toán yêu cầu sinh ra đoạn code vá lỗi, nhưng đối với bài toán **phân loại nhị phân (`0`/`1`)**, toàn bộ nhánh **Decoder** trở nên dư thừa:
  - Nếu chạy cả Encoder-Decoder (như `T5ForSequenceClassification`), số phép tính và bộ nhớ RAM/VRAM tăng gần gấp đôi so với mô hình Encoder 125M, việc xuất sang ONNX + INT8 phức tạp hơn vì phải xử lý đồ thị 2 khối.
  - Nếu cắt bỏ Decoder chỉ giữ phần Encoder (`codet5p-110m-embedding` / trích encoder), biểu diễn phân loại mức hàm trên benchmark chuẩn (như Defect Detection của CodeXGLUE) không vượt trội so với `UniXcoder` vốn được thiết kế tối ưu cho biểu diễn Encoder hợp nhất.

---

## 3. Bảng so sánh tổng hợp theo 5 tiêu chí

| Tiêu chí đánh giá | `microsoft/unixcoder-base` (~125M) | `microsoft/codebert-base` (~125M) | `Salesforce/codet5p-220m` (~220M) |
|---|---|---|---|
| **1. Kiến trúc** | Unified Transformer dùng ở chế độ **Bidirectional Encoder** (12 tầng, 768 chiều, ~125M tham số). | **Bidirectional Encoder** thuần túy họ RoBERTa (12 tầng, 768 chiều, ~125M tham số). | **Encoder-Decoder** họ T5 (12 tầng Encoder + 12 tầng Decoder, ~220M tham số). |
| **2. Khả năng nắm bắt cấu trúc code (AST / Control Flow)** | **Rất tốt** — Được pre-train trực tiếp trên chuỗi hóa **AST** cùng contrastive learning đa phương thức, nhạy với thay đổi cấu trúc nhỏ giữa cặp hàm `before/after`. | **Khá** — Chỉ học ngữ cảnh token hai chiều (MLM + RTD) trên chuỗi văn bản code phẳng, không có tri thức AST tường minh. | **Khá – Tốt** — Học ngữ nghĩa qua Span Denoising & Contrastive Learning, thiên về ánh xạ chuỗi-sang-chuỗi hơn là phân tích cú pháp phục vụ phân loại. |
| **3. Độ dài ngữ cảnh** | Tối đa **`512` token** (bao gồm `<s>` và `</s>`). | Tối đa **`512` token** (bao gồm `<s>` và `</s>`). | Mặc định **`512` token** ở Encoder (có thể mở rộng hơn với chi phí bậc hai $O(L^2)$, gây chậm rõ rệt trên CPU). |
| **4. Tốc độ suy luận & Lượng tử hóa INT8 / ONNX trên CPU** | **Nhanh & Đơn giản** — Đồ thị 1 khối Encoder chuẩn RoBERTa; xuất 1 file ONNX duy nhất và lượng tử hóa động `INT8` (`torch.quantization` / `onnxruntime`) rất mượt, RAM thấp (~150–500 MB). | **Nhanh & Đơn giản** — Tương đương hoàn toàn với UniXcoder (cùng kiến trúc nền RoBERTa 125M), xuất ONNX/INT8 dễ dàng. | **Chậm & Tốn RAM hơn** — Gánh thêm khối Decoder làm tăng dung lượng model (~850 MB FP32), độ trễ CPU cao hơn và xuất ONNX phức tạp hơn. |
| **5. Mức độ phù hợp với phân loại nhị phân lỗ hổng** | **Phù hợp nhất (Điểm chuẩn cao nhất trên CodeXGLUE Defect Detection)** — Cân bằng lý tưởng giữa độ hiểu cấu trúc code và tốc độ chạy local. | **Phù hợp làm Baseline Deep Learning** — Dễ đối chiếu công bằng cùng kích thước 125M và dùng chung 100% pipeline huấn luyện với UniXcoder. | **Không tối ưu** — Phù hợp cho bài toán sinh bản vá code hơn là chấm điểm xác suất nhanh cho hàng trăm hàm trong IDE. |

---

## 4. Kết luận chốt cho dự án

Dựa trên phân tích trên, nhóm thống nhất quyết định cho toàn bộ lộ trình Tuần 1–4 như sau:

1. **Mô hình chính — `microsoft/unixcoder-base`:**
   - Sử dụng cho **Thí nghiệm E3** (fine-tune mô hình riêng cho từng ngôn ngữ: Python, Java, JS/TS) và **Thí nghiệm E4** (fine-tune một mô hình đa ngôn ngữ chung trên toàn bộ dữ liệu gộp).
   - Đây là mô hình sẽ được đóng gói vào `ai-service/app/model/` (hàm `predict(code, language)` và XAI `explain_lines()`).
2. **Mô hình dự phòng & đối chứng — `microsoft/codebert-base`:**
   - Sử dụng cho **Thí nghiệm E5** để chứng minh lợi ích thực nghiệm của việc học biểu diễn AST trong UniXcoder so với Encoder truyền thống cùng quy mô ~125M tham số.
   - Đóng vai trò phương án dự phòng an toàn: chỉ cần truyền `--model_name microsoft/codebert-base` vào `ml/train.py` là chạy được ngay không cần sửa bất kỳ dòng code nào.
3. **Loại `Salesforce/codet5p-220m` (CodeT5+):**
   - Không đưa vào luồng quét local vì thành phần **Decoder** dư thừa cho bài toán phân loại nhị phân, gây tốn bộ nhớ RAM/VRAM và làm tăng độ trễ suy luận trên CPU của máy lập trình viên. (Các tác vụ sinh ngôn ngữ tự nhiên và sinh unit test theo yêu cầu đã được tách riêng sang luồng gọi External LLM API).
