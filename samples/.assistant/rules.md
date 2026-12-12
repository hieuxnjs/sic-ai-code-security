# Quy tắc nghiệp vụ (plugin SIC gửi kèm khi sinh unit test)

- Giá (`price`) phải >= 0. Giá âm là đầu vào không hợp lệ và phải báo lỗi `ValueError`.
- Phần trăm giảm giá (`percent`) nằm trong khoảng 0 đến 100. Ngoài khoảng này phải báo lỗi `ValueError`.
- Giá sau giảm không bao giờ âm và được làm tròn 2 chữ số thập phân.
- Không gọi mạng hay cơ sở dữ liệu thật trong unit test; dùng mock nếu cần.
