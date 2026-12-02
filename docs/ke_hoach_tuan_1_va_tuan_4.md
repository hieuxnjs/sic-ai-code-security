# Kế hoạch tuần 1 và tuần 4 (sản phẩm là plugin VS Code)

> **Bản cũ, đã được thay thế bởi `02_ke_hoach_4_tuan.md`.** Giữ lại để tham khảo chi tiết đọc/học tuần 1 và lịch tuần 4.

*KẾ HOẠCH ĐIỀU CHỈNH THEO HƯỚNG PLUGIN VS CODE  |  Phiên bản 2.0  |  02/12/2026*

> **Bối cảnh**
>
> Sản phẩm cuối là **plugin VS Code quét cả project** (tách hàm bằng tree-sitter, Semgrep và mô hình fine-tune chạy local), cộng lệnh theo yêu cầu dùng LLM cho từng hàm. Bỏ web app và Spring Boot. AI Service (FastAPI) chạy bằng Docker trên máy demo.
>
> Tài liệu này **thay thế** file Phan_cong_Tuan_1.docx và phần tuần 4 trong Ke_hoach_4_tuan.docx. Tuần 2–3 chưa viết lại ở đây.

## TUẦN 1 (02/12 – 08/12): DỮ LIỆU, PIPELINE VÀ KHUNG PLUGIN

### 1. Mục tiêu và điều thay đổi

Mục tiêu giữ nguyên: **dữ liệu sạch 3 ngôn ngữ, bảng baseline, pipeline fine-tune chạy thông**. Điểm mới: tuần 1 còn dựng sẵn **khung plugin, bộ tách hàm và AI Service giả**, để cuối tuần đã có một vòng khép kín nhỏ (plugin gọi AI Service và gạch chân dòng) trước khi mô hình thật xong.

| Việc mới so với bản cũ | Người làm | Vì sao đưa vào tuần 1 |
|---|---|---|
| Khung plugin: lệnh, gạch chân dòng, gọi `/health` | Người 1 | Học TypeScript và API của VS Code là rủi ro lớn nhất; làm sớm để phát hiện khó khăn ngay |
| Bộ tách hàm bằng tree-sitter cho 3 ngôn ngữ | Người 2 | Dùng chung cho dữ liệu, quét project và dựng ngữ cảnh sinh test |
| AI Service giả (FastAPI) và bản nháp hợp đồng API | Người 3 | Để plugin và mô hình phát triển song song, không chờ nhau |

**Lược đồ dữ liệu chung** (chốt Ngày 1): `id`, `language`, `code`, `label` (1 = có lỗi, 0 = an toàn), `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split`. Mỗi người khoảng 30–35 giờ trong tuần, chỉnh theo lịch thực tế.

### 2. Nhiệm vụ từng người

