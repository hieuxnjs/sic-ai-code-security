# Báo cáo tổng hợp & Kịch bản Slide — SIC Code Assistant

Tài liệu này là **nguồn duy nhất, đồng bộ với bản hoàn thiện mới nhất (`main`) để dựng slide báo cáo cuối khóa**. Mỗi slide gồm:

- **Mục tiêu slide:** thông điệp chính cần người xem nhớ.
- **Nội dung đưa lên slide:** gọn, có số liệu thật, dễ chuyển sang PowerPoint / Canva.
- **Hình / biểu đồ gợi ý:** phần trực quan để người xem nhìn thấy rõ sản phẩm và kết quả.
- **Lời dẫn:** kịch bản nói 20–40 giây.

**Tài liệu gốc đã đối chiếu:**

- [Tổng quan hệ thống](./01_tong_quan_he_thong.md) · [Kế hoạch 4 tuần](./02_ke_hoach_4_tuan.md) · [Quy trình mô hình](./03_quy_trinh_model_va_luong_xu_ly.md)
- [Kịch bản demo](./05_kich_ban_demo.md) · [Hướng dẫn cài đặt máy sạch](./guides/huong_dan_cai_dat_may_sach.md)
- [Báo cáo Người 1 (Python & Plugin)](../reports/week4/p1_python/bao_cao_nguoi_1.md) · [Ensemble E6 Python](../reports/week3/p1_python/ensemble_e6.md)
- [Ensemble E6 & Phân tích lỗi Java](../reports/week3/p2_java/ensemble_and_error_analysis.md) · [Model card Java](../reports/week4/p2_java/model_card_and_final_eval.md) · [Quét OWASP WebGoat](../reports/week4/p2_java/real_project_scan.md)
- [Dữ liệu & Baseline JS/TS (11.757 hàm)](../reports/week1/p3_js/data_and_baseline.md) · [Mẫu kiểm thử hệ thống & độ trễ LLM](../reports/week4/p3_js/bao_cao_tuan_4.md)
- [Mô hình đa ngôn ngữ E4 & CodeBERT E5](../reports/week2/p4_model/multilingual_and_codebert.md) · [E6 Hybrid, Benchmark CPU, XAI & E7 LLM](../reports/week3/p4_model/ensemble_xai_and_latency.md) · [Kiến trúc & Triển khai cuối khóa](../reports/week4/p4_model/architecture_deployment_and_future.md)

---

## Slide 1 — Tên đồ án & Nhóm thực hiện

**Tiêu đề:** SIC Code Assistant

**Phụ đề:** Plugin VS Code phát hiện lỗ hổng bảo mật, sinh unit test và gợi ý tối ưu mã nguồn

**Thông tin:** Samsung Innovation Campus – AI | Python · Java · JavaScript / TypeScript

**Nhóm thực hiện:**
- **Người 1 (Bằng):** Dữ liệu & mô hình Python, Plugin VS Code (Diagnostics, Tree View, Quick Fix, `.vsix`)
- **Người 2 (Mạnh):** Dữ liệu & mô hình Java, `tree-sitter`, `/scan`, Ensemble, quét WebGoat & Model Card
- **Người 3 (Bảo):** Dữ liệu & baseline JS/TS, API LLM (`/explain`, `/tests`, `/performance`), lọc bí mật & Docker Sandbox
- **Người 4 (Hiếu):** Pipeline ML (`ml/`), Mô hình đa ngôn ngữ E4 / CodeBERT E5, Hybrid E6, Benchmark CPU, XAI, E7 & Docker

**Hình gợi ý:** Ảnh chụp màn hình giao diện VS Code đang gạch chân lỗi bảo mật + mở Tree View của SIC Code Assistant.

**Lời dẫn:** “Nhóm xây dựng SIC Code Assistant — một trợ lý bảo mật chạy ngay trong VS Code cho Python, Java và JS/TS. Điểm khác biệt cốt lõi là quét bảo mật chạy 100% local bằng Semgrep kết hợp mô hình UniXcoder fine-tune; LLM chỉ được gọi khi lập trình viên chủ động bấm lệnh.”

---

## Slide 2 — Vấn đề cần giải quyết

**Mục tiêu slide:** Cho thấy khoảng trống thực tế mà cả công cụ luật tĩnh lẫn LLM cloud đều không tự giải quyết được.

**Nội dung:**
- **Công cụ quét luật tĩnh (Semgrep / Bandit / ESLint):** nhanh, ít báo nhầm nhưng **bỏ sót 75%–98% lỗ hổng thật** trong dữ liệu CVEfixes (Semgrep offline Recall chỉ `2.4%` ở Python, `7.8%` ở JS/TS, `17.5%` ở Java).
- **Dán code vào LLM (ChatGPT / Gemini zero-shot):** chậm, bị rate-limit khi quét cả project, tiềm ẩn lộ mã nguồn nội bộ, và trên thực nghiệm E7 vẫn **bỏ sót tới 76.4% lỗ hổng thật** (`Recall 23.6%`).
- **Quy trình rời rạc:** lập trình viên phải chạy công cụ ngoài rồi quay lại tìm dòng lỗi, thiếu công cụ giải thích và sinh test kiểm chứng an toàn.

**Hình gợi ý:** Biểu đồ cột so sánh Recall: Semgrep offline (`9.5%`) vs LLM Zero-shot (`23.6%`) vs Mô hình cục bộ E4/E6 (`81.5%–85.4%`).

**Lời dẫn:** “Bài toán không phải thay thế hoàn toàn luật tĩnh bằng AI hay gửi hết code lên ChatGPT. Chúng tôi kết hợp luật tĩnh chính xác, mô hình cục bộ phủ rộng và chỉ dùng LLM theo yêu cầu với sự kiểm soát của lập trình viên.”

