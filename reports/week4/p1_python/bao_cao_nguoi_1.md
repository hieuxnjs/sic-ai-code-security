# Báo cáo cuối: phần của Người 1 (Bằng)

Phạm vi theo kế hoạch: **Giới thiệu, Yêu cầu, Thiết kế plugin, Hướng dẫn dùng**, cùng tóm tắt kết quả dữ liệu và mô hình Python. Các số liệu dưới đây lấy từ `reports/week1/p1_python/data_and_baseline.md`, `reports/week2/p1_python/experiment_log.md` và `reports/week3/p1_python/ensemble_e6.md`.

## 1. Giới thiệu

### 1.1. Bối cảnh

Lỗ hổng bảo mật thường chỉ được phát hiện ở bước review, kiểm thử bảo mật, hoặc tệ hơn là sau khi bị khai thác. Các công cụ quét theo luật (Semgrep, Bandit) chạy nhanh và chính xác với mẫu quen thuộc (`eval`, nối chuỗi SQL...), nhưng bỏ sót phần lớn lỗ hổng thật: trên dữ liệu Python của nhóm, Semgrep chỉ bắt được khoảng 2% và Bandit tối đa khoảng 20% số hàm có lỗi.

### 1.2. Mục tiêu

Xây dựng **plugin VS Code** giúp lập trình viên ngay trong lúc viết code:

1. Quét cả project, chỉ ra hàm và dòng đáng ngờ, kèm mã CWE và mức rủi ro.
2. Giải thích vì sao đoạn code nguy hiểm và gợi ý cách sửa.
3. Sinh unit test có kiểm chứng (chạy thật trong sandbox) và gợi ý tối ưu hiệu năng.

Phần AI chính của nhóm là **mô hình UniXcoder fine-tune** trên các bản sửa lỗ hổng thật (CVEfixes), kết hợp với Semgrep. LLM chỉ là công cụ hỗ trợ, chạy khi người dùng yêu cầu.

### 1.3. Phạm vi

| Ngôn ngữ | Mức hỗ trợ | Lý do |
|---|---|---|
| Python | Đầy đủ: quét (mô hình + Semgrep), giải thích, sinh test và **chạy test** trong sandbox, gợi ý tối ưu | Dữ liệu tốt nhất; sandbox pytest |
| Java | Quét (mô hình + Semgrep), giải thích, sinh test (chưa chạy), gợi ý tối ưu | Mô hình đạt ROC-AUC 0,73 |
| JavaScript/TypeScript | Thử nghiệm: quét chỉ bằng Semgrep; giải thích, sinh test, gợi ý tối ưu | Mô hình chưa học được (ROC-AUC 0,50) |

## 2. Yêu cầu

### 2.1. Yêu cầu chức năng và mức hoàn thành

| Mã | Yêu cầu | Mức | Trạng thái |
|---|---|---|---|
| FR1 | Quét workspace, bỏ `node_modules`, `venv`, `target`, `.git`; tách hàm; chấm điểm bằng Semgrep và mô hình | Bắt buộc | Đạt |
| FR2 | Gạch chân dòng, Problems panel, Tree View theo file và mức rủi ro | Bắt buộc / nên có | Đạt |
| FR3 | Giải thích lỗi và gợi ý sửa bằng LLM | Nên có | Đạt |
| FR4 | Sinh unit test, dev xác nhận giả định, chạy trong sandbox | Bắt buộc (cơ bản) | Đạt với Python; Java/JS sinh test nhưng chưa chạy |
| FR5 | Gợi ý tối ưu hiệu năng | Bắt buộc (cơ bản) | Đạt |
| FR6 | Tiến trình, hủy quét, quét tăng dần nhờ cache theo mã băm hàm | Nên có | Đạt; thêm quét một file và quét khi lưu |
| FR7 | Cấu hình địa chỉ, ngưỡng, ngôn ngữ, `.assistant/rules.md` | Nên có | Đạt |
| FR8 | Tự sửa test, coverage, benchmark trước/sau | Mở rộng | Một phần: LLM sửa test 1 lần khi lỗi |

