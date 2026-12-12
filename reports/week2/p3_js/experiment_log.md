# Nhật ký thí nghiệm JS/TS (tuần 2)

> **Lưu ý (13/12/2026):** nhật ký này dùng bản dữ liệu cũ 11.299 hàm (`build_js_dataset.py`, đã thay thế).
> Bộ dữ liệu chính thức hiện nay là `p3_js_ts.parquet` 11.757 hàm (`clean_and_split_jsts.py`), xem
> `reports/week1/p3_js/data_and_baseline.md`. Số E3 dưới đây chỉ giữ làm tham chiếu lịch sử, không so trực tiếp
> với E1, E2, E4 trên bộ mới. [Khi chạy lại E3 trên 11.757 hàm: thêm mục kết quả mới ở cuối file.]

Ngày chạy: 12/12/2026 (Kaggle, GPU). Seed 42. Tổng kết đầy đủ: `metrics_summary.json` đi kèm checkpoint (không commit).

## 1. Dữ liệu

Nguồn: CVEfixes, các hàm JavaScript/TypeScript (`data/scripts/p3_js/build_js_dataset.py`).

| Bước | Số mẫu |
|---|---|
| Thô | 94,335 |
| Bỏ code minified/bundle (dòng TB > 200 ký tự hoặc > 400 dòng) | -81,181 |
| Sau làm sạch | 11,299 |

Chia theo project (không chia ngẫu nhiên, cặp cùng commit nằm cùng tập):

| Tập | Số mẫu | Dương tính | Project | TypeScript |
|---|---|---|---|---|
| Train | 7,272 | 2,678 (36.8%) | 540 | 1,419 |
| Val | 2,014 | 651 (32.3%) | 99 | 645 |
| Test | 2,013 | 650 (32.3%) | 99 | 311 |

Nhận xét: phần lớn dữ liệu JS thô là code đã minify/đóng gói, phải loại bỏ. Dữ liệu sạch còn khoảng 12%.

## 2. Cấu hình (E3)

- Mô hình: `microsoft/unixcoder-base`, một mô hình chung cho JS và TS (`--language all`).
- `max_length` 512, `long_code_strategy` head_tail, 3 epoch, batch 8 x grad_accum 2, lr 2e-5.
- fp16, class weights {0: 0.79, 1: 1.36}.
- Độ dài: 15.2% hàm train và 21.8% hàm val vượt 512 token (trung vị 140 / 172 token, p95 1,222 / 1,992). Hàm dài được cắt head_tail.
- Ngưỡng chọn trên **val** với mục tiêu Recall >= 0.75, ra **thr = 0.36**. Test chỉ chạy một lần.

## 3. Kết quả

Val (dùng để chọn ngưỡng):

| Tập con | n | P | R | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Tổng | 2,014 | 0.337 | 0.914 | 0.493 | 0.544 | 0.344 |
| JavaScript | 1,369 | 0.329 | 0.951 | 0.488 | 0.542 | 0.334 |
| TypeScript | 645 | 0.358 | 0.842 | 0.502 | 0.569 | 0.422 |

**Test (chính thức):**

| Tập con | n | P | R | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Tổng | 2,013 | 0.327 | 0.663 | 0.438 | **0.503** | 0.346 |
| JavaScript | 1,702 | 0.340 | 0.660 | 0.449 | 0.483 | 0.358 |
| TypeScript | 311 | 0.241 | 0.695 | 0.358 | 0.593 | 0.280 |

Ma trận nhầm lẫn (test): TN 476, FP 887, FN 219, TP 431.

## 4. Phân tích

- ROC-AUC trên test là 0.50, tức **mô hình không phân biệt được** hàm có lỗi và hàm đã sửa (ngang đoán ngẫu nhiên). PR-AUC 0.346 chỉ nhỉnh hơn tỉ lệ dương tính 0.323.
- Ngay cả trên val, ROC-AUC chỉ đạt 0.54. Mô hình chọn ngưỡng thấp (0.36) và báo dương tính cho phần lớn mẫu (R val 0.91, R test 0.66), nên Precision bằng đúng tỉ lệ nền.
- Nguyên nhân có thể:
  1. Nhãn mức hàm của CVEfixes nhiều nhiễu. Hàm "trước sửa" (1) và "sau sửa" (0) thường gần giống hệt nhau, và nhiều hàm trong commit sửa lỗi không thực sự chứa lỗi.
  2. Dữ liệu sạch ít (7k mẫu train) và phân tán trên 540 project, với nhiều framework khác nhau.
  3. Hàm val/test dài hơn train (vượt 512 token: 21.8% so với 15.2%), nên phần bị cắt bỏ nhiều hơn.
  4. Lỗi JS thường nằm ở luồng dữ liệu giữa nhiều hàm và file (XSS, prototype pollution), khó thấy được trong một hàm 512 token.
- So với Python (test ROC 0.62) và Java (0.735), JS/TS là ngôn ngữ yếu nhất.

## 5. Quyết định

- **JS/TS được đánh dấu "thử nghiệm"** (theo mục rủi ro "Fine-tune không vượt baseline" trong kế hoạch).
- Không triển khai checkpoint JS/TS vào AI Service. Quét JS/TS chỉ dùng **Semgrep** (luật offline `ai-service/rules/javascript.yaml`) để tránh khoảng 65% hàm bị báo nhầm.
- Checkpoint và `metrics_summary.json` được lưu lại để đối chiếu trong báo cáo.
- Việc tiếp theo nếu còn thời gian: (a) baseline TF-IDF (E2) cho JS/TS để kiểm tra dữ liệu có tín hiệu hay không; (b) thử một mô hình chung cho cả 3 ngôn ngữ; (c) E6 và E7 cho JS để so sánh Semgrep, model và LLM zero-shot.
