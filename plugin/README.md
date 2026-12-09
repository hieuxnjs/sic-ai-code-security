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


## Chạy thử bản hello world (Tuần 1)

```bat
cd plugin
npm install
npm run compile
npm run mock
```

- `npm run mock` bật AI Service giả tại `http://localhost:8000` (chỉ có `GET /health`). Để cửa sổ này mở.
- Mở thư mục `plugin/` bằng VS Code, nhấn `F5` để mở **Extension Development Host**.
- Trong cửa sổ mới, mở một file bất kỳ, nhấn `Ctrl+Shift+P`, chạy **SIC: Scan**:
  - Có AI Service: hiện thông báo "sẵn sàng" và dòng 1 của file bị gạch chân vàng.
  - Không có AI Service: hiện thông báo lỗi dễ hiểu.
- **SIC: Xóa cảnh báo** để xóa gạch chân. Đổi địa chỉ dịch vụ trong Settings: `sic.serviceUrl`.
