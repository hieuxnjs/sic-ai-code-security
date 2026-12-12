# Báo cáo tổng hợp & Kịch bản Slide — SIC Code Assistant

Tài liệu này dùng làm **nguồn duy nhất để dựng slide hoàn chỉnh**. Mỗi mục gồm:

- **Mục tiêu slide:** thông điệp cần truyền tải.
- **Nội dung:** văn bản có thể đưa thẳng lên slide.
- **Lời dẫn:** lời nói 20–40 giây.
- **Hình/biểu đồ:** gợi ý minh họa.

Tài liệu gốc:

- [Tổng quan hệ thống](./01_tong_quan_he_thong.md)
- [Kế hoạch 4 tuần](./02_ke_hoach_4_tuan.md)
- [Quy trình mô hình](./03_quy_trinh_model_va_luong_xu_ly.md)
- [Kịch bản demo](./05_kich_ban_demo.md)
- [Báo cáo Người 1](../reports/week4/p1_python/bao_cao_nguoi_1.md)
- [Ensemble E6 Python](../reports/week3/p1_python/ensemble_e6.md)
- [Ensemble E6 & phân tích lỗi Java](../reports/week3/p2_java/ensemble_and_error_analysis.md)
- [Model card Java](../reports/week4/p2_java/model_card_and_final_eval.md)
- [Quét WebGoat](../reports/week4/p2_java/real_project_scan.md)
- [Dữ liệu & thực nghiệm JS/TS](../reports/week1/p3_js/data_and_baseline.md) · [Nhật ký JS/TS](../reports/week2/p3_js/experiment_log.md)
- [Mẫu kiểm thử hệ thống & độ trễ LLM](../reports/week4/p3_js/bao_cao_tuan_4.md)
- [Mô hình đa ngôn ngữ E4 & CodeBERT E5](../reports/week2/p4_model/multilingual_and_codebert.md)

---

## Slide 1 — Tên đồ án

**Tiêu đề:** SIC Code Assistant

**Phụ đề:** Plugin VS Code phát hiện lỗ hổng bảo mật, sinh unit test và gợi ý tối ưu mã nguồn

**Thông tin:** Samsung Innovation Campus – AI | Python · Java · JavaScript/TypeScript

**Nhóm thực hiện:**
- Người 1 (Bằng): Dữ liệu/mô hình Python & Plugin VS Code
- Người 2 (Mạnh): Dữ liệu/mô hình Java, `tree-sitter`, `/scan`, Ensemble & Đánh giá cuối
- Người 3 (Bảo): Dữ liệu/mô hình JS/TS, API LLM & Docker Sandbox
- Người 4 (Hiếu): Pipeline ML (`ml/`), Mô hình đa ngôn ngữ E4/E5, AI Service & Docker

**Lời dẫn:** “Nhóm xây dựng một trợ lý bảo mật chạy ngay trong VS Code. Hệ thống quét local bằng Semgrep và mô hình UniXcoder fine-tune; chỉ khi lập trình viên chủ động yêu cầu mới gọi LLM.”

---

## Slide 2 — Vấn đề cần giải quyết

**Thông điệp chính:** Lỗi bảo mật thường chỉ được phát hiện muộn, còn công cụ luật tĩnh bỏ sót nhiều lỗ hổng thật.

**Nội dung:**

- Dev phải chuyển code sang công cụ ngoài, đọc kết quả rồi tìm lại dòng.
- Semgrep/Bandit chạy nhanh nhưng độ phủ thấp.
- Mô hình học máy có thể mở rộng độ phủ nhưng dễ báo nhầm.
- LLM mạnh ở giải thích/sinh test nhưng không nên tự động sửa code hoặc chạy code không tin cậy trên host.

**Số liệu minh họa:**

- Python: Semgrep offline Recall `0.024`, mô hình UniXcoder Recall `0.737`.
- Java: Semgrep local Recall `0.1754`, mô hình seed 42 Recall `0.7917`.

**Lời dẫn:** “Điểm mấu chốt không phải thay thế hoàn toàn công cụ luật bằng AI. Hệ thống cần kết hợp luật, mô hình và xác nhận của lập trình viên.”

---

## Slide 3 — Mục tiêu & phạm vi

**Mục tiêu:**

