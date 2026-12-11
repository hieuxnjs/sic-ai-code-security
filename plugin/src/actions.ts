// Lệnh theo yêu cầu cho từng hàm: Giải thích, Sinh unit test, Gợi ý tối ưu.
// Ba đường vào: menu chuột phải trong editor, Quick Fix (bóng đèn) trên dòng bị gạch chân, Command Palette.
import * as vscode from "vscode";
import { describeError, explain, Finding, generateTests, LlmRequest, suggestPerformance } from "./api";
import { findFunctionAt, FunctionInfo } from "./functions";
import { pageHtml, renderExplain, renderPerformance, renderTests } from "./render";
import { normalizePath } from "./util";

type Kind = "explain" | "tests" | "performance";

interface Target {
  uri: vscode.Uri;
  line: number; // đánh số từ 0
}

const MAX_CODE_CHARS = 20000;

const META: Record<Kind, { command: string; progress: string; ask: string; panel: string }> = {
  explain: {
    command: "sic.explainFunction",
    progress: "đang giải thích",
    ask: "giải thích",
    panel: "Giải thích",
  },
  tests: {
    command: "sic.generateTests",
    progress: "đang sinh unit test cho",
    ask: "sinh unit test",
    panel: "Unit test",
  },
  performance: {
    command: "sic.suggestPerformance",
    progress: "đang tìm gợi ý tối ưu cho",
    ask: "gợi ý tối ưu",
    panel: "Gợi ý tối ưu",
  },
};

let known: Finding[] = []; // kết quả quét gần nhất, dùng để đính kèm ngữ cảnh lỗi khi gọi LLM
let panel: vscode.WebviewPanel | undefined;

export function rememberFindings(findings: Finding[]): void {
  known = findings;
}

function isTarget(x: unknown): x is Target {
  return typeof x === "object" && x !== null && "uri" in x && "line" in x;
}

/** Phát hiện có điểm cao nhất chồng lên phạm vi của hàm (nếu đã quét). */
function findingFor(doc: vscode.TextDocument, fn: FunctionInfo): Finding | undefined {
  const rel = normalizePath(vscode.workspace.asRelativePath(doc.uri, false));
  let best: Finding | undefined;
  for (const f of known) {
    if (normalizePath(f.file) !== rel) {
      continue;
    }
    if (f.end_line < fn.startLine || f.start_line > fn.endLine) {
      continue;
    }
    if (!best || f.score > best.score) {
      best = f;
    }
  }
  return best;
}

async function confirmSend(fn: FunctionInfo, ask: string): Promise<boolean> {
  const c = vscode.workspace.getConfiguration("sic.llm");
  if (!c.get<boolean>("confirmBeforeSend", true)) {
    return true;
  }
  const lines = fn.endLine - fn.startLine + 1;
  const pick = await vscode.window.showInformationMessage(
    `SIC: gửi mã hàm ${fn.name} (${lines} dòng) tới AI Service để ${ask}?`,
    {
      modal: true,
      detail: "Mã nguồn của hàm này sẽ được gửi tới AI Service và nhà cung cấp LLM. Các file khác không bị gửi.",
    },
    "Gửi",
    "Gửi và không hỏi lại"
  );
  if (pick === "Gửi và không hỏi lại") {
    await c.update("confirmBeforeSend", false, vscode.ConfigurationTarget.Global);
    return true;
  }
  return pick === "Gửi";
}

async function callApi(kind: Kind, req: LlmRequest): Promise<string> {
  switch (kind) {
    case "explain":
      return renderExplain(await explain(req));
    case "tests":
      return renderTests(await generateTests(req));
    case "performance":
      return renderPerformance(await suggestPerformance(req));
  }
}

function showPanel(title: string, html: string): void {
  if (panel) {
    panel.title = title;
    panel.webview.html = html;
    panel.reveal(vscode.ViewColumn.Beside, true);
    return;
  }
  panel = vscode.window.createWebviewPanel(
    "sicResult",
    title,
    { viewColumn: vscode.ViewColumn.Beside, preserveFocus: true },
    { enableScripts: false }
  );
  panel.onDidDispose(() => {
    panel = undefined;
  });
  panel.webview.html = html;
}

