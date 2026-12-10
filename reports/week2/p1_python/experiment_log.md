# Nhật ký thí nghiệm tuần 2 — Fine-tune UniXcoder cho Python (Người 1: Bằng)

*Bắt đầu: 10/12/2026 (6 lần chạy huấn luyện hoàn tất, 1 lần chạy thử 500 mẫu; hai lần chạy seed 43/44 đầu tiên bị lỗi hết dung lượng ổ đĩa nên đã chạy lại). Mọi so sánh cấu hình chỉ dựa trên tập **val**; tập test chỉ đọc cho cấu hình đã chốt.*

## 1. Môi trường chạy

- Nền tảng: Kaggle, GPU Tesla T4 (15 GB). Mỗi lần chạy dùng **một GPU** (`CUDA_VISIBLE_DEVICES`), tránh batch hiệu dụng bị nhân đôi do DataParallel.
- Thư viện: torch 2.11.0+cu130, transformers **4.57.6** (đã hạ từ 5.20.2 để khớp `ml/requirements.txt`, yêu cầu <5), tokenizers 0.22.2, huggingface_hub 0.36.2, accelerate 1.15.0.
- Dữ liệu: `python.parquet` (7174 hàm; train 5022 / val 1076 / test 1076), Kaggle Dataset `bangxinchao05/sic-python-parquet`.
- Mô hình: `microsoft/unixcoder-base`; tối đa 512 token; fp16; batch 8 × grad_accum 2 (= 16); weight decay 0.01; warmup 10%; class weight tính từ train; early stopping patience 2 theo F1 trên val; seed 42.
- Mã: `ml/train.py` (không sửa), nhánh `feat/p1-python-data-baseline`.
- Thống kê độ dài: 15.77% hàm train và 20.17% hàm val vượt 512 token (trung vị 187–189 token, p95 khoảng 1100).

## 2. Quy trình chọn cấu hình

1. Chạy lưới learning rate × chiến lược cắt code (`head`, `head_tail`), tối đa 4 epoch.
2. Với mỗi lần chạy, `train.py` chọn ngưỡng trên val (tối đa F1 với điều kiện Recall ≥ 0.75).
3. Chọn cấu hình theo F1 và PR-AUC trên **val**; cấu hình hòa nhau thì ưu tiên ROC-AUC và sự đơn giản.
4. Chỉ cấu hình đã chọn mới được báo cáo kết quả test.

> **Ghi chú kỷ luật:** `ml/train.py` in cả kết quả test ở cuối mỗi lần chạy. Trong lúc chẩn đoán sự cố, kết quả test của lần chạy `py_lr2e-5_head_ep4` đã vô tình hiện ra. Kết quả đó **không** được dùng để chọn cấu hình.

## 3. Kết quả trên val

Mốc tham chiếu: E2 TF-IDF + RF (ngưỡng 0.3): P 0.3562, R 0.8308, F1 0.4986, ROC-AUC 0.6375, PR-AUC 0.4056.

| Run | lr | Chiến lược | Epoch tối đa | Ngưỡng | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `py_lr2e-5_head_ep4` | 2e-5 | head | 4 | 0.50 | 0.3930 | 0.7631 | 0.5188 | 0.6616 | 0.4383 |
| `py_lr2e-5_head_tail_ep4` | 2e-5 | head_tail | 4 | 0.46 | 0.3984 | 0.7723 | 0.5257 | 0.6639 | 0.4358 |
| `py_lr1e-5_head_tail_ep4` | 1e-5 | head_tail | 4 | 0.30 | 0.3556 | 0.8338 | 0.4986 | 0.6456 | 0.4380 |
| `py_lr5e-5_head_tail_ep4` | 5e-5 | head_tail | 4 | 0.50 | 0.3892 | 0.7569 | 0.5141 | 0.6542 | 0.4132 |
| `py_lr2e-5_head_tail_ep4_s43` (seed 43) | 2e-5 | head_tail | 4 | 0.51 | 0.3881 | 0.7846 | 0.5193 | 0.6704 | 0.4444 |
| `py_lr2e-5_head_tail_ep4_s44` (seed 44) | 2e-5 | head_tail | 4 | 0.41 | 0.3685 | 0.7631 | 0.4970 | 0.6612 | 0.4469 |
| **Trung bình ± độ lệch chuẩn, 3 seed** (42, 43, 44) | 2e-5 | head_tail | 4 | — | 0.3850 ± 0.0152 | 0.7733 ± 0.0108 | 0.5140 ± 0.0151 | 0.6652 ± 0.0047 | 0.4424 ± 0.0058 |

