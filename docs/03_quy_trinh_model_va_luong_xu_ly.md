# Quy trình xử lý từ VS Code đến AI và quy trình xây dựng mô hình

*TÀI LIỆU QUY TRÌNH  |  Phiên bản 1.0  |  02/12/2026*

> **Hai quy trình trong tài liệu này**
>
> **Phần A:** điều gì xảy ra từ lúc dev bấm “Scan Workspace” trong VS Code đến lúc nhận kết quả (luồng chạy của hệ thống).
>
> **Phần B:** các bước xây dựng mô hình phát hiện lỗi bảo mật, từ dữ liệu thô đến mô hình đã đóng gói (luồng làm việc của nhóm).

## PHẦN A. QUY TRÌNH TỪ VS CODE ĐẾN AI

### A1. Nguyên tắc

- **Hai luồng riêng:** luồng quét (tự động, chạy local, chỉ dùng Semgrep và mô hình) và luồng theo yêu cầu (dev bấm lệnh trên một hàm, mới gọi LLM).
- **Tách việc theo công cụ:** duyệt file và tách hàm không phải AI (tree-sitter), quét luật là Semgrep, chấm điểm là mô hình fine-tune, giải thích và sinh test là LLM.
- **Trả kết quả dần:** kết quả nhanh (Semgrep) hiện trước, kết quả chậm hơn (mô hình) hiện sau; người dùng hủy được giữa chừng.

### A2. Luồng quét cả project

```
Plugin VS Code                          AI Service (FastAPI)
1. Dev bấm "Scan Workspace"
2. Duyệt file, lọc .py .java .js .ts
   -- POST /scan (theo lô) ------->     3. Tạo job nền, trả scan_id
                                        4. tree-sitter tách hàm + mã băm
                                        5. Tra cache theo mã băm
                                        6. Semgrep quét cả project
   <-- kết quả đợt 1 (Semgrep) ----
                                        7. Mô hình chấm điểm từng hàm
   <-- kết quả đợt 2 (mô hình) ----     8. Ensemble, xếp hạng, gắn CWE
                                        9. XAI cho top-N hàm
10. Hiển thị: gạch chân, Tree View,
    thanh tiến trình, nút Hủy
```

| Bước | Thành phần | Việc làm và lưu ý |
|---|---|---|
| 1–2 | Plugin | Duyệt thư mục, bỏ `node_modules`, `venv`, `target`, `.git` và file trong `.gitignore`; chỉ lấy file ngôn ngữ được hỗ trợ; cho phép chọn thư mục con. |
| 3 | AI Service | Trả `scan_id` ngay để plugin không bị treo. |
| 4 | tree-sitter | Tách hàm (kể cả hàm lồng và hàm trong class), ghi tên, dòng bắt đầu/kết thúc, mã băm. File lỗi cú pháp thì bỏ qua và ghi log. |
| 5 | Cache | Hàm có mã băm đã gặp thì dùng lại kết quả, nên quét lần sau gần như tức thì. |
| 6 | Semgrep | Quét cả project bằng một lệnh, nhanh, nên đẩy kết quả về trước. |
| 7 | Mô hình | Chấm xác suất “có lỗi” theo lô. Có thể lọc trước chỉ các hàm có tín hiệu nguy hiểm để tiết kiệm CPU; nếu làm vậy phải ghi trong báo cáo vì có thể bỏ sót. |
| 8 | Ensemble | Cả Semgrep và mô hình cùng báo: rủi ro cao; chỉ một bên báo: rủi ro vừa. Gắn mã CWE và xếp hạng. |
| 9 | XAI | Xác định dòng đáng ngờ (attention hoặc SHAP/LIME). Chỉ tính cho top-N hàm vì tốn thời gian. |
| 10 | Plugin | Nhận kết quả bằng polling hoặc SSE; hiển thị Diagnostics (gạch chân), Tree View theo file/mức rủi ro, thanh tiến trình, nút Hủy. |

### A3. Luồng theo yêu cầu (một hàm)

