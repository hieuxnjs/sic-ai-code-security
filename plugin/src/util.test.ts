import * as assert from "assert";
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
console.log("util tests OK");