### 2.2. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách plugin đáp ứng |
|---|---|---|
| Hiệu năng | Không làm đơ VS Code | Gửi theo lô, poll nền, kết quả hiện dần; Semgrep có trước, mô hình sau |
| Riêng tư | Quét chạy local; chỉ gửi code ra ngoài khi dev bấm | Plugin chỉ gọi AI Service local; lệnh LLM hỏi xác nhận, chỉ gửi đúng một hàm; khóa API không nằm trong plugin |
| Độ tin cậy | LLM lỗi thì quét vẫn chạy | Lỗi LLM hiện câu dễ hiểu ("tạm thời không khả dụng"); thanh trạng thái báo tình trạng từng thành phần |
| Dễ dùng | Thông báo tiếng Việt, có hướng xử lý | Mọi lỗi HTTP/mạng đổi thành câu tiếng Việt; lỗi kết nối có nút mở cài đặt |
| Đo lường | Có số liệu thời gian và số cảnh báo | Lệnh xuất báo cáo ghi thời gian từng pha, số hàm, số cảnh báo, bảng top 20 để kiểm tra thủ công |

## 3. Thiết kế plugin

### 3.1. Vị trí trong hệ thống

```
VS Code + Plugin (TypeScript)  --HTTP/JSON-->  AI Service (FastAPI, Docker, local)
  - duyệt file, gửi lô                          - tree-sitter tách hàm
  - Diagnostics, Tree View                      - Semgrep + UniXcoder, ensemble, XAI
  - lệnh LLM, WebView kết quả                   - LLM client, sandbox Docker
```

Plugin **không** chứa mô hình hay khóa API. Toàn bộ hợp đồng API nằm ở `plugin/src/api.ts`, khớp `docs/openapi/openapi.yaml`.

### 3.2. Các module

| Module | Trách nhiệm |
|---|---|
| `extension.ts` | Kích hoạt, đăng ký lệnh, trạng thái dùng chung (phát hiện hiện có, kết nối), thanh trạng thái, xuất báo cáo |
| `scanner.ts` | Duyệt workspace theo `include`/`exclude`, bỏ file lớn và file nhị phân; chia lô; `POST /scan` rồi poll `GET /scan/{id}`; hủy bằng `DELETE /scan/{id}`; đổi phát hiện thành Diagnostics |
| `api.ts` | Gọi HTTP có thời gian chờ; kiểu dữ liệu; đổi lỗi kỹ thuật thành câu tiếng Việt |
| `treeModel.ts`, `treeView.ts` | Gom phát hiện theo file hoặc theo mức rủi ro, lọc theo ngưỡng, top-N |
| `actions.ts`, `render.ts` | Giải thích, sinh test (hai bước: `/tests/analyze` rồi `/tests`), gợi ý tối ưu; Quick Fix; trang WebView có thoát HTML |
| `functions.ts` | Tìm hàm Python tại con trỏ; ngôn ngữ khác hỏi `/parse` |
| `report.ts` | Hàm thuần: tóm tắt `/health`, chữ trên thanh trạng thái, ghép kết quả quét một file, báo cáo Markdown |

Các hàm thuần (không phụ thuộc VS Code) được tách riêng để kiểm thử bằng `npm run test:util`.

### 3.3. Luồng quét

1. Dev bấm **Scan Workspace**. Plugin kiểm tra `/health` (không kết nối thì báo lỗi kèm nút mở cài đặt).
2. `findFiles` lấy danh sách file; bỏ file > `maxFileKB`, file nhị phân, đuôi không hỗ trợ.
3. Chia thành lô `batchSize` file; mỗi lô `POST /scan` nhận `scan_id`.
4. Poll `GET /scan/{id}` mỗi 0,8 giây; mỗi lần nhận kết quả từng phần thì cập nhật ngay Problems, Tree View và thanh trạng thái.
5. Bấm **Hủy**: gửi `DELETE /scan/{id}`, giữ kết quả đã có.
6. Xong: thông báo số file, số phát hiện, thời gian, nút **Xuất báo cáo**.

Mức hiển thị theo điểm: >= 0,8 Error, >= 0,5 Warning, còn lại Information. Có dòng đáng ngờ (XAI) thì gạch chân đúng các dòng đó, không thì gạch dòng đầu của hàm.

### 3.4. Luồng sinh unit test

1. Dev chuột phải trong hàm, chọn **Sinh unit test**. Plugin xác định phạm vi hàm, hỏi xác nhận gửi code.
2. `POST /tests/analyze` (kèm `.assistant/rules.md` nếu có): LLM trả giả định (mục đích, đầu vào, mock, quy tắc, câu hỏi).
3. Plugin hiện giả định; dev xác nhận hoặc bổ sung.
4. `POST /tests`: AI Service sinh test, chạy trong Docker (không mạng, chỉ đọc, giới hạn tài nguyên), cho LLM sửa 1 lần nếu lỗi.
5. Plugin hiện code test, giả định và kết quả đạt/không đạt, hoặc ghi rõ "test chưa được chạy".

