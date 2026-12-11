import * as assert from "assert";
import type { Finding } from "./api";
import { buildTree, countByLevel, filterAndSort, sourceLabel } from "./treeModel";
import { chunk, languageForPath, levelForScore, normalizePath } from "./util";

assert.deepStrictEqual(chunk([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]);
assert.deepStrictEqual(chunk([], 3), []);
assert.deepStrictEqual(chunk([1, 2], 0), [[1], [2]]);
assert.strictEqual(normalizePath(".\\src\\a.py"), "src/a.py");
assert.strictEqual(normalizePath("./b.py"), "b.py");
assert.strictEqual(levelForScore(0.87), "error");
assert.strictEqual(levelForScore(0.8), "error");
assert.strictEqual(levelForScore(0.55), "warning");
assert.strictEqual(levelForScore(0.2), "info");
assert.strictEqual(languageForPath("x/y/app.PY"), "python");
assert.strictEqual(languageForPath("a.tsx"), "typescript");
assert.strictEqual(languageForPath("README"), undefined);

// ---- treeModel ----
const mk = (file: string, start: number, score: number, extra: Partial<Finding> = {}): Finding => ({
  file,
  start_line: start,
  end_line: start + 3,
  score,
  cwe: "CWE-89",
  function: `fn${start}`,
  ...extra,
});
const sample: Finding[] = [
  mk("a.py", 10, 0.55),
  mk(".\\b.py", 5, 0.9, { source: "model+semgrep" }),
  mk("a.py", 30, 0.85),
  mk("c.py", 1, 0.3),
];

// lọc theo ngưỡng và sắp xếp điểm giảm dần
assert.deepStrictEqual(
  filterAndSort(sample, { minScore: 0.5 }).map((f) => f.score),
  [0.9, 0.85, 0.55]
);
// top-N
assert.strictEqual(filterAndSort(sample, { topN: 2 }).length, 2);
assert.strictEqual(filterAndSort(sample, {}).length, 4);
// không làm thay đổi mảng đầu vào
assert.strictEqual(sample[0].start_line, 10);

assert.deepStrictEqual(countByLevel(sample), { error: 2, warning: 1, info: 1 });

// gom theo file: file có điểm cao nhất đứng trước, đường dẫn được chuẩn hóa
const byFile = buildTree(sample, { mode: "file", minScore: 0.5 });
assert.deepStrictEqual(byFile.map((n) => n.label), ["b.py", "a.py"]);
assert.strictEqual(byFile[1].description, "2 phát hiện");
assert.strictEqual(byFile[0].level, "error");
assert.deepStrictEqual(
  byFile[1].children.map((c) => c.finding?.start_line),
  [30, 10]
);

// gom theo mức rủi ro
const byLevel = buildTree(sample, { mode: "level", minScore: 0.5 });
assert.deepStrictEqual(byLevel.map((n) => n.label), ["Rủi ro cao (2)", "Rủi ro trung bình (1)"]);
assert.deepStrictEqual(byLevel[0].children.map((n) => n.label), ["b.py", "a.py"]);
assert.strictEqual(byLevel[1].children[0].label, "a.py");

// rỗng
assert.deepStrictEqual(buildTree([], { mode: "file" }), []);
assert.deepStrictEqual(buildTree([], { mode: "level" }), []);

assert.strictEqual(sourceLabel("model+semgrep"), "Cả hai");
assert.strictEqual(sourceLabel("semgrep"), "Semgrep");
assert.strictEqual(sourceLabel("model"), "Mô hình");
assert.strictEqual(sourceLabel(undefined), "");

console.log("util tests OK");