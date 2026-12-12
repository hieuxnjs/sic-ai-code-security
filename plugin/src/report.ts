// Hàm thuần cho thanh trạng thái, thông tin /health và báo cáo quét. Không phụ thuộc VS Code để dễ kiểm thử.
import type { Finding } from "./api";
import { countByLevel, filterAndSort, levelLabel, sourceLabel } from "./treeModel";
import { levelForScore, normalizePath } from "./util";

/** Các trường /health mà plugin quan tâm (AI Service thật trả đủ; mock chỉ trả status). */
export interface HealthInfo {
  status?: string;
  version?: string;
  model_loaded?: boolean;
  model_error?: string | null;
  semgrep_available?: boolean;
  llm_configured?: boolean;
  llm_provider?: string | null;
  sandbox_available?: boolean;
  sandbox_error?: string | null;
  model_thresholds?: Record<string, number>;
}

export interface HealthSummary {
  /** Một dòng ngắn cho thông báo, ví dụ "Mô hình: python, java · Semgrep: có · LLM: gemini · Sandbox: có". */
  line: string;
  /** Các cảnh báo cần người dùng xử lý (thiếu mô hình, thiếu Semgrep...). */
  warnings: string[];
}

const yesNo = (v: boolean | undefined) => (v ? "có" : "không");

export function summarizeHealth(h: HealthInfo): HealthSummary {
  // Mock server chỉ trả {status}; không có thông tin chi tiết thì không cảnh báo.
  if (h.model_loaded === undefined && h.semgrep_available === undefined) {
    return { line: `status: ${h.status ?? "không rõ"}`, warnings: [] };
  }
  const langs = Object.entries(h.model_thresholds ?? {})
    .map(([lang, thr]) => `${lang} (ngưỡng ${thr})`)
    .join(", ");
  const parts = [
    `Mô hình: ${h.model_loaded ? langs || "đã nạp" : "chưa nạp"}`,
    `Semgrep: ${yesNo(h.semgrep_available)}`,
    `LLM: ${h.llm_configured ? h.llm_provider || "có" : "chưa cấu hình"}`,
    `Sandbox: ${yesNo(h.sandbox_available)}`,
  ];
  const warnings: string[] = [];
  if (!h.model_loaded) {
    warnings.push(
      "Chưa nạp mô hình: chỉ có kết quả Semgrep. Kiểm tra thư mục checkpoints/unixcoder_best/<ngôn ngữ> rồi khởi động lại AI Service."
    );
  }
  if (h.semgrep_available === false) {
    warnings.push("Không tìm thấy Semgrep trong AI Service: kết quả quét chỉ đến từ mô hình.");
  }
  if (h.llm_configured === false) {
    warnings.push("Chưa cấu hình LLM (LLM_API_KEY trong ai-service/.env): Giải thích / Sinh test / Gợi ý tối ưu sẽ không chạy.");
  }
  if (h.sandbox_available === false) {
    warnings.push("Sandbox Docker không khả dụng: test được sinh ra nhưng không được chạy.");
  }
  return { line: parts.join(" · "), warnings };
}

/** Nội dung thanh trạng thái theo số phát hiện. */
export function statusText(connected: boolean | undefined, findings: Finding[], minScore: number): string {
  if (connected === false) {
    return "$(debug-disconnect) SIC: chưa kết nối";
  }
  const shown = findings.filter((f) => f.score >= minScore);
  if (shown.length === 0) {
    return "$(shield) SIC";
  }
  const c = countByLevel(shown);
  return `$(shield) SIC: ${c.error} cao · ${c.warning} TB · ${c.info} thấp`;
}

/** Ghép kết quả quét một file vào danh sách chung: bỏ phát hiện cũ của file đó, thêm phát hiện mới. */
export function mergeFileFindings(all: Finding[], file: string, fresh: Finding[]): Finding[] {
  const key = normalizePath(file);
  return [...all.filter((f) => normalizePath(f.file) !== key), ...fresh];
}

export interface ScanMeta {
  workspace: string;
  serviceUrl: string;
  startedAt: Date;
  durationMs: number;
  scannedFiles: number;
  skippedFiles: number;
  functions: number;
  cancelled: boolean;
  timingsMs: Record<string, number>;
  minScore: number;
}

function cell(s: string | undefined): string {
  return (s ?? "").replace(/\|/g, "\\|").replace(/\r?\n/g, " ").trim();
}