1. Quét workspace, gạch đúng dòng đáng ngờ.
2. Hiển thị CWE, điểm rủi ro và nguồn phát hiện.
3. Giải thích lỗi, sinh unit test và gợi ý tối ưu theo yêu cầu.
4. Chạy test do LLM sinh trong sandbox cô lập.

**Mức hỗ trợ hiện tại:**

| Ngôn ngữ | Mức hỗ trợ |
|---|---|
| Python | Đầy đủ: quét, giải thích, sinh test + chạy sandbox, tối ưu |
| Java | Quét mô hình + Semgrep, giải thích/sinh test; test Java chưa chạy kiểm chứng |
| JavaScript/TypeScript | Thử nghiệm: quét Semgrep; mô hình E3 không đạt mức đáng tin |

**Lời dẫn:** “Nhóm không che giấu mức hỗ trợ khác nhau; Python là luồng hoàn chỉnh nhất, Java có mô hình mạnh hơn, JS/TS chỉ dùng Semgrep vì mô hình E3 không phân biệt được lỗi.”

---

## Slide 4 — Kiến trúc tổng thể

**Sơ đồ đề xuất:**

```text
VS Code Plugin (TypeScript)
          |
          | HTTP / JSON
          v
FastAPI AI Service (local/Docker)
  tree-sitter -> Semgrep -> UniXcoder -> Ensemble -> XAI -> Cache
          |
          +--> Docker Sandbox (test, --network none)
          |
          +--> LLM API (chỉ khi dev bấm lệnh)
```

**Vai trò thành phần:**

- Plugin: duyệt file, gửi lô, Diagnostics, Tree View, Quick Fix.
- tree-sitter: tách hàm + mã băm.
- Semgrep: kết quả đợt 1, nhanh và dễ kiểm chứng.
- UniXcoder: kết quả đợt 2, xác suất hàm có lỗi.
- Ensemble/XAI: xếp hạng và chỉ ra dòng đáng ngờ.
- LLM/Sandbox: hỗ trợ theo yêu cầu, không nằm trong luồng quét tự động.

**Lời dẫn:** “Quét bảo mật chạy 100% local. LLM chỉ tham gia khi người dùng chủ động chọn giải thích/sinh test/tối ưu.”

---

## Slide 5 — Hai luồng xử lý

**Luồng 1: quét tự động**

1. Dev bấm Scan.
2. Plugin gửi file theo lô.
3. AI Service tách hàm và tra cache.
4. Semgrep hiện kết quả trước.
5. UniXcoder chấm điểm sau.
6. Ensemble/xếp hạng/XAI.
7. Plugin gạch dòng và mở Tree View.

**Luồng 2: hỗ trợ theo yêu cầu**

1. Dev chọn Giải thích / Sinh test / Tối ưu.
2. AI Service dựng gói ngữ cảnh cho đúng một hàm.
3. Lọc chuỗi giống bí mật.
4. LLM phân tích giả định; dev xác nhận.
5. Sinh test và chạy trong Docker sandbox.

**Lời dẫn:** “Hai luồng tách biệt là quyết định bảo mật quan trọng: quét không phụ thuộc mạng hoặc LLM; LLM chỉ được gọi sau khi dev xác nhận.”

---

## Slide 6 — Dữ liệu & chống rò rỉ

**Nguồn chính:** CVEfixes, gán nhãn xấp xỉ:

- Hàm trước sửa: `label = 1`.
- Hàm sau sửa: `label = 0`.

**Quy mô:**

| Ngôn ngữ | Số mẫu sạch |
|---|---:|
| Python | 7.174 |
| Java | 7.719 |
| JS/TS | 11.757 (bản làm sạch nâng cấp) |
| Tổng chung E4 | 26.650 |

**Kỷ luật dữ liệu:**

- Chuẩn hóa mã và khử trùng lặp SHA-256 trước khi chia split.
- Chia theo project, không chia random.
- Cặp hàm trước/sau sửa nằm cùng split.
- Val/test giữ phân bố thật, không oversample.
- Vectorizer chỉ fit trên train.
- Ngưỡng và cấu hình chỉ chọn trên val; test chỉ đọc một lần.

**Lời dẫn:** “Kết quả chỉ đáng tin nếu không rò rỉ dữ liệu. Nhóm dùng split theo project và khử trùng lặp trước khi chia.”

---

## Slide 7 — Pipeline mô hình

