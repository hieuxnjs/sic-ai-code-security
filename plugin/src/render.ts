// Dựng HTML cho panel kết quả (Giải thích / Sinh test / Gợi ý tối ưu).
// Hàm thuần: mọi nội dung từ AI Service đều được escape, và trang không chạy script (CSP chặn).
import type { ExplainResult, PerformanceResult, TestsResult } from "./api";

export function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

const e = escapeHtml;

const RISK_LABEL: Record<string, string> = { high: "Cao", medium: "Trung bình", low: "Thấp" };

const AI_NOTE = `<p class="note">Nội dung do AI tạo ra, lập trình viên cần kiểm tra lại trước khi áp dụng.</p>`;

export function pageHtml(title: string, body: string): string {
  return `<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${e(title)}</title>
<style>
  body { font-family: var(--vscode-font-family); color: var(--vscode-foreground); padding: 12px 20px; line-height: 1.5; }
  h1 { font-size: 1.3em; }
  h2 { font-size: 1.05em; margin-top: 1.4em; }
  pre { background: var(--vscode-textCodeBlock-background); padding: 10px; overflow-x: auto; border-radius: 4px; font-family: var(--vscode-editor-font-family); }
  table { border-collapse: collapse; }
  td, th { border: 1px solid var(--vscode-panel-border); padding: 4px 10px; text-align: left; }
  .badge { padding: 1px 9px; border-radius: 10px; font-size: 0.85em; border: 1px solid var(--vscode-panel-border); }
  .high, .fail { background: var(--vscode-inputValidation-errorBackground); }
  .medium { background: var(--vscode-inputValidation-warningBackground); }
  .low, .ok { background: var(--vscode-inputValidation-infoBackground); }
  .note { opacity: 0.75; font-size: 0.9em; margin-top: 2em; }
</style>
</head>
<body>
<h1>${e(title)}</h1>
${body}
</body>
</html>`;
}

export function renderExplain(r: ExplainResult): string {
  const risk = RISK_LABEL[r.risk] ?? r.risk;
  const cwe = r.cwe ? ` <span class="badge">${e(r.cwe)}</span>` : "";
  const fix = r.fix_example ? `<h2>Ví dụ cách sửa</h2><pre>${e(r.fix_example)}</pre>` : "";
  return `<p><span class="badge ${e(r.risk)}">Rủi ro: ${e(risk)}</span>${cwe}</p>
<h2>Giải thích</h2>
<p>${e(r.explanation)}</p>
${fix}
${AI_NOTE}`;
}

export function renderTests(r: TestsResult): string {
  const a = r.assumptions;
  const inputs =
    a.inputs.length > 0
      ? `<table><tr><th>Tham số</th><th>Kiểu</th><th>Ví dụ</th></tr>${a.inputs
          .map(
            (i) =>
              `<tr><td>${e(i.name)}</td><td>${e(i.type)}</td><td>${e(
                i.example === undefined ? "" : JSON.stringify(i.example)
              )}</td></tr>`
          )
          .join("")}</table>`
      : "<p>Không có.</p>";
  const mocks =
    a.mocks.length > 0 ? `<ul>${a.mocks.map((m) => `<li>${e(m)}</li>`).join("")}</ul>` : "<p>Không có.</p>";
  const notes = a.notes ? `<p>${e(a.notes)}</p>` : "";
  const run = r.run_result;
  const ok = run.total > 0 && run.failed === 0;
  const runSummary =
    run.executed === false
      ? `<p><span class="badge medium">Test chưa được chạy</span></p>`
      : `<p><span class="badge ${ok ? "ok" : "fail"}">${run.passed}/${run.total} đạt</span> · ${run.failed} lỗi · ${run.duration_ms} ms${
          run.timed_out ? " · hết thời gian" : ""
        }</p>`;
  return `<h2>Giả định về ngữ cảnh</h2>
<h3>Tham số đầu vào</h3>${inputs}
<h3>Thành phần được giả lập (mock)</h3>${mocks}
${notes}
<h2>Mã unit test</h2>
<pre>${e(r.test_code)}</pre>
<h2>Kết quả chạy test</h2>
${runSummary}
<pre>${e(run.output)}</pre>
${AI_NOTE}`;
}

export function renderPerformance(r: PerformanceResult): string {
  const list =
    r.suggestions.length > 0
      ? `<ul>${r.suggestions
          .map((s) => `<li><strong>${e(s.title)}</strong><br>${e(s.detail)}</li>`)
          .join("")}</ul>`
      : "<p>Không có gợi ý nào cho hàm này.</p>";
  return `<h2>Gợi ý tối ưu</h2>
${list}
${AI_NOTE}`;
}