function pad2(n: number): string {
  return n < 10 ? `0${n}` : String(n);
}

/** Tên file báo cáo theo thời điểm, ví dụ scan-report-20261212-201500. */
export function reportBaseName(d: Date): string {
  return `scan-report-${d.getFullYear()}${pad2(d.getMonth() + 1)}${pad2(d.getDate())}-${pad2(d.getHours())}${pad2(
    d.getMinutes()
  )}${pad2(d.getSeconds())}`;
}

/**
 * Báo cáo Markdown cho một lần quét: tóm tắt, thời gian từng pha, số phát hiện theo mức và nguồn,
 * và bảng top-N có cột "Đúng/Sai" để kiểm tra thủ công (kế hoạch tuần 4).
 */
export function buildReportMarkdown(findings: Finding[], meta: ScanMeta, topN = 20): string {
  const shown = filterAndSort(findings, { minScore: meta.minScore });
  const byLevel = countByLevel(shown);
  const bySource = new Map<string, number>();
  for (const f of shown) {
    const s = sourceLabel(f.source) || "Không rõ";
    bySource.set(s, (bySource.get(s) ?? 0) + 1);
  }
  const files = new Set(shown.map((f) => normalizePath(f.file)));

  const out: string[] = [];
  out.push(`# Báo cáo quét SIC: ${meta.workspace}`);
  out.push("");
  out.push(`- Thời điểm: ${meta.startedAt.toLocaleString("vi-VN")}`);
  out.push(`- AI Service: ${meta.serviceUrl}`);
  out.push(`- Trạng thái: ${meta.cancelled ? "đã hủy giữa chừng (kết quả một phần)" : "hoàn tất"}`);
  out.push(
    `- Đã quét: ${meta.scannedFiles} file, ${meta.functions} hàm; bỏ qua ${meta.skippedFiles} file (quá lớn, nhị phân hoặc ngôn ngữ chưa hỗ trợ)`
  );
  out.push(`- Tổng thời gian: ${(meta.durationMs / 1000).toFixed(1)} s`);
  const phases = Object.entries(meta.timingsMs);
  if (phases.length > 0) {
    out.push(`- Thời gian từng pha (cộng dồn các lô): ${phases.map(([k, v]) => `${k} ${(v / 1000).toFixed(1)} s`).join(", ")}`);
  }
  out.push(`- Ngưỡng hiển thị: điểm >= ${meta.minScore}`);
  out.push("");
  out.push("## Tổng hợp");
  out.push("");
  out.push(`| Chỉ số | Giá trị |`);
  out.push(`|---|---:|`);
  out.push(`| Số phát hiện | ${shown.length} |`);
  out.push(`| File có phát hiện | ${files.size} |`);
  for (const lv of ["error", "warning", "info"] as const) {
    out.push(`| ${levelLabel(lv)} | ${byLevel[lv]} |`);
  }
  for (const [s, n] of [...bySource.entries()].sort((a, b) => b[1] - a[1])) {
    out.push(`| Nguồn: ${s} | ${n} |`);
  }
  out.push("");
  const top = shown.slice(0, topN);
  out.push(`## Top ${top.length} phát hiện để kiểm tra thủ công`);
  out.push("");
  out.push("Điền cột **Đúng/Sai** sau khi đọc code: Đúng = lỗ hổng thật, Sai = báo nhầm. Precision thực tế = số Đúng / số dòng.");
  out.push("");
  out.push("| # | File | Hàm | Dòng | CWE | Điểm | Mức | Nguồn | Mô tả | Đúng/Sai | Ghi chú |");
  out.push("|---:|---|---|---|---|---:|---|---|---|---|---|");
  top.forEach((f, i) => {
    out.push(
      `| ${i + 1} | ${cell(normalizePath(f.file))} | ${cell(f.function)} | ${f.start_line}–${f.end_line} | ${cell(
        f.cwe
      )} | ${f.score.toFixed(2)} | ${levelLabel(levelForScore(f.score))} | ${cell(sourceLabel(f.source))} | ${cell(
        f.message
      )} |  |  |`
    );
  });
  if (shown.length === 0) {
    out.push("");
    out.push("_Không có phát hiện nào từ ngưỡng hiển thị trở lên._");
  }
  out.push("");
  return out.join("\n");
}