---

## Slide 3 — Mục tiêu & Phạm vi hỗ trợ hiện tại

**Mục tiêu slide:** Nêu rõ sản phẩm làm được gì và phạm vi hỗ trợ trung thực cho từng ngôn ngữ.

**Mục tiêu sản phẩm:**
1. Quét toàn bộ workspace ngay trong VS Code, trả kết quả 2 đợt và gạch đúng dòng đáng ngờ.
2. Phân tầng cảnh báo 2 mức (`HIGH/CRITICAL` vs `MEDIUM/REVIEW`) kèm CWE, điểm rủi ro và dòng XAI.
3. Hỗ trợ theo yêu cầu cho 1 hàm: **Giải thích lỗi**, **Sinh unit test (xác nhận giả định 2 bước)**, **Gợi ý tối ưu**.
4. Chạy kiểm chứng unit test do LLM sinh ra trong **Docker Sandbox** cô lập hoàn toàn.

**Mức hỗ trợ hiện tại (bản chốt):**

| Ngôn ngữ | Quét cục bộ (100% Local) | Hỗ trợ LLM theo yêu cầu | Chạy test trong Sandbox |
|---|---|---|---|
| **Python** | Đầy đủ: `tree-sitter` + Semgrep + E4 UniXcoder + XAI | `/explain`, `/tests`, `/performance` | **Đầy đủ (`pytest`)** |
| **Java** | Đầy đủ: `tree-sitter` + Semgrep + E4 UniXcoder + XAI | `/explain`, `/tests`, `/performance` | Chưa chạy tự động (hướng JUnit) |
| **JS / TS** | Đầy đủ: `tree-sitter` + Semgrep + E4 UniXcoder + XAI | `/explain`, `/tests`, `/performance` | Chưa chạy tự động (hướng Jest) |

**Lời dẫn:** “Cả 4 ngôn ngữ đều chạy chung một mô hình E4 đa ngôn ngữ kết hợp 25 luật Semgrep cục bộ. Riêng bước tự động chạy test trong Docker sandbox hiện hoàn chỉnh cho Python bằng `pytest`.”

---

## Slide 4 — Kiến trúc tổng thể & Hai luồng xử lý tách biệt

**Mục tiêu slide:** Làm nổi bật quyết định kiến trúc quan trọng nhất: **tách hoàn toàn luồng quét Local khỏi luồng LLM Cloud**.

**Sơ đồ kiến trúc:**

```text
+------------------------+    HTTP / JSON     +---------------------------------------------+
| VS Code Plugin         | <----------------> | FastAPI AI Service (Docker, 127.0.0.1:8000) |
| (TypeScript Extension) |                    |  1. tree-sitter : tách hàm + mã băm SHA-256 |
| - Quét nền workspace   |                    |  2. ProbCache   : cache kết quả theo hash   |
| - Diagnostics gạch dòng|                    |  3. Semgrep     : 25 luật nội bộ (Đợt 1)    |
| - Tree View & QuickFix |                    |  4. UniXcoder E4: chấm xác suất CPU (Đợt 2) |
| - Xác nhận giả định    |                    |  5. Ensemble E6 : cảnh báo 2 tầng + XAI     |
+------------------------+                    +-----------+----------------------+----------+
                                                          | (Local)              | (Chỉ khi dev bấm,
                                                          v                      v  đã lọc bí mật)
                                               +--------------------+   +------------------+
                                               | Docker Sandbox     |   | External LLM API |
                                               | --network none     |   | /explain, /tests |
                                               | 256MB RAM, 0.5 CPU |   | /performance     |
                                               +--------------------+   +------------------+
```

**Hai luồng tách biệt:**
- **Luồng 1 — Quét tự động (100% Local, Offline):** Bấm Scan → gửi lô file → tách hàm & tra cache → Semgrep trả **đợt 1** ngay lập tức → UniXcoder + Ensemble + XAI trả **đợt 2** → gạch dòng & mở Tree View (hỗ trợ hủy giữa chừng).
- **Luồng 2 — Hỗ trợ theo yêu cầu (On-demand):** Dev chọn lệnh trên 1 hàm → lọc chuỗi giống bí mật → LLM phân tích giả định → dev xác nhận → sinh test & chạy kiểm chứng trong Docker Sandbox.

**Lời dẫn:** “Kiến trúc hai luồng đảm bảo mã nguồn workspace không bao giờ tự động rời khỏi máy khi quét. Nếu mất mạng hoặc hết hạn mức LLM, luồng quét bảo mật vẫn hoạt động bình thường.”

---

## Slide 5 — Dữ liệu (26.650 hàm) & Kỷ luật chống rò rỉ

**Mục tiêu slide:** Chứng minh kết quả đánh giá là đáng tin cậy, không bị data leakage.

**Nguồn & quy mô bộ dữ liệu sạch (`CVEfixes v1.0.8`, 10 cột chuẩn `.parquet`):**

| Ngôn ngữ | Số mẫu sạch | Tỉ lệ có lỗi (`label=1`) | Ghi chú làm sạch nổi bật |
|---|---:|---:|---|
| **Python** | 7.174 | 36.1% | Lọc hàm ngắn, khử trùng SHA-256 |
| **Java** | 7.719 | 36.5% | Loại 332 dòng mâu thuẫn nhãn + 214 trùng lặp (277 project) |
| **JS / TS** | 11.757 | 35.6% | Loại **80.095 mẫu minified** (85% dữ liệu thô) + 1.010 mâu thuẫn nhãn |
| **Tổng gộp E4** | **26.650** | **36.02%** | `train`: 19.382 · `val`: 3.639 · `test`: 3.629 |

