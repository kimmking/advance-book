#!/usr/bin/env node
/**
 * 按固定 CSS 尺寸把 HTML 截成 PNG（默认 2x）。
 * 命令行截图的视口高度会被窗口装饰吃掉，底部会少一截；这里用 CDP 精确设定视口与裁剪框。
 *
 * 用法：node tools/shot.js design/book-poster.html design/book-poster.png 1600 900 2
 */
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");
const http = require("http");

const [html, out, w = "1600", h = "900", scale = "2"] = process.argv.slice(2);
if (!html || !out) {
  console.error("用法：node tools/shot.js <input.html> <output.png> [width] [height] [scale]");
  process.exit(1);
}
const W = parseInt(w, 10), H = parseInt(h, 10), S = parseFloat(scale);
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PORT = 9337;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const get = (u) => new Promise((res, rej) =>
  http.get(u, (r) => { let d = ""; r.on("data", (c) => (d += c)); r.on("end", () => res(d)); }).on("error", rej));
const put = (u) => new Promise((res, rej) => {
  const q = http.request(u, { method: "PUT" }, (r) => {
    let d = ""; r.on("data", (c) => (d += c)); r.on("end", () => res(d));
  });
  q.on("error", rej); q.end();
});

(async () => {
  const profile = fs.mkdtempSync("/tmp/wb-shot-");
  const chrome = spawn(CHROME, [
    "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
    "--no-first-run", "--no-default-browser-check",
    "--font-render-hinting=none", "--allow-file-access-from-files", "about:blank",
  ], { stdio: "ignore" });

  try {
    for (let i = 0; i < 60; i++) {
      try { await get(`http://127.0.0.1:${PORT}/json/version`); break; }
      catch { await sleep(250); }
    }
    const target = JSON.parse(await put(`http://127.0.0.1:${PORT}/json/new?about:blank`));
    const ws = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((r) => (ws.onopen = r));
    let id = 0;
    const send = (method, params = {}) => new Promise((res, rej) => {
      const i = ++id;
      const onMsg = (ev) => {
        const m = JSON.parse(ev.data);
        if (m.id === i) { ws.removeEventListener("message", onMsg); m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result); }
      };
      ws.addEventListener("message", onMsg);
      ws.send(JSON.stringify({ id: i, method, params }));
    });

    await send("Page.enable");
    await send("Emulation.setDeviceMetricsOverride",
      { width: W, height: H, deviceScaleFactor: S, mobile: false });
    const loaded = new Promise((res) => {
      const t = setTimeout(res, 3000);
      const onMsg = (ev) => {
        const m = JSON.parse(ev.data);
        if (m.method === "Page.loadEventFired") { clearTimeout(t); ws.removeEventListener("message", onMsg); res(); }
      };
      ws.addEventListener("message", onMsg);
    });
    await send("Page.navigate", { url: "file://" + path.resolve(html) });
    await loaded;
    await sleep(600); // 字体与阴影稳定

    const { data } = await send("Page.captureScreenshot", {
      format: "png",
      clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
      // 输出尺寸 = W×DSF：DSF 已在上面的 metrics 里设过，这里不能再乘一次
      captureBeyondViewport: true,
    });
    fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
    fs.writeFileSync(out, Buffer.from(data, "base64"));
    console.log(`已截图 ${out}（${W * S}×${H * S}）`);
    ws.close();
  } finally {
    chrome.kill("SIGTERM");
  }
})().catch((e) => { console.error(e.message); process.exit(1); });
