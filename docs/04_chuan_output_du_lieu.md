# Chuẩn output dữ liệu và báo cáo Tuần 1

*TÀI LIỆU QUY ƯỚC DỮ LIỆU  |  Phiên bản 1.0  |  08/12/2026*

> **Mục đích**
>
> Thống nhất định dạng đầu ra dữ liệu giữa **Người 4** (chuẩn bị CVEfixes rút gọn & pipeline `ml/`) và **Người 1 (Python), Người 2 (Java), Người 3 (JS/TS)** để khi ghép dữ liệu 3 ngôn ngữ và chạy `baseline_tfidf.py`, `train.py`, `evaluate.py` không bị lệch cột, sai kiểu hoặc rò rỉ dữ liệu (data leakage).

---

## 1. Chuẩn bộ file CVEfixes rút gọn (Người 4 – Hiếu → Bằng, Mạnh, Bảo)

- **Code tái lập quy trình:** [`data/scripts/p4_cvefixes/cvefixes-extract-3-langs.ipynb`](../data/scripts/p4_cvefixes/cvefixes-extract-3-langs.ipynb) (trích xuất từ `CVEfixes v1.0.8`, đã lọc bỏ mẫu rỗng và mẫu quá dài `> 20.000` ký tự).
- **Nơi lưu:** Lưu ngoài Git dưới dạng Kaggle Dataset (và Google Drive dự phòng); xem thống kê chi tiết và hướng dẫn đọc file tại [`data/README.md`](../data/README.md). Khi tải về máy đặt tại `data/raw/`.
- **4 file `.parquet` đã xuất sẵn theo ngôn ngữ:**
  - `cvefixes_python.parquet` (7,528 dòng — giao cho **Bằng**)
  - `cvefixes_java.parquet` (8,362 dòng — giao cho **Mạnh**)
  - `cvefixes_js_ts.parquet` (94,335 dòng — giao cho **Bảo**)
  - `cvefixes_all_3langs.parquet` (110,225 dòng — bản gộp thô cho **Hiếu** đối chiếu)
- **11 cột có trong file rút gọn:** `id`, `language`, `code`, `label` (`1` = `before_change`, `0` = sau khi sửa), `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split` (đang để `""`), và cột phụ `commit_hash` (dùng để giữ cặp hàm trước/sau sửa nằm cùng một `split`, sau khi chia tập xong thì lược bỏ cột `commit_hash` để còn đúng 10 cột chuẩn ở mục 2.2).

---

## 2. Chuẩn dữ liệu đã xử lý (Người 1, 2, 3 → Pipeline `ml/`)

### 2.1. Định dạng file và quy ước đặt tên

Dữ liệu đã xử lý **không đưa lên Git**, lưu trên Drive/Kaggle dùng chung và tải về thư mục local `data/processed/`:

| Thành viên | Ngôn ngữ | Tên file chuẩn |
|---|---|---|
| Người 1 (Bằng) | Python | `data/processed/python.parquet` |
| Người 2 (Mạnh) | Java | `data/processed/java.parquet` |
| Người 3 (Bảo) | JavaScript / TypeScript | `data/processed/jsts.parquet` |
| Người 4 (Hiếu — ghép Ngày 7) | Gộp 3 ngôn ngữ | `data/processed/all_languages.parquet` |

- **Định dạng bắt buộc:** `.parquet` (UTF-8, nén snappy mặc định của pandas/pyarrow).
- **Nguồn bổ sung làm tập kiểm tra thêm** (SecurityEval, PySecDB, Vul4J, OWASP Benchmark...): xuất file riêng cùng lược đồ 10 cột bên dưới, đặt tên `data/processed/<language>_external.parquet` với `split = "test"` để không trộn lẫn vào quá trình huấn luyện chính.

### 2.2. Lược đồ 10 cột bắt buộc

Mọi file dữ liệu đầu vào cho `ml/` phải có **đúng tên và đủ 10 cột** sau:

| # | Tên cột | Kiểu dữ liệu | Cho phép rỗng/null | Quy ước giá trị và ví dụ |
|---|---|---|---|---|
| 1 | `id` | `string` | Không | Duy nhất trên toàn bộ dataset gộp. Định dạng: `<language>_<source>_<số_thứ_tự>` (VD: `python_cvefixes_000001`). |
| 2 | `language` | `string` | Không | Chỉ dùng đúng 4 giá trị viết thường: `"python"`, `"java"`, `"javascript"`, `"typescript"`. |
| 3 | `code` | `string` | Không | Mã nguồn **1 hàm**, chuẩn hóa UTF-8, ký tự xuống dòng `\n`, không rỗng. |
| 4 | `label` | `int64` | Không | Chỉ nhận `1` (có lỗ hổng) hoặc `0` (an toàn). Không dùng `True/False` hay chuỗi. |
| 5 | `cwe` | `string` | Không | Dạng `"CWE-<số>"` (VD: `"CWE-89"`). Nếu `label == 0` ghi `"NONE"`; nếu `label == 1` nhưng không rõ CWE ghi `"UNKNOWN"`. |
| 6 | `cve_id` | `string` | Có (`""`) | Dạng `"CVE-YYYY-NNNNN"` nếu có; không có thì để chuỗi rỗng `""` (không để `NaN`). |
| 7 | `project` | `string` | Không | Tên dự án/repo (VD: `"django/django"`), dùng để kiểm tra chia split theo dự án. |
| 8 | `commit_date` | `string` | Có (`""`) | Chuẩn ISO `"YYYY-MM-DD"` (VD: `"2021-05-14"`); thiếu thì để chuỗi rỗng `""`. |
| 9 | `source` | `string` | Không | Tên nguồn viết thường: `"cvefixes"`, `"securityeval"`, `"pysecdb"`, `"vul4j"`, `"owasp_benchmark"`, `"nodejs_extra"`. |
| 10 | `split` | `string` | Không | Chỉ nhận đúng 3 giá trị viết thường: `"train"`, `"val"`, `"test"`. Không dùng `"valid"` hay `"dev"`. |

