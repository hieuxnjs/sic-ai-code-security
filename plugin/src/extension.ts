import * as vscode from "vscode";
import { registerActions, rememberFindings } from "./actions";
import { describeError, Finding, health, serviceUrl } from "./api";
import {
  buildReportMarkdown,
  HealthSummary,
  mergeFileFindings,
  reportBaseName,
  ScanMeta,
  statusText,
  summarizeHealth,
} from "./report";
import { fileFromDocument, publish, scanFiles, ScanOutcome, scanWorkspace } from "./scanner";
import { FindingsTreeProvider, registerFindingsView } from "./treeView";

let diagnostics: vscode.DiagnosticCollection;
let tree: FindingsTreeProvider | undefined;
let statusItem: vscode.StatusBarItem;
let scanning = false;

// Trạng thái dùng chung: phát hiện hiện có, kết nối, lần quét workspace gần nhất (cho báo cáo).
let allFindings: Finding[] = [];
let connected: boolean | undefined;
let lastHealth: HealthSummary | undefined;
let lastScan: { outcome: ScanOutcome; startedAt: Date } | undefined;

const minScore = () => vscode.workspace.getConfiguration("sic.scan").get<number>("minScore", 0.5);

function refreshStatus(): void {
  statusItem.text = statusText(connected, allFindings, minScore());
  statusItem.backgroundColor =
    connected === false ? new vscode.ThemeColor("statusBarItem.warningBackground") : undefined;
  const tip = new vscode.MarkdownString(undefined, true);
  tip.appendMarkdown(`**SIC Code Assistant**\n\nAI Service: \`${serviceUrl()}\`\n\n`);
  if (connected === false) {
    tip.appendMarkdown("Không kết nối được. Bấm để thử lại.\n\n");
  } else if (lastHealth) {
    tip.appendMarkdown(`${lastHealth.line}\n\n`);
    for (const w of lastHealth.warnings) {
      tip.appendMarkdown(`$(warning) ${w}\n\n`);
    }
  }
  tip.appendMarkdown("Bấm để kiểm tra kết nối.");
  statusItem.tooltip = tip;
}

/** Cập nhật mọi nơi hiển thị: Problems panel, Tree View, ngữ cảnh cho lệnh LLM, thanh trạng thái. */
function showFindings(findings: Finding[]): void {
  allFindings = findings;
  publish(diagnostics, findings, minScore());
  tree?.setFindings(findings);
  rememberFindings(findings);
  refreshStatus();
}

/** Gọi /health. `quiet` = không bật thông báo (dùng khi khởi động hoặc trước khi quét file lúc lưu). */
async function checkConnection(quiet = false): Promise<boolean> {
  const baseUrl = serviceUrl();
  try {
    const h = await health();
    connected = true;
    lastHealth = summarizeHealth(h);
    refreshStatus();
    if (!quiet) {
      vscode.window.showInformationMessage(`SIC: AI Service sẵn sàng (${baseUrl}). ${lastHealth.line}`);
      for (const w of lastHealth.warnings) {
        vscode.window.showWarningMessage(`SIC: ${w}`);
      }
    }
    return true;
  } catch (err) {
    connected = false;
    refreshStatus();
    if (!quiet) {
      vscode.window.showErrorMessage(`SIC: ${describeError(err)}`, "Mở cài đặt").then((pick) => {
        if (pick) {
          void vscode.commands.executeCommand("workbench.action.openSettings", "sic.serviceUrl");
        }
      });
    }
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
  if (!(await checkConnection(true))) {
    await checkConnection(false); // hiện thông báo lỗi kèm nút mở cài đặt
    return;
  }

  scanning = true;
  const startedAt = new Date();
  try {
    showFindings([]);
    const outcome = await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: "SIC: đang quét workspace",
        cancellable: true,
      },
      (progress, token) => scanWorkspace(progress, token, showFindings)
    );
    lastScan = { outcome, startedAt };

    if (outcome.scannedFiles === 0 && !outcome.cancelled) {
      vscode.window.showInformationMessage(
        "SIC: không tìm thấy file nào để quét (kiểm tra sic.scan.include / sic.scan.exclude)."
      );
      return;
    }
    const shown = outcome.findings.filter((f) => f.score >= minScore()).length;
    const skipped = outcome.skippedFiles > 0 ? `, bỏ qua ${outcome.skippedFiles} file` : "";
    const head = outcome.cancelled ? "SIC: đã hủy quét" : "SIC: quét xong";
    const secs = (outcome.durationMs / 1000).toFixed(1);
    const pick = await vscode.window.showInformationMessage(
      `${head}: ${outcome.scannedFiles} file${skipped}, ${shown} phát hiện, ${secs} s. Xem view SIC ở thanh bên hoặc tab Problems (Ctrl+Shift+M).`,
      "Xuất báo cáo"
    );
    if (pick) {
      await exportReport();
    }
  } catch (err) {
    vscode.window.showErrorMessage(`SIC: quét thất bại. ${describeError(err)}`);
  } finally {
    scanning = false;
  }
}

