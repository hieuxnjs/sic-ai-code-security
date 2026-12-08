# Thư mục `ai-service/` — Backend FastAPI điều phối AI & Sandbox

Nhiều thành viên cùng làm việc trong `ai-service/`, vì vậy **mỗi người làm đúng thư mục con được phân công** để không đụng độ (merge conflict):

```
ai-service/
├── .env.example          # Mẫu biến môi trường (copy thành .env khi chạy local, KHÔNG commit .env)
├── app/
│   ├── main.py           # Khởi tạo FastAPI, nạp model 1 lần khi startup (Bảo dựng khung, Hiếu gắn model/Docker)
│   ├── routers/          # Định nghĩa HTTP endpoints theo docs/openapi/
│   │   ├── health.py     # GET /health (Bảo tuần 1 -> Hiếu bổ sung trạng thái model tuần 3)
│   │   ├── scan.py       # POST /scan, GET /scan/{id}, DELETE /scan/{id} (Bảo mock tuần 1 -> Mạnh làm thật tuần 2-3)
│   │   └── assist.py     # POST /explain, /tests, /performance (Bảo tuần 3)
│   ├── parser/           # [Người 2 - Mạnh] tree-sitter tách hàm (extract_functions) & dựng gói ngữ cảnh
│   ├── scanner/          # [Người 2 - Mạnh] Semgrep wrapper, cache theo mã băm hàm, logic ensemble
│   ├── model/            # [Người 4 - Hiếu] predict(code, language), XAI explain_lines(), tối ưu CPU/ONNX
│   ├── llm/              # [Người 3 - Bảo] LLM client, prompt templates, bộ lọc chuỗi bí mật
│   └── sandbox/          # [Người 3 - Bảo] Docker sandbox chạy kiểm chứng unit test (--network none, giới hạn RAM/CPU)
└── tests/                # Unit test cho từng module (đặt tên test_<module>.py theo người phụ trách)
```

## Chạy thử local (tham khảo)
```bash
cp ai-service/.env.example ai-service/.env
uvicorn app.main:app --reload --app-dir ai-service
```