**Ví dụ 1 dòng dữ liệu hợp lệ (dạng JSON minh họa):**

```json
{
  "id": "java_cvefixes_000142",
  "language": "java",
  "code": "public List<User> findByName(String name) {\n    String sql = \"SELECT * FROM users WHERE name = '\" + name + \"'\";\n    return jdbc.query(sql, mapper);\n}",
  "label": 1,
  "cwe": "CWE-89",
  "cve_id": "CVE-2021-12345",
  "project": "example/shop-app",
  "commit_date": "2021-06-10",
  "source": "cvefixes",
  "split": "train"
}
```

---

## 3. Quy tắc làm sạch và chia split bắt buộc (Chống Data Leakage)

Mỗi thành viên khi tạo file `.parquet` của ngôn ngữ mình phải tuân thủ đầy đủ 5 quy tắc sau:

1. **Làm sạch có ghi chép:** Loại bỏ hàm rỗng, quá ngắn hoặc quá dài (ghi rõ ngưỡng ký tự/dòng và quyết định giữ hay bỏ comment trong báo cáo dữ liệu để tái lập).
2. **Khử trùng lặp TRƯỚC khi chia split:** Chuẩn hóa khoảng trắng đầu/cuối và ký tự xuống dòng, tính mã băm (SHA-256) của `code` và bỏ các mẫu trùng lặp trước khi chia tập.
3. **Chia split theo `project` hoặc `commit_date`:** Không chia ngẫu nhiên (`random split`). Tỉ lệ đề xuất: `70% train / 15% val / 15% test` (hoặc `80 / 10 / 10`).
4. **Cặp hàm trước/sau sửa nằm cùng một split:** Hai phiên bản trước sửa (`label = 1`) và sau sửa (`label = 0`) của cùng một hàm/commit phải thuộc cùng một tập (`train`, `val`, hoặc `test`).
5. **Giữ nguyên tỉ lệ nhãn thật ở `val` và `test`:** Không giảm mẫu nhãn `0` (undersampling) hay nhân bản mẫu nhãn `1` (oversampling) trên `val` và `test`. Việc xử lý mất cân bằng chỉ thực hiện trong `train.py` (trọng số lớp / focal loss) hoặc trên tập `train`.

---

## 4. Chuẩn báo cáo dữ liệu và bảng baseline Tuần 1

Báo cáo dạng Markdown được commit lên Git (qua Pull Request từ nhánh `feat/p1-*`, `feat/p2-*`, `feat/p3-*`, `feat/p4-*`) tại:

- Người 1 (Bằng): `reports/week1/p1_python/data_and_baseline.md`
- Người 2 (Mạnh): `reports/week1/p2_java/data_and_baseline.md`
- Người 3 (Bảo): `reports/week1/p3_js/data_and_baseline.md`
- Người 4 (Hiếu): `reports/week1/p4_model/model_selection_and_pipeline.md`

### Nội dung bắt buộc trong báo cáo của Người 1, 2, 3

1. **Bảng phân bố mẫu (`split × label`):**

| Split | Nhãn 1 (Có lỗi) | Nhãn 0 (An toàn) | Tổng | Tỉ lệ nhãn 1 (%) |
|---|---|---|---|---|
| train | ... | ... | ... | ...% |
| val | ... | ... | ... | ...% |
| test | ... | ... | ... | ...% |
| **Tổng** | ... | ... | ... | ...% |

2. **Thống kê độ dài token (dùng tokenizer của `microsoft/unixcoder-base`):**
   - `min`, `median (p50)`, `p95`, `max`, và **tỉ lệ % hàm vượt quá 512 token**.
3. **Phân bố CWE:** Danh sách Top 5–10 CWE xuất hiện nhiều nhất ở nhãn `1`.
4. **Quy tắc xử lý đã áp dụng:** Ngưỡng lọc độ dài, có giữ comment hay không, tiêu chí chia split (theo dự án hay thời gian), số mẫu bị loại ở bước làm sạch và khử trùng lặp.
5. **Bảng kết quả Baseline trên tập `test`:**

| Phương pháp | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú |
|---|---|---|---|---|---|---|
| Semgrep (E1) | ... | ... | ... | — | — | Bộ luật đã dùng |
| Bandit / ESLint / SpotBugs (E1) | ... | ... | ... | — | — | Nếu có |
| TF-IDF + Random Forest (E2) | ... | ... | ... | ... | ... | Chạy bằng script của Người 4 |

---

## 5. Checklist tự kiểm tra trước khi bàn giao dữ liệu cho Người 4

- [ ] File đúng định dạng `.parquet`, tên đúng quy ước ở mục 2.1, đã tải lên Drive/Kaggle và cập nhật link vào `data/README.md`.
- [ ] Có đủ đúng 10 cột, đúng tên và đúng kiểu dữ liệu (mục 2.2).
- [ ] Không có giá trị `null`/`NaN` ở các cột bắt buộc (`id`, `language`, `code`, `label`, `cwe`, `project`, `source`, `split`).
- [ ] `id` không trùng lặp; `label` chỉ gồm `{0, 1}`; `split` chỉ gồm `{"train", "val", "test"}`.
- [ ] Không có mã băm `code` nào trùng giữa `train` với `val` hoặc `test`.
- [ ] Nếu chia theo `project`: không có `project` nào xuất hiện đồng thời ở `train` và `test`.
- [ ] Không commit file dữ liệu lớn lên Git; đã hoàn thiện báo cáo dữ liệu trong `reports/week1/`.