/** Quét riêng một file (file đang mở hoặc vừa lưu); giữ nguyên phát hiện của các file khác. */
async function scanDocument(doc: vscode.TextDocument | undefined, quiet: boolean): Promise<void> {
  if (!doc) {
    if (!quiet) {
      vscode.window.showWarningMessage("SIC: hãy mở một file Python, Java, JavaScript hoặc TypeScript.");
    }
    return;
  }
  const item = fileFromDocument(doc);
  if (!item) {
    if (!quiet) {
      vscode.window.showWarningMessage(
        "SIC: chỉ quét được file .py, .java, .js, .jsx, .ts, .tsx nằm trong thư mục đang mở."
      );
    }
    return;
  }
  if (scanning) {
    return;
  }
  if (!(await checkConnection(true))) {
    if (!quiet) {
      await checkConnection(false);
    }
    return;
  }
  scanning = true;
  try {
    const base = allFindings;
    const outcome = await vscode.window.withProgress(
      {
        location: quiet ? vscode.ProgressLocation.Window : vscode.ProgressLocation.Notification,
        title: `SIC: quét ${item.file.path}`,
        cancellable: !quiet,
      },
      (progress, token) =>
        scanFiles([item], progress, token, (fresh) => showFindings(mergeFileFindings(base, item.file.path, fresh)))
    );
    if (!quiet) {
      const n = outcome.findings.filter((f) => f.score >= minScore()).length;
      vscode.window.showInformationMessage(
        `SIC: ${item.file.path}: ${n} phát hiện (${(outcome.durationMs / 1000).toFixed(1)} s).`
      );
    }
  } catch (err) {
    if (!quiet) {
      vscode.window.showErrorMessage(`SIC: quét thất bại. ${describeError(err)}`);
    }
  } finally {
    scanning = false;
  }
}

/** Ghi báo cáo Markdown + JSON của lần quét workspace gần nhất vào thư mục .sic/ rồi mở ra. */
async function exportReport(): Promise<void> {
  const folder = vscode.workspace.workspaceFolders?.[0];
  if (!folder) {
    vscode.window.showWarningMessage("SIC: hãy mở một thư mục (workspace) trước.");
    return;
  }
  if (!lastScan && allFindings.length === 0) {
    vscode.window.showWarningMessage("SIC: chưa có kết quả quét. Hãy chạy SIC: Scan Workspace trước.");
    return;
  }
  const startedAt = lastScan?.startedAt ?? new Date();
  const o = lastScan?.outcome;
  const meta: ScanMeta = {
    workspace: folder.name,
    serviceUrl: serviceUrl(),
    startedAt,
    durationMs: o?.durationMs ?? 0,
    scannedFiles: o?.scannedFiles ?? 0,
    skippedFiles: o?.skippedFiles ?? 0,
    functions: o?.functions ?? 0,
    cancelled: o?.cancelled ?? false,
    timingsMs: o?.timingsMs ?? {},
    minScore: minScore(),
  };
  const dir = vscode.Uri.joinPath(folder.uri, ".sic");
  const base = reportBaseName(startedAt);
  const md = vscode.Uri.joinPath(dir, `${base}.md`);
  const json = vscode.Uri.joinPath(dir, `${base}.json`);
  const enc = new TextEncoder();
  try {
    await vscode.workspace.fs.createDirectory(dir);
    await vscode.workspace.fs.writeFile(md, enc.encode(buildReportMarkdown(allFindings, meta)));
    await vscode.workspace.fs.writeFile(
      json,
      enc.encode(JSON.stringify({ ...meta, startedAt: startedAt.toISOString(), findings: allFindings }, null, 2))
    );
    await vscode.window.showTextDocument(md);
    vscode.window.showInformationMessage(`SIC: đã lưu báo cáo vào .sic/${base}.md (kèm file .json).`);
  } catch (err) {
    vscode.window.showErrorMessage(`SIC: không ghi được báo cáo. ${describeError(err)}`);
  }
}

export function activate(context: vscode.ExtensionContext): void {
  diagnostics = vscode.languages.createDiagnosticCollection("sic");
  tree = registerFindingsView(context);
  registerActions(context);

  statusItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 50);
  statusItem.command = "sic.checkConnection";
  refreshStatus();
  statusItem.show();

  context.subscriptions.push(
    diagnostics,
    statusItem,
    vscode.commands.registerCommand("sic.scanWorkspace", scanCommand),
    vscode.commands.registerCommand("sic.scanFile", () => scanDocument(vscode.window.activeTextEditor?.document, false)),
    vscode.commands.registerCommand("sic.exportReport", exportReport),
    vscode.commands.registerCommand("sic.checkConnection", () => void checkConnection(false)),
    vscode.commands.registerCommand("sic.clear", () => {
      lastScan = undefined;
      showFindings([]);
    }),
    vscode.workspace.onDidSaveTextDocument((doc) => {
      if (vscode.workspace.getConfiguration("sic.scan").get<boolean>("onSave", false)) {
        void scanDocument(doc, true);
      }
    }),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration("sic.scan.minScore")) {
        showFindings(allFindings);
      }
      if (e.affectsConfiguration("sic.serviceUrl")) {
        void checkConnection(true);
      }
    })
  );

  // Kiểm tra kết nối ngầm khi khởi động để thanh trạng thái hiện đúng tình trạng.
  void checkConnection(true);
}

export function deactivate(): void {
  diagnostics?.dispose();
}