### 3.5. Quyết định thiết kế

| Quyết định | Lý do |
|---|---|
| Poll thay vì SSE | Đơn giản, chạy qua mọi proxy; độ trễ 0,8 giây đủ cho demo |
| Gửi nội dung file thay vì đường dẫn | AI Service chạy trong Docker, không đọc được ổ đĩa của dev |
| Hỏi xác nhận trước khi gửi tới LLM | Riêng tư; có tùy chọn "không hỏi lại" |
| Xác nhận giả định trước khi sinh test | Test sai giả định thì vô nghĩa; dev nắm nghiệp vụ |
| Mặc định `minScore` 0,5 | Ngưỡng mô hình đã được hiệu chỉnh để quy về 0,5 |

## 4. Hướng dẫn dùng

Cài đặt chi tiết trên máy sạch: `docs/guides/huong_dan_cai_dat_may_sach.md`. Tóm tắt:

1. `docker compose up -d --build` ở thư mục gốc; kiểm tra http://localhost:8000/health.
2. `code --install-extension sic-code-assistant-0.2.0.vsix`.
3. Mở thư mục code; thanh trạng thái hiện **SIC**.
4. `Ctrl+Shift+P` → **SIC: Scan Workspace**. Xem kết quả ở view SIC (biểu tượng khiên) hoặc tab Problems.
5. Chuột phải trong hàm: **Giải thích**, **Sinh unit test**, **Gợi ý tối ưu**.
6. **SIC: Xuất báo cáo quét** để lưu kết quả và kiểm tra thủ công.

Bảng lệnh, cấu hình và xử lý sự cố: `plugin/README.md`.

## 5. Kết quả phần Python

### 5.1. Dữ liệu

7.174 hàm Python từ CVEfixes (2.589 có lỗi), chia theo project: train 5.022 / val 1.076 / test 1.076, không có project nào xuất hiện ở hai tập. Nhãn: hàm trước khi sửa = 1, sau khi sửa = 0 (xấp xỉ, có nhiễu).

### 5.2. So sánh trên test (n = 1.076, 414 có lỗi)

| Thí nghiệm | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| E1 Bandit (>= LOW) | 0,391 | 0,198 | 0,263 | – | – |
| E1 Semgrep (luật offline của AI Service) | 0,667 | 0,024 | 0,047 | – | – |
| E2 TF-IDF + Random Forest | 0,399 | 0,831 | 0,539 | 0,561 | 0,432 |
| **E3 UniXcoder fine-tune** (seed 42, ngưỡng 0,46) | **0,456** | 0,737 | **0,563** | **0,621** | **0,478** |
| E3, trung bình 3 seed | 0,450 ± 0,008 | 0,724 ± 0,045 | 0,555 ± 0,019 | 0,622 ± 0,007 | 0,492 ± 0,013 |
| E6b mô hình VÀ Semgrep | **0,889** | 0,019 | 0,038 | – | – |
| E6c Fusion (w = 0,5) | 0,454 | 0,713 | 0,555 | 0,623 | 0,500 |

Nhận xét:
- Mô hình vượt rõ E2 ở ROC-AUC (+0,06) và PR-AUC (+0,05); F1 chỉ hơn ở mức biên, Recall thấp hơn E2.
- Luật bắt rất ít nhưng chính xác; khi cả luật và mô hình cùng báo thì Precision gần 0,9, nên plugin xếp nhóm "Cả hai" lên đầu.
- ROC-AUC khoảng 0,62 cho thấy khả năng phân biệt còn hạn chế, do hàm trước và sau khi sửa gần giống nhau và nhãn mức hàm có nhiễu.

## 6. Hạn chế và hướng phát triển (phần plugin)

- Chưa có kiểm thử giao diện tự động trong VS Code (mới kiểm thử các hàm thuần); đã thử thủ công trên Windows.
- Chạy test do LLM sinh mới hỗ trợ Python.
- Quét mức hàm, chưa theo dõi luồng dữ liệu qua nhiều hàm hoặc nhiều file.
- Hướng phát triển: SSE thay cho poll, quét tăng dần theo `git diff`, đánh dấu "báo nhầm" ngay trong plugin để thu thập phản hồi cải thiện mô hình, hỗ trợ JUnit/Jest trong sandbox.
