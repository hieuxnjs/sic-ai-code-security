# Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu mã nguồn

*TỔNG QUAN HỆ THỐNG  |  Phiên bản 2.0 (đã chốt hướng plugin)  |  02/12/2026*

> **Tóm tắt một đoạn**
>
> Dev mở project trong VS Code và bấm **Scan**. Plugin gửi mã nguồn tới **AI Service** chạy local, nhận lại danh sách hàm đáng ngờ, rồi **gạch chân đúng dòng** trong editor. Với từng hàm, dev có thể bấm lệnh để nhờ LLM giải thích lỗi, sinh unit test hoặc gợi ý tối ưu.
>
> **Phần AI chính của nhóm:** mô hình UniXcoder fine-tune trên dữ liệu lỗ hổng thật (CVEfixes), kết hợp Semgrep. Phần LLM là công cụ hỗ trợ có kiểm chứng.

## 1. Chức năng

| Chức năng | Mô tả | Ví dụ |
|---|---|---|
| Quét lỗi bảo mật cả project | Tách project thành từng hàm, chấm điểm “có lỗ hổng” bằng Semgrep và mô hình fine-tune, gắn mã CWE, xếp hạng theo rủi ro. | Hàm `findByName` nối chuỗi vào câu SQL → gạch chân dòng 45–46, CWE-89, điểm 0,87. |
| Giải thích lỗi và gợi ý sửa | LLM giải thích vì sao nguy hiểm và đề xuất cách sửa (chỉ chạy khi dev bấm). | Gợi ý dùng `PreparedStatement` thay vì nối chuỗi. |
| Sinh unit test | LLM phân tích ngữ cảnh hàm (kèm quy tắc nghiệp vụ nếu có) → dev xác nhận giả định → sinh test → chạy trong sandbox → báo pass/fail. | Hàm giảm giá: test giảm 150% báo lỗi vì hàm trả về số âm. |
| Gợi ý tối ưu hiệu năng (cơ bản) | Đo thời gian chạy và LLM đề xuất cách viết nhanh hơn. | Vòng lặp lồng nhau 1.000 × 1.000 → đề xuất dùng `HashSet`. |

Ngôn ngữ được phân tích: **Python, Java, JavaScript/TypeScript**. Mức hỗ trợ từng ngôn ngữ chốt theo số mẫu dữ liệu thực tế; ngôn ngữ ít dữ liệu được ghi là “thử nghiệm”.

## 2. Yêu cầu

### 2.1. Yêu cầu chức năng

| Mã | Yêu cầu | Mức |
|---|---|---|
| FR1 | Quét workspace: duyệt file (bỏ `node_modules`, `venv`, `target`, `.git`), tách hàm, chấm điểm bằng Semgrep và mô hình. | Bắt buộc |
| FR2 | Hiển thị cảnh báo: gạch chân dòng, Problems panel; Tree View theo file và mức rủi ro. | Bắt buộc / Tree View: nên có |
| FR3 | Giải thích lỗi và gợi ý sửa bằng LLM. | Nên có |
| FR4 | Sinh unit test (pytest, Jest, JUnit), cho dev xác nhận giả định, chạy trong sandbox (đầy đủ với Python). | Bắt buộc (cơ bản) |
| FR5 | Gợi ý tối ưu hiệu năng mức cơ bản. | Bắt buộc (cơ bản) |
| FR6 | Hiện tiến trình, hủy quét, quét tăng dần nhờ cache theo mã băm hàm. | Nên có |
| FR7 | Cấu hình: địa chỉ AI Service, ngưỡng cảnh báo, ngôn ngữ, file `.assistant/rules.md` (quy tắc nghiệp vụ). | Nên có |
| FR8 | Tự sửa test, đo coverage, benchmark trước/sau. | Mở rộng |

### 2.2. Yêu cầu phi chức năng

| Nhóm | Yêu cầu |
|---|---|
| Hiệu năng | Quét chạy nền, không làm đơ VS Code; Semgrep hiện trước, mô hình hiện sau; mục tiêu độ trễ do nhóm đo và chốt ở tuần 3. |
| Độ chính xác | Báo cáo Precision, Recall, F1, ROC-AUC, PR-AUC riêng từng ngôn ngữ; ưu tiên Recall; so sánh với baseline. |
| An toàn | Code của dev và code do LLM sinh chỉ chạy trong Docker: giới hạn thời gian, RAM, không có mạng. |
| Riêng tư | Luồng quét chạy hoàn toàn local. Chỉ gửi code tới LLM bên ngoài khi dev bấm lệnh, sau khi lọc chuỗi giống bí mật. Khóa API đặt ở AI Service, không đặt trong plugin. |
| Độ tin cậy | Khi LLM hoặc mạng lỗi, luồng quét vẫn chạy; lệnh theo yêu cầu báo rõ “tạm thời không khả dụng”. |
| Tái lập | Cố định seed, ghi phiên bản dữ liệu và cấu hình huấn luyện. |

