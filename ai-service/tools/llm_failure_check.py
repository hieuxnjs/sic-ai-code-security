#!/usr/bin/env python3
"""Giả lập LLM lỗi (hết hạn mức 429, quá thời gian, lỗi 500, trả rác) và kiểm tra AI Service xử lý đúng.

Chạy BÊN TRONG container (không gọi mạng thật, không tốn hạn mức), từ thư mục gốc repo trên Windows:
    docker compose cp ai-service\\tools\\llm_failure_check.py ai-service:/tmp/llm_failure_check.py
    docker compose exec -w /srv/ai-service ai-service python /tmp/llm_failure_check.py

Kỳ vọng:
  - 429 từ nhà cung cấp -> AI Service trả 429 "Đã vượt hạn mức gọi LLM." (plugin báo tạm thời không khả dụng)
  - Hết thời gian chờ -> 503 "LLM phản hồi quá lâu."
  - Lỗi 500 / mất kết nối -> 503
  - Trả nội dung không phải JSON -> 503 sau khi thử lại
  - Trong lúc LLM lỗi, /scan vẫn chạy bình thường (quét không phụ thuộc LLM)
"""

from __future__ import annotations

import json
import sys
import time
import uuid

from pathlib import Path  # noqa: E402

# Trong container code nằm ở /srv/ai-service; chạy ngoài container thì dùng thư mục ai-service của repo
sys.path.insert(0, "/srv/ai-service" if Path("/srv/ai-service/app").exists() else str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.llm.client as llm_client  # noqa: E402
from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)  # không dùng `with` nên không nạp lại mô hình


def body() -> dict:
    # Mỗi ca một đoạn code khác nhau để không trúng cache của LlmClient
    return {"language": "python", "function_name": "calc",
            "code": f"def calc(expr):\n    return eval(expr)  # {uuid.uuid4().hex[:8]}\n"}


def fake_response(status: int, payload: object):
    def _post(url, *a, **kw):
        return httpx.Response(status, request=httpx.Request("POST", url),
                              content=json.dumps(payload).encode() if not isinstance(payload, bytes) else payload)
    return _post


def raise_exc(exc):
    def _post(url, *a, **kw):
        raise exc
    return _post


def garbage_ok(url, *a, **kw):
    text = "xin lỗi, tôi không trả JSON được"
    if "generativelanguage" in url:
        payload = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    else:
        payload = {"choices": [{"message": {"content": text}}]}
    return httpx.Response(200, request=httpx.Request("POST", url), content=json.dumps(payload).encode())


CASES = [
    ("Hết hạn mức (429)", fake_response(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}), 429, "hạn mức"),
    ("Quá thời gian chờ", raise_exc(httpx.ReadTimeout("timeout")), 503, "quá lâu"),
    ("Lỗi máy chủ LLM (500)", fake_response(500, {"error": "internal"}), 503, "HTTP 500"),
    ("Mất kết nối", raise_exc(httpx.ConnectError("connection refused")), 503, "Không kết nối"),
    ("Trả nội dung không phải JSON", garbage_ok, 503, "không đọc được"),
]


def main() -> None:
    real_post, real_configured = llm_client.httpx.post, llm_client.llm_configured
    llm_client.llm_configured = lambda: True  # coi như đã có key, để đi tới bước gọi mạng
    results = []
    try:
        for name, fake, want_status, want_text in CASES:
            llm_client.httpx.post = fake
            for ep in ["/explain", "/performance", "/tests/analyze"]:
                t0 = time.perf_counter()
                r = client.post(ep, json=body())
                ms = round((time.perf_counter() - t0) * 1000)
                detail = (r.json() or {}).get("detail", "") if r.headers.get("content-type", "").startswith("application/json") else r.text
                passed = r.status_code == want_status and want_text.lower() in str(detail).lower()
                results.append({"case": name, "endpoint": ep, "http": r.status_code, "ms": ms,
                                "detail": str(detail)[:120], "passed": passed})

        # Quét vẫn hoạt động khi LLM đang lỗi
        llm_client.httpx.post = fake_response(429, {})
        r = client.post("/scan", json={"files": [{"path": "a.py", "content": "import os\n\ndef run(c):\n    os.system('ls ' + c)\n"}]})
        st = {"status": "error"}
        if r.status_code == 200:
            sid = r.json()["scan_id"]
            for _ in range(240):
                st = client.get(f"/scan/{sid}").json()
                if st["status"] in {"done", "failed", "cancelled"}:
                    break
                time.sleep(0.5)
        results.append({"case": "Quét khi LLM lỗi", "endpoint": "/scan", "http": r.status_code, "ms": None,
                        "detail": f"status={st.get('status')}, findings={len(st.get('findings', []))}",
                        "passed": st.get("status") == "done"})
    finally:
        llm_client.httpx.post, llm_client.llm_configured = real_post, real_configured

    print(f"Nhà cung cấp cấu hình: {settings.llm_provider}\n")
    print("| Ca | Endpoint | HTTP | Thời gian (ms) | Thông báo | Kết quả |")
    print("|---|---|---:|---:|---|---|")
    for x in results:
        print(f"| {x['case']} | `{x['endpoint']}` | {x['http']} | {x['ms'] if x['ms'] is not None else '–'} | "
              f"{x['detail']} | {'ĐẠT' if x['passed'] else 'KHÔNG ĐẠT'} |")
    n_ok = sum(x["passed"] for x in results)
    print(f"\nĐạt {n_ok}/{len(results)} ca.")
    sys.exit(0 if n_ok == len(results) else 1)


if __name__ == "__main__":
    main()