**Kỷ luật chống Data Leakage (bắt buộc cho toàn bộ E1–E7):**
- Cố định `SEED = 42`; chuẩn hóa mã nguồn và khử trùng lặp SHA-256 **trước khi** chia tập (`0` mã băm trùng giữa `train–val–test`).
- **Cấm chia ngẫu nhiên:** chia theo **`project`** và giữ cặp hàm trước/sau sửa (`before/after`) trong cùng 1 split.
- Tập `val` và `test` giữ nguyên phân bố thực tế (không oversample); mọi siêu tham số & ngưỡng chỉ chọn trên **`val`**, tập **`test`** chỉ chấm đúng 1 lần.

**Hình gợi ý:** Phễu làm sạch dữ liệu (đặc biệt phễu JS/TS từ 94.335 → 11.757 hàm) + sơ đồ chia split theo project.

**Lời dẫn:** “Kết quả AI chỉ có ý nghĩa khi không rò rỉ dữ liệu. Nhóm loại hơn 80 nghìn hàm minified nhiễu ở JS/TS, khử trùng lặp SHA-256 trước khi chia theo project và tuyệt đối không dùng tập test để chọn ngưỡng.”

---

## Slide 6 — Pipeline mô hình & Lộ trình thực nghiệm (E1 – E7)

**Mục tiêu slide:** Cho thấy quy trình thực nghiệm bài bản, so sánh đầy đủ từ luật tĩnh, ML cổ điển đến Transformer, Ensemble và LLM.

**Cấu hình huấn luyện thống nhất (`ml/train.py`):**
- Mô hình nền: `microsoft/unixcoder-base` (~125M tham số, chạy local trên CPU).
- Độ dài đầu vào: tối đa `512` token, chiến lược hàm dài `head_tail` (256 token đầu + 256 token cuối).
- Xử lý mất cân bằng: `class_weights` tính từ `train`, `EarlyStopping` theo F1 trên `val`.
- Chọn ngưỡng: tối ưu trên `val` với mục tiêu ưu tiên độ phủ (`Recall >= 0.75`).

**7 nhóm thực nghiệm đối chứng (E1 → E7):**
- **E1:** Luật tĩnh (Semgrep / Bandit / ESLint).
- **E2:** Học máy cổ điển (TF-IDF n-gram 1–2 + Random Forest).
- **E3:** UniXcoder fine-tune riêng từng ngôn ngữ (Python, Java — chạy 3 seed `42, 43, 44`).
- **E4:** UniXcoder fine-tune chung 4 ngôn ngữ (26.650 mẫu) — **học chuyển giao đa ngôn ngữ**.
- **E5:** CodeBERT đối chứng trên cùng tập 26.650 mẫu.
- **E6:** Hybrid Ensemble (UniXcoder + 25 luật Semgrep nội bộ: OR / AND / Fusion).
- **E7:** LLM Zero-shot (`gemini-2.5-flash`) đối chứng trên mẫu con tập `test`.

**Lời dẫn:** “Nhóm không chỉ train một mô hình rồi dừng, mà thiết kế chuỗi 7 thí nghiệm E1 đến E7 để so sánh sòng phẳng với luật tĩnh, học máy cổ điển, CodeBERT và LLM zero-shot.”

---

## Slide 7 — Kết quả Mô hình riêng (E3): Python & Java

**Mục tiêu slide:** Trình bày kết quả chi tiết kèm độ ổn định 3 seed trên 2 ngôn ngữ chính.

**Kết quả trên tập `test` (`seed = 42`):**

| Ngôn ngữ / Thí nghiệm | Ngưỡng (`val`) | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Python — E1 Semgrep offline | — | 0.667 | 0.024 | 0.047 | — | — |
| Python — E2 TF-IDF + RF | — | 0.399 | **0.831** | 0.539 | 0.561 | 0.432 |
| **Python — E3 UniXcoder** | 0.46 | **0.456** | 0.737 | **0.563** | **0.621** | **0.478** |
| Java — E1 Semgrep local | — | **0.964** | 0.175 | 0.297 | — | — |
| Java — E2 TF-IDF + RF | 0.15 | 0.339 | **0.991** | 0.505 | 0.624 | 0.529 |
| **Java — E3 UniXcoder** | 0.43 | 0.455 | 0.792 | **0.578** | **0.735** | **0.604** |

**Độ ổn định 3 seed (`42, 43, 44` — Mean ± std):**
- **Python:** `F1 0.5551 ± 0.0189` · `ROC-AUC 0.6221 ± 0.0072` · `PR-AUC 0.4924 ± 0.0133` (khá ổn định).
- **Java:** `F1 0.5483 ± 0.0366` · `ROC-AUC 0.7002 ± 0.0669` · `PR-AUC 0.5404 ± 0.1046` (hiệu năng cao nhất nhưng dao động mạnh hơn giữa các seed).

**Hình gợi ý:** Biểu đồ nhóm cột (F1, ROC-AUC, PR-AUC) giữa E1, E2, E3 cho Python và Java.

**Lời dẫn:** “Cả Python và Java đều vượt E1 và E2 về F1, ROC-AUC và PR-AUC, đồng thời cắt giảm mạnh số ca báo nhầm so với TF-IDF. Nhóm cũng đo 3 seed để phản ánh trung thực độ dao động thay vì chỉ chọn seed đẹp nhất.”

---

## Slide 8 — Mô hình đa ngôn ngữ E4 vs CodeBERT E5 (Quyết định triển khai)

**Mục tiêu slide:** Giải thích vì sao nhóm **chốt triển khai 1 checkpoint chung E4 UniXcoder** thay vì CodeBERT hay nhiều checkpoint riêng.

