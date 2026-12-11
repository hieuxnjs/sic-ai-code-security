// Tìm hàm Python chứa một dòng cho trước. Hàm thuần, không phụ thuộc VS Code để dễ kiểm thử.
// Giới hạn đã biết: dựa vào thụt lề, nên chuỗi nhiều dòng có nội dung thụt lề ít hơn thân hàm
// (ví dụ docstring viết sát lề trái) có thể làm hàm bị cắt sớm.

export interface FunctionInfo {
  name: string;
  startLine: number; // đánh số từ 1, gồm cả dòng decorator (@...) ngay phía trên
  endLine: number; // đánh số từ 1, dòng mã cuối cùng của hàm
  code: string;
}

const DEF_RE = /^(\s*)(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(/;

function indentOf(text: string): number {
  const m = /^[ \t]*/.exec(text);
  return m ? m[0].length : 0;
}

function isBlankOrComment(text: string): boolean {
  const s = text.trim();
  return s === "" || s.startsWith("#");
}

/** Số dấu "(" trừ số dấu ")" trên một dòng, bỏ qua chuỗi và chú thích. */
function parenDelta(line: string): number {
  const s = line.replace(/(["'])(?:\\.|(?!\1).)*\1/g, "").replace(/#.*$/, "");
  let d = 0;
  for (const ch of s) {
    if (ch === "(") {
      d++;
    } else if (ch === ")") {
      d--;
    }
  }
  return d;
}

/** Liệt kê mọi hàm (kể cả hàm lồng nhau và phương thức) trong nội dung file Python. */
export function listFunctions(content: string): FunctionInfo[] {
  const lines = content.split(/\r?\n/);
  const out: FunctionInfo[] = [];
  for (let i = 0; i < lines.length; i++) {
    const m = DEF_RE.exec(lines[i]);
    if (!m) {
      continue;
    }
    const indent = m[1].length;

    // Chữ ký hàm có thể kéo dài nhiều dòng: đi tới khi ngoặc cân bằng.
    let depth = 0;
    let h = i;
    for (; h < lines.length; h++) {
      depth += parenDelta(lines[h]);
      if (depth <= 0) {
        break;
      }
    }
    if (h >= lines.length) {
      h = lines.length - 1;
    }

    // Thân hàm: các dòng mã có thụt lề sâu hơn dòng def.
    let last = h;
    for (let j = h + 1; j < lines.length; j++) {
      if (isBlankOrComment(lines[j])) {
        continue;
      }
      if (indentOf(lines[j]) <= indent) {
        break;
      }
      last = j;
    }

    // Decorator ngay phía trên, cùng mức thụt lề.
    let start = i;
    while (start > 0 && lines[start - 1].trim().startsWith("@") && indentOf(lines[start - 1]) === indent) {
      start--;
    }

    out.push({
      name: m[2],
      startLine: start + 1,
      endLine: last + 1,
      code: lines.slice(start, last + 1).join("\n"),
    });
  }
  return out;
}

/** Hàm trong cùng (lồng sâu nhất) chứa dòng `line0` (đánh số từ 0, như vscode.Position.line). */
export function findFunctionAt(content: string, line0: number): FunctionInfo | undefined {
  const ln = line0 + 1;
  let best: FunctionInfo | undefined;
  for (const f of listFunctions(content)) {
    if (f.startLine <= ln && ln <= f.endLine && (!best || f.startLine > best.startLine)) {
      best = f;
    }
  }
  return best;
}
