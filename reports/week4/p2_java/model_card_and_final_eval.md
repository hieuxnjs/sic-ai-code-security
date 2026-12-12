# Model Card & Tổng hợp Đánh giá Cuối — Java (Người 2 – Mạnh)

*Ngày cập nhật:* `2026-12-12` | *Dự án:* SIC Code Assistant (Plugin VS Code phát hiện lỗ hổng bảo mật)

---

## 1. Model Card — `unixcoder-java-vuln-detector`

| Hạng mục | Thông tin chi tiết |
|---|---|
| **Tên mô hình** | `UniXcoder-base` fine-tune cho phát hiện lỗ hổng mức hàm Java |
| **Kiến trúc nền** | `microsoft/unixcoder-base` (~125M tham số, RoBERTa-based Bidirectional Encoder) |
| **Bài toán** | Phân loại nhị phân mức hàm (`1` = có lỗ hổng bảo mật, `0` = an toàn) |
| **Dữ liệu huấn luyện** | `CVEfixes v1.0.8` (Java), đã làm sạch & khử trùng lặp SHA-256: **7.719** hàm từ **277** dự án (`train`: 4.955 / 199 dự án; `val`: 1.387 / 39 dự án; `test`: 1.377 / 39 dự án). Không rò rỉ `project`, `commit_hash` hay `code_hash` giữa các split. |
| **Tiền xử lý & Độ dài** | Giữ nguyên comment, chuẩn hóa `\n`; `max_length = 512` token, chiến lược cắt `head_tail` (11.14% hàm gốc vượt 512 token). |
| **Siêu tham số chính** | `SEED = 42`, `class_weight` cân bằng lớp, chọn ngưỡng tối ưu trên `val`: **`threshold = 0.43`**. |
| **Tích hợp triển khai** | Chạy 100% local trên CPU trong `ai-service/app/model/predictor.py`, kết hợp `treesitter_parser.py` (tách hàm + SHA-256 cache), `Semgrep` (`ai-service/rules/java.yaml`) và XAI che từng dòng (`explain_lines`). |

---

## 2. Bảng tổng hợp so sánh các thí nghiệm trên tập `test` Java (`n = 1.377`)

| Thí nghiệm | Mô tả | Ngưỡng (`val`) | Precision | Recall | F1 | ROC-AUC | PR-AUC | TP / FP / FN |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **E1 (Registry)** | Semgrep (`p/java`, `p/security-audit`, `p/owasp-top-ten`) | — | 0.8857 | 0.0680 | 0.1263 | — | — | 31 / 4 / 425 |
| **E1 (Local rules)** | Semgrep (`ai-service/rules/java.yaml`) | — | 0.9639 | 0.1754 | 0.2968 | — | — | 80 / 3 / 376 |
| **E2 (ML cổ điển)** | TF-IDF + Random Forest (`SEED=42`) | 0.15 | 0.3386 | **0.9912** | 0.5047 | 0.6240 | 0.5294 | 452 / 883 / 4 |
| **E3 (Chính)** | **UniXcoder fine-tune Java (`SEED=42`)** | **0.43** | 0.4552 | 0.7917 | **0.5781** | **0.7347** | **0.6037** | **361 / 432 / 95** |
| **E3 (Seed 43)** | UniXcoder fine-tune Java (`SEED=43`) | 0.40 | 0.3616 | 0.8509 | 0.5075 | 0.6231 | 0.4197 | 388 / 685 / 68 |
| **E3 (Seed 44)** | UniXcoder fine-tune Java (`SEED=44`) | 0.07 | 0.3987 | 0.9364 | 0.5593 | 0.7428 | 0.5978 | 427 / 644 / 29 |
| **E6a (OR)** | UniXcoder OR Semgrep | 0.43 | 0.4541 | 0.7917 | 0.5771 | — | — | 361 / 434 / 95 |
| **E6b (AND)** | UniXcoder AND Semgrep *(High Confidence)* | 0.81 | **1.0000** | 0.1250 | 0.2222 | — | — | **57 / 0 / 399** |
| **E6c (Fusion)** | Trộn điểm tuyến tính (`weight=0.0`) | 0.43 | 0.4552 | 0.7917 | **0.5781** | **0.7348** | **0.6038** | 361 / 432 / 95 |

### Kết luận chính cho báo cáo & slide

