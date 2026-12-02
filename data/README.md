# Dữ liệu

Dữ liệu KHÔNG nằm trong Git. Nơi lưu:
- Dữ liệu rút gọn và đã xử lý: <link Drive hoặc Kaggle Dataset>
- Checkpoint mô hình: <link>

## Nguồn
- CVEfixes (nguồn chính): <link>, giấy phép: <ghi sau khi kiểm tra>
- Nguồn bổ sung: <ghi khi tìm được>

## Lược đồ chung
id, language, code, label (1=có lỗi, 0=an toàn), cwe, cve_id,
project, commit_date, source, split

## Cách tái tạo
1. Tải file rút gọn về `data/raw/`
2. Chạy <script> để tạo `data/processed/`
(Bổ sung khi có script)