**So sánh E4 (`UniXcoder`) vs E5 (`CodeBERT`) trên tổng tập `test` 4 ngôn ngữ (`n = 3.629`, `thr = 0.05`):**

| Mô hình | Hàm vượt 512 token (`train`) | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| **E4 UniXcoder (chốt triển khai)** | **14.06%** | 0.4239 | 0.8542 | 0.5667 | **0.6615** | **0.5192** |
| E5 CodeBERT (đối chứng) | 25.70% | 0.4244 | 0.8745 | 0.5714 | 0.6496 | 0.5113 |

**Hiệu quả E4 theo từng ngôn ngữ trên `test` (`n = 3.629`):**

| Ngôn ngữ (`n`) | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| Java (`1.377`) | 0.4385 | 0.8289 | 0.5736 | **0.7406** | **0.6054** | Tương đương/nhỉnh hơn E3 Java (`0.7347`) |
| JavaScript (`911`) | 0.4518 | 0.8489 | **0.5897** | **0.6213** | **0.5053** | Vượt rõ E2 TF-IDF (`ROC-AUC 0.561`) |
| Python (`1.076`) | 0.3974 | 0.8937 | 0.5502 | 0.6014 | 0.4603 | Giữ Recall rất cao (`89.4%`) |
| TypeScript (`265`) | 0.3902 | 0.8247 | 0.5298 | 0.5788 | 0.4483 | Vượt rõ E2 TF-IDF (`ROC-AUC 0.522`) |

**Kết luận triển khai:** Chốt **1 checkpoint duy nhất E4 UniXcoder** trong Docker (giảm 3× dung lượng RAM, phủ đủ 4 ngôn ngữ, tokenizer gọn hơn CodeBERT gần 2× nên ít mất ngữ cảnh hàm dài).

**Lời dẫn:** “So với CodeBERT, UniXcoder đạt ROC-AUC và PR-AUC cao hơn trên cả 4 ngôn ngữ và giảm gần một nửa số hàm bị cắt cụt trên 512 token. Đặc biệt, học chuyển giao đa ngôn ngữ giúp JavaScript và TypeScript vượt rõ baseline, cho phép đóng gói gọn bằng đúng một mô hình.”

---

## Slide 9 — Hybrid Ensemble 2 tầng (E6): Semgrep + UniXcoder

**Mục tiêu slide:** Chứng minh giá trị thực tế của việc kết hợp luật tĩnh và mô hình học sâu thành cơ chế cảnh báo 2 tầng trong sản phẩm.

**Kết quả E6 trên toàn tập `test` 4 ngôn ngữ (`n = 3.629`, `E4` + 25 luật Semgrep nội bộ):**

| Cấu hình | Tham số (chọn trên `val`) | Precision | Recall | F1 | ROC-AUC | PR-AUC | FP |
|---|---|---:|---:|---:|---:|---:|---:|
| `E1_semgrep` (25 luật nội bộ) | — | 0.7545 | 0.0947 | 0.1682 | — | — | 41 |
| `E4_model` (UniXcoder chung) | `thr = 0.05` | 0.4239 | 0.8542 | **0.5667** | 0.6615 | 0.5192 | 1.545 |
| **`E6b_and` (Tầng HIGH/CRITICAL)** | `Semgrep AND E4 >= 0.70` | **0.8909** | 0.0736 | 0.1360 | — | — | **12** |
| **`E6c_fusion` (Tầng MEDIUM/REVIEW)** | `E4 + 0.1 * Semgrep >= 0.09` | 0.4292 | 0.8152 | 0.5623 | **0.6633** | **0.5391** | **1.443** |

**Kiểm chứng nhất quán trên từng ngôn ngữ riêng:**
- **Java (`E6b_and`):** Precision **`1.0000`** (`57 TP / 0 FP`).
- **Python (`E6b_and`):** Precision **`0.8890`** (`8 TP / 1 FP`).

**Thiết kế cảnh báo 2 tầng đã đồng bộ vào `ai-service/app/scanner/ensemble.py`:**
- **Tầng 1 (`HIGH / CRITICAL`):** Cả Semgrep và UniXcoder cùng báo (`E6b_and`) — giảm **70.7% báo nhầm** so với Semgrep đơn lẻ (`41 → 12` FP), đẩy lên đầu Tree View để sửa ngay.
- **Tầng 2 (`MEDIUM / REVIEW`):** Vượt ngưỡng `E6c_fusion` — nâng `PR-AUC` thêm `+0.0199`, cắt giảm `102` FP trong khi vẫn giữ `Recall 81.5%`.

**Lời dẫn:** “Ensemble không nhằm ép F1 tăng đột biến, mà tạo ra hệ thống cảnh báo hai tầng thực dụng: tầng đồng thuận đạt Precision gần 90% đến 100% để xử lý ngay, tầng mở rộng giữ độ phủ trên 81% cho lập trình viên rà soát.”

---

## Slide 10 — Đối chứng LLM Zero-shot (E7): “Khác gì dán code vào ChatGPT?”

**Mục tiêu slide:** Trả lời trực diện câu hỏi lớn nhất của hội đồng bằng số liệu thực nghiệm E7 (`ml/llm_zero_shot.py`).

**So sánh E4 / E6 Cục bộ vs E7 LLM Zero-shot (`gemini-2.5-flash`, `n = 150` mẫu phân tầng từ `test`):**

