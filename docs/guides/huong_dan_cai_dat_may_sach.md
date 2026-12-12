# Hướng dẫn cài đặt trên máy sạch (Windows)

Mục tiêu: từ một máy Windows chưa cài gì, chạy được AI Service bằng Docker và plugin VS Code, quét được thư mục `samples/`. Thời gian khoảng 30–45 phút, phần lớn là tải Docker và build image.

Trên macOS/Linux các bước giống nhau, chỉ khác lệnh copy file (`cp` thay cho `copy`).

## 0. Cần chuẩn bị

| Thứ cần có | Ghi chú |
|---|---|
| Windows 10/11 64-bit, RAM >= 8 GB, ổ trống >= 15 GB | Mô hình chạy trên CPU, không cần GPU |
| Quyền quản trị | Để cài Docker Desktop và WSL 2 |
| Thư mục checkpoint | `best_model` của Python và Java (nhóm chia sẻ qua Google Drive, **không** có trên Git) |
| Khóa Gemini (tùy chọn) | Lấy miễn phí ở https://aistudio.google.com/apikey. Không có khóa thì vẫn quét được, chỉ không dùng được Giải thích / Sinh test / Tối ưu |
| File `sic-code-assistant-0.2.0.vsix` | Lấy ở GitHub Releases hoặc thư mục bàn giao, hoặc tự build (mục 6) |

## 1. Cài phần mềm

1. **Git:** https://git-scm.com/download/win (để mặc định).
2. **VS Code:** https://code.visualstudio.com/
3. **WSL 2** (PowerShell chạy với quyền Administrator), rồi khởi động lại máy:
   ```powershell
   wsl --install --no-distribution
   ```
4. **Docker Desktop:** https://www.docker.com/products/docker-desktop/ . Nếu ổ C ít chỗ, cài sang ổ D bằng PowerShell (Administrator), đứng ở thư mục chứa file cài:
   ```powershell
   & ".\Docker Desktop Installer.exe" install --installation-dir=D:\Docker --wsl-default-data-root=D:\DockerData --accept-license
   ```
   Mở Docker Desktop và chờ biểu tượng cá voi báo **Engine running**.

Kiểm tra (cmd):
```bat
git --version
code --version
docker version
```

## 2. Lấy mã nguồn

```bat
cd /d D:\
git clone https://github.com/hieuxnjs/sic-ai-code-security.git
cd sic-ai-code-security
```

## 3. Đặt checkpoint mô hình

Tạo cấu trúc sau (mỗi thư mục chứa `config.json`, `model.safetensors`, các file tokenizer và `metrics_summary.json`):
```
checkpoints\unixcoder_best\python\
checkpoints\unixcoder_best\java\
```
JS/TS là ngôn ngữ thử nghiệm: **không** đặt checkpoint, AI Service tự dùng Semgrep cho JS/TS.

Kiểm tra:
```bat
dir /b checkpoints\unixcoder_best\python\config.json checkpoints\unixcoder_best\java\config.json
```

## 4. Cấu hình và chạy AI Service

```bat
copy ai-service\.env.example ai-service\.env
notepad ai-service\.env
```
Sửa dòng `LLM_API_KEY=` thành khóa Gemini của bạn (giữ `LLM_MODEL_NAME=gemini-3.5-flash-lite`). Không có khóa thì để nguyên.

Build image sandbox chạy unit test (một lần), rồi chạy AI Service:
```bat
docker build -t sic-sandbox-python:latest ai-service/sandbox_image
docker compose up -d --build
```
Lần đầu mất 5–15 phút (tải PyTorch CPU). Kiểm tra:
```bat
docker compose ps
curl http://localhost:8000/health
```
Kết quả mong đợi: `"model_loaded":true`, `"semgrep_available":true`, `"llm_configured":true`, `"sandbox_available":true`, `"model_thresholds":{"python":0.46,"java":0.43}`.

## 5. Cài plugin và chạy thử

```bat
code --install-extension "%USERPROFILE%\Downloads\sic-code-assistant-0.2.0.vsix"
code samples
```
Trong VS Code:
1. Thanh trạng thái góc dưới trái hiện **SIC**. Bấm vào để xem tình trạng AI Service.
2. `Ctrl+Shift+P` → **SIC: Scan Workspace**.
3. Kết quả mong đợi với `samples/python`: 6 phát hiện ở `vulnerable_app.py` (CWE-89 SQL injection, CWE-78 command injection, CWE-502 pickle, CWE-22 path traversal, CWE-327 băm mật khẩu yếu, CWE-95 eval), các hàm `_safe` không bị báo. Java và JS cũng có phát hiện trong `UserService.java` và `server.js`.
4. Chuột phải trong một hàm bị gạch chân → **SIC: Giải thích hàm / lỗi này** (cần khóa LLM).

## 6. (Tùy chọn) Tự build plugin

Cần Node.js 20 LTS (https://nodejs.org/):
```bat
cd plugin
npm ci
npm run package
```

## 7. Gỡ / dừng

```bat
docker compose down
code --uninstall-extension sic-team.sic-code-assistant
```

## 8. Bảng kiểm tra trên máy sạch (điền khi thử)

| # | Bước | Kết quả | Ghi chú |
|---|---|---|---|
| 1 | `docker version` chạy được | | |
| 2 | `docker compose up -d --build` thành công | | thời gian build: |
| 3 | `/health` đủ 4 mục `true` | | |
| 4 | Cài `.vsix`, thanh trạng thái hiện SIC | | |
| 5 | Scan `samples/` ra đúng 6 phát hiện Python | | thời gian quét: |
| 6 | Giải thích lỗi chạy được | | |
| 7 | Sinh test, test được chạy trong sandbox | | |
| 8 | Tắt Docker, plugin báo "chưa kết nối" dễ hiểu | | |

Sự cố thường gặp: xem mục "Xử lý sự cố" trong `plugin/README.md`.
