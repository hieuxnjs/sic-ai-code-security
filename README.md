# SIC Code Assistant

Plugin VS Code phát hiện lỗi bảo mật, sinh unit test và gợi ý tối ưu mã nguồn
(Python, Java, JavaScript/TypeScript). Dự án cuối khóa Samsung Innovation Campus.

## Cấu trúc
- `data/`       script xử lý dữ liệu (KHÔNG chứa dữ liệu lớn)
- `ml/`         huấn luyện và đánh giá mô hình
- `notebooks/`  notebook thí nghiệm (mỗi người một thư mục con)
- `ai-service/` AI Service (FastAPI, tree-sitter, Semgrep, sandbox)
- `plugin/`     plugin VS Code
- `docs/`       tài liệu, OpenAPI, báo cáo
- `reports/`    báo cáo kết quả theo tuần
- `tools/`      script tiện ích

## Quy ước làm việc
- Không push thẳng lên `main`. Làm trên nhánh `p1/...`, `p2/...`, `p3/...`, `p4/...` rồi mở pull request.
- Commit nhỏ, thông điệp rõ ràng.
- Không đưa lên Git: dữ liệu, checkpoint mô hình, khóa API, file `.env`.
- Mỗi notebook chỉ một người sửa; xóa output trước khi commit.

## Dữ liệu và mô hình
Lưu ngoài Git, xem `data/README.md`.

## Thành viên
- Người 1: <tên> – dữ liệu Python, plugin
- Người 2: <tên> – dữ liệu Java, tree-sitter, /scan
- Người 3: <tên> – dữ liệu JS/TS, API, LLM, test
- Người 4: <tên> – pipeline mô hình, đóng gói