import * as vscode from "vscode";
import { health, serviceUrl } from "./api";
import { scanWorkspace } from "./scanner";

let diagnostics: vscode.DiagnosticCollection;
let scanning = false;

async function checkConnection(): Promise<boolean> {
  const baseUrl = serviceUrl();
  try {
    const h = await health();
    vscode.window.showInformationMessage(
      `SIC: AI Service sẵn sàng (${baseUrl}) — status: ${h.status ?? "không rõ"}`
    );
    return true;
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    vscode.window.showErrorMessage(
      `SIC: không kết nối được AI Service tại ${baseUrl} (${reason}). ` +
        "Hãy bật AI Service (hoặc `npm run mock` trong thư mục plugin) rồi thử lại."
    );
    return false;
  }
}

async function scanCommand(): Promise<void> {
  if (!vscode.workspace.workspaceFolders) {
    vscode.window.showWarningMessage("SIC: hãy mở một thư mục (workspace) trước khi quét.");
    return;
  }
  if (scanning) {
    vscode.window.showInformationMessage("SIC: đang có một lần quét chạy, vui lòng đợi hoặc bấm Hủy.");
    return;
  }
  if (!(await checkConnection())) {
    return;
  }

  scanning = true;
  try {
    const outcome = await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: "SIC: đang quét workspace",
        cancellable: true,
      },
      (progress, token) => scanWorkspace(diagnostics, progress, token)
    );

    if (outcome.scannedFiles === 0 && !outcome.cancelled) {
      vscode.window.showInformationMessage(
        "SIC: không tìm thấy file nào để quét (kiểm tra sic.scan.include / sic.scan.exclude)."
      );
      return;
    }
    const skipped = outcome.skippedFiles > 0 ? `, bỏ qua ${outcome.skippedFiles} file` : "";
    const head = outcome.cancelled ? "SIC: đã hủy quét" : "SIC: quét xong";
    vscode.window.showInformationMessage(
      `${head} — ${outcome.scannedFiles} file${skipped}, ${outcome.findings} phát hiện. Xem tab Problems (Ctrl+Shift+M).`
    );
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    vscode.window.showErrorMessage(`SIC: quét thất bại — ${reason}`);
  } finally {
    scanning = false;
  }
}

export function activate(context: vscode.ExtensionContext): void {
  diagnostics = vscode.languages.createDiagnosticCollection("sic");
  context.subscriptions.push(
    diagnostics,
    vscode.commands.registerCommand("sic.scanWorkspace", scanCommand),
    vscode.commands.registerCommand("sic.checkConnection", () => void checkConnection()),
    vscode.commands.registerCommand("sic.clear", () => diagnostics.clear())
  );
}

export function deactivate(): void {
  diagnostics?.dispose();
}