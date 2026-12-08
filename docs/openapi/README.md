# Thư mục `docs/openapi/` — Hợp đồng API giữa Plugin và AI Service

- **Phụ trách chính:** **Người 3 – Bảo** (soạn nháp `v0.1` ở Tuần 1; chốt và đóng băng `v1.0` cùng **Hiếu (Người 4)**, **Bằng (Người 1)**, **Mạnh (Người 2)** vào cuối Tuần 2).
- **File chuẩn:** đặt tên `openapi.yaml` (hoặc `openapi.json`) ngay trong thư mục này.
- **Các endpoint cần đặc tả:**
  - `GET /health`
  - `POST /scan`, `GET /scan/{id}`, `DELETE /scan/{id}`
  - `POST /explain`, `POST /tests`, `POST /performance`

> Sau khi đóng băng `v1.0` ở cuối Tuần 2, chỉ được bổ sung trường tùy chọn (backward-compatible), không tự ý đổi tên trường đang dùng để tránh làm gãy Plugin của Người 1.