## 3. Kiến trúc

```
  Máy dev                                   Máy demo / máy dev (Docker)
  +----------------------+   HTTP/JSON    +------------------------------------+
  | VS Code + Plugin     | <------------> | AI Service (FastAPI, Python)       |
  | (TypeScript)         |                |  - Parser    : tree-sitter         |
  +----------------------+                |  - Scanner   : Semgrep             |
                                          |  - Model     : UniXcoder fine-tune |
                                          |  - Ensemble + XAI                  |
   Kaggle/Colab                           |  - LLM client + Cache              |
   (huấn luyện) --checkpoint------------> |  - Sandbox   : Docker chạy test    |
                                          +-----------------+------------------+
                                                            | HTTPS
                                                            v
                                                      LLM API (bên ngoài)
```

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Plugin VS Code | TypeScript, VS Code API | Duyệt file, gửi lô, hiển thị gạch chân và Tree View, tiến trình, lệnh chuột phải. |
| AI Service | Python, FastAPI, Docker | Điều phối toàn bộ xử lý AI, cung cấp API cho plugin. |
| Parser | tree-sitter | Tách hàm, dựng ngữ cảnh (class, hàm được gọi) cho cả quét và sinh test. |
| Scanner | Semgrep (Bandit, ESLint, SpotBugs tùy ngôn ngữ) | Quét theo luật, nhanh, dùng làm một thành phần và là baseline. |
| Model | UniXcoder, PyTorch (ONNX nếu cần tăng tốc) | Chấm xác suất “hàm có lỗi” trên CPU. |
| LLM client | API của nhà cung cấp LLM | Giải thích, phân tích ngữ cảnh, sinh test, gợi ý tối ưu. |
| Sandbox | Docker | Chạy test an toàn. |
| Cache | SQLite hoặc bộ nhớ | Lưu kết quả theo mã băm hàm để quét lần sau nhanh. |

## 4. Luồng xử lý từ IDE đến mô hình AI

### 4.1. Luồng quét cả project

```
Plugin                                   AI Service
1. Dev bấm "Scan Workspace"
2. Duyệt file, lọc .py .java .js .ts
   -- POST /scan (theo lô) ------->      3. Tạo job nền, trả scan_id
                                         4. tree-sitter tách hàm + mã băm
                                         5. Tra cache theo mã băm
                                         6. Semgrep quét cả project
   <-- kết quả đợt 1 (Semgrep) ----
                                         7. Mô hình chấm điểm từng hàm
   <-- kết quả đợt 2 (mô hình) ----      8. Ensemble, xếp hạng, gắn CWE
                                         9. XAI: dòng đáng ngờ cho top-N hàm
10. Hiển thị gạch chân, Tree View,
    tiến trình, nút Hủy
```

Mô hình chỉ nhìn **một hàm một lần** (tối đa 512 token), nên các bước 3–5 biến project thành danh sách hàm trước khi chấm. Ensemble: Semgrep và mô hình cùng báo → rủi ro cao; một bên báo → rủi ro vừa.

### 4.2. Luồng theo yêu cầu (một hàm)

- Dev chuột phải vào hàm hoặc bấm vào cảnh báo, chọn **Giải thích / Sinh test / Tối ưu**.
- AI Service dựng **gói ngữ cảnh** bằng tree-sitter: class chứa hàm, chữ ký các hàm được gọi, lớp dữ liệu liên quan, test sẵn có, `rules.md`.
- **LLM lần 1** phân tích ngữ cảnh ra JSON (mục đích, quy tắc suy ra, câu hỏi cần xác nhận) → plugin cho dev xác nhận hoặc sửa.
- **LLM lần 2** sinh test từ JSON đã xác nhận → chạy trong Docker sandbox (lỗi cú pháp thì cho LLM sửa 1–2 lần).
- Plugin hiển thị test, các giả định và kết quả pass/fail, kèm lưu ý đây là bản nháp để dev kiểm tra.

### 4.3. API chính giữa plugin và AI Service

| Endpoint | Việc |
|---|---|
| `POST /scan`, `GET /scan/{id}`, `DELETE /scan/{id}` | Bắt đầu quét, lấy tiến trình và kết quả từng phần, hủy quét |
| `POST /explain`, `/tests`, `/performance` | Xử lý một hàm theo yêu cầu |
| `GET /health` | Kiểm tra dịch vụ và mô hình đã nạp |