async function run(kind: Kind, arg?: unknown): Promise<void> {
  const m = META[kind];
  let doc: vscode.TextDocument;
  let line0: number;
  if (isTarget(arg)) {
    doc = await vscode.workspace.openTextDocument(arg.uri);
    line0 = arg.line;
  } else {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      void vscode.window.showWarningMessage("SIC: hãy mở một file Python và đặt con trỏ trong hàm cần xử lý.");
      return;
    }
    doc = editor.document;
    line0 = editor.selection.active.line;
  }

  if (doc.languageId !== "python") {
    void vscode.window.showWarningMessage("SIC: lệnh này hiện mới hỗ trợ Python (Java và JS/TS sẽ bổ sung sau).");
    return;
  }
  const fn = findFunctionAt(doc.getText(), line0);
  if (!fn) {
    void vscode.window.showWarningMessage("SIC: hãy đặt con trỏ bên trong một hàm Python.");
    return;
  }
  if (fn.code.length > MAX_CODE_CHARS) {
    void vscode.window.showWarningMessage(
      `SIC: hàm ${fn.name} quá dài (${fn.code.length} ký tự, tối đa ${MAX_CODE_CHARS}) nên không gửi được.`
    );
    return;
  }
  if (!(await confirmSend(fn, m.ask))) {
    return;
  }

  const req: LlmRequest = {
    language: doc.languageId,
    function_name: fn.name,
    code: fn.code,
    finding: findingFor(doc, fn),
  };
  try {
    const html = await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: `SIC: ${m.progress} hàm ${fn.name}...`,
      },
      () => callApi(kind, req)
    );
    const title = `${m.panel}: ${fn.name}`;
    showPanel(title, pageHtml(title, html));
  } catch (err) {
    void vscode.window.showErrorMessage(`SIC: ${describeError(err)}`);
  }
}

/** Quick Fix (bóng đèn) xuất hiện trên các dòng có cảnh báo của SIC. */
export class SicCodeActionProvider implements vscode.CodeActionProvider {
  static readonly metadata: vscode.CodeActionProviderMetadata = {
    providedCodeActionKinds: [vscode.CodeActionKind.QuickFix],
  };

  provideCodeActions(
    document: vscode.TextDocument,
    range: vscode.Range | vscode.Selection,
    context: vscode.CodeActionContext
  ): vscode.CodeAction[] {
    const sic = context.diagnostics.filter((d) => d.source === "SIC");
    if (sic.length === 0) {
      return [];
    }
    const target: Target = { uri: document.uri, line: range.start.line };
    const make = (kind: Kind, title: string, preferred: boolean): vscode.CodeAction => {
      const a = new vscode.CodeAction(title, vscode.CodeActionKind.QuickFix);
      a.diagnostics = sic;
      a.isPreferred = preferred;
      a.command = { command: META[kind].command, title, arguments: [target] };
      return a;
    };
    return [
      make("explain", "SIC: Giải thích lỗi này", true),
      make("tests", "SIC: Sinh unit test cho hàm này", false),
      make("performance", "SIC: Gợi ý tối ưu hàm này", false),
    ];
  }
}

/** Đăng ký ba lệnh và Quick Fix; extension.ts chỉ cần gọi một lần. */
export function registerActions(context: vscode.ExtensionContext): void {
  for (const kind of Object.keys(META) as Kind[]) {
    context.subscriptions.push(
      vscode.commands.registerCommand(META[kind].command, (arg?: unknown) => run(kind, arg))
    );
  }
  context.subscriptions.push(
    vscode.languages.registerCodeActionsProvider(
      { language: "python", scheme: "file" },
      new SicCodeActionProvider(),
      SicCodeActionProvider.metadata
    )
  );
}
