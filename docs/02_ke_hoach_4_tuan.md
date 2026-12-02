# Kế hoạch 4 tuần: Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu

*KẾ HOẠCH ĐẦY ĐỦ  |  Phiên bản 3.0  |  02/12/2026  |  Thay thế các bản kế hoạch trước*

Thứ tự ưu tiên: **làm xong mô hình AI trước**, đồng thời dựng khung plugin và AI Service bằng dữ liệu giả để tuần 3 chỉ cần nối lại. Ngày tháng tính từ 02/12/2026 và cần chỉnh theo hạn nộp thực tế của khóa.

## 1. Những điều đã chốt và còn mở

| Hạng mục | Quyết định |
|---|---|
| Sản phẩm | Plugin VS Code quét cả project theo từng hàm; lệnh theo yêu cầu cho từng hàm. Bỏ web app và Spring Boot. |
| Ngôn ngữ được phân tích | Python, Java, JavaScript/TypeScript. Mức hỗ trợ cuối cùng chốt theo số mẫu dữ liệu đếm được ở tuần 1. |
| Dữ liệu và mô hình | CVEfixes là nguồn chính; fine-tune UniXcoder (dự phòng CodeBERT), phân loại “hàm có lỗi / an toàn”, chạy local trên CPU. |
| Công cụ kết hợp | tree-sitter (tách hàm), Semgrep (quét luật), ensemble mô hình + Semgrep. |
| LLM (qua API) | Giải thích lỗi, sinh unit test, gợi ý tối ưu; chỉ gọi khi dev bấm lệnh; khóa API đặt ở AI Service. |
| Hạ tầng | AI Service FastAPI chạy bằng Docker trên máy demo; huấn luyện trên Kaggle/Colab. |
| Còn mở | (1) Nhà cung cấp LLM và hạn mức; (2) máy demo; (3) `rules.md` bắt buộc hay tùy chọn; (4) hạn nộp thực tế. Chốt trước cuối tuần 2. |

## 2. Tổng quan 4 tuần và các cổng kiểm tra

| Tuần | Trọng tâm | Đầu ra cuối tuần | Cổng kiểm tra |
|---|---|---|---|
| 1<br>02–08/12 | Dữ liệu 3 ngôn ngữ, baseline, pipeline huấn luyện; khung plugin, tách hàm, AI Service giả | Bộ train/val/test, bảng baseline, pipeline chạy thông, plugin hello world gọi AI Service giả | Đếm được số mẫu từng ngôn ngữ, chốt ngôn ngữ đầy đủ hay thử nghiệm |
| 2<br>09–15/12 | Fine-tune và so sánh mô hình; `/scan` thật (tách hàm + Semgrep); plugin quét nhiều file; LLM và sandbox bản đầu | Bảng kết quả E1–E5; `predict()`; `/scan` chưa có mô hình; OpenAPI v1.0 | Mô hình tốt hơn baseline ở Recall hoặc F1 cho ngôn ngữ chính |
| 3<br>16–22/12 | Nối mô hình vào `/scan`, ensemble, XAI; luồng theo yêu cầu (giải thích, test, hiệu năng); plugin hoàn chỉnh; Docker | Hệ thống chạy từ plugin đến AI Service với dữ liệu thật | Quét một project Python mẫu và sinh test cho một hàm, từ đầu đến cuối |
| 4<br>23–29/12 | Tích hợp 3 ngôn ngữ, quét dự án thật, đánh giá cuối, bản cài `.vsix`, báo cáo, demo | Sản phẩm, báo cáo, slide, video dự phòng | Đóng băng tính năng từ 25/12; cài chạy được trên máy sạch |

## 3. Phân vai cố định

