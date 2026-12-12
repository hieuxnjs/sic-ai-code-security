# Báo cáo Dữ liệu & Baseline Tuần 1 — Ngôn ngữ Java (Người 2 – Mạnh)

*Ngày tạo:* `2026-12-09` | *Seed cố định:* `SEED = 42` | *Nguồn gốc:* `CVEfixes v1.0.8` (`cvefixes_java.parquet`)

---

## 1. Bảng phân bố mẫu (`split × label`)

| Split | Số dự án (`project`) | Nhãn 1 (Có lỗi) | Nhãn 0 (An toàn) | Tổng | Tỉ lệ nhãn 1 (%) |
|---|---:|---:|---:|---:|---:|
| `train` | 199 | 1,907 | 3,048 | 4,955 | 38.49% |
| `val` | 39 | 456 | 931 | 1,387 | 32.88% |
| `test` | 39 | 456 | 921 | 1,377 | 33.12% |
| **Tổng** | **277** | **2,819** | **4,900** | **7,719** | **36.52%** |

---

## 2. Thống kê độ dài Token (`microsoft/unixcoder-base`)

Độ dài được đo bằng tokenizer gốc của `microsoft/unixcoder-base` (kèm special tokens `<s>`, `</s>`, không cắt cụt):

| Chỉ số | Giá trị (token) |
|---|---:|
| `min` | 11 |
| `median (p50)` | 137 |
| `mean` | 251.4 |
| `p95` | 842 |
| `max` | 5,853 |
| **Số hàm vượt `512` token** | **860 / 7,719 (11.14%)** |

---

## 3. Phân bố Top 10 mã lỗi CWE (ở các mẫu `label = 1`)

| Hạng | Mã CWE | Số mẫu (`label = 1`) | Tỉ lệ trên tổng mẫu lỗi (%) |
|---:|---|---:|---:|
| 1 | `CWE-502` | 388 | 13.76% |
| 2 | `CWE-611` | 318 | 11.28% |
| 3 | `CWE-89` | 253 | 8.97% |
| 4 | `CWE-22` | 185 | 6.56% |
| 5 | `CWE-79` | 183 | 6.49% |
| 6 | `UNKNOWN` | 162 | 5.75% |
| 7 | `CWE-287` | 142 | 5.04% |
| 8 | `CWE-74` | 140 | 4.97% |
| 9 | `CWE-668` | 108 | 3.83% |
| 10 | `CWE-918` | 99 | 3.51% |

*(Ghi chú: Toàn bộ mẫu an toàn `label = 0` đã được gán `cwe = "NONE"`. Các chuỗi CWE ghép dạng `NVD-CWE-Other,CWE-79` được trích xuất về mã chuẩn `CWE-79`; các mẫu `NVD-CWE-noinfo` / `NVD-CWE-Other` không có số CWE cụ thể được chuẩn hóa thành `"UNKNOWN"`).*

---

## 4. Quy tắc làm sạch, khử trùng lặp và chia Split đã áp dụng

1. **Chuẩn hóa mã nguồn & Giữ comment:**
   - Chuẩn hóa ký tự xuống dòng (`\r\n`, `\r` $\rightarrow$ `\n`) và cắt khoảng trắng thừa ở hai đầu, **giữ nguyên comment** bên trong thân hàm.
   - **Lọc hàm quá ngắn:** Loại bỏ các hàm có độ dài `< 20` ký tự hoặc `< 3` dòng (đa số là getter/setter 1–2 dòng không mang ngữ cảnh lỗ hổng).
2. **Khử trùng lặp SHA-256 TRƯỚC khi chia split (Chống Data Leakage & Nhiễu nhãn):**
   - Phát hiện **`155` mã băm hàm** (tương ứng `332` dòng) có nội dung code giống hệt nhau 100% nhưng vừa xuất hiện với `label = 1` vừa xuất hiện với `label = 0` (do commit đổi tên file/dịch dòng nhưng thân hàm không đổi trong CVEfixes). Đã loại bỏ hoàn toàn nhóm mâu thuẫn nhãn này để tránh nhiễu ground-truth.
   - Loại bỏ thêm **`214` dòng** trùng mã băm cùng nhãn.
