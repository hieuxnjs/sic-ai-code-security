// Mã DEMO cố ý chứa lỗ hổng để thử công cụ quét. KHÔNG dùng trong sản phẩm thật.
const express = require("express");
const { exec, execFile } = require("child_process");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const app = express();
const PUBLIC_DIR = path.join(__dirname, "public");
const API_TOKEN = "sk-demo-1234567890abcdef"; // CWE-798: khóa viết cứng

// CWE-89: nối chuỗi vào câu SQL
function findUser(db, req, res) {
  db.query("SELECT * FROM users WHERE id = " + req.query.id, (err, rows) => res.json(rows));
}

function findUserSafe(db, req, res) {
  db.query("SELECT * FROM users WHERE id = ?", [req.query.id], (err, rows) => res.json(rows));
}

// CWE-78: command injection
function ping(req, res) {
  exec("ping -c 1 " + req.query.host, (err, out) => res.send(out));
}

function pingSafe(req, res) {
  execFile("ping", ["-c", "1", String(req.query.host)], (err, out) => res.type("text").send(out));
}

// CWE-79: reflected XSS
function greet(req, res) {
  res.send("<h1>Xin chào " + req.query.name + "</h1>");
}

// CWE-22: path traversal
function download(req, res) {
  res.sendFile(PUBLIC_DIR + "/" + req.query.file);
}

function downloadSafe(req, res) {
  const target = path.resolve(PUBLIC_DIR, String(req.query.file));
  if (!target.startsWith(PUBLIC_DIR + path.sep)) {
    return res.status(400).send("Đường dẫn không hợp lệ");
  }
  res.sendFile(target);
}

// CWE-95: eval dữ liệu người dùng
function calc(req, res) {
  res.json({ result: eval(req.body.expr) });
}

// CWE-1321: prototype pollution khi gộp object theo khóa động
function setDeep(obj, key1, key2, value) {
  obj[key1][key2] = value;
  return obj;
}

// CWE-327: băm mật khẩu bằng MD5
function hashPassword(pw) {
  return crypto.createHash("md5").update(pw).digest("hex");
}

// Hàm nghiệp vụ bình thường, dùng để thử "Gợi ý tối ưu"
function findDuplicates(items) {
  const dups = [];
  for (let i = 0; i < items.length; i++) {
    for (let j = i + 1; j < items.length; j++) {
      if (items[i] === items[j] && !dups.includes(items[i])) {
        dups.push(items[i]);
      }
    }
  }
  return dups;
}

app.get("/user", (req, res) => findUser(app.locals.db, req, res));
app.get("/ping", ping);
app.get("/greet", greet);
app.get("/download", download);
app.post("/calc", express.json(), calc);

module.exports = { app, findDuplicates, setDeep, hashPassword, findUserSafe, pingSafe, downloadSafe };