```
Dev chuột phải vào hàm / bấm vào cảnh báo
  -> chọn "Giải thích lỗi" | "Sinh unit test" | "Gợi ý tối ưu"
  -> POST /explain | /tests | /performance
AI Service:
  a. tree-sitter dựng gói ngữ cảnh (class chứa hàm, chữ ký hàm được gọi,
     lớp dữ liệu liên quan, test sẵn có, .assistant/rules.md)
  b. LLM lần 1: phân tích ngữ cảnh -> JSON (mục đích, quy tắc suy ra,
     câu hỏi cần xác nhận)  -> Plugin hiện cho dev xác nhận hoặc sửa
  c. LLM lần 2: sinh test dựa trên JSON đã xác nhận
  d. Chạy test trong Docker sandbox (lỗi cú pháp thì cho LLM sửa 1–2 lần)
Plugin hiển thị: test + giả định + kết quả pass/fail
```

Trước khi gửi lên LLM bên ngoài, hệ thống **lọc chuỗi giống bí mật** (mật khẩu, token, khóa API) và chỉ gửi khi dev chủ động bấm lệnh. Khóa API của LLM nằm ở AI Service (biến môi trường), không nằm trong plugin.

### A4. Giao diện API giữa plugin và AI Service

| Endpoint | Việc | Trả về |
|---|---|---|
| `POST /scan` | Gửi lô file để quét | `scan_id` |
| `GET /scan/{id}` hoặc SSE | Lấy tiến trình và kết quả từng phần | Danh sách phát hiện (xem bên dưới) |
| `DELETE /scan/{id}` | Hủy quét | Xác nhận |
| `POST /explain`, `/tests`, `/performance` | Xử lý một hàm kèm ngữ cảnh | Kết quả theo yêu cầu |
| `GET /health` | Kiểm tra dịch vụ và mô hình đã nạp | Trạng thái |

```
{ "file": "src/UserDao.java", "function": "findByName",
  "start_line": 41, "end_line": 58,
  "cwe": "CWE-89", "score": 0.87, "source": "model+semgrep",
  "suspicious_lines": [45, 46],
  "message": "Nối chuỗi vào câu SQL" }
```

### A5. Xử lý tình huống lỗi

| Tình huống | Cách xử lý |
|---|---|
| AI Service chưa chạy hoặc mô hình chưa nạp xong | Plugin gọi `/health` trước khi quét và báo rõ cho người dùng. |
| Quá nhiều file hoặc file quá lớn | Đặt giới hạn, hỏi người dùng có muốn quét một phần không. |
| Dev sửa file trong lúc đang quét | So mã băm khi hiển thị để tránh gạch sai dòng. |
| Hết hạn mức hoặc lỗi LLM | Phần quét vẫn chạy bình thường; lệnh theo yêu cầu báo “tạm thời không khả dụng”. |
| Ngôn ngữ chưa hỗ trợ | Báo rõ, không im lặng bỏ qua. |

| Phần | Người phụ trách |
|---|---|
| Plugin: duyệt file, gửi lô, hiển thị, tiến trình, hủy | Người 1 |
| Endpoint `/scan`, gộp Semgrep và mô hình, cache | Người 2 |
| Luồng theo yêu cầu: LLM, ngữ cảnh, sandbox | Người 3 |
| tree-sitter tách hàm, bộ duyệt file phía server, đóng gói Docker | Người 4 |

## PHẦN B. QUY TRÌNH XÂY DỰNG MÔ HÌNH AI

### B1. Bài toán và tổng quan quy trình

**Bài toán:** phân loại nhị phân ở mức hàm. Đầu vào là mã nguồn một hàm, đầu ra là xác suất hàm đó có lỗ hổng bảo mật (0–1). Phần mở rộng nếu còn thời gian: phân loại thêm loại lỗi (CWE).