| Người | Mảng phụ trách | Việc xuyên suốt 4 tuần |
|---|---|---|
| Người 1 | Dữ liệu Python và Plugin VS Code | Dữ liệu Python → fine-tune Python → plugin nhiều file → plugin hoàn chỉnh → đóng gói `.vsix` |
| Người 2 | Dữ liệu Java, tree-sitter và `/scan` | Dữ liệu Java → fine-tune Java → `/scan` thật → ensemble và phân tích lỗi → đánh giá cuối |
| Người 3 | Dữ liệu JS/TS, API, LLM, unit test và hiệu năng | Dữ liệu JS/TS → fine-tune JS/TS → prompt và sandbox → luồng theo yêu cầu → kiểm thử hệ thống |
| Người 4 | Pipeline mô hình và đóng gói | CVEfixes và pipeline → mô hình chung, `predict()` → XAI, tối ưu CPU, E7, Docker → máy demo và slide |

Khối lượng mỗi người khoảng 30–35 giờ/tuần. Mỗi người giảng lại 10–15 phút một chủ đề mỗi tuần để cả nhóm cùng hiểu toàn chuỗi. Họp 15 phút mỗi ngày và 1 giờ cuối tuần.

## TUẦN 1 (02–08/12): DỮ LIỆU, PIPELINE, KHUNG PLUGIN

**Mục tiêu:** dữ liệu sạch 3 ngôn ngữ, baseline, pipeline huấn luyện chạy thông, cùng khung plugin, bộ tách hàm và AI Service giả. Lược đồ dữ liệu chung: `id`, `language`, `code`, `label`, `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split`.

| Người | Nhiệm vụ | Cần đọc / học | Output |
|---|---|---|---|
| 1 | Lọc hàm Python từ CVEfixes rút gọn, bổ sung dữ liệu (SecurityEval, PySecDB), chuẩn hóa, khử trùng lặp, chia split, thống kê, baseline Bandit + Semgrep. Plugin hello world (Ngày 5–6): lệnh “Scan”, gạch chân dòng cố định bằng Diagnostics, gọi `/health`. | Bài báo CVEfixes; OWASP Top 10, CWE Top 25; Bandit, Semgrep; pandas; VS Code “Your First Extension”, Diagnostics, TypeScript cơ bản | Bộ dữ liệu Python, báo cáo dữ liệu, baseline; plugin hello world |
| 2 | Như trên cho Java (Vul4J, OWASP Benchmark để tham khảo; baseline Semgrep, SpotBugs nếu cài được). tree-sitter (Ngày 4–6): `extract_functions(source, language)` cho 3 ngôn ngữ, trả tên, dòng, nội dung, mã băm. | CVEfixes; OWASP/CWE; Semgrep; lỗi Spring Boot; tài liệu py-tree-sitter, khái niệm AST | Bộ dữ liệu Java, baseline; module tách hàm có kiểm thử |
| 3 | Như trên cho JS/TS (thống kê % hàm vượt 512 token; baseline Semgrep, ESLint security). AI Service giả (Ngày 5–6): FastAPI `/health`, `/scan`, `/scan/{id}` trả phát hiện giả; OpenAPI nháp v0.1. | CVEfixes; OWASP/CWE; lỗi JS (XSS, prototype pollution); Hugging Face tokenizer; FastAPI, Pydantic | Bộ dữ liệu JS/TS, thống kê token, baseline; AI Service giả, OpenAPI v0.1 |
| 4 | Việc gấp nhất: tải CVEfixes, nhập DB, xuất file rút gọn (hạn hết Ngày 2). So sánh CodeBERT, UniXcoder, CodeT5+, chọn mô hình chính và dự phòng. Viết `train.py`, `evaluate.py`, script TF-IDF + Random Forest. Dựng repo `data/ ml/ ai-service/ plugin/ docs/`. | Hugging Face course ch.1–3; bài báo CodeBERT, UniXcoder; scikit-learn; xử lý mất cân bằng lớp | File CVEfixes rút gọn, ghi chú chọn mô hình, pipeline chạy được, repo |