**Cấu hình chính:**

- Nền: `microsoft/unixcoder-base`.
- Đầu vào: một hàm, tối đa 512 token.
- Chiến lược hàm dài: `head_tail`.
- Fine-tune: class weights, early stopping theo F1/Recall trên val.
- Chọn ngưỡng: val, ưu tiên Recall.
- Đánh giá: test, Precision/Recall/F1/ROC-AUC/PR-AUC/confusion matrix.

**Thí nghiệm:**

- E1: Semgrep/Bandit/ESLint.
- E2: TF-IDF + Random Forest.
- E3: UniXcoder riêng từng ngôn ngữ.
- E4: UniXcoder chung 3 ngôn ngữ.
- E5: CodeBERT đối chứng.
- E6: Ensemble mô hình + Semgrep.

**Lời dẫn:** “Mô hình không được chọn bằng kết quả test. Ngưỡng được chọn trên val; test chỉ dùng để đánh giá cấu hình đã chốt.”

---

## Slide 8 — Kết quả Python

**Test, seed 42:**

| Thí nghiệm | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Semgrep offline | 0.667 | 0.024 | 0.047 | — | — |
| TF-IDF + RF | 0.399 | 0.831 | 0.539 | 0.561 | 0.432 |
| UniXcoder seed 42 | **0.456** | 0.737 | **0.563** | **0.621** | **0.478** |

**Trung bình 3 seed:** `P 0.4504 ± 0.0078`, `R 0.7238 ± 0.0449`, `F1 0.5551 ± 0.0189`, `ROC-AUC 0.6221 ± 0.0072`, `PR-AUC 0.4924 ± 0.0133`.

**Thông điệp:** Mô hình cải thiện ROC-AUC/PR-AUC và F1 ở mức biên, nhưng Recall thấp hơn TF-IDF + RF. Không nên nói mô hình “vượt hoàn toàn”.

**Lời dẫn:** “Python là luồng hoàn chỉnh nhất. Mô hình bắt được nhiều lỗi hơn Semgrep, nhưng Precision vẫn thấp và Recall chưa vượt baseline.”

---

## Slide 9 — Kết quả Java

**Test, seed 42:**

| Thí nghiệm | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Semgrep local | 0.964 | 0.175 | 0.297 | — | — |
| TF-IDF + RF | 0.339 | **0.991** | 0.505 | 0.624 | 0.529 |
| UniXcoder seed 42 | 0.455 | 0.792 | **0.578** | **0.735** | **0.604** |

**Trung bình 3 seed:** `P 0.4052 ± 0.0471`, `R 0.8597 ± 0.0727`, `F1 0.5483 ± 0.0366`, `ROC-AUC 0.7002 ± 0.0669`, `PR-AUC 0.5404 ± 0.1046`.

**Thông điệp:** Java là ngôn ngữ có kết quả mô hình tốt nhất trong các mô hình riêng. Tuy nhiên độ dao động giữa seed lớn, đặc biệt ở PR-AUC và ngưỡng.

**Lời dẫn:** “Java đạt F1 và PR-AUC cao hơn baseline, nhưng kết quả không ổn định tuyệt đối. Ngưỡng val của 3 seed lần lượt là 0.43, 0.40 và 0.07.”

---

## Slide 10 — JS/TS: kết quả thử nghiệm

**E3 UniXcoder riêng JS/TS:**

| Tập test | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Tổng | 0.327 | 0.663 | 0.438 | 0.503 | 0.346 |
| JavaScript | 0.340 | 0.660 | 0.449 | 0.483 | 0.358 |
| TypeScript | 0.241 | 0.695 | 0.358 | 0.593 | 0.280 |

**Kết luận:**

- Mô hình E3 không phân biệt được hàm lỗi/an toàn ở mức tổng (`ROC-AUC 0.503`).
- Dữ liệu sạch còn ít; nhãn CVEfixes nhiều nhiễu; lỗi JS thường cần ngữ cảnh liên hàm/liên file.
- Đánh dấu **“thử nghiệm”** và không triển khai checkpoint E3 JS/TS.

**Mô hình chung E4 (UniXcoder) vs Đối chứng E5 (CodeBERT) trên tổng 3 ngôn ngữ (`n = 3.629` test, `thr = 0.05`):**