|   | Nhiệm vụ chính | Cần đọc / học | Output |
|---|---|---|---|
| Người 1<br>Dữ liệu Python + khung plugin | Dữ liệu: lọc hàm Python từ CVEfixes rút gọn; tìm dữ liệu bổ sung (SecurityEval, PySecDB); chuẩn hóa, khử trùng lặp, chia split; thống kê; baseline Bandit + Semgrep.<br>Plugin (Ngày 5–6, khoảng 1,5 ngày): tạo extension theo hướng dẫn chính thức, một lệnh “Scan”, gạch chân một dòng cố định bằng Diagnostics, gọi `GET /health` của AI Service giả và hiện kết quả trên thanh trạng thái. | Bài báo CVEfixes; OWASP Top 10, CWE Top 25; Bandit, Semgrep; pandas. VS Code: “Your First Extension”, Diagnostics (`createDiagnosticCollection`), TypeScript cơ bản. | Bộ train/val/test Python, báo cáo dữ liệu, baseline Python. Plugin “hello world” chạy được, có demo 10 phút. |
| Người 2<br>Dữ liệu Java + tree-sitter | Dữ liệu: lọc hàm Java; tìm Vul4J, OWASP Benchmark (tham khảo); chuẩn hóa, khử trùng lặp, chia split; thống kê; baseline Semgrep (+ SpotBugs/FindSecBugs nếu cài được).<br>tree-sitter (Ngày 4–6): viết module `extract_functions(source, language)` trả về tên hàm, dòng bắt đầu/kết thúc, nội dung, mã băm, cho Python, Java, JS/TS; kiểm thử trên vài file thật; dùng để đối chiếu hàm trong dataset. | Bài báo CVEfixes; OWASP/CWE; Semgrep (luật, đọc JSON); lỗi hay gặp ở Spring Boot. tree-sitter: tài liệu `py-tree-sitter`, khái niệm cây cú pháp (AST). | Bộ train/val/test Java, báo cáo dữ liệu, baseline Java. Module tách hàm có kiểm thử. |
| Người 3<br>Dữ liệu JS/TS + AI Service giả | Dữ liệu: lọc hàm JS/TS (kiểm tra `.ts/.tsx`); tìm nguồn bổ sung cho Node.js; chuẩn hóa, khử trùng lặp, chia split; thống kê % hàm vượt 512 token; baseline Semgrep + ESLint security.<br>AI Service giả (Ngày 5–6): FastAPI với `/health`, `/scan`, `/scan/{id}` trả phát hiện giả; viết bản nháp hợp đồng API (OpenAPI) theo mẫu trong tài liệu quy trình. | Bài báo CVEfixes; OWASP/CWE; lỗi JS (XSS, prototype pollution); Hugging Face course (tokenizer); ESLint security. FastAPI tutorial, Pydantic. | Bộ train/val/test JS/TS, báo cáo dữ liệu (kèm thống kê token), baseline JS/TS. AI Service giả và OpenAPI nháp v0.1. |
| Người 4<br>Pipeline mô hình | Việc gấp nhất: tải CVEfixes, nhập DB, xuất file rút gọn (hạn hết Ngày 2). So sánh CodeBERT, UniXcoder, CodeT5+ và chọn mô hình chính + dự phòng. Viết `train.py`, `evaluate.py`, script TF-IDF + Random Forest. Dựng repo, cấu trúc thư mục, quy ước Git. | Hugging Face course chương 1–3; bài báo CodeBERT và UniXcoder (phần ý tưởng); scikit-learn (TF-IDF, Random Forest, ROC-AUC); xử lý mất cân bằng lớp. | File CVEfixes rút gọn, ghi chú chọn mô hình, `train.py`, `evaluate.py`, script TF-IDF chạy được; repo có cấu trúc `data/ ml/ ai-service/ plugin/ docs/`. |

**Chủ đề giảng lại (15 phút/người):** Người 1 – nhãn dữ liệu và data leakage (Ngày 3), kèm demo plugin (Ngày 6). Người 3 – tokenization và giới hạn 512 token (Ngày 4). Người 4 – Transformer và fine-tuning (Ngày 4). Người 2 – phân tích tĩnh so với AI và tree-sitter (Ngày 5).

### 3. Lịch theo ngày

