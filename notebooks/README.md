# Thư mục `notebooks/` — Notebook thí nghiệm và thống kê

Để **tuyệt đối không xảy ra xung đột (merge conflict)** trên file `.ipynb`, mỗi thành viên **chỉ tạo và sửa notebook trong thư mục con của riêng mình**:

- `notebooks/p1_python/` — **Người 1 (Bằng)** (khám phá dữ liệu, thống kê & thí nghiệm fine-tune Python)
- `notebooks/p2_java/` — **Người 2 (Mạnh)** (khám phá dữ liệu, thống kê & thí nghiệm fine-tune Java)
- `notebooks/p3_js/` — **Người 3 (Bảo)** (khám phá dữ liệu, thống kê token & thí nghiệm fine-tune JS/TS)
- `notebooks/p4_model/` — **Người 4 (Hiếu)** (khảo sát CVEfixes, mô hình chung E4, CodeBERT E5, XAI, E7)

## Quy tắc bắt buộc trước khi `git commit`
1. **Xóa toàn bộ output (Clear All Outputs)** của notebook trước khi commit (để repo nhẹ và không lộ đường dẫn/dữ liệu nhạy cảm).
2. Có thể dùng lệnh nhanh:
   ```bash
   jupyter nbconvert --clear-output --inplace notebooks/<thu_muc_cua_ban>/*.ipynb
   ```
3. Logic nào đã chốt để dùng chung hoặc chạy lặp lại thì chuyển thành script `.py` vào `data/scripts/` hoặc `ml/`.