1. **Vượt trội hoàn toàn so với Baseline:** UniXcoder (`E3`) đạt **F1 = `0.5781`** (+`0.2813` so với Semgrep local, +`0.0734` so với TF-IDF+RF) và **PR-AUC = `0.6038`** (+`0.0744` so với TF-IDF+RF), đồng thời giảm hơn một nửa số ca báo nhầm so với E2 (`432` vs `883` FP).
2. **Sức mạnh của Ensemble phân tầng:** Trong sản phẩm thực tế, Semgrep trả kết quả tức thì (đợt 1) và kết hợp với UniXcoder (đợt 2). Những ca cả hai đồng thuận (`E6b_and`) đạt **Precision 100% (`0` FP)** — giúp lập trình viên xử lý ngay các lỗ hổng chắc chắn trước.

### Độ ổn định 3 seed (`42, 43, 44`)

| Chỉ số test | Mean ± std (`ddof=1`) |
|---|---|
| Precision | `0.4052 ± 0.0471` |
| Recall | `0.8597 ± 0.0727` |
| F1 | `0.5483 ± 0.0366` |
| ROC-AUC | `0.7002 ± 0.0669` |
| PR-AUC | `0.5404 ± 0.1046` |

Ngưỡng val lần lượt là `0.43`, `0.40`, `0.07`. Độ dao động lớn, đặc biệt ở PR-AUC và ngưỡng, cho thấy kết quả không nên được trình bày như một mức hiệu năng cố định từ seed 42 duy nhất.

---

## 3. Hạn chế & Đạo đức AI (Ghi nhận trung thực)

- **Phạm vi đơn hàm:** Mô hình chỉ đọc từng hàm riêng lẻ (tối đa 512 token), nên có tỉ lệ bỏ sót cao với các lỗ hổng phụ thuộc luồng dữ liệu liên hàm/liên file (`CWE-78`, `CWE-22`, `CWE-74` trên các thư viện lõi chưa gặp trong `train`).
- **Nhiễu nhãn xấp xỉ từ CVEfixes:** Nhãn `1`/`0` lấy theo cặp `before_change`/`after_change` của commit sửa lỗi, nên vẫn tồn tại hàm sau vá có cấu trúc gần giống hàm lỗi gây báo nhầm (`FP = 432`).
- **Thiên lệch độ dài:** Hàm dài dễ bị chấm điểm cao hơn hàm ngắn (TP TB 1.430 ký tự vs FN TB 508 ký tự).
- **Khuyến nghị sử dụng:** Cảnh báo của mô hình chỉ đóng vai trò **công cụ hỗ trợ rà soát (human-in-the-loop)**, không thay thế kiểm định bảo mật chuyên sâu hay tự động sửa code không có lập trình viên xác nhận.

---

## 4. Thử nghiệm quét dự án Java thực tế (OWASP WebGoat) & Độ trễ CPU

Quét thử nghiệm trực tiếp bằng pipeline `ai-service` (`treesitter_parser.py` + `Semgrep` local rules + `UniXcoder Java` chạy trên CPU, `threshold = 0.43`) trên **80 file Java** (267 hàm) của **OWASP WebGoat**:

| Chỉ số đo thực tế | Giá trị |
|---|---:|
| Số file Java / Tổng số hàm tách được (`tree-sitter`) | **80 file** / **267 hàm** |
| Thời gian tách hàm (`parse`) | **38 ms** |
| Thời gian quét luật (`semgrep` offline) | **3.666 ms** (~3.7s) |
| Thời gian suy luận mô hình (`model` trên CPU) | **47.885 ms** (~**179.3 ms/hàm**) |
| Tổng số cảnh báo vượt ngưỡng `0.43` | **181** (100% từ `model`) |

- **Kiểm tra thủ công Top 20 cảnh báo (`score` 0.756–0.815):** Bắt trúng **#4 `VulnerableTaskHolder.readObject`** (lỗ hổng *Insecure Deserialization CWE-502* của WebGoat mà bộ luật Semgrep offline chưa phủ tới). Phần lớn các cảnh báo còn lại rơi vào nhóm hàm khung hệ thống (`org/owasp/webgoat/container/`) do *domain shift* và độ dài hàm — củng cố thiết kế hiển thị Top-N rủi ro cao và kết hợp `/explain` (LLM) để lọc báo nhầm.
