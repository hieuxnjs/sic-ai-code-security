# Báo cáo Tuần 4: kiểm thử hệ thống và độ trễ LLM

*Người thực hiện: [tên] · Ngày: [dd/12/2026] · Commit AI Service: [git rev-parse --short HEAD]*

## 1. Mục tiêu

Kiểm tra AI Service và plugin xử lý đúng các ca biên trước khi chốt tính năng (25/12), và đo độ trễ thật của các lệnh dùng LLM.

## 2. Môi trường

| Mục | Giá trị |
|---|---|
| Máy | [CPU, RAM, Windows 10/11] |
| AI Service | Docker Desktop, `docker compose up -d`, giới hạn RAM 4 GB |
| Mô hình | UniXcoder Python + Java (CPU); JS/TS chỉ Semgrep |
| LLM | [gemini-3.5-flash-lite], gói [miễn phí / trả phí] |
| Sandbox | image `sic-sandbox-python:latest` |

## 3. Cách chạy

```bat
:: Ca biên + độ trễ qua HTTP (service đang chạy)
python ai-service\tools\system_check.py --llm-runs 5 --llm-sleep 5
:: Giả lập LLM lỗi bên trong container (không tốn hạn mức)
docker compose cp ai-service\tools\llm_failure_check.py ai-service:/tmp/llm_failure_check.py
docker compose exec -w /srv/ai-service ai-service python /tmp/llm_failure_check.py
```

## 4. Kết quả ca biên

[Dán bảng "| Ca | Kết quả | Ghi chú |" từ `outputs/system_check/system_check_*.md`.]

## 5. LLM lỗi và hết hạn mức

[Dán bảng từ `llm_failure_check.py`.] Kết luận: [AI Service trả 429/503 kèm thông báo rõ; quét vẫn chạy khi LLM lỗi.]

Kiểm tra thủ công trên plugin (đánh dấu khi đã thử):

- [ ] Xóa `LLM_API_KEY`, khởi động lại service: bấm "Giải thích" hiện thông báo lỗi rõ, không treo
- [ ] Hủy quét bằng nút Hủy trên thông báo tiến trình: dừng trong [..] giây, cảnh báo cũ vẫn giữ
- [ ] Tắt Docker Desktop khi đang quét: thanh trạng thái chuyển nền vàng, có nút "Mở cài đặt"
- [ ] Mở file lỗi cú pháp và lưu với `sic.scan.onSave` bật: không báo lỗi, không treo

## 6. Độ trễ

[Dán bảng "Độ trễ LLM" từ `system_check_*.md`.]

| Chỉ số | Giá trị |
|---|---|
| Quét project lớn ([..] file, [..] hàm) | [..] s, [..] hàm/giây |
| Một lô 20 file | trung bình [..] ms, tối đa [..] ms |
| `/explain` trung bình / p95 | [..] / [..] ms |
| `/tests` (sinh + chạy sandbox) trung bình / p95 | [..] / [..] ms |

## 7. Lỗi phát hiện và cách xử lý

| # | Mô tả | Mức | Trạng thái |
|---|---|---|---|
| 1 | [..] | [cao/trung bình/thấp] | [đã sửa ở commit .. / chưa sửa] |

## 8. Kết luận và việc tiếp theo

- [Các ca biên đạt / không đạt.]
- [Độ trễ có đủ cho demo trực tiếp không; nếu `/tests` > 20 s thì gọi trước để có cache khi demo.]
- [Việc còn lại trước 25/12.]
