import * as vscode from "vscode";
import { cancelScan, Finding, getScan, ScanFile, ScanStatus, startScan } from "./api";
import { chunk, languageForPath, levelForScore, normalizePath, sleep } from "./util";

export interface Collected {
  uri: vscode.Uri;
  file: ScanFile;
}

function cfg<T>(key: string, fallback: T): T {
  return vscode.workspace.getConfiguration("sic.scan").get<T>(key, fallback);
}

/** Duyệt workspace, đọc nội dung các file cần quét. */
export async function collectFiles(): Promise<{ files: Collected[]; skipped: number }> {
  const include = cfg("include", "**/*.py");
  const exclude = cfg("exclude", "**/{node_modules,venv,.venv,env,target,.git,__pycache__,dist,build,out,.tox}/**");
  const maxFiles = cfg("maxFiles", 500);
  const maxBytes = cfg("maxFileKB", 200) * 1024;

  const uris = await vscode.workspace.findFiles(include, exclude, maxFiles);
  const files: Collected[] = [];
  let skipped = 0;
  const decoder = new TextDecoder("utf-8");

  for (const uri of uris) {
    const rel = normalizePath(vscode.workspace.asRelativePath(uri, false));
    const language = languageForPath(rel);
    if (!language) {
      skipped++;
      continue;
    }
    const bytes = await vscode.workspace.fs.readFile(uri);
    if (bytes.byteLength > maxBytes) {
      skipped++;
      continue;
    }
    const content = decoder.decode(bytes);
    if (content.includes("\u0000")) {
      skipped++; // file nhị phân
      continue;
    }
    files.push({ uri, file: { path: rel, language, content } });
  }
  return { files, skipped };
}

function resolveUri(findingFile: string, byPath: Map<string, vscode.Uri>): vscode.Uri | undefined {
  const norm = normalizePath(findingFile);
  const hit = byPath.get(norm);
  if (hit) {
    return hit;
  }
  const folder = vscode.workspace.workspaceFolders?.[0];
  return folder ? vscode.Uri.joinPath(folder.uri, norm) : undefined;
}

function severityOf(score: number): vscode.DiagnosticSeverity {
  const level = levelForScore(score);
  return level === "error"
    ? vscode.DiagnosticSeverity.Error
    : level === "warning"
      ? vscode.DiagnosticSeverity.Warning
      : vscode.DiagnosticSeverity.Information;
}

function toDiagnostics(f: Finding): vscode.Diagnostic[] {
  const parts = [
    f.cwe ? `[${f.cwe}]` : "",
    f.message ?? "Hàm có dấu hiệu lỗ hổng bảo mật.",
    f.function ? `(hàm ${f.function})` : "",
    `điểm ${f.score.toFixed(2)}`,
    f.source ? `nguồn: ${f.source}` : "",
  ].filter(Boolean);
  const message = parts.join(" ");

  // Có dòng đáng ngờ thì gạch chân đúng các dòng đó; không thì gạch dòng đầu của hàm.
  const lines =
    f.suspicious_lines && f.suspicious_lines.length > 0 ? f.suspicious_lines : [f.start_line];
  return lines.map((ln) => {
    const line0 = Math.max(0, ln - 1);
    const d = new vscode.Diagnostic(
      new vscode.Range(line0, 0, line0, Number.MAX_SAFE_INTEGER),
      message,
      severityOf(f.score)
    );
    d.source = "SIC";
    if (f.cwe) {
      d.code = f.cwe;
    }
    return d;
  });
}

/** Hiển thị toàn bộ phát hiện (từ ngưỡng minScore) lên Problems panel; trả về số phát hiện đã hiển thị. */
export function publish(
  collection: vscode.DiagnosticCollection,
  findings: Finding[],
  minScore: number,
  byPath: Map<string, vscode.Uri> = new Map()
): number {
  const perUri = new Map<string, { uri: vscode.Uri; list: vscode.Diagnostic[] }>();
  let count = 0;
  for (const f of findings) {
    if (f.score < minScore) {
      continue;
    }
    const uri = resolveUri(f.file, byPath);
    if (!uri) {
      continue;
    }
    const key = uri.toString();
    const entry = perUri.get(key) ?? { uri, list: [] };
    entry.list.push(...toDiagnostics(f));
    perUri.set(key, entry);
    count++;
  }
  collection.clear();
  for (const { uri, list } of perUri.values()) {
    collection.set(uri, list);
  }
  return count;
}

export interface ScanOutcome {
  scannedFiles: number;
  skippedFiles: number;
  findings: Finding[]; // toàn bộ phát hiện trả về (chưa lọc theo minScore)
  cancelled: boolean;
  functions: number;
  timingsMs: Record<string, number>; // cộng dồn qua các lô
  durationMs: number;
}

