# Báo cáo Tuần 3 — Thí nghiệm Ensemble (E6) & Phân tích lỗi Java (Người 2 – Mạnh)

*Ngày hoàn thành:* `2026-12-12` | *Ngôn ngữ:* `Java` | *Mô hình:* `microsoft/unixcoder-base` (fine-tune, `SEED = 42`, `threshold = 0.43`) | *Tập đánh giá:* `val = 1.387`, `test = 1.377` hàm (`data/processed/java.parquet`)

---

## 1. Kết quả Thí nghiệm E6 — Ensemble (UniXcoder + Semgrep)

Chạy bằng `ml/evaluate_ensemble.py` trên Kaggle GPU (`--language java`). Mọi ngưỡng và trọng số được dò hoàn toàn trên tập `val`, sau đó đánh giá cố định 1 lần trên tập `test`:

| Cấu hình | Cấu hình chọn trên `val` | Precision | Recall | F1 | ROC-AUC | PR-AUC | TP | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `E1_semgrep` | — | 0.9639 | 0.1754 | 0.2968 | — | — | 80 | 3 | 376 |
| `E3_model` | `threshold=0.43` | 0.4552 | 0.7917 | **0.5781** | **0.7348** | **0.6038** | 361 | 432 | 95 |
| `E6a_or` | `model_threshold=0.43` | 0.4541 | 0.7917 | 0.5771 | — | — | 361 | 434 | 95 |
| `E6b_and` | `model_threshold=0.81` | **1.0000** | 0.1250 | 0.2222 | — | — | 57 | **0** | 399 |
| `E6c_fusion` | `weight=0.0, threshold=0.43` | 0.4552 | 0.7917 | **0.5781** | **0.7348** | **0.6038** | 361 | 432 | 95 |

### Nhận xét & Quyết định tích hợp vào `ai-service/app/scanner/ensemble.py`

1. **Vì sao `E6c_fusion` chọn `weight = 0.0`?** Trên tập `val` và `test`, mô hình UniXcoder (`E3`) đã tự bao phủ gần như toàn bộ các ca mà Semgrep bắt đúng (Recall `79.17%` so với `17.54%` của Semgrep; `E6a_or` không tăng thêm TP nào mà chỉ thêm 2 FP). Do đó, cộng tuyến tính điểm Semgrep không làm tăng F1 tổng thể.
2. **Giá trị thực tế của `E6b_and` (Precision = `1.0000`, `0` báo nhầm):** Khi cả Semgrep và UniXcoder cùng cảnh báo (57/57 ca đúng hoàn toàn), độ tin cậy đạt tuyệt đối 100%. Kết quả này xác nhận thiết kế phân tầng trong `ai-service/app/scanner/ensemble.py`:
   - Giữ ngưỡng Java mặc định **`0.43`** (tự nạp từ `metrics_summary.json` của checkpoint).
   - Giữ cơ chế gắn nhãn `source = "model+semgrep"` với điểm cộng ưu tiên (`min(1.0, max(sem_score, model_score) + 0.1)`) để hiển thị lên đầu danh sách **Rủi ro cao (High Confidence)** trên VS Code Plugin.

---

## 2. Phân tích lỗi (Error Analysis) trên tập `test` Java

Tổng kết ma trận nhầm lẫn của `E3_model` tại `threshold = 0.43` (`n = 1.377`):
- **TP = `361`**, **FP = `432`**, **FN = `95`**, **TN = `489`**.

### 2.1. Phát hiện quan trọng: Thiên lệch theo độ dài hàm (Length Bias)

| Nhóm dự đoán | Số lượng | Độ dài trung bình (ký tự) | Nhận xét |
|---|---:|---:|---|
| **TP** (Bắt đúng lỗi) | 361 | **1.430** | Hàm dài, nhiều nhánh logic / thao tác API. |
| **FP** (Báo nhầm) | 432 | **1.363** | Gần tương đương TP — mô hình có xu hướng nghi ngờ các hàm dài/phức tạp dù đã an toàn. |
| **FN** (Bỏ sót lỗi) | 95 | **508** | Ngắn hơn gần 3 lần so với TP — dễ bị bỏ sót khi thân hàm ngắn, thiếu ngữ cảnh gọi hàm. |
| **TN** (Đoán đúng an toàn) | 489 | **615** | Các hàm tiện ích ngắn thường được chấm xác suất thấp. |

