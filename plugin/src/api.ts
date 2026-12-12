// Toàn bộ phần phụ thuộc vào hợp đồng API (docs/openapi/openapi.yaml) nằm trong file này.
// Khi OpenAPI v1.0 được chốt, chỉ cần chỉnh kiểu dữ liệu và các hàm bên dưới.
import * as vscode from "vscode";
import type { HealthInfo } from "./report";

export interface ScanFile {
  path: string; // đường dẫn tương đối so với workspace, dùng "/"
  language: string;
  content: string;
}

export interface Finding {
  file: string;
  function?: string;
  start_line: number; // đánh số từ 1
  end_line: number;
  cwe?: string;
  score: number; // 0–1
  source?: string; // semgrep | model | model+semgrep
  suspicious_lines?: number[]; // đánh số từ 1
  message?: string;
}

export interface ScanStatus {
  scan_id?: string;
  status: string; // queued | running | done | cancelled | failed
  progress?: { done: number; total: number };
  findings?: Finding[];
  error?: string;
  functions?: number; // số hàm đã tách được trong lô
  timings_ms?: Record<string, number>; // thời gian từng pha: parse, semgrep, model, xai
}

// ---- Lệnh theo yêu cầu (LLM): /explain, /tests, /performance ----
// CHÚ Ý: đây là cấu trúc ĐỀ XUẤT từ mock server, chưa có trong OpenAPI. Chờ họp 14/12.

export interface LlmRequest {
  language: string;
  function_name: string;
  code: string;
  finding?: Finding;
  rules?: string; // nội dung .assistant/rules.md nếu có
  assumptions?: Assumptions; // giả định dev đã xác nhận (chỉ dùng cho /tests)
}

/** Kết quả bước 1 của sinh test (/tests/analyze): giả định để dev xác nhận. */
export interface Assumptions {
  purpose: string;
  inputs: { name: string; type: string; example?: unknown }[];
  mocks: string[];
  rules: string[];
  questions: string[];
  secrets_redacted?: string[];
}

/** Hàm do AI Service (tree-sitter) tách ra — dùng cho Java/JS/TS. */
export interface ParsedFunction {
  name: string;
  start_line: number;
  end_line: number;
  hash: string;
}

export interface ExplainResult {
  function: string;
  cwe: string | null;
  risk: "high" | "medium" | "low";
  explanation: string;
  fix_example: string | null;
}

export interface TestAssumptions {
  inputs: { name: string; type: string; example?: unknown }[];
  mocks: string[];
  notes?: string;
}

export interface TestRunResult {
  total: number;
  passed: number;
  failed: number;
  duration_ms: number;
  output: string;
  executed?: boolean; // false = test chưa được chạy (thiếu Docker, ngôn ngữ chưa hỗ trợ chạy)
  timed_out?: boolean;
}

export interface TestsResult {
  function: string;
  assumptions: TestAssumptions;
  test_code: string;
  run_result: TestRunResult;
}

export interface PerformanceResult {
  function: string;
  suggestions: { title: string; detail: string }[];
}

/** Lỗi HTTP từ AI Service; giữ message dạng "HTTP <mã>" như trước để code cũ không bị ảnh hưởng. */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail?: string,
  ) {
    super(`HTTP ${status}`);
    this.name = "ApiError";
  }
}

export function serviceUrl(): string {
  const url = vscode.workspace
    .getConfiguration("sic")
    .get<string>("serviceUrl", "http://localhost:8000");
  return url.replace(/\/+$/, "");
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  timeoutMs = 30000,
): Promise<T> {
  const res = await fetch(`${serviceUrl()}${path}`, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(timeoutMs),
  });
  if (!res.ok) {
    let detail: string | undefined;
    try {
      const j = (await res.json()) as { detail?: unknown };
      if (typeof j.detail === "string") detail = j.detail;
    } catch {
      // phản hồi lỗi không phải JSON, bỏ qua
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

/** Đổi lỗi kỹ thuật thành câu tiếng Việt dễ hiểu cho người dùng. */
export function describeError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 503) {
      return "Dịch vụ AI (LLM) tạm thời không khả dụng. Phần quét vẫn dùng được, hãy thử lại sau.";
    }
    if (e.status === 400) {
      return `Yêu cầu không hợp lệ${e.detail ? `: ${e.detail}` : ""}.`;
    }
    if (e.status === 404) {
      return "AI Service không có chức năng này (có thể phiên bản chưa khớp).";
    }
    if (e.status === 429) {
      return "Đã vượt hạn mức gọi LLM. Hãy thử lại sau.";
    }
    return `AI Service báo lỗi (HTTP ${e.status})${e.detail ? `: ${e.detail}` : ""}.`;
  }
  if (e instanceof Error) {
    if (e.name === "TimeoutError" || e.name === "AbortError") {
      return "AI Service phản hồi quá lâu (hết thời gian chờ). Hãy thử lại hoặc kiểm tra dịch vụ.";
    }
    if (e instanceof TypeError) {
      return `Không kết nối được AI Service tại ${serviceUrl()}. Hãy kiểm tra dịch vụ đã chạy chưa (docker-compose hoặc npm run mock).`;
    }
    return e.message;
  }
  return String(e);
}

export const health = (timeoutMs = 10000) => request<HealthInfo>("GET", "/health", undefined, timeoutMs);

export const startScan = (files: ScanFile[]) =>
  request<{ scan_id: string }>("POST", "/scan", { files });

export const getScan = (id: string) =>
  request<ScanStatus>("GET", `/scan/${encodeURIComponent(id)}`);

export const cancelScan = (id: string) =>
  request<unknown>("DELETE", `/scan/${encodeURIComponent(id)}`);

const LLM_TIMEOUT_MS = 90000;

export const explain = (req: LlmRequest) =>
  request<ExplainResult>("POST", "/explain", req, LLM_TIMEOUT_MS);

export const analyzeTests = (req: LlmRequest) =>
  request<Assumptions>("POST", "/tests/analyze", req, LLM_TIMEOUT_MS);

export const parseFunctions = (language: string, content: string, path: string) =>
  request<ParsedFunction[]>("POST", "/parse", { language, content, path });

export const generateTests = (req: LlmRequest) =>
  request<TestsResult>("POST", "/tests", req, LLM_TIMEOUT_MS);

export const suggestPerformance = (req: LlmRequest) =>
  request<PerformanceResult>("POST", "/performance", req, LLM_TIMEOUT_MS);