| Ngày | Việc chính |
|---|---|
| 1 | Họp cả nhóm 2–3 giờ: đọc tài liệu, chốt lược đồ dữ liệu, tạo repo, tài khoản Kaggle, nhận danh sách đọc. |
| 2 | Đọc CVEfixes, tải dữ liệu bổ sung, cài công cụ quét. Người 4 giao file rút gọn trước hết ngày. |
| 3–4 | Lọc hàm, gán nhãn, làm sạch, khử trùng lặp, chia split. Người 4 chốt mô hình và viết `train.py`. Tối: giảng nhãn/leakage (Người 1), tokenization (Người 3), Transformer (Người 4). |
| 5 | Thống kê, báo cáo dữ liệu, baseline quét luật. Người 4 viết `evaluate.py`. Bắt đầu plugin, AI Service giả. Tối: giảng phân tích tĩnh và tree-sitter (Người 2). |
| 6 | TF-IDF baseline; fine-tune thử 1 epoch trên mẫu con dữ liệu của mình. Hoàn thiện plugin, OpenAPI, tree-sitter. |
| 7 | Họp cả nhóm: nối plugin với AI Service giả, ghép kết quả, chạy pipeline trên dữ liệu gộp, chốt quyết định tuần 2. |

**Ghép cuối tuần:** bộ dữ liệu thống nhất 3 ngôn ngữ, bảng thống kê và baseline, pipeline chạy thông, và một vòng khép kín nhỏ (bấm Scan trong VS Code, plugin gọi AI Service giả, dòng cố định bị gạch chân). Đường găng: file CVEfixes rút gọn của Người 4.

## TUẦN 2 (09–15/12): FINE-TUNE VÀ DỰNG LUỒNG QUÉT

**Mục tiêu:** có mô hình tốt hơn baseline, và `/scan` thật (tách hàm + Semgrep) chạy cùng plugin quét nhiều file, để tuần 3 chỉ phải gắn mô hình vào. Huấn luyện chạy nền trên Kaggle nên thời gian chờ GPU dùng để làm phần hệ thống.

| Người | Nhiệm vụ | Cần đọc / học | Output |
|---|---|---|---|
| 1 | Mô hình: fine-tune UniXcoder cho Python trên Kaggle; chỉnh learning rate, epoch, trọng số lớp, ngưỡng (ưu tiên Recall); ghi nhật ký thí nghiệm. Plugin: duyệt workspace (bỏ `node_modules`, `venv`, `target`, `.git`), gửi lô file tới `/scan`, nhận kết quả, hiển thị Diagnostics ở nhiều file. Soạn bộ code demo Python. | Hugging Face Trainer và hướng dẫn fine-tune phân loại văn bản; cách dùng GPU Kaggle; VS Code `workspace.findFiles`, `DiagnosticCollection` nhiều URI | Checkpoint và bảng kết quả Python; plugin quét được nhiều file với dữ liệu từ AI Service |
| 2 | Mô hình: fine-tune cho Java; thử CodeBERT nếu UniXcoder kém. `/scan` thật: thay phần giả bằng tree-sitter tách hàm và Semgrep thật; chạy job nền, trả `scan_id`, cache theo mã băm hàm. | Semgrep CLI và đầu ra JSON; FastAPI BackgroundTasks; hash và cache | Checkpoint và bảng kết quả Java; `/scan` trả phát hiện Semgrep thật theo cấu trúc API |
| 3 | Mô hình: fine-tune cho JS/TS; thử cắt cửa sổ cho hàm dài. LLM và sandbox: chốt nhà cung cấp, viết prompt bản đầu (phân tích ngữ cảnh ra JSON, sinh test), dựng Docker sandbox chạy pytest. Chốt OpenAPI v1.0 cùng Người 4. | Tài liệu API của LLM đã chọn, prompt có đầu ra JSON; Docker cơ bản; giới hạn tài nguyên khi chạy tiến trình | Checkpoint và bảng kết quả JS/TS; prompt v0.1, sandbox Python chạy được; OpenAPI v1.0 |
| 4 | Mô hình chung cho 3 ngôn ngữ (E4) so với mô hình riêng; thử CodeBERT (E5) trên một ngôn ngữ; viết `predict(code, language)` bọc checkpoint; tổng hợp bảng kết quả E1–E5 theo ngôn ngữ. | Đánh giá mô hình (PR-AUC, ROC-AUC); transfer learning; chọn ngưỡng trên tập val | Mô hình chung, `predict()`, bảng so sánh tổng hợp |

