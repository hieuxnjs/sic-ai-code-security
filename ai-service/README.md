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
│   │   └── assist.py     # POST /explain, /tests/analyze, /tests, /performance
│   ├── parser/treesitter_parser.py      # [Người 2] extract_functions(source, language) bằng tree-sitter
│   ├── scanner/semgrep_runner.py# [Người 2] chạy Semgrep CLI trên lô file
│   ├── scanner/ensemble.py      # [Người 2] gộp Semgrep + mô hình, quy đổi điểm theo ngưỡng
│   ├── scanner/jobs.py          # [Người 2] job nền 2 đợt, tiến độ, hủy, cache theo mã băm hàm
│   ├── model/predictor.py       # [Người 4] predict(code, language) bọc checkpoint UniXcoder (CPU)
│   ├── llm/client.py     # [Người 3] gọi Gemini / API tương thích OpenAI, luôn trả JSON, cache
│   ├── llm/prompts.py    # [Người 3] prompt giải thích, phân tích giả định, sinh test, sửa test, hiệu năng
│   ├── llm/secrets_filter.py # [Người 3] ẩn chuỗi giống bí mật trước khi gửi code ra ngoài
│   ├── llm/service.py    # [Người 3] luồng /explain, /tests (2 lần gọi LLM + sandbox + sửa 1 lần), /performance
│   └── sandbox/runner.py # [Người 3] chạy pytest trong container: --network none, read-only, giới hạn RAM/CPU/PID
├── sandbox_image/        # Dockerfile + runner.py của image sandbox (sic-sandbox-python)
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

## Chạy bằng Docker

```bash
# Đặt checkpoint (thư mục best_model từ Kaggle) vào checkpoints/unixcoder_best/
docker build -t sic-sandbox-python:latest ai-service/sandbox_image   # 1 lần: image chạy unit test
docker compose up --build
```

## LLM và sandbox

- Điền `LLM_API_KEY` (Gemini: https://aistudio.google.com/apikey) trong `ai-service/.env`, rồi khởi động lại service.
- `/health` báo `llm_configured` và `sandbox_available` (kèm `sandbox_error` nếu thiếu image/Docker).
- `/tests` gọi LLM 2 lần: phân tích giả định -> sinh test; test Python chạy trong sandbox, lỗi import/cú pháp
  thì cho LLM sửa 1 lần. `/tests/analyze` trả riêng bước giả định để plugin cho dev xác nhận rồi gửi lại
  trong trường `assumptions` của `/tests`.
- Code chỉ được gửi tới LLM sau khi ẩn chuỗi giống bí mật; test KHÔNG BAO GIỜ chạy trên máy host.

## Mô hình

- Copy thư mục `best_model` do `ml/train.py` lưu (có `config.json`, trọng số, tokenizer) vào
  `checkpoints/unixcoder_best/` (chung) hoặc `checkpoints/unixcoder_best/<language>/` (riêng từng ngôn ngữ).
- Ngưỡng `MODEL_THRESHOLD_DEFAULT` lấy từ nhật ký thí nghiệm (Python seed 42: 0.46).
- Không có checkpoint thì service vẫn chạy, chỉ dùng Semgrep (`/health` báo `model_loaded: false`).

## Hợp đồng API

`docs/openapi/openapi.yaml` được sinh từ code: `python tools/export_openapi.py`. Sửa `app/schemas.py`
rồi sinh lại, không sửa tay file YAML. Sau khi đóng băng v1.0 chỉ thêm trường tùy chọn.