```
Dữ liệu thô -> trích hàm + gán nhãn -> làm sạch -> khử trùng lặp -> chia split
   -> baseline -> tokenize -> fine-tune -> chọn ngưỡng (val) -> đánh giá (test)
   -> phân tích lỗi + XAI -> ensemble với Semgrep -> đóng gói predict()
```

**Lược đồ dữ liệu chung** (cả nhóm dùng thống nhất): `id`, `language`, `code`, `label` (1 = có lỗi, 0 = an toàn), `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split`.

### B2. Các bước chi tiết

| Bước | Việc cần làm | Đầu ra | Lưu ý / bẫy thường gặp |
|---|---|---|---|
| 1. Thu thập dữ liệu | Tải CVEfixes (dữ liệu chính), lọc theo Python, Java, JS/TS; tìm nguồn bổ sung nhỏ cho từng ngôn ngữ làm tập kiểm tra thêm. | Dữ liệu thô theo từng ngôn ngữ. | Xử lý trên Kaggle nếu máy yếu. Kiểm tra giấy phép từng nguồn. Đếm số mẫu có lỗi trước khi cam kết ngôn ngữ nào. |
| 2. Trích hàm, gán nhãn | Lấy hàm trước khi sửa làm nhãn 1, hàm sau khi sửa làm nhãn 0; thêm hàm không bị sửa làm nhãn 0 (lấy mẫu con). Dùng tree-sitter để chuẩn hóa ranh giới hàm. | Bảng dữ liệu theo lược đồ chung. | Đây là cách gán nhãn xấp xỉ, có nhiễu; đối chiếu tài liệu dataset và ghi rõ trong báo cáo. |
| 3. Làm sạch | Bỏ hàm rỗng, quá ngắn, quá dài; chuẩn hóa khoảng trắng; kiểm tra mã hóa ký tự; quyết định giữ hay bỏ comment (thử cả hai nếu có thời gian). | Dữ liệu sạch. | Ghi lại mọi quy tắc lọc để người khác tái lập được. |
| 4. Khử trùng lặp | Chuẩn hóa mã rồi so mã băm; bỏ mẫu trùng trong và giữa các nguồn. | Dữ liệu không trùng. | Làm trước khi chia split, nếu không điểm sẽ cao giả. |
| 5. Chia split | Chia train/val/test theo dự án hoặc theo thời gian, không chia ngẫu nhiên. | Ba tập đã cố định. | Cặp hàm trước/sau khi sửa rất giống nhau, nên phải nằm cùng một split. |
| 6. Xử lý mất cân bằng | Dùng trọng số lớp hoặc focal loss; cân nhắc giảm mẫu nhãn 0 ở tập train. | Cấu hình chọn được. | Tập val và test giữ nguyên tỉ lệ thật để phản ánh thực tế. |
| 7. Baseline | Chạy Semgrep/Bandit/ESLint trên tập test; huấn luyện TF-IDF + Random Forest (hoặc XGBoost). | Bảng baseline từng ngôn ngữ. | Không có baseline thì không chứng minh được mô hình tốt hơn. |
| 8. Tokenize | Dùng tokenizer của mô hình nền, `max_length` 512; thống kê tỉ lệ hàm bị cắt. | Dữ liệu dạng token. | Chọn cách xử lý hàm dài: giữ phần đầu, giữ đầu + cuối, hoặc cửa sổ trượt rồi lấy điểm cao nhất. |
| 9. Fine-tune | Huấn luyện UniXcoder (dự phòng CodeBERT) với lớp phân loại; theo dõi loss và F1/Recall trên val; early stopping; lưu checkpoint sau mỗi epoch. | Checkpoint tốt nhất, nhật ký thí nghiệm. | Chạy trên Kaggle/Colab. Cấu hình khởi điểm thường dùng (cần chỉnh): learning rate khoảng 2e-5, batch 8–16 kèm tích lũy gradient, 3–5 epoch, fp16, warmup. Cố định seed. |
| 10. Chọn ngưỡng | Trên tập val, chọn ngưỡng phân loại ưu tiên Recall (ví dụ đặt mức Recall tối thiểu rồi tối đa hóa Precision). | Ngưỡng cho từng ngôn ngữ. | Không chọn ngưỡng trên tập test. |
| 11. Đánh giá | Trên tập test tính Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix; báo cáo riêng từng ngôn ngữ và, nếu có, từng CWE. | Bảng và biểu đồ kết quả. | Với dữ liệu mất cân bằng, PR-AUC phản ánh tốt hơn Accuracy. Chỉ chạy tập test sau khi đã chốt cấu hình. |
| 12. Phân tích lỗi và XAI | Xem mẫu báo nhầm và bỏ sót; viết hàm xác định dòng đáng ngờ (attention hoặc SHAP/LIME). | Nhận xét lỗi, hàm `explain()`. | Giải thích chỉ là gợi ý, không phải bằng chứng. |
| 13. Ensemble | Kết hợp điểm mô hình và kết quả Semgrep (ví dụ cả hai đồng ý thì rủi ro cao); so sánh với từng thành phần. | Bảng so sánh có dòng ensemble. | Tối ưu quy tắc kết hợp trên val, không trên test. |
| 14. Đóng gói | Lưu checkpoint và tokenizer; viết `predict(code, language)`; đo độ trễ trên CPU; nếu chậm thì lượng tử hóa hoặc xuất ONNX; viết model card (dữ liệu, chỉ số, hạn chế). | Mô-đun dùng được trong AI Service. | Nạp mô hình một lần khi dịch vụ khởi động. |