| Ngày | Người 1 | Người 2 | Người 3 | Người 4 |
|---|---|---|---|---|
| 1 | Họp cả nhóm 2–3 giờ: đọc tài liệu tổng quan và quy trình, chốt lược đồ, tạo repo, tài khoản Kaggle, nhận danh sách đọc |   |   |   |
| 2 | Đọc CVEfixes; tải dữ liệu bổ sung Python; cài Bandit, Semgrep | Như Người 1 (Java); cài Semgrep | Như Người 1 (JS/TS); cài Semgrep, ESLint | Tải và nhập CVEfixes, xuất file rút gọn, giao trước hết ngày |
| 3 | Lọc hàm, gán nhãn, làm sạch. Tối: giảng nhãn/leakage | Lọc hàm, gán nhãn, làm sạch | Lọc hàm, gán nhãn, làm sạch | So sánh mô hình, chốt mô hình; viết script TF-IDF |
| 4 | Khử trùng lặp, chia split | Khử trùng lặp, chia split; bắt đầu tree-sitter | Khử trùng lặp, chia split. Tối: giảng tokenization | Viết `train.py`, chạy thử mẫu nhỏ. Tối: giảng Transformer |
| 5 | Thống kê, báo cáo dữ liệu, baseline. Bắt đầu khung plugin | Thống kê, baseline; hoàn thiện tree-sitter. Tối: giảng phân tích tĩnh | Thống kê token, baseline; bắt đầu AI Service giả | Viết `evaluate.py`, hoàn thiện pipeline |
| 6 | Hoàn thiện plugin hello world; TF-IDF baseline và fine-tune thử 1 epoch trên mẫu con | Kiểm thử tree-sitter; TF-IDF và fine-tune thử 1 epoch trên mẫu con | Hoàn thiện OpenAPI nháp; TF-IDF và fine-tune thử 1 epoch trên mẫu con | Hỗ trợ 3 người, sửa lỗi pipeline |
| 7 | Họp cả nhóm: nối plugin với AI Service giả, ghép kết quả, chạy pipeline trên dữ liệu gộp, chốt tuần 2 |   |   |   |

### 4. Output và tác động đến tiến trình

| Output | Tác động |
|---|---|
| File CVEfixes rút gọn (Người 4, hết Ngày 2) | Đường găng của tuần. Nếu trễ, 3 người kia làm trước việc bổ sung dữ liệu và cài công cụ. |
| Bộ train/val/test từng ngôn ngữ | Đầu vào của fine-tune tuần 2. Split sai (rò rỉ) làm sai mọi kết quả sau. |
| Báo cáo dữ liệu từng ngôn ngữ | Quyết định ngôn ngữ nào hỗ trợ đầy đủ, ngôn ngữ nào thử nghiệm. |
| Bảng baseline | Mốc để chứng minh mô hình fine-tune tốt hơn. |
| Module tách hàm tree-sitter | Dùng cho quét project (tuần 3) và dựng ngữ cảnh sinh test. |
| Khung plugin + AI Service giả + OpenAPI v0.1 | Người 1 và Người 3 phát triển song song ở tuần 2–3 mà không chờ mô hình; hợp đồng API là chỗ bốn người nối vào nhau. |
| `train.py`, `evaluate.py`, mô hình đã chọn | Tuần 2 chỉ cần cắm dữ liệu vào là chạy. |

### 5. Cuối tuần ghép lại được gì

- Bộ dữ liệu thống nhất cho 3 ngôn ngữ, bảng thống kê tổng và bảng baseline từng ngôn ngữ.
- Pipeline fine-tune đã chạy thông cả 3 ngôn ngữ trên mẫu con.
- **Một vòng khép kín nhỏ (demo cuối Ngày 7):** bấm “Scan” trong VS Code → plugin gọi AI Service giả → dòng cố định bị gạch chân và hiện thông báo.
- Quyết định tuần 2: mô hình chính và dự phòng, ngôn ngữ nào đầy đủ hay thử nghiệm, huấn luyện mô hình riêng hay chung.
- Cả nhóm cùng hiểu chuỗi: dữ liệu và nhãn → tokenization → Transformer và fine-tuning → tree-sitter và phân tích tĩnh → plugin và API.

### 6. Rủi ro tuần 1

