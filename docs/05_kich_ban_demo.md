# Kịch bản demo (5–7 phút)

Người trình bày: Người 1 điều khiển máy, Người 4 nói phần kiến trúc và số liệu. Mỗi bước có **dự phòng** để demo không phụ thuộc mạng.

## Chuẩn bị (trước giờ demo 30 phút)

| Việc | Lệnh / thao tác | Kiểm tra |
|---|---|---|
| Bật Docker Desktop, chạy AI Service | `docker compose up -d` | `curl http://localhost:8000/health`: 4 mục `true` |
| Mở VS Code tại `samples/` | `code samples` | Thanh trạng thái hiện **SIC** |
| Chạy thử 1 lần để làm nóng cache và mô hình | **SIC: Scan Workspace** | Lần quét sau nhanh hơn rõ rệt |
| Gọi thử LLM 1 lần cho đúng 3 hàm sẽ demo | Giải thích `get_user_by_name`, Sinh test `apply_discount`, Gợi ý tối ưu `find_duplicates` | AI Service cache theo mã băm hàm: khi demo trả kết quả ngay, kể cả mạng chập chờn |
| Xóa kết quả cũ | **SIC: Xóa cảnh báo** | View SIC trống |
| Mở sẵn video dự phòng và slide số liệu | | |
| Tắt thông báo hệ điều hành, phóng to font VS Code (Ctrl +) | | |

## Kịch bản

| Thời gian | Bước | Thao tác | Lời dẫn gợi ý | Dự phòng |
|---|---|---|---|---|
| 0:00–0:45 | 1. Bối cảnh | Slide 1–2 | "Dev thường chỉ phát hiện lỗ hổng khi review hoặc khi bị tấn công. Plugin của nhóm quét ngay trong VS Code, kết hợp luật Semgrep và mô hình UniXcoder fine-tune trên các bản sửa lỗ hổng thật từ CVEfixes." | |
| 0:45–2:00 | 2. Quét cả project | Bấm **SIC: Scan Workspace**. Chỉ thanh tiến trình, nút Hủy | "Plugin gửi code theo lô tới AI Service chạy local. Semgrep trả về trước, mô hình chấm điểm sau, kết quả hiện dần." | Video đoạn 1; ảnh chụp kết quả |
| 2:00–2:45 | 3. Đọc kết quả | Mở view **SIC**, đổi nhóm theo mức rủi ro, bấm `get_user_by_name` | "Mỗi cảnh báo có CWE, điểm và nguồn. 'Cả hai' nghĩa là luật và mô hình cùng đồng ý, Precision của nhóm này khoảng 0,9. Hàm `_safe` bên cạnh không bị báo." Rê chuột lên dòng bị gạch chân | |
| 2:45–3:30 | 4. Giải thích lỗi | Bóng đèn Quick Fix → **Giải thích hàm / lỗi này** | "Chỉ khi dev bấm, mã của đúng hàm này mới được gửi tới LLM, sau khi hỏi xác nhận và lọc chuỗi bí mật." | Kết quả đã cache; ảnh chụp |
| 3:30–5:00 | 5. Sinh unit test | Mở `pricing.py`, chuột phải trong `apply_discount` → **Sinh unit test cho hàm này**. Xem bảng giả định, bấm xác nhận | "LLM suy ra giả định trước, dev xác nhận rồi mới sinh test. File `.assistant/rules.md` nói phần trăm giảm phải từ 0 đến 100. Test chạy trong Docker không có mạng, và bắt được lỗi: giảm 150% cho ra giá âm." | Video đoạn 2 |
| 5:00–5:30 | 6. Gợi ý tối ưu | Chuột phải `find_duplicates` → **Gợi ý tối ưu hàm này** | "Hai vòng lặp lồng nhau O(n²); gợi ý dùng set để còn O(n)." | Ảnh chụp |
| 5:30–6:30 | 7. Số liệu | Slide bảng đánh giá | "Python: mô hình Recall 0,74, F1 0,56, so với Semgrep Recall 0,02. Java: ROC-AUC 0,73. JS/TS: mô hình chưa học được (ROC-AUC 0,50) nên nhóm chỉ dùng Semgrep và trình bày trung thực." | |
| 6:30–7:00 | 8. Hạn chế, hướng phát triển | Slide cuối | "Precision còn thấp (khoảng 0,46), nhãn mức hàm của CVEfixes nhiều nhiễu; hướng tới: thêm ngữ cảnh liên hàm, thêm luật Semgrep, mô hình chung 3 ngôn ngữ." | |

## Nếu có sự cố

| Sự cố | Xử lý trong lúc demo |
|---|---|
| Thanh trạng thái báo "SIC: chưa kết nối" | `docker compose up -d`, chờ 20 giây, bấm thanh trạng thái để kiểm tra lại. Quá 1 phút thì chuyển sang video |
| LLM báo "tạm thời không khả dụng" (mất mạng, hết hạn mức) | Nói rõ: "luồng quét vẫn chạy độc lập với LLM", rồi chiếu ảnh chụp kết quả đã lưu |
| Quét chậm | Bấm **Hủy** để chứng minh hủy giữa chừng, rồi dùng **SIC: Quét file đang mở** trên `vulnerable_app.py` |
| Máy demo treo | Chiếu video đầy đủ |

## Danh sách quay video dự phòng

1. Đoạn 1 (khoảng 60 giây): Scan Workspace từ đầu đến khi có kết quả, mở view SIC.
2. Đoạn 2 (khoảng 90 giây): Giải thích lỗi `get_user_by_name`, sinh test `apply_discount` (thấy giả định, kết quả FAIL), gợi ý tối ưu `find_duplicates`.
3. Đoạn 3 (khoảng 30 giây): tắt AI Service, plugin báo lỗi dễ hiểu; bật lại, quét tiếp được.

Quay bằng OBS hoặc Xbox Game Bar (Win + G), độ phân giải 1080p, phóng to font VS Code.

## Câu hỏi hội đồng có thể hỏi

| Câu hỏi | Ý trả lời |
|---|---|
| Vì sao không chỉ dùng Semgrep? | Semgrep chính xác nhưng chỉ bắt 2–7% lỗ hổng thật; mô hình bắt được khoảng 74–79% với Precision khoảng 0,46. Kết hợp cho cả độ phủ và một nhóm cảnh báo rất đáng tin. |
| Code của dev có bị gửi ra ngoài không? | Quét chạy hoàn toàn local. Chỉ gửi đúng một hàm tới LLM khi dev bấm, sau khi xác nhận và lọc bí mật. Khóa API nằm ở AI Service. |
| Chạy test do LLM sinh có nguy hiểm không? | Chạy trong container Docker: không mạng, chỉ đọc, giới hạn RAM/CPU/số tiến trình, bỏ hết quyền, có thời gian chờ. |
| Vì sao JS/TS kém? | 86% dữ liệu JS thô là code minified; còn khoảng 11 nghìn hàm, nhãn nhiễu, lỗi JS thường nằm ở luồng dữ liệu qua nhiều hàm. Nhóm báo cáo trung thực và chỉ dùng Semgrep. |
| Ngưỡng 0,46 chọn thế nào? | Chọn trên tập val sao cho Recall >= 0,75, tập test chỉ chạy một lần. |
