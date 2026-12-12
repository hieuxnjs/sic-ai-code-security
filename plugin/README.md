# SIC Code Assistant: plugin VS Code

Plugin phát hiện lỗi bảo mật, giải thích lỗi, sinh unit test và gợi ý tối ưu cho **Python, Java, JavaScript/TypeScript**. Plugin chỉ lo giao diện; mọi xử lý AI nằm ở **AI Service** (thư mục `ai-service/`, chạy bằng Docker trên máy local).

- **Chủ sở hữu:** Người 1 (Bằng).
- **Phiên bản:** 0.2.0. Lịch sử thay đổi ở cuối file.

> Không commit `node_modules/`, `out/`, `*.vsix` và thư mục `.sic/` (báo cáo quét) lên Git. File `.vsix` phát hành đưa vào GitHub Releases hoặc thư mục bàn giao.

## 1. Cài đặt nhanh (người dùng)

1. Bật AI Service theo [hướng dẫn cài đặt](../docs/guides/huong_dan_cai_dat_may_sach.md): `docker compose up -d --build` ở thư mục gốc repo, rồi mở http://localhost:8000/health.
2. Cài plugin:
   ```bat
   code --install-extension sic-code-assistant-0.2.0.vsix
   ```
   hoặc trong VS Code: Extensions → `...` → **Install from VSIX...**
3. Mở một thư mục code (ví dụ `samples/`). Thanh trạng thái góc dưới bên trái hiện **SIC** nếu kết nối được, hoặc **SIC: chưa kết nối** (nền vàng) nếu chưa. Bấm vào đó để xem tình trạng mô hình, Semgrep, LLM, sandbox.

## 2. Cách dùng

| Lệnh (Ctrl+Shift+P) | Ở đâu | Tác dụng |
|---|---|---|
| **SIC: Scan Workspace** | Command Palette, nút ▶ trên view SIC | Quét toàn bộ thư mục theo lô, có thanh tiến trình và nút **Hủy**. Kết quả hiện dần: gạch chân dòng đáng ngờ, tab Problems, view **SIC** ở thanh bên. |
| **SIC: Quét file đang mở** | Chuột phải trong editor | Chỉ quét file hiện tại (dùng nội dung đang sửa, kể cả chưa lưu); kết quả các file khác giữ nguyên. |
| **SIC: Xuất báo cáo quét** | Nút trên view SIC, hoặc nút trong thông báo "quét xong" | Ghi `.sic/scan-report-<thời điểm>.md` và `.json`: số file, số hàm, thời gian từng pha, số phát hiện theo mức và nguồn, bảng top 20 có cột **Đúng/Sai** để kiểm tra thủ công. |
| **SIC: Giải thích hàm / lỗi này** | Chuột phải trong hàm, Quick Fix (bóng đèn) trên dòng bị gạch | LLM giải thích vì sao nguy hiểm (CWE, mức rủi ro) và gợi ý sửa. |
| **SIC: Sinh unit test cho hàm này** | Chuột phải trong hàm, Quick Fix | LLM suy ra giả định (đầu vào, mock, quy tắc), bạn xác nhận hoặc bổ sung, rồi sinh test và chạy trong sandbox Docker (Python). Kết quả ghi rõ số test đạt/không đạt hoặc "test chưa được chạy". |
| **SIC: Gợi ý tối ưu hàm này** | Chuột phải trong hàm, Quick Fix | LLM đề xuất cách viết nhanh hơn. |
| **SIC: Kiểm tra kết nối AI Service** | Bấm thanh trạng thái | Gọi `/health`, báo mô hình nào đã nạp (kèm ngưỡng), có Semgrep, LLM, sandbox hay không, và cảnh báo phần còn thiếu. |
| **SIC: Xóa cảnh báo** | Nút trên view SIC | Xóa toàn bộ gạch chân và danh sách. |

**View SIC** (biểu tượng khiên ở thanh bên trái): gom phát hiện theo file hoặc theo mức rủi ro (nút đổi nhóm), bấm một mục để nhảy tới dòng đáng ngờ. Nguồn phát hiện: **Semgrep**, **Mô hình** hoặc **Cả hai** (độ tin cậy cao nhất).

**Mức hiển thị theo điểm:** >= 0.8 là Error (rủi ro cao), >= 0.5 là Warning (trung bình), còn lại là Information (thấp).

**Quy tắc nghiệp vụ:** tạo file `.assistant/rules.md` trong thư mục đang mở (ví dụ "giảm giá không vượt quá 100%"). Plugin gửi kèm nội dung này khi sinh test để LLM viết test đúng nghiệp vụ.

**Riêng tư:** quét chạy hoàn toàn trên máy (Semgrep + mô hình). Chỉ khi bạn bấm Giải thích / Sinh test / Gợi ý tối ưu thì mã của **đúng hàm đó** mới được gửi tới LLM, sau khi hỏi xác nhận và lọc chuỗi giống mật khẩu, khóa API. Khóa API nằm ở AI Service, không nằm trong plugin.

## 3. Cấu hình (Settings, tìm "SIC")

