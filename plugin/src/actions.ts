// Lệnh theo yêu cầu cho từng hàm: Giải thích, Sinh unit test, Gợi ý tối ưu.
// Ba đường vào: menu chuột phải trong editor, Quick Fix (bóng đèn) trên dòng bị gạch chân, Command Palette.
import * as vscode from "vscode";
import {
  analyzeTests,
  Assumptions,
  describeError,
  explain,
  Finding,
  generateTests,
  LlmRequest,
  parseFunctions,
  suggestPerformance,
} from "./api";
import { findFunctionAt, FunctionInfo } from "./functions";
import { pageHtml, renderExplain, renderPerformance, renderTests } from "./render";
import { normalizePath } from "./util";

type Kind = "explain" | "tests" | "performance";

interface Target {
  uri: vscode.Uri;
  line: number; // đánh số từ 0
}

const MAX_CODE_CHARS = 20000;

// languageId của VS Code -> ngôn ngữ của AI Service
const LANGS: Record<string, string> = {
  python: "python",
  java: "java",
  javascript: "javascript",
  javascriptreact: "javascript",
  typescript: "typescript",
  typescriptreact: "typescript",
};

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

/** Tìm hàm chứa dòng line0: Python tách ngay trong plugin, Java/JS/TS nhờ AI Service (tree-sitter /parse). */
async function locateFunction(
  doc: vscode.TextDocument,
  language: string,
  line0: number
): Promise<FunctionInfo | undefined> {
  if (language === "python") {
    return findFunctionAt(doc.getText(), line0);
  }
  const rel = normalizePath(vscode.workspace.asRelativePath(doc.uri, false));
  const funcs = await parseFunctions(language, doc.getText(), rel);
  const line1 = line0 + 1;
  let best: (typeof funcs)[number] | undefined;
  for (const f of funcs) {
    if (f.start_line <= line1 && line1 <= f.end_line) {
      if (!best || f.end_line - f.start_line < best.end_line - best.start_line) {
        best = f;
      }
    }
  }
  if (!best) {
    return undefined;
  }
  const lines = doc.getText().split(/\r?\n/).slice(best.start_line - 1, best.end_line);
  return { name: best.name, startLine: best.start_line, endLine: best.end_line, code: lines.join("\n") };
}

/** Đọc .assistant/rules.md (quy tắc nghiệp vụ) ở thư mục workspace chứa file, nếu có. */
async function readRules(doc: vscode.TextDocument): Promise<string | undefined> {
  const folder = vscode.workspace.getWorkspaceFolder(doc.uri);
  if (!folder) {
    return undefined;
  }
  try {
    const bytes = await vscode.workspace.fs.readFile(vscode.Uri.joinPath(folder.uri, ".assistant", "rules.md"));
    const text = new TextDecoder("utf-8").decode(bytes).trim();
    return text ? text.slice(0, 8000) : undefined;
  } catch {
    return undefined;
  }
}

/** Cho dev xem giả định LLM suy ra; dev có thể bổ sung trước khi sinh test. Trả undefined nếu hủy. */
async function confirmAssumptions(name: string, a: Assumptions): Promise<Assumptions | undefined> {
  const parts: string[] = [];
  if (a.purpose) {
    parts.push(`Mục đích: ${a.purpose}`);
  }
  if (a.inputs.length) {
    parts.push(
      "Đầu vào: " +
        a.inputs.map((i) => `${i.name}: ${i.type}${i.example !== undefined ? ` (vd ${JSON.stringify(i.example)})` : ""}`).join("; ")
    );
  }
  if (a.mocks.length) {
    parts.push("Cần giả lập: " + a.mocks.join("; "));
  }
  if (a.rules.length) {
    parts.push("Quy tắc suy ra:\n- " + a.rules.join("\n- "));
  }
  if (a.questions.length) {
    parts.push("Cần bạn xác nhận:\n- " + a.questions.join("\n- "));
  }
  const pick = await vscode.window.showInformationMessage(
    `SIC: giả định để sinh test cho ${name}`,
    { modal: true, detail: parts.join("\n\n") || "LLM không nêu giả định nào." },
    "Sinh test",
    "Bổ sung / sửa giả định..."
  );
  if (pick === "Sinh test") {
    return a;
  }
  if (pick !== "Bổ sung / sửa giả định...") {
    return undefined;
  }
  const extra = await vscode.window.showInputBox({
    title: `Bổ sung giả định cho ${name}`,
    prompt: "Viết quy tắc đúng hoặc trả lời câu hỏi ở trên (ví dụ: giảm giá tối đa 100%, giá âm phải báo lỗi).",
    ignoreFocusOut: true,
  });
  if (extra === undefined) {
    return undefined;
  }
  return extra.trim() ? { ...a, rules: [...a.rules, `Dev xác nhận: ${extra.trim()}`], questions: [] } : a;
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
      void vscode.window.showWarningMessage("SIC: hãy mở một file mã nguồn và đặt con trỏ trong hàm cần xử lý.");
      return;
    }
    doc = editor.document;
    line0 = editor.selection.active.line;
  }

  const language = LANGS[doc.languageId];
  if (!language) {
    void vscode.window.showWarningMessage("SIC: lệnh này hỗ trợ Python, Java, JavaScript và TypeScript.");
    return;
  }
  let fn: FunctionInfo | undefined;
  try {
    fn = await locateFunction(doc, language, line0);
  } catch (err) {
    void vscode.window.showErrorMessage(`SIC: ${describeError(err)}`);
    return;
  }
  if (!fn) {
    void vscode.window.showWarningMessage("SIC: hãy đặt con trỏ bên trong một hàm.");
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
    language,
    function_name: fn.name,
    code: fn.code,
    finding: findingFor(doc, fn),
    rules: await readRules(doc),
  };
  try {
    if (kind === "tests" && vscode.workspace.getConfiguration("sic.tests").get<boolean>("confirmAssumptions", true)) {
      const analyzed = await vscode.window.withProgress(
        { location: vscode.ProgressLocation.Notification, title: `SIC: đang phân tích ngữ cảnh hàm ${fn.name}...` },
        () => analyzeTests(req)
      );
      const confirmed = await confirmAssumptions(fn.name, analyzed);
      if (!confirmed) {
        return;
      }
      req.assumptions = confirmed;
    }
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
      Object.keys(LANGS).map((language) => ({ language, scheme: "file" })),
      new SicCodeActionProvider(),
      SicCodeActionProvider.metadata
    )
  );
}