| Rủi ro | Xử lý |
|---|---|
| CVEfixes nặng hoặc nhập chậm | Người 4 báo ngay trong Ngày 2, xử lý trên Kaggle; 3 người kia làm việc bổ sung. |
| Học plugin (TypeScript, API VS Code) lâu hơn dự kiến | Giới hạn tuần 1 ở hello world; nhờ AI sinh phần khung; báo ngay nếu quá 2 ngày. |
| Nhãn “trước khi sửa = có lỗi” chỉ là xấp xỉ | Ghi rõ cách gán nhãn trong báo cáo dữ liệu. |
| Ngôn ngữ quá ít mẫu có lỗi | Báo trong báo cáo Ngày 5, đánh dấu “thử nghiệm”. |
| Ngữ pháp tree-sitter cho TS/TSX khó hơn dự kiến | Bắt đầu với JavaScript, thêm TypeScript sau. |
| Quá tải cho Người 2 và Người 3 khi thêm việc mới | Việc mới chỉ ở Ngày 4–6; nếu trễ, bỏ phần đối chiếu dataset hoặc hợp đồng API chi tiết, giữ bản tối thiểu. |

## TUẦN 4 (23/12 – 29/12): HOÀN THIỆN PLUGIN, ĐÁNH GIÁ, BÁO CÁO, DEMO

### 1. Mục tiêu

- Plugin chạy **ổn định trên máy khác** (cài từ file `.vsix`, AI Service chạy bằng Docker), không chỉ chạy trên máy lập trình viên.
- Có số liệu cuối: đánh giá mô hình trên tập test và thử nghiệm quét trên dự án thật.
- Có báo cáo, slide, video demo dự phòng; **đóng băng tính năng từ 25/12**.

Điều kiện vào tuần 4: cuối tuần 3 đã chạy được luồng quét và luồng theo yêu cầu với ít nhất Python. Nếu chưa, tuần 4 tập trung nối cho xong Python trước rồi mới thêm ngôn ngữ khác.

### 2. Lịch theo ngày

| Ngày | Việc chính | Đầu ra |
|---|---|---|
| 23/12 | Nối nốt ngôn ngữ còn lại vào plugin. Quét thử dự án thật (gợi ý: WebGoat cho Java, Juice Shop cho JS/TS, một dự án Python cố tình có lỗi mà nhóm tìm và kiểm tra giấy phép). Đo thời gian quét, số cảnh báo, độ trễ từng bước. | Bảng thời gian và số cảnh báo theo dự án |
| 24/12 | Kiểm tra thủ công khoảng 20 cảnh báo cao nhất mỗi dự án để ước lượng độ chính xác thực tế. Chạy đánh giá cuối trên tập test (cấu hình đã chốt, không chỉnh nữa). Đóng gói `.vsix` và Docker AI Service; thử cài trên một máy sạch. | Bảng số liệu cuối; file `.vsix`; docker-compose; ghi chú lỗi khi cài |
| 25/12 | Đóng băng tính năng, chỉ sửa lỗi nghiêm trọng. Bắt đầu viết báo cáo và slide; chốt kịch bản demo. | Khung báo cáo, kịch bản demo |
| 26/12 | Viết báo cáo; tập demo lần 1 trên máy demo; ghi danh sách lỗi cần sửa. | Bản nháp báo cáo; danh sách lỗi |
| 27/12 | Sửa lỗi; tập demo lần 2; quay video demo dự phòng; lưu sẵn kết quả quét và kết quả LLM mẫu để demo không phụ thuộc mạng. | Video demo; dữ liệu demo lưu sẵn |
| 28/12 | Chốt báo cáo và slide; cả nhóm đọc chéo; chuẩn bị câu hỏi dự kiến của hội đồng. | Báo cáo và slide bản cuối |
| 29/12 | Nộp sản phẩm; dành thời gian dự phòng xử lý sự cố. | Bộ nộp hoàn chỉnh |

### 3. Nhiệm vụ từng người

