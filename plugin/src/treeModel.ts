// Mô hình dữ liệu cho Tree View: gom phát hiện theo file hoặc theo mức rủi ro.
// Hàm thuần, không phụ thuộc VS Code (chỉ import type từ api.ts) để dễ kiểm thử.
import type { Finding } from "./api";
import type { Level } from "./util";
import { levelForScore, normalizePath } from "./util";

export type GroupMode = "file" | "level";

export interface TreeNode {
  kind: "level" | "file" | "finding";
  id: string;
  label: string;
  description?: string;
  level?: Level;
  finding?: Finding; // chỉ có ở nút kind = "finding"
  children: TreeNode[];
}

export interface BuildOptions {
  mode: GroupMode;
  minScore?: number; // bỏ phát hiện có điểm thấp hơn ngưỡng
  topN?: number; // chỉ giữ N phát hiện điểm cao nhất (0 hoặc bỏ trống = không giới hạn)
}

const LEVEL_ORDER: Level[] = ["error", "warning", "info"];

const LEVEL_LABEL: Record<Level, string> = {
  error: "Rủi ro cao",
  warning: "Rủi ro trung bình",
  info: "Rủi ro thấp",
};

export function levelLabel(level: Level): string {
  return LEVEL_LABEL[level];
}

/** Nhãn nguồn phát hiện: Semgrep, Mô hình, hoặc Cả hai. */
export function sourceLabel(source?: string): string {
  if (!source) {
    return "";
  }
  if (source.includes("+")) {
    return "Cả hai";
  }
  switch (source) {
    case "semgrep":
      return "Semgrep";
    case "model":
      return "Mô hình";
    case "mock":
      return "Mock";
    default:
      return source;
  }
}

/** Lọc theo ngưỡng, sắp xếp điểm giảm dần (rồi theo file, dòng), cắt top-N. */
export function filterAndSort(findings: Finding[], opts: Pick<BuildOptions, "minScore" | "topN">): Finding[] {
  const min = opts.minScore ?? 0;
  const sorted = findings
    .filter((f) => f.score >= min)
    .sort((a, b) => {
      if (b.score !== a.score) {
        return b.score - a.score;
      }
      const pa = normalizePath(a.file);
      const pb = normalizePath(b.file);
      if (pa !== pb) {
        return pa < pb ? -1 : 1;
      }
      return a.start_line - b.start_line;
    });
  const n = opts.topN ?? 0;
  return n > 0 ? sorted.slice(0, n) : sorted;
}

/** Số phát hiện theo từng mức (dùng cho tiêu đề/badge). */
export function countByLevel(findings: Finding[]): Record<Level, number> {
  const out: Record<Level, number> = { error: 0, warning: 0, info: 0 };
  for (const f of findings) {
    out[levelForScore(f.score)]++;
  }
  return out;
}

function findingNode(f: Finding): TreeNode {
  const path = normalizePath(f.file);
  const parts = [`dòng ${f.start_line}–${f.end_line}`, `${Math.round(f.score * 100)}%`];
  const src = sourceLabel(f.source);
  if (src) {
    parts.push(src);
  }
  return {
    kind: "finding",
    id: `f|${path}|${f.start_line}|${f.end_line}|${f.cwe ?? ""}`,
    label: `${f.function ?? "(không rõ hàm)"} · ${f.cwe ?? "CWE ?"}`,
    description: parts.join(" · "),
    level: levelForScore(f.score),
    finding: f,
    children: [],
  };
}

/** Gom các phát hiện (đã sắp xếp) thành các nút file; file có điểm cao nhất đứng trước. */
function fileNodes(sorted: Finding[], idPrefix: string): TreeNode[] {
  const byFile = new Map<string, Finding[]>();
  for (const f of sorted) {
    const p = normalizePath(f.file);
    const list = byFile.get(p);
    if (list) {
      list.push(f);
    } else {
      byFile.set(p, [f]);
    }
  }
  // Map giữ thứ tự chèn; vì đầu vào đã sắp điểm giảm dần nên file có điểm cao nhất xuất hiện trước.
  return [...byFile.entries()].map(([path, list]) => ({
    kind: "file" as const,
    id: `${idPrefix}file|${path}`,
    label: path,
    description: `${list.length} phát hiện`,
    level: levelForScore(list[0].score),
    children: list.map(findingNode),
  }));
}

export function buildTree(findings: Finding[], opts: BuildOptions): TreeNode[] {
  const sorted = filterAndSort(findings, opts);
  if (opts.mode === "file") {
    return fileNodes(sorted, "");
  }
  const nodes: TreeNode[] = [];
  for (const level of LEVEL_ORDER) {
    const inLevel = sorted.filter((f) => levelForScore(f.score) === level);
    if (inLevel.length === 0) {
      continue;
    }
    nodes.push({
      kind: "level",
      id: `level|${level}`,
      label: `${LEVEL_LABEL[level]} (${inLevel.length})`,
      level,
      children: fileNodes(inLevel, `${level}|`),
    });
  }
  return nodes;
}