| Ngày | Việc chính |
|---|---|
| 09/12 | Họp ngắn nhận dữ liệu và chốt cấu hình thí nghiệm; mỗi người chạy fine-tune lần đầu trên mẫu con để kiểm tra pipeline. |
| 10–11/12 | Chạy fine-tune chính; trong lúc chờ GPU làm phần hệ thống (plugin nhiều file, `/scan` thật, prompt và sandbox). |
| 12/12 | Điều chỉnh siêu tham số, trọng số lớp, ngưỡng trên tập val. |
| 13/12 | Chốt cấu hình, chạy tập test một lần; Người 4 tổng hợp bảng E1–E5. |
| 14/12 | Họp 1 giờ: mỗi người trình bày kết quả 10 phút; quyết định mục “Ghép cuối tuần”; chốt OpenAPI v1.0. |
| 15/12 | Đệm: sửa lỗi, viết nhật ký thí nghiệm, chuẩn bị tuần 3. |

**Cuối tuần quyết định:** (1) mô hình chính cho từng ngôn ngữ; (2) ngôn ngữ nào đầy đủ, ngôn ngữ nào thử nghiệm; (3) mô hình riêng hay chung; (4) OpenAPI v1.0 đóng băng, chỉ thêm không đổi. **Nếu fine-tune không vượt baseline:** thử mô hình dự phòng, chỉnh ngưỡng và trọng số lớp; nếu vẫn kém thì chuyển trọng tâm sang ensemble với Semgrep và trình bày trung thực.

## TUẦN 3 (16–22/12): TÍCH HỢP VÀ HOÀN THIỆN HỆ THỐNG

**Mục tiêu:** gắn mô hình thật vào luồng quét, hoàn thiện luồng theo yêu cầu với LLM, và có plugin chạy được từ đầu đến cuối. Ưu tiên **Python chạy trọn vẹn trước**, Java và JS/TS nối sau.

| Người | Nhiệm vụ | Cần đọc / học | Output |
|---|---|---|---|
| 1 | Plugin hoàn chỉnh: Tree View theo file/mức rủi ro, thanh tiến trình, nút Hủy; lệnh chuột phải và Quick Fix (Giải thích, Sinh test, Gợi ý tối ưu); màn hình cho dev xác nhận JSON ngữ cảnh; thông báo lỗi dễ hiểu. | VS Code TreeView API, `withProgress` và CancellationToken, CodeActionProvider, QuickPick/WebView | Plugin dùng được trọn vẹn với AI Service thật |
| 2 | `/scan` hoàn chỉnh: nối `predict()`, ensemble mô hình + Semgrep, gắn CWE, xếp hạng; tiến trình theo polling hoặc SSE; có thể lọc hàm có tín hiệu nguy hiểm; hủy job. Phân tích lỗi báo nhầm và bỏ sót. | FastAPI streaming (SSE) hoặc polling; logic ensemble; phân tích lỗi mô hình | `/scan` đầy đủ; bảng so sánh có dòng ensemble (E6); nhận xét lỗi |
| 3 | Luồng theo yêu cầu: `/explain`, `/tests`, `/performance`; gói ngữ cảnh bằng tree-sitter (class, chữ ký hàm được gọi, test sẵn có, `rules.md`); hai lần gọi LLM; chạy test trong sandbox, cho LLM sửa 1–2 lần; lọc chuỗi giống bí mật; cache theo mã băm; hiệu năng cơ bản bằng `timeit` và LLM. | pytest, `unittest.mock`; tùy chọn Docker `--network none`, giới hạn RAM/CPU; prompt injection; nhận diện bí mật bằng regex | Ba endpoint chạy được; sandbox an toàn; kết quả có giả định và pass/fail |
| 4 | XAI: hàm trả về dòng đáng ngờ (attention hoặc SHAP/LIME). Tối ưu CPU: đo độ trễ, lượng tử hóa hoặc ONNX nếu chậm. E7: LLM zero-shot trên mẫu con tập test. Đóng gói: docker-compose cho AI Service, `/health`, chuẩn bị máy demo. | SHAP/LIME hoặc trích attention; ONNX Runtime hoặc lượng tử hóa động của PyTorch; docker-compose | `explain_lines()`; độ trễ đo được; dòng E7; Docker chạy được trên máy demo |