| Mô hình | Vượt 512 token (train) | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| **E4 UniXcoder (chung)** | **14.06%** | 0.4239 | 0.8542 | 0.5667 | **0.6615** | **0.5192** |
| E5 CodeBERT (đối chứng) | 25.70% | 0.4244 | 0.8745 | 0.5714 | 0.6496 | 0.5113 |

- Trên bộ dữ liệu sạch nâng cấp (11.757 mẫu JS/TS, đối chứng E2 TF-IDF+RF đạt `ROC-AUC 0.5570` / `PR-AUC 0.4393`), **E4 kéo JS lên `ROC-AUC 0.6213` / `PR-AUC 0.5053`** và TS lên `ROC-AUC 0.5788` / `PR-AUC 0.4483`.
- **Vì sao chọn UniXcoder thay vì CodeBERT:** ROC-AUC và PR-AUC cao hơn trên cả 4 ngôn ngữ, đồng thời tỉ lệ hàm bị cắt cụt >512 token thấp hơn gần một nửa (`14.06%` vs `25.70%`).

**Lời dẫn:** “JS/TS E3 không đạt nên nhóm đánh dấu thử nghiệm và chỉ bật Semgrep. Đối chứng E4 cho thấy học chuyển giao đa ngôn ngữ giúp cải thiện rõ JS/TS, đồng thời khẳng định chọn UniXcoder tốt hơn CodeBERT cả về AUC lẫn độ gọn token.”

---

## Slide 11 — Ensemble & mức độ tin cậy

**Ý tưởng:** Semgrep và mô hình bổ sung cho nhau.

| Ngôn ngữ / Cấu hình | Precision | Recall | F1 | Ghi chú |
|---|---:|---:|---:|---|
| Java — E3 UniXcoder | 0.4552 | 0.7917 | 0.5781 | Bộ phát hiện chính |
| Java — E6a OR | 0.4541 | 0.7917 | 0.5771 | Không tăng F1 |
| **Java — E6b AND (high confidence)** | **1.0000** | 0.1250 | 0.2222 | **57 TP / 0 FP** |
| Python — E3 UniXcoder | 0.4570 | 0.7370 | 0.5640 | Bộ phát hiện chính |
| **Python — E6b AND (high confidence)** | **0.8890** | 0.0190 | 0.0380 | **8 TP / 1 FP** |
| Python — E6c Fusion (`w=0.5`) | 0.4540 | 0.7130 | 0.5550 | `PR-AUC` 0.478 → 0.500 |

**Thông điệp:**

- Semgrep: chính xác nhưng Recall rất thấp.
- Mô hình: Recall cao hơn nhưng nhiều báo nhầm.
- Cả hai cùng báo (`model+semgrep`): Precision đạt **`1.000` (Java)** và **`0.889` (Python)** — dùng làm nhóm ưu tiên **“high confidence”** đứng đầu danh sách.
- Chỉ một bên báo: rủi ro trung bình, cần người dùng kiểm tra.

**Lời dẫn:** “Xu hướng Ensemble nhất quán trên cả Java lẫn Python: không làm F1 tăng mạnh, nhưng tạo ra nhóm cảnh báo `model+semgrep` độ tin cậy rất cao để lập trình viên xử lý trước.”

---

## Slide 12 — Quét thật OWASP WebGoat

**Quét model trên Kaggle:**

- 80 file Java, 267 hàm.
- 181 cảnh báo model.
- Parse `38 ms`.
- Semgrep `3.666 s`.
- Model CPU `47.885 s` (~`179.3 ms/hàm`).

**Kiểm tra thủ công Top-20 model:**

- 1 đúng.
- 1 cần ngữ cảnh.
- 18 báo nhầm.

**Cảnh báo đúng:** `VulnerableTaskHolder.readObject` → `Runtime.exec(taskAction)` sau deserialization, CWE-502.

**Kiểm tra Semgrep registry Top-20:**

- 17 đúng, 3 báo nhầm.
- Nhiều cảnh báo SQLi CWE-89.

**Lời dẫn:** “Quét thật cho thấy mô hình có thể bắt một lỗ hổng mà luật offline chưa phủ, nhưng top-20 model vẫn có nhiều FP. Vì vậy UI phải hiển thị top-N và giữ human-in-the-loop.”

---

## Slide 13 — Plugin & trải nghiệm người dùng