Mỗi phát hiện trả về: `file`, `function`, `start_line`, `end_line`, `cwe`, `score`, `source` (semgrep/model/cả hai), `suspicious_lines`, `message`.

## 5. Các bước xây dựng mô hình AI

**Bài toán:** phân loại nhị phân ở mức hàm. Đầu vào là mã nguồn một hàm, đầu ra là xác suất có lỗ hổng (0–1).

| Bước | Nội dung |
|---|---|
| 1. Dữ liệu | Chuẩn bị bộ dữ liệu đã chia split (mục 6). |
| 2. Baseline | Semgrep/Bandit/ESLint trên tập test; TF-IDF + Random Forest. Là mốc để chứng minh mô hình tốt hơn. |
| 3. Tokenize | Dùng tokenizer của UniXcoder, tối đa 512 token; thống kê tỉ lệ hàm bị cắt; hàm dài xử lý bằng cách giữ phần đầu, đầu + cuối, hoặc cửa sổ trượt rồi lấy điểm cao nhất. |
| 4. Fine-tune | Thêm lớp phân loại lên UniXcoder, huấn luyện trên Kaggle/Colab với trọng số lớp để xử lý mất cân bằng; early stopping theo F1/Recall trên val; lưu checkpoint. Giá trị khởi điểm thường dùng (cần chỉnh): learning rate khoảng 2e-5, batch 8–16, 3–5 epoch, fp16. |
| 5. Chọn ngưỡng | Chọn ngưỡng phân loại trên tập val, ưu tiên Recall. |
| 6. Đánh giá | Trên tập test: Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix, riêng từng ngôn ngữ. Chỉ chạy tập test sau khi đã chốt cấu hình. |
| 7. Phân tích lỗi, XAI | Xem các ca báo nhầm và bỏ sót; viết hàm tìm dòng đáng ngờ (attention hoặc SHAP/LIME). |
| 8. Ensemble | Kết hợp mô hình với Semgrep, so sánh với từng thành phần. |
| 9. Đóng gói | Viết `predict(code, language)`; đo độ trễ trên CPU, lượng tử hóa hoặc ONNX nếu chậm; viết model card; nạp mô hình một lần khi AI Service khởi động. |

**Thí nghiệm cần chạy:** E1 quét luật; E2 TF-IDF + RF; E3 mô hình riêng từng ngôn ngữ; E4 mô hình chung; E5 CodeBERT; E6 ensemble; E7 LLM zero-shot trên mẫu con (trả lời câu hỏi “khác gì dán code vào ChatGPT”); E8 các thay đổi nhỏ (cách xử lý hàm dài, trọng số lớp, giữ/bỏ comment).

## 6. Xử lý dataset

**Nguồn:** CVEfixes là nguồn chính (commit sửa lỗi bảo mật thật, có CVE/CWE, nhiều ngôn ngữ). Nguồn nhỏ bổ sung chỉ dùng làm tập kiểm tra thêm: SecurityEval, PySecDB (Python); Vul4J, OWASP Benchmark (Java); bộ cho Node.js (JS/TS). Cần kiểm tra giấy phép và việc còn tải được.

**Lược đồ chung:** `id`, `language`, `code`, `label` (1 = có lỗi, 0 = an toàn), `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split`.

| Bước | Việc làm | Lưu ý |
|---|---|---|
| 1. Tải và lọc | Tải CVEfixes (xử lý trên Kaggle nếu máy yếu), lọc theo Python, Java, JS/TS, đếm số mẫu có lỗi và an toàn. | Số mẫu quyết định ngôn ngữ nào hỗ trợ đầy đủ. |
| 2. Trích hàm, gán nhãn | Hàm trước khi sửa → nhãn 1; hàm sau khi sửa → nhãn 0; thêm hàm không bị sửa làm nhãn 0 (lấy mẫu con). | Cách gán nhãn là xấp xỉ, có nhiễu; đối chiếu tài liệu dataset và ghi trong báo cáo. |
| 3. Làm sạch | Bỏ hàm rỗng, quá ngắn, quá dài; chuẩn hóa khoảng trắng và ký tự; quyết định giữ hay bỏ comment. | Ghi lại mọi quy tắc lọc. |
| 4. Khử trùng lặp | Chuẩn hóa mã, so mã băm, bỏ mẫu trùng trong và giữa các nguồn. | Làm trước khi chia split. |
| 5. Chia split | Chia train/val/test theo dự án hoặc thời gian. | Cặp hàm trước/sau khi sửa phải nằm cùng một split. |
| 6. Mất cân bằng | Trọng số lớp hoặc focal loss; có thể giảm mẫu nhãn 0 ở tập train. | Giữ val và test đúng tỉ lệ thật. |
| 7. Thống kê | Số mẫu theo ngôn ngữ × nhãn × split, phân bố CWE, độ dài token, % hàm bị cắt. | Tạo báo cáo dữ liệu cho từng ngôn ngữ. |