## 4. Nhận xét

- Cả bốn cấu hình có learning rate hợp lý đều cao hơn E2 trên val ở ROC-AUC (+0.008 đến +0.026) và PR-AUC (+0.007 đến +0.032). Recall của mô hình thấp hơn E2 ở hầu hết cấu hình vì ngưỡng được chọn để cân bằng F1 với ràng buộc Recall ≥ 0.75.
- **Learning rate:** 2e-5 là hợp lý nhất. 5e-5 kém rõ ở PR-AUC (0.4132). 1e-5 có PR-AUC ngang 2e-5 nhưng ROC-AUC thấp hơn (0.6456) và cần hạ ngưỡng xuống 0.30 để đạt Recall ≥ 0.75, tức xác suất đầu ra tập trung hơn.
- **Chiến lược cắt code:** `head` và `head_tail` (lr 2e-5) gần như bằng nhau (chênh F1 0.007, ROC-AUC 0.002, PR-AUC 0.0025 ngược chiều), nằm trong mức dao động của một lần chạy. Một phần lý do là chỉ khoảng 16–20% hàm vượt 512 token.
- ROC-AUC khoảng 0.66 cho thấy khả năng phân biệt còn yếu: hàm trước và sau khi sửa lỗi có từ vựng gần giống nhau.
- Các chỉ số val của cả E2 lẫn mô hình fine-tune đều tính tại ngưỡng được chọn trên chính val nên hơi lạc quan như nhau; so sánh ROC-AUC và PR-AUC (không phụ thuộc ngưỡng) công bằng hơn.

- **Dao động giữa các seed** (cấu hình đã chọn): độ lệch chuẩn của F1 trên val là 0.015, của ROC-AUC là 0.005, của PR-AUC là 0.006. Chênh lệch giữa `head` và `head_tail` (F1 0.007, ROC-AUC 0.002) nhỏ hơn độ lệch chuẩn này, nên không thể nói chiến lược cắt nào tốt hơn. Seed 42 có F1 val cao nhất trong ba seed nhưng không có ROC-AUC/PR-AUC cao nhất; việc chọn seed 42 để bàn giao theo quy ước seed cố định của nhóm, không phải do kết quả.

## 4b. Cấu hình đã chọn

**`microsoft/unixcoder-base`, `head_tail`, lr 2e-5, 4 epoch tối đa, batch 8 × grad_accum 2, seed 42** (run `py_lr2e-5_head_tail_ep4`). Lý do: dẫn đầu ở F1 (0.5257) và ROC-AUC (0.6639) trên val, PR-AUC ngang nhóm đầu. Độ chênh với `head` nhỏ hơn dao động giữa các lần chạy, nên lựa chọn này chưa chắc chắn tuyệt đối. Hai seed bổ sung (43, 44) chạy để ước lượng độ dao động; mô hình bàn giao vẫn là bản seed 42.

## 5. Việc tiếp theo

- [x] Hoàn tất hai lần chạy lr 1e-5 và 5e-5; đã chốt cấu hình (mục 4b).
- [x] Hoàn tất hai seed bổ sung (43, 44) và tính trung bình ± độ lệch chuẩn (mục 3).
- [x] Đọc kết quả test của cấu hình đã chọn (ba seed cùng lúc), ghi vào mục 6.
- [ ] Lưu `best_model` (seed 42) và các `metrics_summary.json` ra khỏi Kaggle (thư mục `/kaggle/working` không được giữ sau phiên), gửi cho Người 4.
- [ ] Nếu chưa vượt rõ baseline: thử CodeBERT (`--model_name microsoft/codebert-base`), thêm seed, hoặc ensemble với Semgrep.

