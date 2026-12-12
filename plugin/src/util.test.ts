import * as assert from "assert";
import type { ExplainResult, Finding, TestsResult } from "./api";
import { findFunctionAt, listFunctions } from "./functions";
import { escapeHtml, pageHtml, renderExplain, renderTests } from "./render";
import { buildReportMarkdown, mergeFileFindings, reportBaseName, statusText, summarizeHealth } from "./report";
import { buildTree, countByLevel, filterAndSort, sourceLabel } from "./treeModel";
import { chunk, languageForPath, levelForScore, normalizePath } from "./util";

assert.deepStrictEqual(chunk([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]);
assert.deepStrictEqual(chunk([], 3), []);
assert.deepStrictEqual(chunk([1, 2], 0), [[1], [2]]);
assert.strictEqual(normalizePath(".\\src\\a.py"), "src/a.py");
assert.strictEqual(normalizePath("./b.py"), "b.py");
assert.strictEqual(levelForScore(0.87), "error");
assert.strictEqual(levelForScore(0.8), "error");
assert.strictEqual(levelForScore(0.55), "warning");
assert.strictEqual(levelForScore(0.2), "info");
assert.strictEqual(languageForPath("x/y/app.PY"), "python");
assert.strictEqual(languageForPath("a.tsx"), "typescript");
assert.strictEqual(languageForPath("README"), undefined);

// ---- treeModel ----
const mk = (file: string, start: number, score: number, extra: Partial<Finding> = {}): Finding => ({
  file,
  start_line: start,
  end_line: start + 3,
  score,
  cwe: "CWE-89",
  function: `fn${start}`,
  ...extra,
});
const sample: Finding[] = [
  mk("a.py", 10, 0.55),
  mk(".\\b.py", 5, 0.9, { source: "model+semgrep" }),
  mk("a.py", 30, 0.85),
  mk("c.py", 1, 0.3),
];

// lọc theo ngưỡng và sắp xếp điểm giảm dần
assert.deepStrictEqual(
  filterAndSort(sample, { minScore: 0.5 }).map((f) => f.score),
  [0.9, 0.85, 0.55]
);
// top-N
assert.strictEqual(filterAndSort(sample, { topN: 2 }).length, 2);
assert.strictEqual(filterAndSort(sample, {}).length, 4);
// không làm thay đổi mảng đầu vào
assert.strictEqual(sample[0].start_line, 10);

assert.deepStrictEqual(countByLevel(sample), { error: 2, warning: 1, info: 1 });

// gom theo file: file có điểm cao nhất đứng trước, đường dẫn được chuẩn hóa
const byFile = buildTree(sample, { mode: "file", minScore: 0.5 });
assert.deepStrictEqual(byFile.map((n) => n.label), ["b.py", "a.py"]);
assert.strictEqual(byFile[1].description, "2 phát hiện");
assert.strictEqual(byFile[0].level, "error");
assert.deepStrictEqual(
  byFile[1].children.map((c) => c.finding?.start_line),
  [30, 10]
);

// gom theo mức rủi ro
const byLevel = buildTree(sample, { mode: "level", minScore: 0.5 });
assert.deepStrictEqual(byLevel.map((n) => n.label), ["Rủi ro cao (2)", "Rủi ro trung bình (1)"]);
assert.deepStrictEqual(byLevel[0].children.map((n) => n.label), ["b.py", "a.py"]);
assert.strictEqual(byLevel[1].children[0].label, "a.py");

// rỗng
assert.deepStrictEqual(buildTree([], { mode: "file" }), []);
assert.deepStrictEqual(buildTree([], { mode: "level" }), []);

assert.strictEqual(sourceLabel("model+semgrep"), "Cả hai");
assert.strictEqual(sourceLabel("semgrep"), "Semgrep");
assert.strictEqual(sourceLabel("model"), "Mô hình");
assert.strictEqual(sourceLabel(undefined), "");

// ---- functions: tìm hàm Python chứa một dòng ----
const py = [
  "import os", // 1
  "", // 2
  "@decorator", // 3
  "def get_user(name):", // 4
  '    cur.execute(f"SELECT {name}")', // 5
  "    return cur.fetchall()", // 6
  "", // 7
  "class A:", // 8
  "    def m(", // 9
  "        self,", // 10
  "        x,", // 11
  "    ) -> int:", // 12
  "        return x", // 13
  "", // 14
  "    def n(self): return 1", // 15
  "", // 16
  "def last():", // 17
  "    pass", // 18
].join("\n");

const fns = listFunctions(py);
assert.deepStrictEqual(
  fns.map((f) => [f.name, f.startLine, f.endLine]),
  [
    ["get_user", 3, 6], // gồm cả dòng decorator
    ["m", 9, 13], // chữ ký nhiều dòng
    ["n", 15, 15], // hàm một dòng
    ["last", 17, 18], // hàm ở cuối file
  ]
);
assert.ok(fns[0].code.startsWith("@decorator"));
assert.strictEqual(findFunctionAt(py, 4)?.name, "get_user"); // dòng 5
assert.strictEqual(findFunctionAt(py, 2)?.name, "get_user"); // dòng decorator
assert.strictEqual(findFunctionAt(py, 11)?.name, "m"); // dòng 12, phần cuối chữ ký
assert.strictEqual(findFunctionAt(py, 14)?.name, "n");
assert.strictEqual(findFunctionAt(py, 13), undefined); // dòng trống giữa các hàm
assert.strictEqual(findFunctionAt(py, 0), undefined); // ngoài mọi hàm

const nested = "def outer():\n    def inner():\n        return 1\n    return inner\n";
assert.strictEqual(findFunctionAt(nested, 2)?.name, "inner"); // chọn hàm lồng trong cùng
assert.strictEqual(findFunctionAt(nested, 3)?.name, "outer");
assert.strictEqual(listFunctions("async def a(): pass\n")[0].name, "a");
assert.deepStrictEqual(listFunctions(""), []);

// ---- render: escape và CSP ----
assert.strictEqual(escapeHtml(`<a href="x">&'`), "&lt;a href=&quot;x&quot;&gt;&amp;&#39;");
assert.ok(pageHtml("t", "").includes("Content-Security-Policy"));

const ex: ExplainResult = {
  function: "f",
  cwe: "CWE-89",
  risk: "high",
  explanation: "<script>alert(1)</script>",
  fix_example: null,
};
const exHtml = renderExplain(ex);
assert.ok(!exHtml.includes("<script>"));
assert.ok(exHtml.includes("&lt;script&gt;"));
assert.ok(exHtml.includes("Cao"));

const tr: TestsResult = {
  function: "f",
  assumptions: { inputs: [{ name: "x", type: "str" }], mocks: [], notes: "ghi chú" },
  test_code: "assert 1 < 2",
  run_result: { total: 2, passed: 1, failed: 1, duration_ms: 5, output: "1 failed" },
};
const trHtml = renderTests(tr);
assert.ok(trHtml.includes("1/2 đạt"));
assert.ok(trHtml.includes("assert 1 &lt; 2"));
assert.ok(trHtml.includes("badge fail"));

// ---- report ----
const hFull = summarizeHealth({
  status: "ok",
  model_loaded: true,
  semgrep_available: true,
  llm_configured: true,
  llm_provider: "gemini",
  sandbox_available: false,
  model_thresholds: { python: 0.46, java: 0.43 },
});
assert.ok(hFull.line.includes("python (ngưỡng 0.46)"));
assert.ok(hFull.line.includes("LLM: gemini"));
assert.strictEqual(hFull.warnings.length, 1); // chỉ thiếu sandbox
assert.ok(hFull.warnings[0].includes("Sandbox"));
const hNoModel = summarizeHealth({ status: "ok", model_loaded: false, semgrep_available: true, llm_configured: false });
assert.ok(hNoModel.line.includes("Mô hình: chưa nạp"));
assert.strictEqual(hNoModel.warnings.length, 2);
assert.deepStrictEqual(summarizeHealth({ status: "ok" }).warnings, []); // mock server

const rf = [
  mk("a.py", 1, 0.9, { source: "model+semgrep", message: "SQL | nối chuỗi" }),
  mk("a.py", 20, 0.6, { source: "model" }),
  mk("b.py", 5, 0.3, { source: "semgrep" }),
];
assert.strictEqual(statusText(false, rf, 0.5), "$(debug-disconnect) SIC: chưa kết nối");
assert.strictEqual(statusText(true, [], 0.5), "$(shield) SIC");
assert.strictEqual(statusText(true, rf, 0.5), "$(shield) SIC: 1 cao · 1 TB · 0 thấp");

const merged = mergeFileFindings(rf, "./a.py", [mk("a.py", 40, 0.7)]);
assert.strictEqual(merged.length, 2);
assert.ok(merged.some((f) => f.file === "b.py"));
assert.ok(merged.some((f) => f.start_line === 40));

assert.strictEqual(reportBaseName(new Date(2026, 11, 2, 8, 5, 9)), "scan-report-20261202-080509");
const md = buildReportMarkdown(rf, {
  workspace: "samples",
  serviceUrl: "http://localhost:8000",
  startedAt: new Date(2026, 11, 12, 20, 0, 0),
  durationMs: 4200,
  scannedFiles: 3,
  skippedFiles: 1,
  functions: 12,
  cancelled: false,
  timingsMs: { parse: 100, model: 2500 },
  minScore: 0.5,
});
assert.ok(md.includes("| Số phát hiện | 2 |"));
assert.ok(md.includes("| Nguồn: Cả hai | 1 |"));
assert.ok(md.includes("model 2.5 s"));
assert.ok(md.includes("SQL \\| nối chuỗi")); // ký tự | được thoát trong bảng
assert.ok(!md.includes("b.py")); // dưới ngưỡng 0.5
assert.ok(md.includes("## Top 2 phát hiện"));

console.log("util tests OK");