import { createServer } from "node:http";

let mode = "ready";
const waiting = new Set();

function sendReadiness(response) {
  const ready = mode === "ready";
  response.writeHead(ready ? 200 : 503, { "Content-Type": "application/json" });
  response.end(JSON.stringify({ status: ready ? "ready" : "unavailable" }));
}

createServer((request, response) => {
  if (request.url === "/health") {
    response.end("ok");
    return;
  }
  if (request.method === "POST" && ["/hold", "/ready", "/unavailable"].includes(request.url)) {
    mode = request.url.slice(1);
    if (mode !== "hold") {
      for (const pending of waiting) sendReadiness(pending);
      waiting.clear();
    }
    response.writeHead(204).end();
    return;
  }
  if (request.url === "/ready") {
    if (mode === "hold") {
      waiting.add(response);
      response.on("close", () => waiting.delete(response));
    } else {
      sendReadiness(response);
    }
    return;
  }
  response.writeHead(404).end();
}).listen(8106, "127.0.0.1");
