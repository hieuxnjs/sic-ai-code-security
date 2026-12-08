# Thư mục `data/` — Dữ liệu CVEfixes rút gọn & Script xử lý

> **QUAN TRỌNG:** Toàn bộ file dữ liệu (`.parquet`, `.csv`, `.db`, `.sqlite`, `.zip`, `.gz`) **KHÔNG đưa lên Git** (đã chặn trong `.gitignore`). Git chỉ lưu **notebook/script tái lập quy trình xử lý** trong `data/scripts/`.

---

## 1. Cấu trúc thư mục `data/`

```
data/
├── raw/                  # [Local - Git ignored] Đặt các file cvefixes_*.parquet tải về từ Kaggle
├── processed/            # [Local - Git ignored] Đặt python.parquet, java.parquet, jsts.parquet, all_languages.parquet
└── scripts/              # [Git tracked] Code trích xuất, làm sạch, khử trùng lặp, chia split
    ├── p1_python/        # Người 1 (Bằng): xử lý dữ liệu Python
    ├── p2_java/          # Người 2 (Mạnh): xử lý dữ liệu Java
    ├── p3_js/            # Người 3 (Bảo): xử lý dữ liệu JS/TS
    └── p4_cvefixes/      # Người 4 (Hiếu): trích xuất CVEfixes rút gọn & gộp dữ liệu
        └── cvefixes-extract-3-langs.ipynb   # Bằng chứng tái lập trích xuất CVEfixes v1.0.8 trên Kaggle
```

---

## 2. Nguồn dữ liệu & Nơi lưu trữ dùng chung

- **Nguồn gốc:** **CVEfixes v1.0.8** (Bhandari et al., *CVEfixes: Automated Collection of Vulnerabilities and Their Fixes from Open-Source Software*, PROMISE 2021 — bản phân phối `starsofchance/CVEfixes_v1.0.8`, SQLite DB gốc ~49 GB).
- **Giấy phép:** Dataset phát hành theo **CC BY 4.0** (script thu thập theo MIT; mã nguồn từng mẫu tuân theo giấy phép kho mã nguồn mở gốc).
- **Link Kaggle Dataset rút gọn (Người 4 – Hiếu đã trích xuất):** `<điền URL Kaggle Dataset của nhóm, VD: https://www.kaggle.com/datasets/<username>/cvefixes-reduced-3langs>`
- **Link Google Drive dự phòng & Checkpoint:** `<điền link Drive nếu có>`

### Danh sách 4 file `.parquet` trong bộ CVEfixes rút gọn

| Tên file | Dung lượng | Tổng số mẫu | Người nhận & sử dụng |
|---|---:|---:|---|
| `cvefixes_python.parquet` | 4.1 MB | 7,528 | **Người 1 – Bằng** (làm sạch, khử trùng, chia split Python) |
| `cvefixes_java.parquet` | 3.3 MB | 8,362 | **Người 2 – Mạnh** (làm sạch, khử trùng, chia split Java) |
| `cvefixes_js_ts.parquet` | 82.0 MB | 94,335 | **Người 3 – Bảo** (làm sạch, khử trùng, chia split JS/TS) |
| `cvefixes_all_3langs.parquet` | 89.0 MB | 110,225 | **Người 4 – Hiếu** (bản gộp thô 3 ngôn ngữ để đối chiếu) |

---

## 3. Thống kê kết quả trích xuất CVEfixes v1.0.8 (chạy trên Kaggle)

### 3.1. Quy tắc lọc sơ bộ ở bước trích xuất (Người 4)
1. Chỉ giữ 4 ngôn ngữ trong bảng `file_change`: `Python`, `Java`, `JavaScript`, `TypeScript`.
2. Loại bỏ bản ghi có `code IS NULL` hoặc chuỗi rỗng (`LENGTH(TRIM(code)) == 0`).
3. **Loại bỏ mẫu quá dài `> 20.000` ký tự (`LENGTH(code) <= 20000`):** Giúp tránh tràn RAM và loại sớm các file mã nguồn gộp/minified bất thường (với giới hạn `512` token của UniXcoder, 20.000 ký tự đã vượt xa kích thước một hàm thông thường).

**Thống kê số mẫu bị loại bởi ngưỡng `> 20.000` ký tự:**

| Ngôn ngữ gốc | Tổng số dòng (`code IS NOT NULL`) | Số mẫu bị loại (`> 20.000` ký tự) | Tỉ lệ bị loại (%) | Nhận xét |
|---|---:|---:|---:|---|
| Java | 8,387 | 25 | 0.30% | Không đáng kể |
| JavaScript | 174,928 | 83,535 | **47.75%** | Đa số là file bundle / minified (`.min.js`, vendor, webpack) bị ghi nhận thành 1 hàm cực dài |
| Python | 7,568 | 40 | 0.53% | Không đáng kể |
| TypeScript | 2,948 | 5 | 0.17% | Không đáng kể |

> **Lưu ý cho Người 3 (Bảo):** Dù đã lọc ngưỡng `> 20.000` ký tự, trong `cvefixes_js_ts.parquet` vẫn có thể còn các đoạn JS minified dài `< 20.000` ký tự (ít dòng nhưng mỗi dòng hàng nghìn ký tự). Khi làm sạch ở bước tiếp theo nên kiểm tra thêm độ dài trung bình mỗi dòng để lọc sạch code minified.

### 3.2. Phân bố số mẫu theo Ngôn ngữ × Nhãn (sau lọc sơ bộ)