3. **Thống kê số lượng mẫu qua từng bước lọc:**
   - Tổng số dòng ban đầu (`cvefixes_java.parquet`): **`8,362`**
   - Bị loại do quá ngắn (`< 3` dòng hoặc `< 20` ký tự): **`97`**
   - Bị loại do trùng code nhưng mâu thuẫn nhãn (`0` vs `1`): **`332`**
   - Bị loại do trùng code cùng nhãn (SHA-256): **`214`**
   - **Còn lại đưa vào chia tập (`data/processed/java.parquet`):** **`7,719`** mẫu sạch.
4. **Chiến lược chia Split (`70% train / 15% val / 15% test`):**
   - Chia theo **`project`** (cố định `SEED = 42`), đảm bảo không có bất kỳ `project` hay `commit_hash` (cặp hàm trước/sau sửa) nào xuất hiện ở hai tập khác nhau.
   - Giữ nguyên phân bố nhãn tự nhiên của từng dự án trên `val` và `test` (không oversample/undersample).

---

## 5. Kết quả Baseline trên tập `test`

> Đánh giá chỉ thực hiện một lần trên tập `test` (`1,377` mẫu). Mỗi phương thức Java rời được bọc vào một class hợp lệ `public class Sample_<idx> { ... }` để bộ phân tích cú pháp Java của Semgrep đọc được cây AST.

| Phương pháp | Precision | Recall | F1 | ROC-AUC | PR-AUC | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| **Semgrep (E1)** | **0.8857** | **0.0680** | **0.1263** | — | — | Semgrep `1.188.0`, bộ luật: `p/java`, `p/security-audit`, `p/owasp-top-ten` |
| **TF-IDF + Random Forest (E2)** | **0.3386** | **0.9912** | **0.5047** | **0.6240** | **0.5294** | `ml/tfidf_baseline.py` (`SEED=42`, ngưỡng `0.15` chọn trên `val` với `min_recall=0.75`; CM test: `TN=38, FP=883, FN=4, TP=452`) |

### Ma trận nhầm lẫn (Confusion Matrix) của Semgrep (E1) trên tập `test`

- **True Positive (TP — Bắt đúng hàm lỗi):** `31`
- **False Positive (FP — Báo nhầm hàm an toàn):** `4`
- **True Negative (TN — Nhận diện đúng hàm an toàn):** `917`
- **False Negative (FN — Bỏ sót hàm lỗi):** `425`
- *(Tổng số hàm bị Semgrep gắn cờ trên tập `test`: `35` / `1377`; số hàm cảnh báo cú pháp cục bộ khi bọc class: `6`).*

**Nhận xét sơ bộ Baseline E1 (Semgrep):**
- Semgrep quét theo mẫu luật tĩnh ở mức từng hàm đơn lẻ (thiếu ngữ cảnh liên hàm/liên file và import đầy đủ) nên **Recall đạt mức thấp (`0.0680`)** — bỏ sót nhiều lỗ hổng logic/ngữ nghĩa trong dữ liệu thực tế CVEfixes. Đây chính là động lực để nhóm kết hợp fine-tune mô hình ngữ nghĩa **UniXcoder** ở Tuần 2 và **Ensemble** ở Tuần 3 nhằm cải thiện Recall.

---

## 6. Checklist tự kiểm tra bàn giao dữ liệu (`data/processed/java.parquet`)

- [x] Định dạng `.parquet` nén chuẩn, đúng tên `data/processed/java.parquet` (không commit file dữ liệu lên Git).
- [x] Đủ đúng 10 cột chuẩn (`id`, `language`, `code`, `label`, `cwe`, `cve_id`, `project`, `commit_date`, `source`, `split`), đã bỏ cột phụ `commit_hash`.
- [x] Không có `null`/`NaN` ở bất kỳ cột nào; `label` đúng kiểu `int64` chỉ gồm `{0, 1}`.
- [x] `id` duy nhất toàn cục (`java_cvefixes_000001` .. `java_cvefixes_007719`).
- [x] Không có mã băm SHA-256 `code` nào trùng nhau trên toàn bộ dataset và giữa `train` / `val` / `test`.
- [x] Không có `project` hay `commit_hash` nào xuất hiện đồng thời ở hai tập khác nhau.
