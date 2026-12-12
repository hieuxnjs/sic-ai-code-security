# E6: Ensemble mô hình + Semgrep cho Python

Ngày chạy: 12/12/2026, Kaggle, script `ml/evaluate_ensemble.py`, seed 42.
Dữ liệu: `data/processed/python.parquet` (val 1,076 hàm, 325 dương tính; test 1,076 hàm, 414 dương tính).
Checkpoint: UniXcoder fine-tune Python (head_tail, ngưỡng 0.46). Semgrep: luật offline `ai-service/rules`.
Mọi ngưỡng và trọng số chọn trên **val** (mục tiêu Recall >= 0.75), test chỉ chạy một lần.

## 1. Kết quả trên test

| Cấu hình | Chọn trên val | Precision | Recall | F1 | ROC-AUC | PR-AUC | TP | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E1 Semgrep | (không) | 0.667 | 0.024 | 0.047 | – | – | 10 | 5 | 404 |
| E3 Model | ngưỡng 0.46 | 0.457 | **0.737** | **0.564** | 0.621 | 0.478 | 305 | 363 | 109 |
| E6a OR (model hoặc Semgrep) | ngưỡng model 0.48 | 0.455 | 0.713 | 0.555 | – | – | 295 | 354 | 119 |
| E6b AND (cả hai cùng báo) | ngưỡng model 0.68 | **0.889** | 0.019 | 0.038 | – | – | 8 | 1 | 406 |
| E6c Fusion (w=0.5) | ngưỡng 0.33 | 0.454 | 0.713 | 0.555 | **0.623** | **0.500** | 295 | 355 | 119 |

Trên val (để đối chiếu): E3 ROC-AUC 0.664 / PR-AUC 0.436; E6c ROC-AUC 0.673 / PR-AUC 0.465; E1 P 0.70 / R 0.043.

## 2. Nhận xét

- **Semgrep có độ chính xác cao nhưng bắt rất ít** (Recall 2.4%): bộ luật offline chỉ phủ các mẫu rõ ràng (eval/exec, SQL nối chuỗi, subprocess shell=True, pickle, yaml.load...). Phần lớn lỗ hổng thật trong CVEfixes là lỗi logic, kiểm tra thiếu, xử lý đầu vào. Các lỗi này không có mẫu cú pháp cố định.
- **Mô hình là nguồn phát hiện chính**: Recall 0.74 và F1 0.56. Precision 0.46 vẫn cao hơn tỉ lệ nền 0.385 (414/1076).
- **OR và Fusion không cải thiện F1** so với chỉ dùng mô hình, vì Semgrep bắt quá ít để bổ sung. Fusion chỉ nâng nhẹ PR-AUC (0.478 lên 0.500), tức là thứ hạng rủi ro tốt hơn một chút.
- **AND cho Precision 0.89**: khi cả mô hình (p >= 0.68) và Semgrep cùng báo thì gần như chắc chắn là lỗi thật, nhưng chỉ chiếm khoảng 2% số lỗ hổng.
- Kết quả cùng xu hướng với Java (báo cáo của P2): Semgrep P cao / R thấp, mô hình R cao / P trung bình.

## 3. Quyết định cho AI Service

1. Giữ **mô hình (ngưỡng 0.46)** làm bộ phát hiện chính cho Python, cùng cấu hình E3.
2. Dùng AND làm **mức tin cậy cao nhất**: cảnh báo có nguồn `model+semgrep` được cộng thêm 0.1 điểm rủi ro nên đứng đầu danh sách. Logic này đã có sẵn trong `ai-service/app/scanner/ensemble.py`.
3. Cảnh báo chỉ từ Semgrep vẫn hiển thị (Precision 0.67), vì chúng kèm mã luật và hướng sửa cụ thể.
4. Không bật Fusion, vì lợi ích nhỏ (PR-AUC +0.02) không đáng thêm một tham số cần giải thích.

## 4. Hạn chế

- Bộ luật Semgrep offline còn nhỏ. Thêm các gói `p/python`, `p/owasp-top-ten` từ registry có thể tăng Recall, nhưng cần mạng khi quét.
- Nhãn mức hàm của CVEfixes nhiều nhiễu, nên Precision thực tế cần được kiểm tra thủ công trên dự án thật (kế hoạch tuần 4: khoảng 20 cảnh báo cao nhất mỗi dự án).
