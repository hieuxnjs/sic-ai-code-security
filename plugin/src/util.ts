// Hàm thuần (không phụ thuộc VS Code) để dễ kiểm thử.

export type Level = "error" | "warning" | "info";

/** Chia mảng thành các lô có tối đa `size` phần tử. */
export function chunk<T>(items: T[], size: number): T[][] {
  const n = Math.max(1, Math.floor(size) || 1);
  const out: T[][] = [];
  for (let i = 0; i < items.length; i += n) {
    out.push(items.slice(i, i + n));
  }
  return out;
}

/** Chuẩn hóa đường dẫn để so khớp: dùng "/", bỏ "./" ở đầu. */
export function normalizePath(p: string): string {
  return p.replace(/\\/g, "/").replace(/^\.\//, "");
}

/** Điểm rủi ro (0–1) -> mức hiển thị. */
export function levelForScore(score: number): Level {
  if (score >= 0.8) {
    return "error";
  }
  if (score >= 0.5) {
    return "warning";
  }
  return "info";
}

export function languageForPath(p: string): string | undefined {
  const m = /\.([A-Za-z0-9]+)$/.exec(p);
  const ext = m ? m[1].toLowerCase() : "";
  const map: Record<string, string> = {
    py: "python",
    java: "java",
    js: "javascript",
    jsx: "javascript",
    ts: "typescript",
    tsx: "typescript",
  };
  return map[ext];
}

export const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