| Ngày | Việc chính |
|---|---|
| 16–17/12 | Gắn mô hình vào `/scan` (Người 2, 4); plugin hiển thị kết quả thật (Người 1); hoàn thiện prompt và sandbox (Người 3). |
| 18/12 | Điểm kiểm tra giữa tuần: quét một project Python mẫu từ plugin, kết quả hiện đúng dòng. Nếu chưa được, dồn mọi người vào chỗ nghẽn. |
| 19–21/12 | Ghép luồng theo yêu cầu vào plugin; thêm Java và JS/TS vào luồng quét; XAI và đo độ trễ; chạy E6, E7. |
| 22/12 | Họp tích hợp cả ngày: chạy thử toàn bộ kịch bản, ghi danh sách lỗi cho tuần 4; chốt API, đóng băng hợp đồng. |

**Cuối tuần phải có:** quét được một project Python từ plugin; sinh test cho một hàm kèm giả định và kết quả chạy; AI Service chạy bằng docker-compose. **Nếu trễ:** giữ Python trọn vẹn, Java/JS chỉ demo qua kết quả quét; bỏ module hiệu năng hoặc chỉ giữ mức đo thời gian.

## TUẦN 4 (23–29/12): HOÀN THIỆN, ĐÁNH GIÁ CUỐI, BÁO CÁO, DEMO

**Mục tiêu:** plugin cài và chạy ổn định trên máy khác (`.vsix` + Docker), có số liệu cuối, báo cáo, slide, video dự phòng; **đóng băng tính năng từ 25/12**.

| Ngày | Việc chính | Đầu ra |
|---|---|---|
| 23/12 | Nối nốt ngôn ngữ còn lại. Quét dự án thật (gợi ý WebGoat cho Java, Juice Shop cho JS/TS, một dự án Python cố tình có lỗi mà nhóm tìm và kiểm tra giấy phép). Đo thời gian quét, số cảnh báo, độ trễ. | Bảng thời gian và số cảnh báo |
| 24/12 | Kiểm tra thủ công khoảng 20 cảnh báo cao nhất mỗi dự án để ước lượng độ chính xác thực tế. Chạy đánh giá cuối. Đóng gói `.vsix` và Docker; thử cài trên máy sạch. | Bảng số liệu cuối, `.vsix`, docker-compose |
| 25/12 | Đóng băng tính năng, chỉ sửa lỗi nghiêm trọng. Bắt đầu báo cáo, slide, kịch bản demo. | Khung báo cáo, kịch bản |
| 26–27/12 | Viết báo cáo; tập demo trên máy demo; quay video dự phòng; lưu sẵn kết quả quét và kết quả LLM mẫu để demo không phụ thuộc mạng. | Bản nháp báo cáo, video, dữ liệu demo |
| 28/12 | Chốt báo cáo và slide; đọc chéo; chuẩn bị câu hỏi dự kiến của hội đồng. | Bản cuối |
| 29/12 | Nộp; dành thời gian dự phòng cho sự cố. | Bộ nộp hoàn chỉnh |

