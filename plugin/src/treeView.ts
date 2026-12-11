// Tree View "Phát hiện bảo mật": hiển thị kết quả quét theo file hoặc theo mức rủi ro.
// Logic gom nhóm nằm ở treeModel.ts (hàm thuần); file này chỉ nối với VS Code.
import * as vscode from "vscode";
import type { Finding } from "./api";
import { buildTree, countByLevel, filterAndSort, GroupMode, TreeNode } from "./treeModel";
import type { Level } from "./util";
import { normalizePath } from "./util";

export const TREE_VIEW_ID = "sicFindings";
export const CMD_REVEAL = "sic.revealFinding";
export const CMD_TOGGLE_GROUP = "sic.tree.toggleGroup";

function scanCfg<T>(key: string, fallback: T): T {
  return vscode.workspace.getConfiguration("sic.scan").get<T>(key, fallback);
}

function iconFor(level?: Level): vscode.ThemeIcon | undefined {
  switch (level) {
    case "error":
      return new vscode.ThemeIcon("error", new vscode.ThemeColor("problemsErrorIcon.foreground"));
    case "warning":
      return new vscode.ThemeIcon("warning", new vscode.ThemeColor("problemsWarningIcon.foreground"));
    case "info":
      return new vscode.ThemeIcon("info", new vscode.ThemeColor("problemsInfoIcon.foreground"));
    default:
      return undefined;
  }
}

function workspaceUri(relPath: string): vscode.Uri | undefined {
  const folder = vscode.workspace.workspaceFolders?.[0];
  return folder ? vscode.Uri.joinPath(folder.uri, normalizePath(relPath)) : undefined;
}

function tooltipOf(f: Finding): string {
  return [
    f.message ?? "Hàm có dấu hiệu lỗ hổng bảo mật.",
    f.cwe ? `CWE: ${f.cwe}` : "",
    `Điểm: ${f.score.toFixed(2)}`,
    f.source ? `Nguồn: ${f.source}` : "",
    f.suspicious_lines && f.suspicious_lines.length > 0
      ? `Dòng đáng ngờ: ${f.suspicious_lines.join(", ")}`
      : "",
  ]
    .filter(Boolean)
    .join("\n");
}

export class FindingsTreeProvider implements vscode.TreeDataProvider<TreeNode> {
  private readonly emitter = new vscode.EventEmitter<TreeNode | undefined | void>();
  readonly onDidChangeTreeData = this.emitter.event;

  view?: vscode.TreeView<TreeNode>;
  private findings: Finding[] = [];
  private roots: TreeNode[] = [];
  private mode: GroupMode = "file";

  /** scanner.ts gọi hàm này mỗi khi có danh sách phát hiện mới (kể cả kết quả từng phần). */
  setFindings(findings: Finding[]): void {
    this.findings = findings;
    this.rebuild();
  }

  toggleMode(): void {
    this.mode = this.mode === "file" ? "level" : "file";
    this.rebuild();
  }

  refresh(): void {
    this.rebuild();
  }

  private rebuild(): void {
    const opts = { minScore: scanCfg("minScore", 0.5), topN: scanCfg("topN", 0) };
    this.roots = buildTree(this.findings, { mode: this.mode, ...opts });
    if (this.view) {
      const visible = filterAndSort(this.findings, opts);
      const c = countByLevel(visible);
      this.view.description =
        visible.length > 0
          ? `${visible.length} phát hiện · ${c.error} cao · ${c.warning} TB · ${c.info} thấp`
          : undefined;
      this.view.message =
        visible.length === 0
          ? "Chưa có phát hiện nào (chưa quét, hoặc tất cả thấp hơn ngưỡng sic.scan.minScore). Chạy “SIC: Scan Workspace”."
          : undefined;
    }
    this.emitter.fire();
  }

  getTreeItem(node: TreeNode): vscode.TreeItem {
    const state =
      node.children.length > 0
        ? vscode.TreeItemCollapsibleState.Expanded
        : vscode.TreeItemCollapsibleState.None;
    const item = new vscode.TreeItem(node.label, state);
    item.id = node.id;
    item.description = node.description;

    if (node.kind === "file") {
      item.resourceUri = workspaceUri(node.label);
      item.iconPath = vscode.ThemeIcon.File;
      item.contextValue = "sicFile";
    } else {
      item.iconPath = iconFor(node.level);
    }

    if (node.kind === "finding" && node.finding) {
      item.contextValue = "sicFinding";
      item.tooltip = tooltipOf(node.finding);
      item.command = { command: CMD_REVEAL, title: "Mở tới dòng", arguments: [node.finding] };
    }
    return item;
  }

  getChildren(node?: TreeNode): TreeNode[] {
    return node ? node.children : this.roots;
  }
}

/** Mở file và nhảy tới dòng đáng ngờ đầu tiên (hoặc dòng đầu của hàm). */
export async function revealFinding(f: Finding): Promise<void> {
  const uri = workspaceUri(f.file);
  if (!uri) {
    return;
  }
  const line0 = Math.max(0, (f.suspicious_lines?.[0] ?? f.start_line) - 1);
  const range = new vscode.Range(line0, 0, line0, 0);
  try {
    const doc = await vscode.workspace.openTextDocument(uri);
    const editor = await vscode.window.showTextDocument(doc, { preview: true, selection: range });
    editor.revealRange(range, vscode.TextEditorRevealType.InCenterIfOutsideViewport);
  } catch {
    void vscode.window.showWarningMessage(
      `Không mở được ${f.file}. File có thể đã bị đổi tên hoặc xóa kể từ lần quét.`
    );
  }
}

/** Đăng ký view và các lệnh liên quan; extension.ts chỉ cần gọi hàm này một lần. */
export function registerFindingsView(context: vscode.ExtensionContext): FindingsTreeProvider {
  const provider = new FindingsTreeProvider();
  const view = vscode.window.createTreeView(TREE_VIEW_ID, { treeDataProvider: provider });
  provider.view = view;
  provider.refresh(); // hiện thông báo "chưa có phát hiện" ngay từ đầu
  context.subscriptions.push(
    view,
    vscode.commands.registerCommand(CMD_REVEAL, revealFinding),
    vscode.commands.registerCommand(CMD_TOGGLE_GROUP, () => provider.toggleMode()),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration("sic.scan.minScore") || e.affectsConfiguration("sic.scan.topN")) {
        provider.refresh();
      }
    })
  );
  return provider;
}