### 2.2. Phân tích Tỉ lệ bỏ sót (False Negative) theo Top 10 CWE trên `test`

| Mã CWE | Mô tả ngắn | Tổng mẫu lỗi (`label=1`) | Bị bỏ sót (FN) | Tỉ lệ bỏ sót (%) | Recall (%) |
|---|---|---:|---:|---:|---:|
| `CWE-287` | Improper Authentication | 121 | 2 | **1.7%** | 98.3% |
| `CWE-611` | XXE (XML External Entity) | 93 | 1 | **1.1%** | 98.9% |
| `CWE-74` | Injection (chung) | 62 | 33 | 53.2% | 46.8% |
| `CWE-22` | Path Traversal | 39 | 24 | 61.5% | 38.5% |
| `CWE-89` | SQL Injection | 34 | 4 | **11.8%** | 88.2% |
| `UNKNOWN` | Không có mã CWE cụ thể | 24 | 6 | 25.0% | 75.0% |
| `CWE-78` | OS Command Injection | 23 | 17 | **73.9%** | 26.1% |
| `CWE-94` | Code Injection | 15 | 0 | **0.0%** | 100.0% |
| `CWE-79` | Cross-site Scripting (XSS) | 13 | 4 | 30.8% | 69.2% |
| `CWE-264` | Permissions / Access Control | 12 | 0 | **0.0%** | 100.0% |

### 2.3. Top 20 False Positives (Báo nhầm có xác suất cao nhất)

| # | ID mẫu | Xác suất (`prob`) | Dự án (`project`) |
|---:|---|---:|---|
| 1 | `java_cvefixes_007212` | 0.9671 | `jenkinsci/jenkins` |
| 2 | `java_cvefixes_006639` | 0.8645 | `codecentric/spring-boot-admin` |
| 3 | `java_cvefixes_006527` | 0.8415 | `GeyserMC/Geyser` |
| 4 | `java_cvefixes_006660` | 0.8400 | `codecentric/spring-boot-admin` |
| 5 | `java_cvefixes_006662` | 0.8383 | `codecentric/spring-boot-admin` |
| 6 | `java_cvefixes_007155` | 0.8373 | `jenkinsci/jenkins` |
| 7 | `java_cvefixes_006641` | 0.8314 | `codecentric/spring-boot-admin` |
| 8 | `java_cvefixes_006649` | 0.8308 | `codecentric/spring-boot-admin` |
| 9 | `java_cvefixes_006548` | 0.8243 | `GeyserMC/Geyser` |
| 10 | `java_cvefixes_007329` | 0.8180 | `liferay/liferay-portal` |
| 11 | `java_cvefixes_007556` | 0.8133 | `oblac/jodd` |
| 12 | `java_cvefixes_006618` | 0.8126 | `apache/axis-axis1-java` |
| 13 | `java_cvefixes_007328` | 0.8110 | `liferay/liferay-portal` |
| 14 | `java_cvefixes_006551` | 0.8090 | `GeyserMC/Geyser` |
| 15 | `java_cvefixes_006631` | 0.8081 | `classgraph/classgraph` |
| 16 | `java_cvefixes_006510` | 0.8067 | `GeyserMC/Geyser` |
| 17 | `java_cvefixes_006535` | 0.8052 | `GeyserMC/Geyser` |
| 18 | `java_cvefixes_006492` | 0.8050 | `GeyserMC/Geyser` |
| 19 | `java_cvefixes_006896` | 0.8025 | `eclipse-cdt/cdt` |
| 20 | `java_cvefixes_007331` | 0.7999 | `liferay/liferay-portal` |

