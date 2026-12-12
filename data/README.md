# Thư mục `data/` — Dữ liệu CVEfixes rút gọn & Lược đồ chuẩn

> **QUAN TRỌNG:** Toàn bộ file dữ liệu (`.parquet`, `.csv`, `.db`, `.sqlite`, `.zip`, `.tar.gz`) **KHÔNG đưa lên Git** (đã chặn trong `.gitignore`). Git chỉ lưu script/notebook tái lập quy trình xử lý trong `data/scripts/`.

---

## 1. Lược đồ dữ liệu chuẩn bắt buộc (10 cột)

Mọi file dữ liệu đã xử lý cuối cùng của nhóm (`data/processed/*.parquet`) phải tuân thủ đúng **10 cột chuẩn** sau (xem chi tiết tại [`docs/04_chuan_output_du_lieu.md`](../docs/04_chuan_output_du_lieu.md)):

| # | Tên cột | Kiểu dữ liệu | Mô tả & Quy ước giá trị |
|---|---|---|---|
| 1 | `id` | `string` | Định danh duy nhất toàn cục cho mỗi mẫu hàm. |
| 2 | `language` | `string` | Ngôn ngữ mục tiêu: `"python"`, `"java"`, `"javascript"`, `"typescript"`. |
| 3 | `code` | `string` | Mã nguồn 1 hàm (UTF-8, không rỗng). |
| 4 | `label` | `int64` | `1` = có lỗ hổng (`before_change`), `0` = an toàn (`after_change`). |
| 5 | `cwe` | `string` | Mã CWE (VD: `"CWE-89"`); `"NONE"` nếu `label == 0`; `"UNKNOWN"` nếu thiếu. |
| 6 | `cve_id` | `string` | Mã CVE (VD: `"CVE-2021-12345"`), `""` nếu không có. |
| 7 | `project` | `string` | URL / tên dự án gốc (dùng để chia `split` theo dự án). |
| 8 | `commit_date` | `string` | Ngày commit chuẩn `"YYYY-MM-DD"` (dùng để chia `split` theo thời gian). |
| 9 | `source` | `string` | Nguồn dữ liệu (`"cvefixes"`, `"securityeval"`, `"pysecdb"`, `"vul4j"`, `"owasp_benchmark"`...). |
| 10 | `split` | `string` | Tập dữ liệu: `"train"`, `"val"`, hoặc `"test"`. |

- **Ghi chú cột phụ `commit_hash`:** Trong 4 file rút gọn từ CVEfixes bên dưới có kèm thêm cột thứ 11 là `commit_hash` để Người 1, 2, 3 **gom cặp hàm `before/after` của cùng một commit vào chung một `split`** (tránh rò rỉ dữ liệu). Sau khi chia `split` xong, lược bỏ cột `commit_hash` để xuất đúng 10 cột chuẩn.

---

## 2. Thống kê bộ dữ liệu rút gọn từ `CVEfixes_v1.0.8`

- **Notebook tái lập trích xuất:** [`data/scripts/p4_cvefixes/cvefixes-extract-3-langs.ipynb`](scripts/p4_cvefixes/cvefixes-extract-3-langs.ipynb)
- **Nguồn gốc:** `CVEfixes_v1.0.8` (Bhandari et al., giấy phép CC BY 4.0 / MIT).
- **Quy tắc lọc sơ bộ (Người 4 – Hiếu):** Bỏ bản ghi `code` rỗng/`NULL` và **lọc bỏ các mẫu `> 20.000` ký tự** nhằm loại sớm các file JS minified/bundle khổng lồ gây tràn RAM (vốn vượt rất xa giới hạn 512 token của UniXcoder).

### Bảng thống kê lọc mẫu `> 20.000` ký tự và phân bố nhãn còn lại

| Ngôn ngữ | Tổng mẫu gốc | Bị lọc (`> 20.000` ký tự) | Mẫu còn lại | `label = 1` (Có lỗi) | `label = 0` (An toàn) | File `.parquet` tương ứng |
|---|---:|---:|---:|---:|---:|---|
| **Python** | 7,568 | 40 (0.53%) | **7,528** | 2,757 | 4,771 | `cvefixes_python.parquet` (4.1 MB) |
| **Java** | 8,387 | 25 (0.30%) | **8,362** | 3,089 | 5,273 | `cvefixes_java.parquet` (3.3 MB) |
| **JavaScript** | 174,928 | 83,535 (47.75%) | **91,392** | 43,397 | 47,995 | `cvefixes_js_ts.parquet` (82.0 MB, gộp JS+TS) |
| **TypeScript** | 2,948 | 5 (0.17%) | **2,943** | 1,036 | 1,907 | *(nằm chung trong `cvefixes_js_ts.parquet`)* |
| **Tổng cộng** | **193,831** | **83,605 (43.13%)** | **110,225** | **50,279** | **59,946** | `cvefixes_all_3langs.parquet` (89.0 MB) |

---

## 3. Hướng dẫn đọc dữ liệu trên Kaggle cho Người 1, 2, 3

Trong Kaggle Notebook của bạn, bấm **Add Input** → gắn output từ notebook/dataset **`cvefixes-extract-3-langs`** của Hiếu, sau đó đọc trực tiếp từ đường dẫn `/kaggle/input/cvefixes-extract-3-langs/cvefixes_reduced/...`:

```python
import pandas as pd

BASE_DIR = "/kaggle/input/cvefixes-extract-3-langs/cvefixes_reduced"

# Người 1 (Bằng) — Python (7,528 mẫu):
df_python = pd.read_parquet(f"{BASE_DIR}/cvefixes_python.parquet")

# Người 2 (Mạnh) — Java (8,362 mẫu):
df_java = pd.read_parquet(f"{BASE_DIR}/cvefixes_java.parquet")

# Người 3 (Bảo) — JavaScript + TypeScript (94,335 mẫu):
df_jsts = pd.read_parquet(f"{BASE_DIR}/cvefixes_js_ts.parquet")

# File tổng hợp 3 nhóm ngôn ngữ (110,225 mẫu — Người 4 đối chiếu):
# df_all = pd.read_parquet(f"{BASE_DIR}/cvefixes_all_3langs.parquet")
```

*(Nếu tải về chạy trên máy local, đặt file vào `data/raw/` và đọc bằng `pd.read_parquet("data/raw/cvefixes_<lang>.parquet")`.)*

> **Lưu ý quan trọng riêng cho Người 3 (Bảo – JS/TS):**
> Dù ngưỡng `> 20.000` ký tự đã loại `47.75%` mẫu JavaScript bundle/minified quá lớn, trong `cvefixes_js_ts.parquet` vẫn còn các hàm/file JS nén (minified) dài `< 20.000` ký tự (chỉ có 1–3 dòng nhưng mỗi dòng dài hàng nghìn ký tự). Khi làm sạch dữ liệu, Bảo cần **lọc thêm các mẫu có độ dài trung bình mỗi dòng quá lớn** (ví dụ `len(code) / max(code.count("\n") + 1, 1) > 300` hoặc có dòng đơn lẻ `> 1000` ký tự) trước khi khử trùng lặp và chia `split`.

Pipeline tái lập cho Người 3 nằm tại [`scripts/p3_js/`](scripts/p3_js/README.md): làm sạch/split, thống kê token, Semgrep baseline và lệnh gọi TF-IDF/fine-tune.
