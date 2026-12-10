// Toàn bộ phần phụ thuộc vào hợp đồng API (docs/openapi/openapi.yaml) nằm trong file này.
// Khi OpenAPI v1.0 được chốt, chỉ cần chỉnh kiểu dữ liệu và các hàm bên dưới.
import * as vscode from "vscode";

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
}

export function serviceUrl(): string {
  const url = vscode.workspace
    .getConfiguration("sic")
    .get<string>("serviceUrl", "http://localhost:8000");
  return url.replace(/\/+$/, "");
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${serviceUrl()}${path}`, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const health = () => request<{ status?: string }>("GET", "/health");

export const startScan = (files: ScanFile[]) =>
  request<{ scan_id: string }>("POST", "/scan", { files });

export const getScan = (id: string) =>
  request<ScanStatus>("GET", `/scan/${encodeURIComponent(id)}`);

export const cancelScan = (id: string) =>
  request<unknown>("DELETE", `/scan/${encodeURIComponent(id)}`);