| Phương pháp | Precision | Recall | F1 | ROC-AUC | PR-AUC | Độ trễ / hàm | Chi phí & Quyền riêng tư |
|---|---:|---:|---:|---:|---:|---:|---|
| **E4 UniXcoder (CPU FP32)** | 0.4239 | **0.8542** | **0.5667** | 0.6615 | 0.5192 | **~257 ms** | 0 đ · **100% Local** |
| **E6 Hybrid (`Fusion` \| `AND`)** | 0.4292 \| **0.8909** | 0.8152 \| 0.0736 | 0.5623 | **0.6633** | **0.5391** | **~260 ms** | 0 đ · **100% Local** |
| **E7 LLM Zero-shot (`gemini-2.5-flash`)** | 0.6190 | **0.2364** | 0.3421 | 0.6191 | 0.4977 | 610 ms *(p95: 830 ms)* | Tốn token, rate-limit, gửi lên cloud |

**3 lý do không dùng LLM để quét cả project:**
1. **Bỏ sót 76.4% lỗ hổng thật:** `Recall = 0.2364` (`FN = 42/55`), F1 (`0.3421`) thấp hơn hẳn mô hình fine-tune cục bộ (`0.5667`).
2. **Chậm & nghẽn rate-limit:** `~610 ms/hàm` (gấp **2.4×** CPU FP32); gói miễn phí ~15 req/phút mất ~13 phút chỉ cho 150 hàm.
3. **An toàn mã nguồn:** Quét nền phải chạy 100% local; LLM chỉ phát huy đúng thế mạnh ở **luồng on-demand** (`/explain`, `/tests`, `/performance`) trên đúng 1 hàm sau khi lọc bí mật.

**Hình gợi ý:** Biểu đồ so sánh Recall, F1 và Độ trễ giữa E6 Hybrid Local vs E7 LLM Zero-shot.

**Lời dẫn:** “Thực nghiệm E7 trên 150 hàm chứng minh LLM zero-shot bỏ sót hơn 76% lỗ hổng, chậm gấp 2,4 lần CPU và vướng rate-limit. Do đó mô hình cục bộ phụ trách quét toàn dự án, còn LLM chỉ dùng theo yêu cầu để giải thích và sinh test.”

---

## Slide 11 — Benchmark CPU (`FP32` vs `INT8`) & XAI Định vị dòng

**Mục tiêu slide:** Cho thấy nhóm đã kiểm chứng kỹ cả hiệu năng triển khai CPU lẫn khả năng giải thích dòng nghi ngờ.

**1. Benchmark CPU thuần (200 hàm đều 4 ngôn ngữ, warm-up 5 mẫu):**

| Phiên bản (CPU) | Dung lượng | Latency Mean | Latency p50 | ROC-AUC | PR-AUC | Quyết định |
|---|---:|---:|---:|---:|---:|---|
| **FP32 (Chuẩn)** | 480.47 MB | 256.95 ms/hàm | 196.51 ms | **0.6549** | **0.5142** | **Chốt giữ FP32** |
| Dynamic INT8 | 235.83 MB (-50.9%) | 199.04 ms (1.29×) | 151.34 ms | 0.5883 (**-0.0666**) | 0.4035 (**-0.1107**) | Loại (phá vỡ ngưỡng `0.05`) |

**2. XAI định vị dòng đáng ngờ (`Line-Occlusion` trên top-N cảnh báo):**
- Che từng dòng $i$ và đo độ giảm xác suất $\Delta p_i = p_{\text{base}} - p_{\text{masked}}(i)$.
- **Ca chuẩn SQLi Python (`base_prob = 0.9677`):** định vị chính xác **Line 3** (`query = "SELECT ... + username"`) với $\Delta p = +0.1538$, cao gấp **> 20×** dòng đứng thứ hai (`+0.0076`).
- **Hạn chế quan sát được:** Ở ca JS bão hòa Softmax (`p = 0.9997`), che 1 dòng đơn lẻ cho $\Delta p = 0$ → giải thích XAI chỉ là gợi ý tham khảo, luôn kết hợp Semgrep và định hướng hiệu chuẩn *Temperature Scaling*.

**Hình gợi ý:** Minh họa đoạn code SQLi với thanh nhiệt $\Delta p$ nổi bật ở Line 3 + bảng so sánh FP32 vs INT8.

**Lời dẫn:** “Chúng tôi đã thử nén Dynamic INT8 để chạy CPU nhanh hơn 1,29 lần, nhưng đo lại thấy tụt tới 11% PR-AUC nên quyết định giữ FP32 để bảo toàn độ chính xác. Với XAI, phương pháp che từng dòng chỉ đúng dòng SQLi trên ca chuẩn, đồng thời giúp nhóm nhận ra điểm cần hiệu chuẩn xác suất.”

---

## Slide 12 — Quét thực tế dự án OWASP WebGoat

**Mục tiêu slide:** Kiểm chứng hệ thống ngoài tập `test` trên mã nguồn Java thực tế (OWASP WebGoat).

**Kết quả quét bằng pipeline `ai-service` (CPU, `treesitter_parser` + Semgrep offline + UniXcoder Java):**
- Quy mô: **80 file Java**, **267 hàm**.
- Thời gian từng pha: Parse **`38 ms`** · Semgrep offline **`3.67 s`** · Model CPU **`47.89 s`** (~`179.3 ms/hàm`).
- Tổng cảnh báo model vượt ngưỡng: **181**.