| Người | Việc kỹ thuật | Phần báo cáo |
|---|---|---|
| 1 | Hoàn thiện plugin (hướng dẫn cài, thông báo lỗi, tinh chỉnh giao diện), đóng gói `.vsix`, README, kịch bản demo. | Giới thiệu, yêu cầu, thiết kế plugin, hướng dẫn dùng |
| 2 | Đánh giá cuối: bảng và biểu đồ E1–E8, thí nghiệm quét dự án thật và kiểm tra thủ công cảnh báo, model card. | Dữ liệu, mô hình, đánh giá, so sánh baseline và LLM zero-shot |
| 3 | Kiểm thử hệ thống (hết hạn mức LLM, file lỗi cú pháp, project lớn, hủy giữa chừng), đo độ trễ, thí nghiệm có/không ngữ cảnh nếu chưa làm. | Module LLM, sandbox, an toàn và đạo đức AI, hạn chế |
| 4 | Đóng gói và triển khai AI Service, chuẩn bị và kiểm tra máy demo trên máy sạch, slide, điều phối sửa lỗi. | Kiến trúc, triển khai, hướng phát triển |

**Kịch bản demo (5–7 phút):** (1) mở dự án mẫu có lỗi, bấm Scan; (2) Semgrep hiện trước, mô hình hiện sau, mở Tree View; (3) bấm một cảnh báo, xem dòng bị gạch chân và giải thích; (4) chuột phải một hàm, sinh test, xem giả định và kết quả chạy; (5) slide bảng đánh giá (baseline, fine-tune, ensemble, LLM zero-shot) và hạn chế. Mỗi bước đều có dự phòng: kết quả lưu sẵn hoặc video.

**Bàn giao:** mã nguồn trên Git; `.vsix`, docker-compose, README; mô hình kèm tokenizer và model card; báo cáo, slide, video, bảng số liệu; danh sách hạn chế và hướng phát triển.

**Nếu thiếu thời gian, cắt theo thứ tự:** thí nghiệm E8; thí nghiệm có/không ngữ cảnh; kiểm chứng chạy test cho Java và JS/TS (giữ Python); Tree View (giữ gạch chân và Problems panel); module hiệu năng. **Không cắt:** mô hình bảo mật, bảng đánh giá so với baseline, bản cài chạy được, video dự phòng.

### Rủi ro chính và cách xử lý

| Rủi ro | Thời điểm | Xử lý |
|---|---|---|
| CVEfixes nặng hoặc nhập chậm | Tuần 1 | Xử lý trên Kaggle; 3 người còn lại làm dữ liệu bổ sung và cài công cụ trong lúc chờ |
| Một ngôn ngữ ít mẫu có lỗi | Tuần 1 | Đánh dấu “thử nghiệm”, dồn sức cho ngôn ngữ nhiều dữ liệu |
| Fine-tune không vượt baseline | Tuần 2 | Mô hình dự phòng, chỉnh ngưỡng và trọng số lớp; nhấn mạnh ensemble và báo cáo trung thực |
| Học plugin lâu hơn dự kiến | Tuần 1–3 | Làm hello world từ tuần 1; nhờ AI sinh phần khung; báo ngay nếu nghẽn quá 2 ngày |
| Hết hạn mức hoặc lỗi LLM | Tuần 3–4 | Cache; chỉ gọi khi bấm lệnh; luồng quét không phụ thuộc LLM; dùng kết quả lưu sẵn khi demo |
| Quét dự án lớn quá chậm | Tuần 3–4 | Chạy nền và trả dần; quét tăng dần; đặt giới hạn số hàm; lọc hàm có tín hiệu nguy hiểm (ghi rõ trong báo cáo) |
| Máy yếu không chạy nổi Docker và mô hình | Tuần 3–4 | Chốt máy demo mạnh nhất từ đầu tuần 3, các máy khác kết nối qua mạng nội bộ |
| Báo nhầm nhiều | Tuần 3–4 | Hiển thị top-N rủi ro cao, ưu tiên cảnh báo mà cả mô hình và Semgrep đồng ý, báo cáo Precision đo được |
