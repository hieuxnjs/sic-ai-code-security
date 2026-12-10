# Thư mục `plugin/` — VS Code Extension (TypeScript)

- **Chủ sở hữu:** **Người 1 – Bằng**.
- **Nhiệm vụ theo tuần:**
  - **Tuần 1:** Khung extension "hello world", lệnh `Scan`, gọi `GET /health` của AI Service giả, gạch chân dòng cố định bằng `DiagnosticCollection`.
  - **Tuần 2:** Duyệt file trong workspace (bỏ `node_modules`, `venv`, `.venv`, `target`, `.git`), gửi lô tới `POST /scan`, hiển thị Diagnostics trên nhiều file.
  - **Tuần 3:** Tree View theo file / mức rủi ro, thanh tiến trình (`withProgress`) + nút Hủy, lệnh chuột phải / Quick Fix (`Giải thích lỗi`, `Sinh unit test`, `Gợi ý tối ưu`), màn hình xác nhận JSON giả định ngữ cảnh.
  - **Tuần 4:** Tinh chỉnh thông báo lỗi, hướng dẫn cài đặt, đóng gói bằng `vsce package` ra file `.vsix`.

> **Lưu ý Git:** Không commit `node_modules/`, `out/`, `dist/` và file `*.vsix` lên Git (file `.vsix` bản phát hành đưa vào GitHub Releases hoặc thư mục bàn giao trên Drive).


## Chạy thử bản hello world (Tuần 1)

1. Cài thư viện và biên dịch: `npm install` rồi `npm run compile` (trong thư mục `plugin/`).
2. Bật AI Service giả: `npm run mock` (giữ cửa sổ này mở). Có thể đổi cổng bằng biến môi trường `PORT`.
3. Mở thư mục `plugin/` bằng VS Code, nhấn `F5` để mở cửa sổ *Extension Development Host*.
4. Trong cửa sổ mới, mở một file bất kỳ, nhấn `Ctrl+Shift+P`, chạy **SIC: Scan**. Plugin gọi `GET /health`, rồi gạch chân dòng 1 của file bằng Diagnostics. **SIC: Clear Diagnostics** để xóa.
5. Địa chỉ AI Service đổi ở cài đặt `sic.serviceUrl` (mặc định `http://localhost:8000`).


## Chạy thử plugin (Tuần 1–2)

```bat
cd plugin
npm install
npm run compile
npm run test:util
npm run mock
```

- `npm run mock` bật AI Service **giả** tại `http://localhost:8000` (`/health`, `POST /scan`, `GET /scan/{id}`, `DELETE /scan/{id}`). Mock dùng vài luật regex để thử luồng, **không** dùng mô hình thật. Để cửa sổ này mở.
- Mở thư mục `plugin/` bằng VS Code, nhấn `F5` để mở **Extension Development Host**.
- Trong cửa sổ mới, mở thư mục `samples/python` (File → Open Folder), nhấn `Ctrl+Shift+P`:
  - **SIC: Kiểm tra kết nối AI Service**: gọi `GET /health`.
  - **SIC: Scan Workspace**: duyệt workspace, gửi từng lô file tới `/scan`, hiện tiến độ (có nút Hủy) và gạch chân các dòng đáng ngờ ở nhiều file. Xem danh sách ở tab Problems (`Ctrl+Shift+M`).
  - **SIC: Xóa cảnh báo**: xóa toàn bộ gạch chân.

### Cấu hình (Settings, tìm "SIC")

| Cài đặt | Mặc định | Ý nghĩa |
|---|---|---|
| `sic.serviceUrl` | `http://localhost:8000` | Địa chỉ AI Service |
| `sic.scan.include` | `**/*.py` | File cần quét (ví dụ thêm `**/*.{py,java,js,ts}`) |
| `sic.scan.exclude` | `**/{node_modules,venv,.venv,env,target,.git,__pycache__,dist,build,out,.tox}/**` | Thư mục bỏ qua |
| `sic.scan.maxFiles` / `maxFileKB` | 500 / 200 | Giới hạn số file, dung lượng mỗi file |
| `sic.scan.batchSize` | 20 | Số file mỗi lô gửi tới `/scan` |
| `sic.scan.minScore` | 0.5 | Chỉ hiện phát hiện có điểm từ ngưỡng này |
| `sic.scan.timeoutSeconds` | 300 | Thời gian chờ tối đa mỗi lô |

Mức hiển thị theo điểm: ≥ 0.8 là Error, ≥ 0.5 là Warning, còn lại là Information.

### Hợp đồng API đang giả định

Chưa có `docs/openapi/openapi.yaml`, nên plugin dùng tạm các trường trong `docs/01_tong_quan_he_thong.md`:

- `POST /scan` nhận `{"files": [{"path", "language", "content"}]}` và trả `{"scan_id"}`.
- `GET /scan/{id}` trả `{"status": "running|done|cancelled|failed", "progress": {"done", "total"}, "findings": [...]}`.
- Mỗi `finding`: `file`, `function`, `start_line`, `end_line`, `cwe`, `score`, `source`, `suspicious_lines`, `message`.

Mọi phụ thuộc vào hợp đồng này nằm trong `src/api.ts`; khi OpenAPI v1.0 chốt, chỉ cần chỉnh file đó (và mock nếu cần).