**Các chức năng đã có:**

- Quét workspace nhiều file, bỏ file lớn/nhị phân.
- Poll tiến trình, hủy quét, cache theo mã băm.
- Diagnostics gạch đúng dòng.
- Tree View theo file/mức rủi ro.
- Quick Fix: giải thích, sinh test, gợi ý tối ưu.
- Sinh test hai bước: phân tích giả định -> xác nhận -> sinh test.
- Xuất báo cáo quét.

**Luồng demo 5–7 phút:**

1. Mở project mẫu, bấm Scan.
2. Xem Semgrep hiện trước, model hiện sau.
3. Mở một cảnh báo và dòng gạch chân.
4. Giải thích lỗi.
5. Sinh test và xem pass/fail.
6. Mở bảng số liệu và hạn chế.

**Lời dẫn:** “Plugin không chỉ trả JSON. Nó biến kết quả AI thành Diagnostics, Tree View và lời nhắc xác nhận, nên lập trình viên vẫn giữ quyền kiểm soát.”

---

## Slide 14 — An toàn & quyền riêng tư

**Thiết kế an toàn:**

- Quét bảo mật chạy local.
- LLM chỉ gọi khi dev bấm lệnh.
- Lọc chuỗi giống bí mật trước khi gửi.
- Khóa API nằm ở AI Service, không nằm trong plugin.
- Test do LLM sinh chạy trong Docker sandbox:
  - không mạng;
  - giới hạn RAM/CPU/thời gian;
  - không chạy trực tiếp trên host.
- Lỗi LLM không làm hỏng luồng quét.

**Lời dẫn:** “Sản phẩm tách rõ luồng quét local và luồng LLM. LLM là công cụ hỗ trợ, không được phép tự động sửa code hoặc chạy code không tin cậy trên máy host.”

---

## Slide 15 — Hạn chế & rủi ro

**Hạn chế chính:**

- Mô hình chỉ đọc một hàm, tối đa 512 token.
- Không theo dõi luồng dữ liệu liên hàm/liên file.
- Nhãn CVEfixes là xấp xỉ; hàm trước/sau sửa thường gần giống nhau.
- Precision còn thấp; nhiều cảnh báo model là FP.
- JS/TS E3 không đạt mức đáng tin.
- Thời gian model CPU còn cao (~179 ms/hàm).
- Chưa có số liệu hệ thống/LLM latency hoàn chỉnh trong báo cáo Tuần 4.

**Cách xử lý trong sản phẩm:**

- Hiển thị top-N rủi ro cao.
- Ưu tiên cảnh báo cả Semgrep và model cùng báo.
- Giữ xác nhận của lập trình viên.
- Lưu kết quả demo để không phụ thuộc mạng.

**Lời dẫn:** “Nhóm không trình bày mô hình là bộ phát hiện hoàn hảo. Sản phẩm được thiết kế như công cụ hỗ trợ rà soát.”

---

## Slide 16 — Kết luận & hướng phát triển

**Kết luận:**

- Xây dựng được plugin + AI Service với quét local, Semgrep, mô hình fine-tune, ensemble và XAI.
- Java có kết quả tốt nhất trong mô hình riêng; Python có luồng hoàn chỉnh nhất.
- Ensemble tạo nhóm high-confidence với Precision `1.0` trên test Java.
- Quét WebGoat chứng minh mô hình có thể bắt lỗ hổng luật offline chưa phủ.
- Mô hình vẫn có FP lớn, nên cần human-in-the-loop.

**Hướng phát triển:**

- Thêm ngữ cảnh liên hàm/liên file.
- Hiệu chuẩn xác suất và chọn ngưỡng theo ngôn ngữ.
- Tối ưu CPU/ONNX hoặc lượng tử hóa.
- Thêm JUnit/Jest sandbox.
- Thu thập phản hồi “đúng/báo nhầm” từ plugin để cải thiện mô hình.

**Câu kết:** “Sản phẩm đang ở mức prototype có thể demo và đo lường; giá trị chính là kết hợp nhiều tín hiệu và giữ lập trình viên trong vòng xác nhận.”

---

## Phụ lục A — Bảng số liệu dùng cho slide