| Cài đặt | Mặc định | Ý nghĩa |
|---|---|---|
| `sic.serviceUrl` | `http://localhost:8000` | Địa chỉ AI Service |
| `sic.scan.include` | `**/*.{py,java,js,jsx,ts,tsx}` | File cần quét. Chỉ Python: `**/*.py` |
| `sic.scan.exclude` | `**/{node_modules,venv,.venv,env,target,.git,__pycache__,dist,build,out,.tox}/**` | Thư mục bỏ qua |
| `sic.scan.maxFiles` / `sic.scan.maxFileKB` | 500 / 200 | Giới hạn số file và dung lượng mỗi file |
| `sic.scan.batchSize` | 20 | Số file mỗi lô gửi tới `/scan` |
| `sic.scan.minScore` | 0.5 | Chỉ hiện phát hiện có điểm từ ngưỡng này (đổi là cập nhật ngay) |
| `sic.scan.topN` | 0 | View SIC chỉ hiện N phát hiện điểm cao nhất (0 = tất cả) |
| `sic.scan.timeoutSeconds` | 300 | Thời gian chờ tối đa mỗi lô |
| `sic.scan.onSave` | `false` | Tự quét lại file mỗi khi lưu |
| `sic.tests.confirmAssumptions` | `true` | Cho xem và sửa giả định trước khi sinh test |
| `sic.llm.confirmBeforeSend` | `true` | Hỏi trước khi gửi mã hàm tới LLM |

## 4. Xử lý sự cố

| Thông báo / hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| "Không kết nối được AI Service tại http://localhost:8000" | Docker Desktop hoặc container chưa chạy | Mở Docker Desktop, chạy `docker compose up -d` ở thư mục gốc repo, thử `curl http://localhost:8000/health` |
| "Chưa nạp mô hình: chỉ có kết quả Semgrep" | Thiếu checkpoint | Đặt `best_model` vào `checkpoints/unixcoder_best/python` (và `java`), chạy `docker compose down` rồi `up -d` |
| "Dịch vụ AI (LLM) tạm thời không khả dụng" | Chưa có `LLM_API_KEY`, sai tên mô hình, hoặc hết hạn mức | Kiểm tra `ai-service/.env` (`LLM_MODEL_NAME=gemini-3.5-flash-lite`), rồi `docker compose up -d` |
| "Test chưa được chạy" | Chưa build image sandbox, hoặc ngôn ngữ không phải Python | `docker build -t sic-sandbox-python:latest ai-service/sandbox_image` |
| "không tìm thấy file nào để quét" | `sic.scan.include` không khớp | Kiểm tra cài đặt, hoặc mở đúng thư mục chứa code |
| Quét chậm lần đầu | Mô hình chạy trên CPU | Lần sau nhanh hơn nhờ cache theo mã băm hàm; giảm `sic.scan.maxFiles` khi thử |

## 5. Phát triển plugin

```bat
cd plugin
npm ci
npm run compile
npm run test:util
```

- Chạy thử: mở thư mục `plugin/` bằng VS Code, nhấn **F5** (Extension Development Host), rồi mở `samples/` trong cửa sổ mới.
- Không có Docker: `npm run mock` bật AI Service **giả** tại cổng 8000 (vài luật regex, không có mô hình, không có LLM thật).
- Đóng gói: `npm run package` tạo `sic-code-assistant-<version>.vsix`.

| File | Vai trò |
|---|---|
| `src/extension.ts` | Kích hoạt, đăng ký lệnh, thanh trạng thái, quét workspace / file, xuất báo cáo |
| `src/scanner.ts` | Duyệt file, gửi lô tới `/scan`, poll `/scan/{id}`, đổi phát hiện thành Diagnostics |
| `src/api.ts` | Mọi lời gọi HTTP và kiểu dữ liệu theo `docs/openapi/openapi.yaml`; đổi lỗi kỹ thuật thành câu dễ hiểu |
| `src/treeView.ts`, `src/treeModel.ts` | View SIC: gom theo file / mức rủi ro, top-N |
| `src/actions.ts`, `src/render.ts` | Giải thích, sinh test (kèm xác nhận giả định), gợi ý tối ưu; Quick Fix; trang kết quả WebView |
| `src/functions.ts` | Tìm hàm Python tại vị trí con trỏ (ngôn ngữ khác dùng `/parse` của AI Service) |
| `src/report.ts` | Hàm thuần: tóm tắt `/health`, chữ trên thanh trạng thái, báo cáo Markdown |
| `src/util.test.ts` | Kiểm thử các hàm thuần (`npm run test:util`) |

## 6. Lịch sử thay đổi

- **0.2.0:** thanh trạng thái (kết nối, số phát hiện theo mức); `/health` chi tiết kèm cảnh báo thiếu mô hình, LLM, sandbox; lệnh **Quét file đang mở** và tùy chọn quét khi lưu; lệnh **Xuất báo cáo quét** (Markdown + JSON, bảng kiểm tra thủ công top 20); đổi `minScore` cập nhật ngay; thông báo quét xong có thời gian và nút xuất báo cáo; lỗi kết nối có nút mở cài đặt.
- **0.1.0:** đa ngôn ngữ (Python, Java, JS/TS), xác nhận giả định trước khi sinh test, `.assistant/rules.md`, Tree View, Quick Fix, đóng gói `.vsix`.
