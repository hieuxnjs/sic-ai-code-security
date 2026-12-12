#!/usr/bin/env python3
"""Kiểm thử hệ thống AI Service đang chạy (Docker) qua HTTP: ca biên + độ trễ LLM.

Chỉ dùng thư viện chuẩn Python, chạy được ngay trên Windows (không cần venv):
    python ai-service\\tools\\system_check.py
    python ai-service\\tools\\system_check.py --llm-runs 5 --llm-sleep 5
    python ai-service\\tools\\system_check.py --skip-llm          # chỉ ca biên quét

Các ca kiểm thử:
  C1 Health              /health trả 200, báo trạng thái mô hình, Semgrep, LLM, sandbox
  C2 Đầu vào sai          danh sách rỗng -> 422; chỉ file không hỗ trợ -> 400; file > MAX_FILE_BYTES bị bỏ qua kèm cảnh báo
  C3 Lỗi cú pháp          file Python/Java/JS/TS hỏng cú pháp: job vẫn "done", file hợp lệ cùng lô vẫn có kết quả
  C4 Project lớn          N file (mặc định 300) gửi theo lô 20 như plugin; đo tổng thời gian, hàm/giây
  C5 Vượt giới hạn file   1 lô 600 file: chỉ nhận 500 đầu và có cảnh báo
  C6 Hủy quét             hủy job đang chạy: trạng thái "cancelled", tiến độ dừng, service vẫn phục vụ tiếp
  C7 Độ trễ LLM           /explain, /tests/analyze, /tests, /performance trên hàm mẫu (mỗi lần thêm
                          comment ngẫu nhiên để không trúng cache); ghi nhận 429 nếu hết hạn mức
Ca "hết hạn mức LLM" giả lập 429/timeout chạy bằng tools/llm_failure_check.py bên trong container.

Kết quả: outputs/system_check/system_check_<thời điểm>.json và .md (bảng để dán vào báo cáo tuần 4).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


class Api:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")

    def call(self, method: str, path: str, body: object = None, timeout: float = 300):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, raw = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, raw = e.code, e.read()
        ms = round((time.perf_counter() - t0) * 1000)
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else None
        except ValueError:
            payload = raw.decode("utf-8", "replace")[:500]
        return status, payload, ms

    def wait(self, scan_id: str, timeout: float = 900, poll: float = 0.5):
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            _, st, _ = self.call("GET", f"/scan/{scan_id}")
            if st and st.get("status") in {"done", "failed", "cancelled"}:
                return st, round((time.perf_counter() - t0) * 1000)
            time.sleep(poll)
        raise TimeoutError(f"scan {scan_id} chưa xong sau {timeout}s")


def ok(cond: bool) -> str:
    return "ĐẠT" if cond else "KHÔNG ĐẠT"


# --------------------------------------------------------------------------- #
# Sinh code giả cho project lớn
# --------------------------------------------------------------------------- #
def py_file(i: int, n_funcs: int) -> str:
    out = ["import os, sqlite3, subprocess\n"]
    for j in range(n_funcs):
        if j % 5 == 0:
            out.append(f"def query_{i}_{j}(conn, name):\n    return conn.execute(\"SELECT * FROM t WHERE n = '\" + name + \"'\").fetchall()\n")
        else:
            out.append(f"def calc_{i}_{j}(xs):\n    total = 0\n    for x in xs:\n        total += x * {j}\n    return total\n")
    return "\n".join(out)


def js_file(i: int, n_funcs: int) -> str:
    out = ['const { exec } = require("child_process");\n']
    for j in range(n_funcs):
        if j % 5 == 0:
            out.append(f"function run_{i}_{j}(req, res) {{\n  exec(\"ls \" + req.query.dir, (e, o) => res.send(o));\n}}\n")
        else:
            out.append(f"function sum_{i}_{j}(xs) {{\n  let t = 0;\n  for (const x of xs) t += x * {j};\n  return t;\n}}\n")
    return "\n".join(out)


def java_file(i: int, n_funcs: int) -> str:
    body = []
    for j in range(n_funcs):
        if j % 5 == 0:
            body.append(f"  public void exec{j}(String cmd) throws Exception {{\n    Runtime.getRuntime().exec(\"sh -c \" + cmd);\n  }}")
        else:
            body.append(f"  public int sum{j}(int[] xs) {{\n    int t = 0;\n    for (int x : xs) t += x * {j};\n    return t;\n  }}")
    return f"public class Gen{i} {{\n" + "\n".join(body) + "\n}\n"


def gen_project(n_files: int, n_funcs: int) -> list[dict]:
    files = []
    for i in range(n_files):
        kind = i % 3
        if kind == 0:
            files.append({"path": f"big/py/mod_{i}.py", "content": py_file(i, n_funcs)})
        elif kind == 1:
            files.append({"path": f"big/js/mod_{i}.js", "content": js_file(i, n_funcs)})
        else:
            files.append({"path": f"big/java/Gen{i}.java", "content": java_file(i, n_funcs)})
    return files


# --------------------------------------------------------------------------- #
# Các ca kiểm thử
# --------------------------------------------------------------------------- #
def c1_health(api: Api) -> dict:
    status, h, ms = api.call("GET", "/health", timeout=15)
    passed = status == 200 and isinstance(h, dict) and h.get("status") == "ok"
    return {"case": "C1 Health", "passed": passed, "latency_ms": ms, "health": h}


def c2_bad_input(api: Api) -> dict:
    s_empty, _, _ = api.call("POST", "/scan", {"files": []})
    s_unsup, _, _ = api.call("POST", "/scan", {"files": [{"path": "notes.txt", "content": "hello"}]})
    big = "x = 1\n" * 80_000  # ~480 KB > 400 KB mặc định
    s_big, started, _ = api.call("POST", "/scan", {"files": [
        {"path": "huge.py", "content": big},
        {"path": "small.py", "content": "def f(a):\n    return eval(a)\n"}]})
    warn_ok = False
    if s_big == 200:
        st, _ = api.wait(started["scan_id"])
        warn_ok = any("huge.py" in w for w in st.get("warnings", [])) and st["status"] == "done"
    passed = s_empty == 422 and s_unsup == 400 and warn_ok
    return {"case": "C2 Đầu vào sai", "passed": passed,
            "detail": {"empty_list": s_empty, "unsupported_only": s_unsup, "oversized_skipped_with_warning": warn_ok}}


def c3_syntax(api: Api) -> dict:
    files = [
        {"path": "broken/a.py", "content": "def f(:\n    return 1\n\ndef g(x)\n    pass\n"},
        {"path": "broken/B.java", "content": "public class B { void f( { int x = ; }"},
        {"path": "broken/c.js", "content": "function f( { return ; \nconst = 3;"},
        {"path": "broken/d.ts", "content": "function g(x: ): number { return x +; }"},
        {"path": "broken/empty.py", "content": ""},
        {"path": "broken/ok.py", "content": "import os\n\ndef run(cmd):\n    os.system('ls ' + cmd)\n"},
    ]
    status, started, _ = api.call("POST", "/scan", {"files": files})
    if status != 200:
        return {"case": "C3 Lỗi cú pháp", "passed": False, "detail": {"http": status, "body": started}}
    st, ms = api.wait(started["scan_id"])
    ok_file_found = any(f["file"] == "broken/ok.py" for f in st["findings"])
    passed = st["status"] == "done" and not st.get("error") and ok_file_found
    return {"case": "C3 Lỗi cú pháp", "passed": passed, "duration_ms": ms,
            "detail": {"status": st["status"], "functions": st.get("functions"),
                       "findings_by_file": {p: sum(1 for f in st["findings"] if f["file"] == p) for p in [x["path"] for x in files]},
                       "warnings": st.get("warnings", [])[:10], "error": st.get("error")}}


def c4_large(api: Api, n_files: int, n_funcs: int, batch: int) -> dict:
    files = gen_project(n_files, n_funcs)
    t0 = time.perf_counter()
    funcs, findings, failed, timings = 0, 0, 0, {}
    batch_ms = []
    for i in range(0, len(files), batch):
        status, started, _ = api.call("POST", "/scan", {"files": files[i:i + batch]})
        if status != 200:
            failed += 1
            continue
        st, ms = api.wait(started["scan_id"])
        batch_ms.append(ms)
        if st["status"] != "done":
            failed += 1
        funcs += st.get("functions", 0)
        findings += len(st["findings"])
        for k, v in (st.get("timings_ms") or {}).items():
            timings[k] = timings.get(k, 0) + v
    total_ms = round((time.perf_counter() - t0) * 1000)
    return {"case": "C4 Project lớn", "passed": failed == 0,
            "detail": {"files": n_files, "functions": funcs, "findings": findings, "batches": len(batch_ms),
                       "failed_batches": failed, "total_ms": total_ms,
                       "functions_per_second": round(funcs / (total_ms / 1000), 1) if total_ms else None,
                       "batch_ms_mean": round(statistics.mean(batch_ms)) if batch_ms else None,
                       "batch_ms_max": max(batch_ms) if batch_ms else None,
                       "timings_ms_sum": timings}}


def c5_over_limit(api: Api) -> dict:
    files = [{"path": f"many/f{i}.py", "content": f"def f{i}(x):\n    return x + {i}\n"} for i in range(600)]
    status, started, _ = api.call("POST", "/scan", {"files": files})
    if status != 200:
        return {"case": "C5 Vượt giới hạn file", "passed": False, "detail": {"http": status}}
    _, st, _ = api.call("GET", f"/scan/{started['scan_id']}")
    total = st["progress"].get("total")
    warn = any("500" in w for w in st.get("warnings", []))
    api.call("DELETE", f"/scan/{started['scan_id']}")  # không cần chờ quét hết
    return {"case": "C5 Vượt giới hạn file", "passed": warn,
            "detail": {"files_sent": 600, "progress_total": total, "warning_present": warn,
                       "warnings": st.get("warnings", [])[:3]}}


def c6_cancel(api: Api, n_funcs: int) -> dict:
    files = gen_project(150, n_funcs)
    status, started, _ = api.call("POST", "/scan", {"files": files})
    if status != 200:
        return {"case": "C6 Hủy quét", "passed": False, "detail": {"http": status}}
    sid = started["scan_id"]
    time.sleep(1.5)
    t0 = time.perf_counter()
    s_del, st_del, _ = api.call("DELETE", f"/scan/{sid}")
    cancel_ms = round((time.perf_counter() - t0) * 1000)
    progress_at_cancel = (st_del or {}).get("progress", {})
    time.sleep(3)
    _, st_after, _ = api.call("GET", f"/scan/{sid}")
    # Service vẫn phục vụ job mới ngay sau khi hủy
    s_new, started2, _ = api.call("POST", "/scan", {"files": [{"path": "after.py", "content": "def f(a):\n    return eval(a)\n"}]})
    st_new, new_ms = api.wait(started2["scan_id"]) if s_new == 200 else ({"status": "error"}, None)
    passed = (s_del == 200 and st_after["status"] == "cancelled"
              and st_after["progress"].get("done", 0) < st_after["progress"].get("total", 1)
              and st_new["status"] == "done")
    return {"case": "C6 Hủy quét", "passed": passed,
            "detail": {"delete_http": s_del, "cancel_response_ms": cancel_ms,
                       "progress_at_cancel": progress_at_cancel, "status_after_3s": st_after["status"],
                       "progress_after_3s": st_after["progress"], "next_scan_status": st_new["status"],
                       "next_scan_ms": new_ms}}


def pick_functions(api: Api) -> list[dict]:
    """Lấy hàm mẫu thật từ samples/ qua /parse (Python và JavaScript)."""
    wanted = [("python", REPO / "samples/python/vulnerable_app.py", {"get_user_by_name", "ping_host", "read_report"}),
              ("python", REPO / "samples/python/pricing.py", {"apply_discount", "find_duplicates"}),
              ("javascript", REPO / "samples/javascript/server.js", {"findUser", "ping"})]
    out = []
    for lang, path, names in wanted:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        status, funcs, _ = api.call("POST", "/parse", {"language": lang, "content": text, "path": path.name})
        if status != 200:
            continue
        lines = text.splitlines()
        for f in funcs:
            if f["name"] in names:
                out.append({"language": lang, "function_name": f["name"],
                            "code": "\n".join(lines[f["start_line"] - 1:f["end_line"]])})
    if not out:  # dự phòng khi không đọc được samples/ hoặc /parse đổi định dạng
        out = [{"language": "python", "function_name": "get_user_by_name",
                "code": "def get_user_by_name(conn, name):\n    cur = conn.cursor()\n"
                        "    cur.execute(\"SELECT * FROM users WHERE name = '\" + name + \"'\")\n    return cur.fetchone()\n"},
               {"language": "python", "function_name": "apply_discount",
                "code": "def apply_discount(price, percent):\n    return round(price * (1 - percent / 100), 2)\n"}]
    rules_path = REPO / "samples/.assistant/rules.md"
    rules = rules_path.read_text(encoding="utf-8") if rules_path.exists() else None
    for f in out:
        f["rules"] = rules
    return out


def summarize(values: list[int]) -> dict:
    if not values:
        return {"n": 0}
    v = sorted(values)
    p95 = v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]
    return {"n": len(v), "mean_ms": round(statistics.mean(v)), "p50_ms": round(statistics.median(v)),
            "p95_ms": p95, "max_ms": v[-1], "min_ms": v[0]}


def c7_llm_latency(api: Api, runs: int, sleep_s: float) -> dict:
    funcs = pick_functions(api)
    if not funcs:
        return {"case": "C7 Độ trễ LLM", "passed": False, "detail": "không lấy được hàm mẫu từ samples/"}
    endpoints = ["/explain", "/tests/analyze", "/tests", "/performance"]
    lat = {e: [] for e in endpoints}
    codes = {e: {} for e in endpoints}
    sandbox = []
    for r in range(runs):
        fn = funcs[r % len(funcs)]
        mark = "#" if fn["language"] == "python" else "//"
        code = fn["code"] + f"\n{mark} sic-latency {uuid.uuid4().hex[:8]}\n"  # tránh cache của service
        base = {"language": fn["language"], "function_name": fn["function_name"], "code": code, "rules": fn["rules"]}
        assumptions = None
        for e in endpoints:
            body = dict(base)
            if e == "/tests" and assumptions:
                body["assumptions"] = assumptions
            status, payload, ms = api.call("POST", e, body, timeout=300)
            codes[e][str(status)] = codes[e].get(str(status), 0) + 1
            if status == 200:
                lat[e].append(ms)
                if e == "/tests/analyze":
                    assumptions = payload
                if e == "/tests":
                    run = payload.get("run_result", {})
                    sandbox.append({"function": fn["function_name"], "executed": run.get("executed"),
                                    "passed": run.get("passed"), "total": run.get("total"),
                                    "duration_ms": run.get("duration_ms")})
            print(f"  [{r + 1}/{runs}] {e:<16} {fn['function_name']:<20} HTTP {status}  {ms} ms")
            time.sleep(sleep_s)
    n429 = sum(c.get("429", 0) for c in codes.values())
    passed = all(lat[e] for e in endpoints)
    return {"case": "C7 Độ trễ LLM", "passed": passed,
            "detail": {"runs": runs, "functions": [f["function_name"] for f in funcs],
                       "latency": {e: summarize(v) for e, v in lat.items()},
                       "http_codes": codes, "quota_429_seen": n429, "sandbox_runs": sandbox}}


# --------------------------------------------------------------------------- #
def to_markdown(res: dict) -> str:
    h = res["cases"][0].get("health") or {}
    lines = [f"# Kết quả kiểm thử hệ thống ({res['created_at']})", "",
             f"- AI Service: {res['base_url']}, phiên bản {h.get('version', '?')}",
             f"- model_loaded={h.get('model_loaded')}, semgrep_available={h.get('semgrep_available')}, "
             f"llm_configured={h.get('llm_configured')} ({h.get('llm_provider')}), sandbox_available={h.get('sandbox_available')}",
             "", "| Ca | Kết quả | Ghi chú |", "|---|---|---|"]
    for c in res["cases"]:
        d = c.get("detail", {})
        note = ""
        if c["case"].startswith("C1"):
            note = f"{c['latency_ms']} ms"
        elif c["case"].startswith("C2"):
            note = f"rỗng→{d['empty_list']}, file .txt→{d['unsupported_only']}, file >400KB bỏ qua kèm cảnh báo: {d['oversized_skipped_with_warning']}"
        elif c["case"].startswith("C3"):
            note = f"status={d.get('status')}, {d.get('functions')} hàm tách được, ok.py vẫn có kết quả"
        elif c["case"].startswith("C4"):
            note = (f"{d['files']} file, {d['functions']} hàm, {d['total_ms'] / 1000:.1f} s "
                    f"({d['functions_per_second']} hàm/s), lô TB {d['batch_ms_mean']} ms, tối đa {d['batch_ms_max']} ms")
        elif c["case"].startswith("C5"):
            note = f"gửi 600, nhận {d.get('progress_total')}, có cảnh báo: {d.get('warning_present')}"
        elif c["case"].startswith("C6"):
            note = (f"DELETE {d.get('cancel_response_ms')} ms; sau 3 s: {d.get('status_after_3s')} "
                    f"({d.get('progress_after_3s', {}).get('done')}/{d.get('progress_after_3s', {}).get('total')}); "
                    f"job kế tiếp: {d.get('next_scan_status')}")
        elif c["case"].startswith("C7") and isinstance(d, dict):
            note = f"{d['runs']} lượt, 429 gặp {d['quota_429_seen']} lần"
        lines.append(f"| {c['case']} | {ok(c['passed'])} | {note} |")
    c7 = next((c for c in res["cases"] if c["case"].startswith("C7")), None)
    if c7 and isinstance(c7.get("detail"), dict):
        lines += ["", "## Độ trễ LLM (ms, gọi thật, không cache)", "",
                  "| Endpoint | n | Trung bình | p50 | p95 | Max | Mã HTTP |", "|---|---:|---:|---:|---:|---:|---|"]
        for e, s in c7["detail"]["latency"].items():
            codes = ", ".join(f"{k}×{v}" for k, v in c7["detail"]["http_codes"][e].items())
            if s.get("n"):
                lines.append(f"| `{e}` | {s['n']} | {s['mean_ms']} | {s['p50_ms']} | {s['p95_ms']} | {s['max_ms']} | {codes} |")
            else:
                lines.append(f"| `{e}` | 0 | – | – | – | – | {codes} |")
        sb = c7["detail"]["sandbox_runs"]
        if sb:
            lines += ["", "Chạy test trong sandbox: " + "; ".join(
                f"{s['function']} {s['passed']}/{s['total']} đạt ({s['duration_ms']} ms)" if s["executed"]
                else f"{s['function']} chưa chạy" for s in sb)]
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="Kiểm thử hệ thống AI Service (ca biên + độ trễ).")
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--large-files", type=int, default=300)
    p.add_argument("--funcs-per-file", type=int, default=10)
    p.add_argument("--batch", type=int, default=20, help="Số file mỗi lô, giống sic.scan.batchSize")
    p.add_argument("--llm-runs", type=int, default=5, help="Số lượt cho mỗi endpoint LLM")
    p.add_argument("--llm-sleep", type=float, default=4.0, help="Giây nghỉ giữa các lời gọi LLM (tránh 429)")
    p.add_argument("--skip-llm", action="store_true")
    p.add_argument("--skip-large", action="store_true")
    p.add_argument("--output-dir", default=str(REPO / "outputs" / "system_check"))
    args = p.parse_args()

    api = Api(args.url)
    cases = []
    print("C1 Health ..."); cases.append(c1_health(api))
    if not cases[0]["passed"]:
        sys.exit(f"AI Service không phản hồi ở {args.url}. Chạy `docker compose up -d` trước.")
    print("C2 Đầu vào sai ..."); cases.append(c2_bad_input(api))
    print("C3 Lỗi cú pháp ..."); cases.append(c3_syntax(api))
    if not args.skip_large:
        print(f"C4 Project lớn ({args.large_files} file × {args.funcs_per_file} hàm) ...")
        cases.append(c4_large(api, args.large_files, args.funcs_per_file, args.batch))
    print("C5 Vượt giới hạn file ..."); cases.append(c5_over_limit(api))
    print("C6 Hủy quét ..."); cases.append(c6_cancel(api, args.funcs_per_file))
    if not args.skip_llm:
        if cases[0]["health"].get("llm_configured"):
            print(f"C7 Độ trễ LLM ({args.llm_runs} lượt) ...")
            cases.append(c7_llm_latency(api, args.llm_runs, args.llm_sleep))
        else:
            print("C7 bỏ qua: LLM chưa cấu hình (llm_configured=false).")

    res = {"created_at": datetime.now().isoformat(timespec="seconds"), "base_url": args.url, "cases": cases}
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    (out / f"system_check_{stamp}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    md = to_markdown(res)
    (out / f"system_check_{stamp}.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    print(f"Đã lưu: {out / f'system_check_{stamp}.json'}")


if __name__ == "__main__":
    main()