/** Đọc một tài liệu đang mở thành ScanFile (dùng nội dung trong editor, kể cả khi chưa lưu). */
export function fileFromDocument(doc: vscode.TextDocument): Collected | undefined {
  if (doc.uri.scheme !== "file" || !vscode.workspace.getWorkspaceFolder(doc.uri)) {
    return undefined;
  }
  const rel = normalizePath(vscode.workspace.asRelativePath(doc.uri, false));
  const language = languageForPath(rel);
  if (!language) {
    return undefined;
  }
  return { uri: doc.uri, file: { path: rel, language, content: doc.getText() } };
}

/**
 * Gửi danh sách file tới AI Service theo từng lô: POST /scan -> poll GET /scan/{id}.
 * `onFindings` được gọi mỗi khi có danh sách phát hiện mới (kể cả kết quả từng phần của lô đang chạy)
 * để Problems panel, Tree View và thanh trạng thái cập nhật ngay.
 */
export async function scanFiles(
  files: Collected[],
  progress: vscode.Progress<{ message?: string; increment?: number }>,
  token: vscode.CancellationToken,
  onFindings?: (findings: Finding[]) => void
): Promise<ScanOutcome> {
  const started = Date.now();
  const outcome: ScanOutcome = {
    scannedFiles: 0,
    skippedFiles: 0,
    findings: [],
    cancelled: false,
    functions: 0,
    timingsMs: {},
    durationMs: 0,
  };
  const timeoutMs = cfg("timeoutSeconds", 300) * 1000;
  const batches = chunk(files, cfg("batchSize", 20));
  const done: Finding[] = []; // phát hiện của các lô đã xong

  for (let b = 0; b < batches.length; b++) {
    if (token.isCancellationRequested) {
      outcome.cancelled = true;
      break;
    }
    const batch = batches[b];
    const label = batches.length > 1 ? `lô ${b + 1}/${batches.length}` : "đang quét";
    progress.report({ message: `${label}: gửi ${batch.length} file...` });
    const { scan_id } = await startScan(batch.map((c) => c.file));

    const deadline = Date.now() + timeoutMs;
    let last: ScanStatus | undefined;
    for (;;) {
      if (token.isCancellationRequested) {
        await cancelScan(scan_id).catch(() => undefined);
        outcome.cancelled = true;
        break;
      }
      last = await getScan(scan_id);
      const p = last.progress;
      progress.report({ message: p ? `${label}: ${p.done}/${p.total} file` : label });
      onFindings?.([...done, ...(last.findings ?? [])]);

      if (last.status === "done") {
        break;
      }
      if (last.status === "failed") {
        throw new Error(last.error ?? "AI Service báo lỗi khi quét");
      }
      if (last.status === "cancelled") {
        outcome.cancelled = true;
        break;
      }
      if (Date.now() > deadline) {
        await cancelScan(scan_id).catch(() => undefined);
        throw new Error(`Quá thời gian chờ (${timeoutMs / 1000}s) ở ${label}`);
      }
      await sleep(800);
    }
    if (last?.findings) {
      done.push(...last.findings);
    }
    outcome.functions += last?.functions ?? 0;
    for (const [phase, ms] of Object.entries(last?.timings_ms ?? {})) {
      outcome.timingsMs[phase] = (outcome.timingsMs[phase] ?? 0) + ms;
    }
    // Nếu hủy giữa chừng thì chỉ tính số file server đã xử lý xong trong lô này
    outcome.scannedFiles += outcome.cancelled ? (last?.progress?.done ?? 0) : batch.length;
    if (outcome.cancelled) {
      break;
    }
  }
  outcome.findings = done;
  outcome.durationMs = Date.now() - started;
  onFindings?.(done);
  return outcome;
}

/** Quét toàn bộ workspace (duyệt file theo sic.scan.include / exclude). */
export async function scanWorkspace(
  progress: vscode.Progress<{ message?: string; increment?: number }>,
  token: vscode.CancellationToken,
  onFindings?: (findings: Finding[]) => void
): Promise<ScanOutcome> {
  progress.report({ message: "đang duyệt workspace..." });
  const { files, skipped } = await collectFiles();
  if (files.length === 0) {
    return { scannedFiles: 0, skippedFiles: skipped, findings: [], cancelled: false, functions: 0, timingsMs: {}, durationMs: 0 };
  }
  const outcome = await scanFiles(files, progress, token, onFindings);
  outcome.skippedFiles = skipped;
  return outcome;
}
