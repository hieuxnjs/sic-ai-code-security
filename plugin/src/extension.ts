import * as vscode from "vscode";

// Dòng cố định bị gạch chân trong bản hello world (đánh số từ 0 => dòng 1 của file).
const DEMO_LINE = 0;

let diagnostics: vscode.DiagnosticCollection;

interface HealthResponse {
  status?: string;
  [key: string]: unknown;
}

function getServiceUrl(): string {
  const url = vscode.workspace
    .getConfiguration("sic")
    .get<string>("serviceUrl", "http://localhost:8000");
  return url.replace(/\/+$/, "");
}

async function checkHealth(baseUrl: string): Promise<HealthResponse> {
  const res = await fetch(`${baseUrl}/health`, {
    signal: AbortSignal.timeout(5000),
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as HealthResponse;
}

function markDemoLine(editor: vscode.TextEditor): void {
  const doc = editor.document;
  if (doc.lineCount === 0) {
    return;
  }
  const line = doc.lineAt(Math.min(DEMO_LINE, doc.lineCount - 1));
  const diagnostic = new vscode.Diagnostic(
    line.range,
    "SIC hello world: dòng này được đánh dấu cố định để thử Diagnostics.",
    vscode.DiagnosticSeverity.Warning
  );
  diagnostic.source = "SIC";
  diagnostic.code = "SIC-DEMO";
  diagnostics.set(doc.uri, [diagnostic]);
}

async function scanCommand(): Promise<void> {
  const baseUrl = getServiceUrl();
  try {
    const health = await checkHealth(baseUrl);
    vscode.window.showInformationMessage(
      `SIC: AI Service sẵn sàng (${baseUrl}) — status: ${health.status ?? "không rõ"}`
    );
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    vscode.window.showErrorMessage(
      `SIC: không kết nối được AI Service tại ${baseUrl} (${reason}). ` +
        "Hãy bật AI Service (hoặc `npm run mock`) rồi thử lại."
    );
    return;
  }

  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    vscode.window.showWarningMessage("SIC: hãy mở một file để thấy dòng bị gạch chân.");
    return;
  }
  markDemoLine(editor);
}

export function activate(context: vscode.ExtensionContext): void {
  diagnostics = vscode.languages.createDiagnosticCollection("sic");
  context.subscriptions.push(
    diagnostics,
    vscode.commands.registerCommand("sic.scan", scanCommand),
    vscode.commands.registerCommand("sic.clear", () => diagnostics.clear())
  );
}

export function deactivate(): void {
  diagnostics?.dispose();
}
