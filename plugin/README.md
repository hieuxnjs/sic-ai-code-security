# Thư mục `plugin/` — VS Code Extension (TypeScript)

- **Chủ sở hữu:** **Người 1 – Bằng**.
- **Nhiệm vụ theo tuần:**
  - **Tuần 1:** Khung extension "hello world", lệnh `Scan`, gọi `GET /health` của AI Service giả, gạch chân dòng cố định bằng `DiagnosticCollection`.
  - **Tuần 2:** Duyệt file trong workspace (bỏ `node_modules`, `venv`, `.venv`, `target`, `.git`), gửi lô tới `POST /scan`, hiển thị Diagnostics trên nhiều file.
  - **Tuần 3:** Tree View theo file / mức rủi ro, thanh tiến trình (`withProgress`) + nút Hủy, lệnh chuột phải / Quick Fix (`Giải thích lỗi`, `Sinh unit test`, `Gợi ý tối ưu`), màn hình xác nhận JSON giả định ngữ cảnh.
  - **Tuần 4:** Tinh chỉnh thông báo lỗi, hướng dẫn cài đặt, đóng gói bằng `vsce package` ra file `.vsix`.

> **Lưu ý Git:** Không commit `node_modules/`, `out/`, `dist/` và file `*.vsix` lên Git (file `.vsix` bản phát hành đưa vào GitHub Releases hoặc thư mục bàn giao trên Drive).
