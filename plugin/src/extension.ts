import * as vscode from "vscode";
import { registerActions, rememberFindings } from "./actions";
import { describeError, health, serviceUrl } from "./api";
import { scanWorkspace } from "./scanner";
import { FindingsTreeProvider, registerFindingsView } from "./treeView";

let diagnostics: vscode.DiagnosticCollection;
let tree: FindingsTreeProvider | undefined;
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
    vscode.window.showErrorMessage(`SIC: ${describeError(err)}`);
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
      (progress, token) =>
        scanWorkspace(diagnostics, progress, token, (findings) => {
          tree?.setFindings(findings);
          rememberFindings(findings);
        })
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
      `${head} — ${outcome.scannedFiles} file${skipped}, ${outcome.findings} phát hiện. Xem view SIC ở thanh bên hoặc tab Problems (Ctrl+Shift+M).`
    );
  } catch (err) {
    vscode.window.showErrorMessage(`SIC: quét thất bại — ${describeError(err)}`);
  } finally {
    scanning = false;
  }
}

export function activate(context: vscode.ExtensionContext): void {
  diagnostics = vscode.languages.createDiagnosticCollection("sic");
  tree = registerFindingsView(context);
  registerActions(context);
  context.subscriptions.push(
    diagnostics,
    vscode.commands.registerCommand("sic.scanWorkspace", scanCommand),
    vscode.commands.registerCommand("sic.checkConnection", () => void checkConnection()),
    vscode.commands.registerCommand("sic.clear", () => {
      diagnostics.clear();
      tree?.setFindings([]);
      rememberFindings([]);
    })
  );
}

export function deactivate(): void {
  diagnostics?.dispose();
}