## 7. Ứng dụng cần cài đặt và sử dụng

| Công cụ | Dùng để | Ai cần |
|---|---|---|
| VS Code | Môi trường dùng plugin; chạy thử plugin bằng cửa sổ Extension Development Host (F5) | Cả nhóm |
| Git, GitHub | Quản lý mã nguồn, nhánh, pull request | Cả nhóm |
| Python (phiên bản gần đây) và `venv` | AI Service, huấn luyện, xử lý dữ liệu | Cả nhóm |
| Thư viện Python: PyTorch, transformers, scikit-learn, pandas, FastAPI, uvicorn, tree-sitter và các grammar (Python, Java, JavaScript, TypeScript), Semgrep, Bandit, pytest | Mô hình, API, tách hàm, quét luật, test | Người 1–4 (theo phần việc) |
| Tài khoản Kaggle / Colab | GPU để fine-tune; xử lý CVEfixes | Cả nhóm |
| Jupyter hoặc notebook trong VS Code | Thí nghiệm, thống kê dữ liệu | Người 1–4 |
| SQLite (hoặc PostgreSQL) và công cụ xem DB | Đọc CVEfixes | Người 4, nhóm dữ liệu |
| Node.js LTS, npm, Yeoman (`generator-code`), `vsce` | Viết, chạy và đóng gói plugin thành `.vsix` | Người 1 (các bạn khác để thử) |
| ESLint + plugin bảo mật | Baseline cho JS/TS | Người 3 |
| JDK, Maven/Gradle; SpotBugs + FindSecBugs (tùy chọn) | Chạy dự án Java mẫu; baseline Java | Người 2 |
| Docker Desktop | Chạy AI Service và sandbox | Người 3, 4 và máy demo |
| Swagger UI của FastAPI hoặc Postman | Thử API | Người 2, 3 |
| SDK của nhà cung cấp LLM | Gọi LLM | Người 3 |

**Lệnh tham khảo** (tên gói và phiên bản cần kiểm tra theo tài liệu hiện hành, đặc biệt tree-sitter vì cách dùng thay đổi giữa các phiên bản):

```
python -m venv .venv
pip install torch transformers scikit-learn pandas fastapi uvicorn pytest
pip install semgrep bandit tree-sitter
npm install -g yo generator-code @vscode/vsce
uvicorn app.main:app --reload        # chạy AI Service
docker compose up                    # chạy AI Service + sandbox
```

- **Chạy thử plugin:** mở thư mục plugin trong VS Code, nhấn F5, cửa sổ mới sẽ chứa plugin; đóng gói bằng `vsce package` để tạo `.vsix`.
- **Máy yếu:** huấn luyện và xử lý dữ liệu nặng làm trên Kaggle/Colab; chọn một máy khỏe nhất làm **máy demo** chạy Docker và AI Service, máy khác kết nối qua mạng nội bộ. Máy demo nên có nhiều RAM (đề xuất khoảng 16 GB, cần đo thực tế).
- **Semgrep:** hỗ trợ trên Windows có thể hạn chế, cần kiểm tra; nếu gặp vấn đề hãy dùng WSL hoặc Docker.

## 8. Phạm vi và hạn chế

| Trong phạm vi | Ngoài phạm vi (hướng phát triển) |
|---|---|
| Phân tích từng hàm trong project, 3 ngôn ngữ<br>Mô hình phát hiện lỗi bảo mật fine-tune và đánh giá có baseline<br>Sinh test và gợi ý tối ưu ở mức cơ bản<br>Plugin VS Code, AI Service chạy Docker | Phân tích luồng dữ liệu qua nhiều file<br>Tự sửa code và commit<br>Plugin IntelliJ<br>Tự sửa test, coverage, benchmark tự động<br>C/C++, PHP<br>Triển khai server từ xa |

- Mô hình chỉ thấy từng hàm, nên **không bắt được lỗi chỉ lộ ra khi theo dõi dữ liệu qua nhiều file**.
- Phân loại lỗ hổng mức hàm thường chỉ đạt kết quả vừa phải trên dữ liệu thực, vì vậy nhóm kết hợp Semgrep và báo cáo trung thực số liệu từng ngôn ngữ.
- Unit test sinh tự động là **bản nháp**: công cụ không tự biết quy tắc nghiệp vụ, nên nêu rõ giả định để dev kiểm duyệt.
- Hàm dài hơn 512 token bị cắt hoặc xử lý bằng cửa sổ trượt; nhãn dữ liệu có nhiễu do cách gán xấp xỉ.
