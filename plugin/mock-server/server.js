// AI Service giả chỉ để thử plugin (chưa dùng AI Service thật của Người 3).
// Chạy: npm run mock   (mặc định cổng 8000, đổi bằng biến môi trường PORT)
const http = require("http");

const PORT = Number(process.env.PORT || 8000);

const server = http.createServer((req, res) => {
  if (req.method === "GET" && req.url === "/health") {
    res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ status: "ok", model_loaded: false, version: "mock-0.1" }));
    return;
  }
  res.writeHead(404, { "Content-Type": "application/json; charset=utf-8" });
  res.end(JSON.stringify({ detail: "Not found" }));
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Mock AI Service dang chay: http://localhost:${PORT}/health (Ctrl+C de dung)`);
});