**Kiểm tra thủ công Top-20 cảnh báo cao nhất:**
- **Top-20 Model:** **1 đúng**, 1 cần thêm ngữ cảnh, **18 báo nhầm** (chủ yếu hàm khung `webgoat/container/` do domain shift & hàm dài).
  - **Ca bắt trúng nổi bật (#4):** `VulnerableTaskHolder.readObject` → `Runtime.exec(taskAction)` (**CWE-502 Insecure Deserialization** — lỗ hổng thật mà bộ luật Semgrep offline chưa phủ tới).
- **Đối chứng Top-20 Semgrep Registry:** **17 đúng / 3 báo nhầm** (chủ yếu SQLi CWE-89).

**Hình gợi ý:** Đoạn code `VulnerableTaskHolder.readObject` bị gạch chân + biểu đồ thời gian 3 pha (Parse / Semgrep / Model).

**Lời dẫn:** “Quét thực tế trên WebGoat cho thấy đúng hai mặt của mô hình: nó bắt trúng lỗ hổng Deserialization CWE-502 mà luật offline bỏ lọt, nhưng top-20 vẫn nhiều báo nhầm. Đây là lý do giao diện ưu tiên cảnh báo đồng thuận, giới hạn top-N và luôn giữ con người trong vòng xác nhận.”

---

## Slide 13 — Trải nghiệm Plugin VS Code & Kịch bản Demo (5–7 phút)

**Mục tiêu slide:** Trình diễn những gì người dùng thực sự thấy và thao tác trong VS Code.

**Các tính năng đã hoàn thiện trong Plugin (`plugin/`, đóng gói `.vsix`):**
- Quét toàn bộ workspace theo lô, bỏ qua thư mục rác (`node_modules`, `.git`, `venv`, `target`) và file quá lớn.
- Cập nhật tiến trình theo pha (`parsing → semgrep → model → xai`), hỗ trợ nút **Hủy** và cache theo `code_hash`.
- **Diagnostics** gạch chân đúng dòng + **Tree View** nhóm theo file / mức rủi ro (`HIGH` / `MEDIUM`).
- **Quick Fix & Menu chuột phải:** Giải thích lỗi, Sinh unit test (2 bước: xem & chỉnh giả định JSON → sinh test + chạy sandbox), Gợi ý tối ưu, Xuất báo cáo quét.

**Kịch bản Demo trực tiếp (5–7 phút):**
1. Mở dự án mẫu có lỗ hổng (`samples/`), bấm **Scan Workspace**.
2. Quan sát kết quả **Semgrep đợt 1** hiện tức thì, **UniXcoder + Ensemble đợt 2** cập nhật ngay sau.
3. Mở **Tree View**, bấm cảnh báo mức `HIGH` xem dòng bị gạch chân và thông tin CWE/XAI.
4. Bấm **Giải thích lỗi** (`/explain`) để xem phân tích nguyên nhân & cách sửa.
5. Chuột phải một hàm → **Sinh unit test** (`/tests`) → duyệt giả định → xem kết quả **pass/fail từ Docker Sandbox**.
6. Chốt bằng bảng số liệu E1–E7 và hạn chế.

**Lời dẫn:** “Plugin biến toàn bộ pipeline AI phía sau thành trải nghiệm tự nhiên ngay trong editor: gạch đúng dòng, phân tầng rủi ro rõ ràng và yêu cầu lập trình viên xác nhận giả định trước khi sinh test.”

---

## Slide 14 — An toàn, Quyền riêng tư & Triển khai Docker

**Mục tiêu slide:** Khẳng định sản phẩm được thiết kế an toàn ngay từ kiến trúc và dễ cài đặt trên máy sạch.

**Thiết kế bảo mật nhiều lớp:**
- **Quét 100% Local:** Không gửi mã nguồn ra Internet; `ai-service` chỉ bind `127.0.0.1:8000` với giới hạn RAM `4 GB`.
- **Kiểm soát luồng LLM:** Chỉ gọi khi dev chủ động bấm lệnh; lọc chuỗi giống bí mật (`secrets_filter.py`: API key, token, mật khẩu) trước khi gửi; `LLM_API_KEY` đặt hoàn toàn ở `ai-service/.env`, không đặt trong plugin.
- **Cô lập thực thi (Docker Sandbox):** Unit test do LLM sinh ra chạy trong container riêng `sic-sandbox-python:latest` với `--network none`, `256 MB` RAM, `0.5` CPU, timeout `10s` — tuyệt đối không chạy code không tin cậy trên máy host.
- **Độ tin cậy kỹ thuật:** Lỗi/hết hạn mức LLM trả `429/503` rõ ràng, không làm gián đoạn luồng quét; bộ test tự động đạt **`29 passed`** (`ai-service/tests/`).

**Triển khai gọn trong 3 bước (xem `docs/guides/huong_dan_cai_dat_may_sach.md`):**
1. Đặt checkpoint E4 vào `checkpoints/unixcoder_best/` & cấu hình `ai-service/.env`.
2. `docker build -t sic-sandbox-python:latest ai-service/sandbox_image` & `docker compose up --build`.
3. Cài file `.vsix` vào VS Code và bấm Scan.

**Lời dẫn:** “Mọi code do LLM sinh ra đều được coi là không tin cậy và chỉ chạy trong Docker không mạng, giới hạn 256 MB RAM và 10 giây. Cả hệ thống đóng gói bằng Docker Compose và file `.vsix` để cài nhanh trên máy sạch.”

---

## Slide 15 — Hạn chế trung thực & Cách sản phẩm giảm thiểu

**Mục tiêu slide:** Thể hiện tư duy kỹ thuật chín chắn, không che giấu điểm yếu của mô hình.

**Hạn chế đã ghi nhận:**
- **Phạm vi đơn hàm (`512` token):** Chưa theo dõi được luồng dữ liệu liên hàm / liên file (*inter-procedural taint*).
- **Nhiễu nhãn `CVEfixes` & Overconfidence:** Nhãn `before/after` là xấp xỉ; `eval_loss` tăng qua các epoch làm xác suất bị đẩy sát `0/1` (ngưỡng `val` thấp `0.05` và làm giảm độ nhạy XAI trên ca bão hòa).
- **Precision mức hàm còn thấp (~`0.42–0.46`):** Top-20 WebGoat vẫn có nhiều báo nhầm nếu chỉ nhìn mô hình đơn lẻ.
- **Tốc độ CPU & phạm vi Sandbox:** Suy luận CPU `~257 ms/hàm`; sandbox kiểm chứng tự động hiện mới hỗ trợ `pytest` (Python).

**Cách sản phẩm xử lý ngay trong thiết kế:**
- Phân tầng cảnh báo (`HIGH` đồng thuận `model+semgrep` ưu tiên đầu danh sách, hiển thị Top-N).
- Caching theo `code_hash` (quét lại tức thì khi hàm không đổi) + trả kết quả 2 đợt + cho phép hủy.
- Giữ lập trình viên trong vòng xác nhận (*human-in-the-loop*), không tự động sửa code.

**Lời dẫn:** “Nhóm trình bày trung thực các giới hạn của mô hình mức hàm hiện tại. Chính vì những giới hạn này mà sản phẩm được định vị là trợ lý hỗ trợ rà soát có phân tầng tin cậy, chứ không phải công cụ thay thế hoàn toàn kỹ sư bảo mật.”

---

## Slide 16 — Kết luận & Hướng phát triển

**Mục tiêu slide:** Đóng lại bài trình bày bằng giá trị đã đạt được và lộ trình nâng cấp rõ ràng.

**Kết luận:**
- Xây dựng hoàn chỉnh **SIC Code Assistant** (VS Code Plugin + FastAPI AI Service + Docker Sandbox) hỗ trợ Python, Java, JS/TS.
- Hoàn tất chuỗi thực nghiệm **E1 → E7** chuẩn chống data leakage trên **26.650 hàm**, chốt 1 mô hình chung **E4 UniXcoder** (vượt E1, E2, CodeBERT E5 và LLM Zero-shot E7 về F1/Recall/độ trễ).
- Triển khai **Hybrid Ensemble 2 tầng** (Precision `89.1%` đa ngôn ngữ, `100%` trên Java, `88.9%` trên Python ở tầng đồng thuận) và kiểm chứng thực tế trên **OWASP WebGoat**.

**Hướng phát triển tiếp theo:**
1. **Hiệu chuẩn xác suất (*Temperature Scaling*):** Khắc phục overconfidence để ngưỡng ổn định và tăng độ nhạy cho XAI.
2. **Tối ưu CPU không mất độ chính xác:** Xuất **ONNX Runtime FP32** hoặc **Quantization-Aware Training (QAT)** (giữ tầng `classifier` ở FP32).
3. **Ngữ cảnh liên hàm:** Kết hợp Call Graph từ `tree-sitter` hoặc Semgrep Pro để bắt lỗi taint xuyên hàm.
4. **Mở rộng Sandbox & Vòng lặp phản hồi:** Bổ sung Docker sandbox cho **JUnit (Java)** và **Jest (JS/TS)**; thêm nút đánh dấu *Đúng / Báo nhầm* trên plugin để tinh chỉnh mô hình liên tục.

**Câu kết:** “SIC Code Assistant chứng minh một hướng đi thực tế cho AI trong bảo mật mã nguồn: quét cục bộ bảo vệ quyền riêng tư, kết hợp đa tín hiệu để giảm báo nhầm và luôn giữ lập trình viên làm trung tâm.”

---

## Phụ lục A — Bảng tổng hợp số liệu E1–E7 (Dùng để vẽ biểu đồ)

*(Toàn bộ tuân thủ `SEED = 42`, khử trùng lặp SHA-256 trước khi chia `split` theo `project`, chỉ chọn ngưỡng trên `val`.)*

| Thí nghiệm | Phạm vi / Mô hình | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---:|---:|---:|---:|---:|
| **E1 (Luật tĩnh)** | Python (Bandit \| Semgrep offline) *(n=1.076)* | 0.391 \| 0.667 | 0.198 \| 0.024 | 0.263 \| 0.047 | — | — |
| **E1 (Luật tĩnh)** | Java (Semgrep registry \| local) *(n=1.377)* | 0.886 \| 0.964 | 0.068 \| 0.175 | 0.126 \| 0.297 | — | — |
| **E1 (Luật tĩnh)** | JS/TS (Semgrep \| ESLint) *(n=1.176)* | 0.522 \| 0.441 | 0.078 \| 0.243 | 0.136 \| 0.313 | — | — |
| **E2 (TF-IDF + RF)** | Python *(n=1.076)* | 0.3986 | 0.8309 | 0.5388 | 0.5609 | 0.4321 |
| **E2 (TF-IDF + RF)** | Java *(n=1.377, thr=0.15)* | 0.3386 | 0.9912 | 0.5047 | 0.6240 | 0.5294 |
| **E2 (TF-IDF + RF)** | JS/TS *(n=1.176, thr=0.14)* | 0.3995 | 0.9740 | 0.5666 | 0.5570 | 0.4393 |
| **E3 (UniXcoder riêng)** | Python seed 42 *(thr=0.46)* | 0.4559 | 0.7367 | 0.5633 | 0.6209 | 0.4778 |
| **E3 (UniXcoder riêng)** | Java seed 42 *(thr=0.43)* | 0.4552 | 0.7917 | 0.5781 | 0.7347 | 0.6037 |
| **E4 (UniXcoder chung)** | **4 ngôn ngữ (`n=3.629`, `thr=0.05`)** | **0.4239** | **0.8542** | **0.5667** | **0.6615** | **0.5192** |
| **E5 (CodeBERT chung)** | Đối chứng 4 ngôn ngữ (`n=3.629`, `thr=0.05`) | 0.4244 | 0.8745 | 0.5714 | 0.6496 | 0.5113 |
| **E6b_and (Ensemble)** | Đa ngôn ngữ (`n=3.629`, `E4 >= 0.70`) | **0.8909** | 0.0736 | 0.1360 | — | — |
| **E6b_and (Ensemble)** | Java riêng (`57 TP / 0 FP`) \| Python riêng (`8 TP / 1 FP`) | **1.0000 \| 0.8890** | 0.1250 \| 0.0190 | 0.2222 \| 0.0380 | — | — |
| **E6c_fusion (Ensemble)** | Đa ngôn ngữ (`E4 + 0.1*Semgrep >= 0.09`) | 0.4292 | 0.8152 | 0.5623 | **0.6633** | **0.5391** |
| **E7 (LLM Zero-shot)** | `gemini-2.5-flash` (`n=150`, `610 ms/hàm`) | 0.6190 | 0.2364 | 0.3421 | 0.6191 | 0.4977 |

**Độ ổn định 3 seed (`42, 43, 44`, Mean ± std):**

| Ngôn ngữ (E3) | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|
| Python | `0.4504 ± 0.0078` | `0.7238 ± 0.0449` | `0.5551 ± 0.0189` | `0.6221 ± 0.0072` | `0.4924 ± 0.0133` |
| Java | `0.4052 ± 0.0471` | `0.8597 ± 0.0727` | `0.5483 ± 0.0366` | `0.7002 ± 0.0669` | `0.5404 ± 0.1046` |

---

## Phụ lục B — Câu hỏi hội đồng & Câu trả lời ngắn có số liệu

| Câu hỏi | Ý trả lời ngắn gọn, bám số liệu |
|---|---|
| **Khác gì copy code dán vào ChatGPT / Gemini?** | Thực nghiệm E7 (`gemini-2.5-flash`, `n=150`) cho thấy LLM zero-shot **bỏ sót 76.4% lỗi** (`Recall 0.236`, `F1 0.342`), chậm gấp 2.4× CPU (`610 ms/hàm`), vướng rate-limit và phải gửi code lên cloud. Hệ thống quét cả workspace **100% local**, chỉ gọi LLM on-demand cho 1 hàm sau lọc bí mật + xác nhận giả định + chạy sandbox. |
| **Vì sao không chỉ dùng Semgrep?** | Semgrep chính xác cao nhưng bỏ sót 82%–98% lỗ hổng trong CVEfixes; mô hình E4 nâng Recall lên `85.4%`. |
| **Vì sao chọn UniXcoder thay vì CodeBERT?** | Trên cùng 26.650 mẫu (E4 vs E5), UniXcoder cao hơn về ROC-AUC (`0.6615` vs `0.6496`) và PR-AUC (`0.5192` vs `0.5113`) trên cả 4 ngôn ngữ, đồng thời giảm gần một nửa tỉ lệ hàm bị cắt cụt >512 token (`14.06%` vs `25.70%`). |
| **Tại sao không lượng tử hóa INT8 để chạy CPU nhanh hơn?** | Đã benchmark trên 200 hàm: Dynamic INT8 nhanh hơn `1.29×` nhưng làm tụt `ROC-AUC -0.0666` và `PR-AUC -0.1107`, phá vỡ ngưỡng `0.05`. Giữ FP32 (`~257 ms/hàm`, `480 MB`) vẫn đủ mượt cho VS Code mà bảo toàn chất lượng. |
| **Ensemble có cải thiện F1 không?** | F1 giữ tương đương (`0.562` vs `0.567`), nhưng tạo ra giá trị lớn hơn khi vận hành: tầng đồng thuận `E6b_and` đạt **Precision 89.1%** (giảm `70.7%` FP; riêng Java `100%`), còn `E6c_fusion` tăng `PR-AUC +0.0199` và cắt giảm `102` FP. |
| **Vì sao không tin hoàn toàn mô hình?** | Mô hình chỉ đọc 1 hàm (512 token), nhãn CVEfixes có nhiễu, top-20 WebGoat vẫn có 18/20 FP → cần phân tầng cảnh báo, hiển thị Top-N và giữ `human-in-the-loop`. |
| **Code của dev có bị gửi ra ngoài không?** | Không khi quét (100% local). Chỉ gửi đúng 1 hàm tới LLM khi dev chủ động bấm lệnh, sau khi đã qua bộ lọc bí mật `secrets_filter.py`. |
| **Ngưỡng chọn thế nào? Có rò rỉ tập test không?** | Khử trùng lặp SHA-256 trước khi chia theo `project`; mọi ngưỡng/trọng số chọn duy nhất trên `val` (`min_recall = 0.75`); tập `test` chỉ đánh giá 1 lần sau khi chốt. |
| **Vì sao cần Docker Sandbox?** | Code unit test do LLM sinh ra là code không tin cậy; chỉ được chạy trong container riêng `--network none`, `256 MB` RAM, `0.5` CPU, timeout `10s`. |

---

## Phụ lục C — Checklist hoàn tất trước giờ bảo vệ

Các mục kỹ thuật cuối cùng cần chốt trước khi lên sân khấu (không tự điền số giả nếu chưa chạy):

1. Chạy `ai-service/tools/system_check.py` và điền bảng độ trễ thật của `/explain`, `/tests`, `/performance` vào `reports/week4/p3_js/bao_cao_tuan_4.md`.
2. Chép checkpoint `e4_unixcoder_multilang/best_model` vào `checkpoints/unixcoder_best/` và chạy kiểm thử end-to-end Docker Compose + `.vsix` trên máy sạch theo `docs/guides/huong_dan_cai_dat_may_sach.md`.
3. Quay sẵn video dự phòng 3–5 phút cho kịch bản demo (quét → giải thích → sinh test + sandbox pass/fail) phòng trường hợp mất mạng hoặc lỗi máy chiếu.