| Ngôn ngữ / thí nghiệm | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Python E2 TF-IDF + RF | 0.3986 | 0.8309 | 0.5388 | 0.5609 | 0.4321 |
| Python E3 UniXcoder seed 42 | 0.4559 | 0.7367 | 0.5633 | 0.6209 | 0.4778 |
| Python E6b AND | 0.8890 | 0.0190 | 0.0380 | — | — |
| Java E2 TF-IDF + RF | 0.3386 | 0.9912 | 0.5047 | 0.6240 | 0.5294 |
| Java E3 UniXcoder seed 42 | 0.4552 | 0.7917 | 0.5781 | 0.7347 | 0.6037 |
| Java E6b AND | 1.0000 | 0.1250 | 0.2222 | — | — |
| JS/TS E3 tổng test | 0.327 | 0.663 | 0.438 | 0.503 | 0.346 |
| E4 UniXcoder chung 3 ngôn ngữ (`n=3.629`) | 0.4239 | 0.8542 | 0.5667 | 0.6615 | 0.5192 |
| E5 CodeBERT đối chứng (`n=3.629`) | 0.4244 | 0.8745 | 0.5714 | 0.6496 | 0.5113 |

**Mean ± std 3 seed:**

| Ngôn ngữ | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|
| Python | `0.4504 ± 0.0078` | `0.7238 ± 0.0449` | `0.5551 ± 0.0189` | `0.6221 ± 0.0072` | `0.4924 ± 0.0133` |
| Java | `0.4052 ± 0.0471` | `0.8597 ± 0.0727` | `0.5483 ± 0.0366` | `0.7002 ± 0.0669` | `0.5404 ± 0.1046` |

---

## Phụ lục B — Câu hỏi hội đồng có thể hỏi

| Câu hỏi | Ý trả lời ngắn |
|---|---|
| Vì sao không chỉ dùng Semgrep? | Semgrep chính xác nhưng Recall rất thấp; mô hình mở rộng độ phủ. |
| Vì sao không tin hoàn toàn mô hình? | Mô hình chỉ nhìn một hàm; nhãn dữ liệu có nhiễu; top-20 WebGoat vẫn nhiều FP. |
| Code của dev có bị gửi ra ngoài không? | Quét local. Chỉ gửi đúng một hàm tới LLM khi dev chủ động bấm, sau lọc bí mật. |
| Tại sao JS/TS không dùng mô hình? | E3 ROC-AUC 0.503, gần đoán ngẫu nhiên; nhóm chỉ dùng Semgrep và ghi rõ thử nghiệm. |
| Ngưỡng chọn thế nào? | Chọn trên val, ưu tiên Recall; test chỉ đánh giá sau khi chốt. |
| Ensemble có cải thiện F1 không? | Không rõ ràng; giá trị chính là tạo nhóm high-confidence Precision 1.0. |
| Vì sao cần sandbox? | Code do LLM sinh không tin cậy; chỉ chạy trong Docker giới hạn tài nguyên, không mạng. |
| Khác gì copy code dán vào ChatGPT/Claude? | Quét cả workspace 100% local (miễn phí, không lộ mã nguồn, không lo rate-limit hàng trăm hàm), gạch trực tiếp vào VS Code; LLM chỉ gọi theo yêu cầu cho 1 hàm sau lọc bí mật, có xác nhận giả định và chạy kiểm chứng trong Docker sandbox. |
| Vì sao chọn UniXcoder thay vì CodeBERT? | Trên cùng tập E4/E5 (26.650 mẫu), UniXcoder cao hơn CodeBERT về ROC-AUC (0.6615 vs 0.6496) và PR-AUC (0.5192 vs 0.5113) trên cả 4 ngôn ngữ, đồng thời tỉ lệ hàm vượt 512 token thấp hơn gần một nửa (14.06% vs 25.70%). |

---

## Phụ lục C — Các mục cần bổ sung trước khi chốt slide cuối

Các mục sau không nên bị che giấu hoặc tự điền số giả:

1. Độ trễ `/explain`, `/tests`, `/performance` thật từ `system_check.py`.
2. Kết quả kiểm thử hệ thống trên máy sạch và `.vsix`.
3. Video dự phòng cho quét, giải thích và sinh test.
4. Kết quả test Java/JS/TS trong sandbox nếu có; hiện chỉ Python được kiểm chứng chạy test.
5. Số liệu model chung E4 được nạp thực tế vào AI Service nếu muốn trình bày là “đã deploy”.
