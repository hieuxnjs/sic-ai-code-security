# Quy trình Git & Thao tác Repo chung cho cả nhóm

Tài liệu này hướng dẫn quy trình Git thống nhất để 4 thành viên làm việc song song mà không làm hỏng nhánh `main` hoặc ghi đè code của nhau.

---

## 1. Thiết lập ban đầu (Làm 1 lần trên máy)

```bash
# 1. Clone repo về máy
git clone <URL_GITHUB_REPO>
cd sic-ai-code-security

# 2. Tạo môi trường ảo Python (.venv đã được chặn trong .gitignore)
python3 -m venv .venv
source .venv/bin/activate        # Trên Windows PowerShell: .\.venv\Scripts\Activate.ps1

# 3. Tạo file .env cho AI Service (nếu chạy thử backend)
cp ai-service/.env.example ai-service/.env
```

---

## 2. Quy tắc vàng khi làm việc với Git

1. **KHÔNG push thẳng lên `main`:** Mọi thay đổi đều đi qua nhánh cá nhân và mở **Pull Request (PR)**.
2. **Đặt tên nhánh đúng tiền tố vai trò (`feat/p<số>-*`):**
   - **Người 1 (Bằng):** `feat/p1-<ten-cong-viec>` (VD: `feat/p1-python-dataset`, `feat/p1-plugin-hello-world`)
   - **Người 2 (Mạnh):** `feat/p2-<ten-cong-viec>` (VD: `feat/p2-java-dataset`, `feat/p2-treesitter-parser`)
   - **Người 3 (Bảo):** `feat/p3-<ten-cong-viec>` (VD: `feat/p3-jsts-dataset`, `feat/p3-mock-ai-service`)
   - **Người 4 (Hiếu):** `feat/p4-<ten-cong-viec>` (VD: `feat/p4-cvefixes-extract`, `feat/p4-ml-pipeline`)
3. **KHÔNG đưa lên Git các file sau** (đã cấu hình trong `.gitignore`, tuyệt đối không dùng `git add -f`):
   - Dữ liệu lớn: `data/raw/*`, `data/processed/*`, `*.parquet`, `*.sqlite`, `*.db`, `*.zip`
   - Trọng số mô hình: `checkpoints/*`, `*.pt`, `*.bin`, `*.safetensors`, `*.onnx`, `*.pkl`
   - Khóa bí mật & bản build: `.env`, `node_modules/`, `out/`, `dist/`, `*.vsix`
4. **Notebook (`.ipynb`):** Mỗi người chỉ sửa trong `notebooks/p<so>_.../` của mình và **bắt buộc xóa sạch output** trước khi commit.

---

## 3. Vòng lặp làm việc hàng ngày (Copy & chạy)

### Bước 1: Cập nhật `main` mới nhất và tạo nhánh việc mới
```bash
git checkout main
git pull origin main
git checkout -b feat/p<SO_CUA_BAN>-<ten-viec-ngan-gon>
```

### Bước 2: Kiểm tra file trước khi commit
```bash
# Nếu có sửa notebook, xóa output trước:
jupyter nbconvert --clear-output --inplace notebooks/p<SO_CUA_BAN>_*/*.ipynb

# Luôn chạy git status để chắc chắn không lọt file nặng hoặc file của người khác
git status
```

### Bước 3: Commit nhỏ, thông điệp rõ ràng và đẩy lên GitHub
```bash
git add <cac-file-cua-ban>
git commit -m "feat(p<SO_CUA_BAN>): <mô tả ngắn việc đã làm>"
git push -u origin feat/p<SO_CUA_BAN>-<ten-viec-ngan-gon>
```

### Bước 4: Mở Pull Request (PR)
- Lên GitHub mở Pull Request từ nhánh `feat/p<SO_CUA_BAN>-*` vào `main`.
- Điền đầy đủ mẫu kiểm tra trong `.github/pull_request_template.md` và nhờ ít nhất 1 thành viên khác đọc chéo rồi mới Merge.