| Người | Việc kỹ thuật | Phần báo cáo |
|---|---|---|
| Người 1 | Hoàn thiện plugin: Tree View theo file/mức rủi ro, thanh tiến trình, nút Hủy, thông báo lỗi dễ hiểu (AI Service chưa chạy, ngôn ngữ chưa hỗ trợ); đóng gói `.vsix`; README hướng dẫn cài; kịch bản demo. | Giới thiệu, yêu cầu, thiết kế plugin, hướng dẫn sử dụng |
| Người 2 | Đánh giá cuối: bảng và biểu đồ cho E1–E8; thí nghiệm quét dự án thật và kiểm tra thủ công cảnh báo; model card. | Dữ liệu, mô hình, đánh giá, so sánh với baseline và LLM zero-shot |
| Người 3 | Kiểm thử hệ thống: hết hạn mức LLM, file lỗi cú pháp, project lớn, hủy giữa chừng; đo độ trễ; hoàn thiện module test/hiệu năng; lọc chuỗi bí mật trước khi gửi LLM; thí nghiệm “có ngữ cảnh và không ngữ cảnh” nếu chưa làm. | Module LLM, sandbox, an toàn và đạo đức AI, hạn chế |
| Người 4 | Tích hợp và đóng gói AI Service bằng Docker; chuẩn bị máy demo (cài sẵn VS Code, Docker, mô hình) và kiểm tra trên máy sạch; làm slide; điều phối sửa lỗi. | Kiến trúc, triển khai, hướng phát triển |

### 4. Kịch bản demo (5–7 phút)

| Bước | Nội dung | Dự phòng nếu lỗi |
|---|---|---|
| 1 | Mở dự án mẫu có lỗi trong VS Code, bấm “Scan Workspace”. | Dùng kết quả quét lưu sẵn |
| 2 | Cho thấy kết quả Semgrep hiện trước, kết quả mô hình hiện sau; mở Tree View theo mức rủi ro. | Video demo |
| 3 | Bấm vào một cảnh báo: dòng nghi ngờ bị gạch chân, xem giải thích và gợi ý sửa. | Kết quả LLM lưu sẵn |
| 4 | Chuột phải vào một hàm → sinh unit test → xem giả định → chạy test và xem pass/fail. | Test sinh sẵn |
| 5 | Một slide bảng đánh giá: baseline, mô hình fine-tune, ensemble, LLM zero-shot; nêu hạn chế. | — |

### 5. Danh sách bàn giao

- Mã nguồn đầy đủ trên Git (plugin, AI Service, huấn luyện, dữ liệu xử lý hoặc script tái tạo).
- File `.vsix`, docker-compose và README cài đặt; mô hình đã huấn luyện kèm tokenizer và model card.
- Báo cáo, slide, video demo, bảng số liệu và biểu đồ.
- Danh sách hạn chế và hướng phát triển (luồng dữ liệu liên file, IntelliJ, thêm ngôn ngữ).

### 6. Rủi ro và thứ tự cắt giảm

| Rủi ro | Xử lý |
|---|---|
| Plugin cài trên máy khác bị lỗi | Thử trên máy sạch từ 24/12; ghi lại mọi bước cài; giữ video dự phòng. |
| Mạng hoặc hạn mức LLM lỗi lúc demo | Dùng kết quả LLM lưu sẵn; luồng quét không phụ thuộc LLM. |
| Quét dự án lớn quá chậm | Demo trên dự án nhỏ hoặc dùng cache; đặt giới hạn số hàm. |
| Máy demo thiếu RAM khi chạy Docker và mô hình | Chốt máy mạnh nhất từ tuần 3; chạy AI Service trên máy đó và kết nối từ máy khác. |
| Báo nhầm nhiều làm hội đồng nghi ngờ | Trình bày top-N rủi ro cao, báo cáo trung thực Precision đo được và nêu hạn chế. |

**Nếu thiếu thời gian, cắt theo thứ tự:** (1) thí nghiệm E8, (2) thí nghiệm “có/không ngữ cảnh”, (3) chạy kiểm chứng test cho Java và JS/TS (chỉ giữ Python), (4) Tree View (giữ gạch chân và Problems panel), (5) module hiệu năng. **Không cắt:** phần mô hình bảo mật, bảng đánh giá so với baseline, bản cài chạy được và video dự phòng.