### B3. Các thí nghiệm cần chạy

| Mã | Thí nghiệm | Mục đích |
|---|---|---|
| E1 | Semgrep, Bandit, ESLint | Baseline quét luật |
| E2 | TF-IDF + Random Forest | Baseline học máy cổ điển |
| E3 | UniXcoder, mô hình riêng từng ngôn ngữ | Kết quả chính |
| E4 | UniXcoder, một mô hình chung cho 3 ngôn ngữ | Xem transfer learning có giúp không |
| E5 | CodeBERT | Mô hình dự phòng, so sánh mô hình nền |
| E6 | Ensemble mô hình + Semgrep | Xem kết hợp có tốt hơn từng phần |
| E7 | LLM zero-shot trên mẫu con tập test | Trả lời câu hỏi “khác gì dán code vào ChatGPT”; ghi rõ là mẫu con |
| E8 | Thay đổi nhỏ: cách xử lý hàm dài, trọng số lớp, giữ/bỏ comment | Biết yếu tố nào ảnh hưởng nhiều |

### B4. Gắn với kế hoạch 4 tuần

| Tuần | Các bước của quy trình mô hình |
|---|---|
| 1 | Bước 1–7: dữ liệu, làm sạch, khử trùng lặp, chia split, baseline; viết và thử pipeline huấn luyện |
| 2 | Bước 8–11: tokenize, fine-tune, chọn ngưỡng, đánh giá lần đầu (E3, E4, E5) |
| 3 | Bước 12–14: phân tích lỗi, XAI, ensemble, đóng gói; chạy E6, E7 |
| 4 | Chạy đánh giá cuối (E8 nếu kịp), điền bảng số liệu và viết phần mô hình trong báo cáo |

### B5. Danh sách kiểm tra tránh sai lầm

- Đã khử trùng lặp **trước** khi chia split chưa?
- Cặp hàm trước/sau khi sửa có nằm cùng một split không?
- Split theo dự án hoặc thời gian, không phải ngẫu nhiên?
- Ngưỡng và quy tắc ensemble chọn trên val, không phải test?
- Có báo cáo riêng từng ngôn ngữ, không chỉ một con số trung bình?
- Có baseline và có nêu rõ tỉ lệ hàm bị cắt ở 512 token?
- Có ghi seed, cấu hình và phiên bản dữ liệu để chạy lại được?
- Báo cáo có nêu trung thực hạn chế: nhãn xấp xỉ, nhiễu, ngôn ngữ ít dữ liệu?