Nhãn được ánh xạ trực tiếp từ trường `before_change` của bảng `method_change`:
- `label = 1`: Hàm **trước khi sửa** (`before_change = True` → có lỗ hổng).
- `label = 0`: Hàm **sau khi sửa** (`before_change = False` → đã vá lỗi / an toàn).

| `language` | `label = 0` (An toàn) | `label = 1` (Có lỗi) | Tổng cộng | Tỉ lệ `label = 1` (%) |
|---|---:|---:|---:|---:|
| `python` | 4,771 | 2,757 | **7,528** | 36.62% |
| `java` | 5,273 | 3,089 | **8,362** | 36.94% |
| `javascript` | 47,995 | 43,397 | **91,392** | 47.48% |
| `typescript` | 1,907 | 1,036 | **2,943** | 35.20% |
| **Tổng (All)** | **59,946** | **50,279** | **110,225** | **45.61%** |

*(Ghi chú: `javascript` và `typescript` được xuất chung trong file `cvefixes_js_ts.parquet` với tổng `94,335` dòng: `49,902` nhãn `0` và `44,433` nhãn `1`).*

---

## 4. Cấu trúc cột của file rút gọn & Hướng dẫn đọc cho Người 1, 2, 3

### 4.1. Các cột có sẵn trong 4 file `cvefixes_*.parquet` (11 cột)

| Cột | Nội dung hiện tại trong file rút gọn | Việc Người 1, 2, 3 cần làm tiếp khi tạo `data/processed/*.parquet` |
|---|---|---|
| `id` | `"cvefixes_<method_change_id>"` | Chuẩn hóa hoặc giữ đảm bảo duy nhất toàn cục |
| `language` | `"python"`, `"java"`, `"javascript"`, `"typescript"` | Giữ nguyên |
| `code` | Mã nguồn hàm (`<= 20.000` ký tự) | Làm sạch sâu hơn (hàm quá ngắn, minified...), khử trùng lặp SHA-256 **trước** khi chia split |
| `label` | `1` (có lỗi) hoặc `0` (an toàn), kiểu `int` | Giữ nguyên kiểu `int64` |
| `cwe` | Mã CWE (có thể ghép nhiều mã `"CWE-79,CWE-89"` hoặc `"Unknown"`) | Chuẩn hóa theo [`docs/04_chuan_output_du_lieu.md`](../docs/04_chuan_output_du_lieu.md) (nhãn `0` → `"NONE"`, nhãn `1` thiếu CWE → `"UNKNOWN"`) |
| `cve_id` | Mã CVE (`"CVE-YYYY-NNNNN"`) | Điền `""` nếu gặp `null` |
| `project` | URL kho mã nguồn (`repo_url`) | Dùng làm khóa nhóm khi chia `split` theo dự án để không rò rỉ dữ liệu |
| `commit_date` | Thời gian commit gốc | Chuẩn hóa về `"YYYY-MM-DD"` (dùng nếu chia `split` theo thời gian) |
| `source` | `"CVEfixes_v1.0.8"` | Chuẩn hóa về `"cvefixes"` (hoặc giữ thống nhất theo quy ước nhóm) |
| `split` | `""` (đang để trống) | Điền `"train"`, `"val"`, `"test"` sau khi chia tập |
| `commit_hash` | Mã băm commit sửa lỗi *(cột phụ hỗ trợ)* | Dùng để đảm bảo **cặp hàm trước/sau sửa của cùng `commit_hash` nằm cùng một `split`**, sau đó bỏ cột này khi xuất 10 cột chuẩn |

### 4.2. Hướng dẫn đọc file trên Kaggle Notebook (cho Bằng, Mạnh, Bảo)

1. Mở Kaggle Notebook mới của bạn → ở cột bên phải bấm **Add Input** → tìm Dataset CVEfixes rút gọn do **Hiếu** chia sẻ (ví dụ slug dataset là `cvefixes-reduced-3langs`).
2. Đọc trực tiếp bằng `pandas` (không cần giải nén):

```python
import pandas as pd

# Thay <ten-dataset-kaggle> bằng tên thư mục hiển thị trong /kaggle/input/
KAGGLE_INPUT_DIR = "/kaggle/input/cvefixes-reduced-3langs"

# Người 1 (Bằng) đọc file Python:
df_py = pd.read_parquet(f"{KAGGLE_INPUT_DIR}/cvefixes_python.parquet")

# Người 2 (Mạnh) đọc file Java:
# df_java = pd.read_parquet(f"{KAGGLE_INPUT_DIR}/cvefixes_java.parquet")

# Người 3 (Bảo) đọc file JS/TS:
# df_jsts = pd.read_parquet(f"{KAGGLE_INPUT_DIR}/cvefixes_js_ts.parquet")

print(df_py.info())
print(df_py["label"].value_counts())
```

### 4.3. Hướng dẫn đọc file trên máy Local

1. Tải file `.parquet` của ngôn ngữ bạn phụ trách về thư mục `data/raw/` (thư mục này đã được `.gitignore` tự động bỏ qua, không lo bị đẩy nhầm lên GitHub).
2. Đọc trong script Python (`cần cài pyarrow`: `pip install pandas pyarrow`):

```python
import pandas as pd

df = pd.read_parquet("data/raw/cvefixes_python.parquet")  # hoặc cvefixes_java / cvefixes_js_ts
```
3. Sau khi làm sạch, khử trùng lặp và chia `split`, lưu kết quả 10 cột chuẩn vào `data/processed/` theo đúng [`docs/04_chuan_output_du_lieu.md`](../docs/04_chuan_output_du_lieu.md).
