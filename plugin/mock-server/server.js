// AI Service GIẢ để thử plugin khi chưa có AI Service thật (chưa dùng mô hình thật).
// Hỗ trợ: GET /health, POST /scan, GET|DELETE /scan/{id}, POST /explain, /tests, /performance.
// Chạy: npm run mock   (cổng mặc định 8000, đổi bằng biến môi trường PORT)
// MOCK_LLM_DOWN=1 để giả lập LLM không khả dụng (503); MOCK_LLM_MS đổi độ trễ LLM giả.
const http = require("http");

const PORT = Number(process.env.PORT || 8000);
const SECONDS_PER_FILE = Number(process.env.MOCK_FILE_MS || 250); // giả lập thời gian xử lý
const jobs = new Map();
let counter = 0;

// Luật đơn giản chỉ để demo: [regex, cwe, điểm, thông báo]
const RULES = [
  [/execute\(\s*(f["']|"[^"]*"\s*[+%]|'[^']*'\s*[+%]|.*\.format\()/, "CWE-89", 0.87, "Câu SQL được dựng bằng cách nối chuỗi."],
  [/os\.system\(|shell\s*=\s*True/, "CWE-78", 0.82, "Chạy lệnh shell với dữ liệu có thể do người dùng điều khiển."],
  [/pickle\.loads?\(/, "CWE-502", 0.9, "Giải tuần tự hóa dữ liệu không tin cậy."],
  [/\b(eval|exec)\(/, "CWE-95", 0.85, "Thực thi mã động từ chuỗi."],
  [/hashlib\.(md5|sha1)\(/, "CWE-327", 0.6, "Thuật toán băm yếu."],
  [/open\(\s*(f["']|[^)]*\+)/, "CWE-22", 0.7, "Đường dẫn file ghép từ dữ liệu đầu vào, có nguy cơ path traversal."],
];

/** Tách hàm Python rất đơn giản theo thụt lề. */
function functionsOf(content) {
  const lines = content.split(/\r?\n/);
  const defs = [];
  lines.forEach((text, i) => {
    const m = /^(\s*)def\s+([A-Za-z_]\w*)\s*\(/.exec(text);
    if (m) defs.push({ name: m[2], indent: m[1].length, start: i + 1 });
  });
  return defs.map((d, k) => {
    let end = lines.length;
    for (let j = k + 1; j < defs.length; j++) {
      if (defs[j].indent <= d.indent) { end = defs[j].start - 1; break; }
    }
    while (end > d.start && lines[end - 1].trim() === "") end--;
    return { ...d, end };
  });
}

function scanFile(file) {
  const lines = file.content.split(/\r?\n/);
  const findings = [];
  for (const fn of functionsOf(file.content)) {
    const hits = [];
    let best = null;
    for (let ln = fn.start; ln <= fn.end; ln++) {
      const text = lines[ln - 1];
      if (/^\s*#/.test(text)) continue;
      for (const [re, cwe, score, message] of RULES) {
        if (re.test(text)) {
          hits.push(ln);
          if (!best || score > best.score) best = { cwe, score, message };
        }
      }
    }
    if (best) {
      findings.push({
        file: file.path, function: fn.name, start_line: fn.start, end_line: fn.end,
        cwe: best.cwe, score: best.score, source: "mock",
        suspicious_lines: [...new Set(hits)], message: best.message,
      });
    }
  }
  return findings;
}

function startJob(files) {
  const id = `mock-${++counter}`;
  const job = { id, status: "running", total: files.length, done: 0, findings: [], timer: null };
  jobs.set(id, job);
  let i = 0;
  job.timer = setInterval(() => {
    if (job.status !== "running") return clearInterval(job.timer);
    if (i < files.length) {
      job.findings.push(...scanFile(files[i]));
      job.done = ++i;
    }
    if (i >= files.length) {
      job.status = "done";
      clearInterval(job.timer);
    }
  }, SECONDS_PER_FILE);
  return job;
}

function send(res, code, obj) {
  res.writeHead(code, { "Content-Type": "application/json; charset=utf-8" });
  res.end(JSON.stringify(obj));
}

// ---- Các endpoint LLM giả: /explain, /tests, /performance ----
const LLM_DOWN = process.env.MOCK_LLM_DOWN === "1";
const LLM_DELAY = Number(process.env.MOCK_LLM_MS || 800);

function readJson(req, cb) {
  let body = "";
  req.on("data", (c) => (body += c));
  req.on("end", () => {
    try { cb(null, JSON.parse(body || "{}")); } catch (e) { cb(e); }
  });
}

function llmRoute(req, res, handler) {
  readJson(req, (err, data) => {
    if (err) return send(res, 400, { detail: "JSON không hợp lệ" });
    if (typeof data.code !== "string" || !data.code.trim()) {
      return send(res, 400, { detail: "Thiếu trường code" });
    }
    if (LLM_DOWN) return send(res, 503, { detail: "LLM tạm thời không khả dụng" });
    setTimeout(() => send(res, 200, handler(data)), LLM_DELAY);
  });
}

function ruleOf(code) {
  for (const [re, cwe, score, message] of RULES) {
    if (re.test(code)) return { cwe, score, message };
  }
  return null;
}

function explainOf(d) {
  const r = ruleOf(d.code);
  return {
    function: d.function_name,
    cwe: r ? r.cwe : null,
    risk: r ? (r.score >= 0.8 ? "high" : "medium") : "low",
    explanation: r
      ? `[MOCK] ${r.message} Kẻ tấn công có thể điều khiển dữ liệu đầu vào để thay đổi hành vi của hàm ${d.function_name}.`
      : `[MOCK] Không thấy mẫu rủi ro rõ ràng trong hàm ${d.function_name}.`,
    fix_example: r ? "# [MOCK] Dùng truy vấn tham số hóa / API an toàn thay cho nối chuỗi." : null,
  };
}

function testsOf(d) {
  const name = d.function_name || "func";
  return {
    function: name,
    assumptions: {
      inputs: [{ name: "x", type: "str", example: "abc" }],
      mocks: ["Kết nối cơ sở dữ liệu được thay bằng đối tượng giả"],
      notes: "[MOCK] Giả định tham số đầu tiên là chuỗi do người dùng nhập.",
    },
    test_code: `def test_${name}_basic():\n    # [MOCK]\n    assert ${name}("abc") is not None\n`,
    run_result: { total: 2, passed: 2, failed: 0, duration_ms: 120, output: "2 passed in 0.12s" },
  };
}

function performanceOf(d) {
  return {
    function: d.function_name,
    suggestions: [
      { title: "[MOCK] Tránh tính lại trong vòng lặp", detail: "Đưa phép tính không đổi ra ngoài vòng lặp." },
      { title: "[MOCK] Dùng set thay list khi kiểm tra tồn tại", detail: "Độ phức tạp từ O(n) xuống O(1)." },
    ],
  };
}

const server = http.createServer((req, res) => {
  const url = req.url.split("?")[0];
  if (req.method === "GET" && url === "/health") {
    return send(res, 200, { status: "ok", model_loaded: false, version: "mock-0.3" });
  }
  if (req.method === "POST" && url === "/explain") return llmRoute(req, res, explainOf);
  if (req.method === "POST" && url === "/tests") return llmRoute(req, res, testsOf);
  if (req.method === "POST" && url === "/performance") return llmRoute(req, res, performanceOf);
  if (req.method === "POST" && url === "/scan") {
    let body = "";
    req.on("data", (c) => (body += c));
    req.on("end", () => {
      try {
        const { files } = JSON.parse(body);
        if (!Array.isArray(files)) throw new Error("thiếu files");
        const job = startJob(files);
        send(res, 200, { scan_id: job.id });
      } catch (e) {
        send(res, 400, { detail: String(e.message || e) });
      }
    });
    return;
  }
  const m = /^\/scan\/([\w-]+)$/.exec(url);
  if (m) {
    const job = jobs.get(m[1]);
    if (!job) return send(res, 404, { detail: "Không tìm thấy scan_id" });
    if (req.method === "GET") {
      return send(res, 200, {
        scan_id: job.id, status: job.status,
        progress: { done: job.done, total: job.total }, findings: job.findings,
      });
    }
    if (req.method === "DELETE") {
      if (job.status === "running") job.status = "cancelled";
      return send(res, 200, { scan_id: job.id, status: job.status });
    }
  }
  send(res, 404, { detail: "Not found" });
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Mock AI Service dang chay: http://localhost:${PORT}/health (Ctrl+C de dung)`);
});