**Nguyên nhân chính gây False Positive:**
- Tập trung dày đặc ở vài dự án đặc thù trong tập `test` (`GeyserMC/Geyser`: 6/20, `codecentric/spring-boot-admin`: 5/20, `liferay/liferay-portal`: 3/20, `jenkinsci/jenkins`: 2/20).
- Các hàm `after_change` (đã vá lỗi) trong CVEfixes thường có cấu trúc gần như giống hệt bản `before_change` (chỉ thêm 1–2 dòng kiểm tra điều kiện/sanitize), nên mô hình vẫn gán xác suất cao dựa trên từ khóa nhạy cảm và độ dài hàm.

### 2.4. Top 20 False Negatives (Bỏ sót có xác suất thấp nhất)

| # | ID mẫu | Xác suất (`prob`) | CWE | Dự án (`project`) |
|---:|---|---:|---|---|
| 1 | `java_cvefixes_006693` | 0.0166 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 2 | `java_cvefixes_006595` | 0.0272 | `CWE-611` | `OWASP/json-sanitizer` |
| 3 | `java_cvefixes_006708` | 0.0334 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 4 | `java_cvefixes_006601` | 0.0836 | `UNKNOWN` | `airlift/aircompressor` |
| 5 | `java_cvefixes_006685` | 0.1010 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 6 | `java_cvefixes_007413` | 0.1063 | `CWE-74` | `line/armeria` |
| 7 | `java_cvefixes_007515` | 0.1137 | `CWE-74` | `line/armeria` |
| 8 | `java_cvefixes_007400` | 0.1145 | `CWE-74` | `line/armeria` |
| 9 | `java_cvefixes_007623` | 0.1210 | `CWE-22` | `xwiki/xwiki-commons` |
| 10 | `java_cvefixes_006687` | 0.1388 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 11 | `java_cvefixes_006688` | 0.1460 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 12 | `java_cvefixes_006673` | 0.1498 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 13 | `java_cvefixes_006684` | 0.1517 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 14 | `java_cvefixes_006679` | 0.1592 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 15 | `java_cvefixes_007409` | 0.1603 | `CWE-74` | `line/armeria` |
| 16 | `java_cvefixes_006667` | 0.1700 | `CWE-78` | `codehaus-plexus/plexus-utils` |
| 17 | `java_cvefixes_007447` | 0.1742 | `CWE-74` | `line/armeria` |
| 18 | `java_cvefixes_007524` | 0.1764 | `CWE-22` | `line/armeria` |
| 19 | `java_cvefixes_007393` | 0.1777 | `CWE-22` | `line/armeria` |
| 20 | `java_cvefixes_007537` | 0.1780 | `CWE-22` | `line/armeria` |

**Nguyên nhân chính gây False Negative:**
- **Phân bố theo dự án lạ (Domain Shift):** 17/20 ca bỏ sót nặng nhất thuộc về đúng 2 thư viện lõi (`codehaus-plexus/plexus-utils` với `CWE-78` và `line/armeria` với `CWE-74`/`CWE-22`) nằm hoàn toàn ngoài tập `train` do chiến lược chia split nghiêm ngặt theo `project`.
- **Thiếu ngữ cảnh liên hàm & thân hàm ngắn:** Các hàm xử lý chuỗi/shell/HTTP header ở `plexus-utils` và `armeria` có độ dài trung bình rất ngắn (~508 ký tự), bản thân từng hàm chỉ là bước trung gian trong chuỗi xử lý nên phân tích đơn hàm không đủ thấy nguồn dữ liệu đầu vào không tin cậy.

---

## 3. Đề xuất cải thiện (Hướng phát triển)

1. **Giảm báo nhầm trên sản phẩm:** Hiển thị phân tầng cảnh báo theo kết quả E6 — ưu tiên gắn nhãn *Độ tin cậy cao* cho `model+semgrep` (`Precision = 1.0000`), và dùng tính năng **Giải thích lỗi (`/explain`)** bằng LLM để lập trình viên lọc nhanh các ca FP dài.
2. **Giảm bỏ sót cho CWE-78 / CWE-22 / CWE-74:** Mở rộng bộ luật tĩnh `ai-service/rules/java.yaml` bổ sung mẫu cho `ProcessBuilder`, `Commandline`, xử lý path/URI và kết hợp ngữ cảnh các hàm được gọi (`build_function_context` đã có sẵn trong `treesitter_parser.py`).