## 6. Kết quả cuối trên test (cấu hình đã chọn: `head_tail`, lr 2e-5, 4 epoch tối đa)

Ngưỡng của từng seed được chọn trên val (không chỉnh theo test). Test chỉ được đọc cho cấu hình đã chốt, ba seed cùng lúc, sau khi cấu hình được chốt ở mục 4b.

| Mô hình | Ngưỡng | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Seed 42 (mô hình bàn giao) | 0.46 | 0.4559 | 0.7367 | 0.5633 | 0.6209 | 0.4778 |
| Seed 43 | 0.51 | 0.4539 | 0.7609 | 0.5686 | 0.6298 | 0.5039 |
| Seed 44 | 0.41 | 0.4415 | 0.6739 | 0.5335 | 0.6156 | 0.4956 |
| **Trung bình ± độ lệch chuẩn** | — | 0.4504 ± 0.0078 | 0.7238 ± 0.0449 | 0.5551 ± 0.0189 | 0.6221 ± 0.0072 | 0.4924 ± 0.0133 |
| E2 TF-IDF + RF (mốc, ngưỡng 0.3) | 0.30 | 0.3986 | 0.8309 | 0.5388 | 0.5609 | 0.4321 |
| Chênh lệch (trung bình − E2) | — | +0.052 | −0.107 | +0.016 | +0.061 | +0.060 |

Ma trận nhầm lẫn của seed 42 trên test: TN 298, FP 364, FN 109, TP 305 (n = 1076, 414 dương).

**Đánh giá:**

- **Cải thiện rõ và nhất quán:** ROC-AUC (+0.061) và PR-AUC (+0.060) cao hơn E2 ở cả ba seed (seed thấp nhất vẫn cao hơn E2 khoảng 0.055 và 0.046), lớn hơn nhiều so với độ lệch chuẩn giữa các seed (0.007 và 0.013). Precision cũng cao hơn ở cả ba seed (+0.052 trung bình). Với tỉ lệ nhãn 1 của test là 0.385, PR-AUC của mô hình hơn mức ngẫu nhiên khoảng 0.107, của E2 chỉ khoảng 0.047.
- **F1 chỉ hơn ở mức biên:** trung bình hơn E2 0.016, thấp hơn độ lệch chuẩn giữa các seed (0.019); hai seed hơn E2 và seed 44 thấp hơn E2. Không nên kết luận mô hình vượt E2 về F1.
- **Recall thấp hơn E2:** 0.724 so với 0.831, ở cả ba seed. Ngưỡng chọn trên val nhằm Recall ≥ 0.75 nhưng trên test hai seed (42 và 44) rơi dưới 0.75, nên ràng buộc Recall chọn trên val không bảo đảm được trên test. Nếu hệ thống cần Recall ≥ 0.83 như E2, phải hạ ngưỡng và chấp nhận Precision thấp hơn; chưa có số liệu ở điểm vận hành đó.
- **Điều kiện qua cổng tuần 2 ("Recall hoặc F1 tốt hơn baseline"):** đạt ở mức biên theo F1 trung bình, không đạt theo Recall. Bằng chứng mạnh nhất nằm ở các chỉ số không phụ thuộc ngưỡng (ROC-AUC, PR-AUC).
- **Giới hạn của kết luận:** các seed chỉ thay đổi tính ngẫu nhiên của huấn luyện, không thay đổi cách chia dữ liệu; test chỉ có 62 project và 1076 hàm, nên độ bất định thực tế lớn hơn độ lệch chuẩn giữa seed. ROC-AUC khoảng 0.62 vẫn cho thấy khả năng phân biệt hạn chế.

**Thông số bàn giao cho Người 4:** `best_model` seed 42, ngưỡng 0.46, độ dài tối đa 512 token, chiến lược cắt `head_tail`, ngôn ngữ python.
