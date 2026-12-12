# Thư mục `ai-service/` — Backend FastAPI điều phối AI & Sandbox

```
ai-service/
├── .env.example          # Mẫu biến môi trường (copy thành .env, KHÔNG commit .env)
├── requirements.txt      # Thư viện chạy service; requirements-dev.txt thêm pytest
├── Dockerfile            # Image CPU (docker-compose.yml ở thư mục gốc repo)
├── rules/                # Bộ luật Semgrep chạy offline (python.yaml, java.yaml, javascript.yaml)
├── app/
│   ├── main.py           # Khởi tạo FastAPI, nạp mô hình nền khi startup
│   ├── config.py         # Đọc cấu hình từ biến môi trường / .env
│   ├── schemas.py        # Kiểu request/response = nguồn sinh docs/openapi/openapi.yaml
│   ├── routers/
│   │   ├── health.py     # GET /health
│   │   ├── scan.py       # POST /scan, GET /scan/{id}, DELETE /scan/{id}, POST /parse (debug)
│   │   └── assist.py     # POST /explain, /tests, /performance
│   ├── parser/functions.py      # [Người 2] extract_functions(source, language) bằng tree-sitter
│   ├── scanner/semgrep_runner.py# [Người 2] chạy Semgrep CLI trên lô file
│   ├── scanner/ensemble.py      # [Người 2] gộp Semgrep + mô hình, quy đổi điểm theo ngưỡng
│   ├── scanner/jobs.py          # [Người 2] job nền 2 đợt, tiến độ, hủy, cache theo mã băm hàm
│   ├── model/predictor.py       # [Người 4] predict(code, language) bọc checkpoint UniXcoder (CPU)
│   ├── llm/              # [Người 3] OpenAI-compatible client, prompt, lọc chuỗi bí mật
│   └── sandbox/          # [Người 3] Docker sandbox runner
└── tests/                # pytest: test_parser.py, test_api.py
```

## Chạy local (Linux / macOS / WSL)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r ai-service/requirements-dev.txt
cp ai-service/.env.example ai-service/.env        # sửa nếu cần
uvicorn app.main:app --reload --app-dir ai-service
# Mở http://localhost:8000/docs để thử API; http://localhost:8000/health để kiểm tra
pytest -q ai-service/tests
```

> Semgrep không chạy trên Windows thuần. Trên Windows hãy dùng WSL hoặc Docker (bên dưới).

## LLM theo yêu cầu và Docker sandbox

1. Copy `.env.example` thành `.env`, sau đó cấu hình `LLM_BASE_URL`, `LLM_API_KEY` và `LLM_MODEL_NAME`.
   Endpoint phải dùng HTTPS; HTTP chỉ được phép cho endpoint localhost. Không commit `.env`.
2. `/explain` và `/performance` gửi riêng hàm đã lọc secret tới API tương thích OpenAI Chat Completions.
   `/tests` hiện hỗ trợ Python: gọi LLM hai bước để tạo giả định và test, rồi chạy test trong Docker.
3. Nếu AI Service chạy trực tiếp trên host, cài Docker Desktop và build image sandbox từ thư mục gốc repo:

   ```bat
   docker build -t sic-python-sandbox:latest -f ai-service/sandbox/Dockerfile ai-service/sandbox
   ```

4. Chạy AI Service trên host để có thể gọi Docker CLI. Khi chạy qua `docker compose`, sandbox không được cấp quyền Docker API/socket và endpoint `/tests` sẽ báo 503 thay vì chạy code trên host.

Sandbox chạy với network tắt, filesystem chỉ đọc, user không đặc quyền, giới hạn RAM/CPU/PID và timeout. Không mount workspace hoặc Docker socket vào container sandbox.

## Chạy bằng Docker

```bash
# Đặt checkpoint (thư mục best_model từ Kaggle) vào checkpoints/unixcoder_best/
docker compose up --build
```

## Mô hình

- Copy thư mục `best_model` do `ml/train.py` lưu (có `config.json`, trọng số, tokenizer) vào
  `checkpoints/unixcoder_best/` (chung) hoặc `checkpoints/unixcoder_best/<language>/` (riêng từng ngôn ngữ).
- Ngưỡng `MODEL_THRESHOLD_DEFAULT` lấy từ nhật ký thí nghiệm (Python seed 42: 0.46).
- Không có checkpoint thì service vẫn chạy, chỉ dùng Semgrep (`/health` báo `model_loaded: false`).

## Hợp đồng API

`docs/openapi/openapi.yaml` được sinh từ code: `python tools/export_openapi.py`. Sửa `app/schemas.py`
rồi sinh lại, không sửa tay file YAML. Sau khi đóng băng v1.0 chỉ thêm trường tùy chọn.
