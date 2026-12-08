# Thư mục `data/` — Script xử lý dữ liệu

> **QUAN TRỌNG:** Dữ liệu lớn (`.parquet`, `.sqlite`, `.db`, `.zip`, file CSV dữ liệu) **KHÔNG đưa lên Git** (đã chặn trong `.gitignore`). Chỉ commit các **script xử lý dữ liệu** vào `data/scripts/`.

## 1. Nơi lưu dữ liệu & checkpoint dùng chung (ngoài Git)
- **Dữ liệu CVEfixes rút gọn & dữ liệu đã xử lý:** `<điền link Google Drive / Kaggle Dataset>`
- **Checkpoint mô hình huấn luyện:** `<điền link Google Drive / Kaggle>`

## 2. Cấu trúc thư mục `data/`
```
data/
├── raw/                  # [Local - Git ignored] Đặt CVEfixes rút gọn và dataset gốc tải về
├── processed/            # [Local - Git ignored] Đặt python.parquet, java.parquet, jsts.parquet, all_languages.parquet
└── scripts/              # [Git tracked] Script lọc, làm sạch, khử trùng lặp, chia split
    ├── p1_python/        # Người 1 (Bằng): xử lý dữ liệu Python
    ├── p2_java/          # Người 2 (Mạnh): xử lý dữ liệu Java
    ├── p3_js/            # Người 3 (Bảo): xử lý dữ liệu JS/TS
    └── p4_cvefixes/      # Người 4 (Hiếu): trích xuất CVEfixes rút gọn & gộp dữ liệu 3 ngôn ngữ
```

## 3. Nguồn dữ liệu & Giấy phép
- **CVEfixes (nguồn chính):** `<link>`, giấy phép: `<ghi sau khi kiểm tra>`
- **Nguồn bổ sung (kiểm tra thêm):**
  - Python (SecurityEval, PySecDB): `<ghi link & giấy phép>`
  - Java (Vul4J, OWASP Benchmark): `<ghi link & giấy phép>`
  - JS/TS: `<ghi link & giấy phép>`

## 4. Lược đồ 10 cột bắt buộc
Xem quy định đầy đủ tại [`docs/04_chuan_output_du_lieu.md`](../docs/04_chuan_output_du_lieu.md):
`id`, `language`, `code`, `label` (`1`=có lỗi, `0`=an toàn), `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split` (`train`/`val`/`test`).
