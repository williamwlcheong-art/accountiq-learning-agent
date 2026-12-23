// Loopback-only test proxy for exercising server-rendered access settings.
import http from "node:http";

const target = new URL(process.env.ACCOUNTIQ_TEST_PROXY_TARGET ?? "http://127.0.0.1:18780");
const port = Number(process.env.ACCOUNTIQ_TEST_PROXY_PORT ?? 18779);
if (target.hostname !== "127.0.0.1" || target.protocol !== "http:") throw new Error("Loopback target required");
let mode = "normal";
http.createServer((req, res) => {
  if (req.url === "/__test/pilot-config" && req.method === "POST") {
    let body = "";
    req.on("data", (chunk) => { body += chunk; if (body.length > 64) req.destroy(); });
    req.on("end", () => {
      if (!["normal", "unavailable", "malformed"].includes(body)) { res.writeHead(400).end(); return; }
      mode = body;
      res.writeHead(204).end();
    });
    return;
  }
  if (req.url === "/pilot/config" && mode !== "normal") {
    res.writeHead(mode === "unavailable" ? 503 : 200, { "content-type": "application/json" });
    res.end(mode === "unavailable" ? '{"detail":"Unavailable"}' : '{"operator_only":false}');
    return;
  }
  const destination = new URL(req.url ?? "/", target);
  if (destination.origin !== target.origin) { res.writeHead(400).end(); return; }
  const upstream = http.request(destination, {
    method: req.method, headers: { ...req.headers, host: target.host },
  }, (response) => {
    res.writeHead(response.statusCode ?? 502, response.headers);
    response.pipe(res);
  });
  upstream.on("error", () => { if (!res.headersSent) res.writeHead(502); res.end(); });
  req.pipe(upstream);
}).listen(port, "127.0.0.1");
