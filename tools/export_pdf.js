#!/usr/bin/env node
/**
 * 用 Chrome 无头模式把 output/*.html 打印成 A4 PDF。
 * 通过 CDP 的 Page.printToPDF 打印，才能带页眉页脚（册名 + 页码 X / N）。
 *
 * 用法：node tools/export_pdf.js
 * 产物：output/pdf/v1-行业定位.pdf … v5-其他讨论.pdf
 */
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");
const http = require("http");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "output");
const PDF_DIR = path.join(OUT, "pdf", ".body");   // 正文（无封面），供 toc_pages / qa_pdf 读取
const COVER_DIR = path.join(OUT, "pdf", ".covers"); // 封面单页 PDF，供 merge_cover 合成
const PORT = 9333;
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const COVERS = ["v1", "v2", "v3", "v4", "v5", "all"];

const VOLS = [
  ["v1-行业定位", "第一册 · 行业定位"],
  ["v2-工程难题", "第二册 · 工程难题"],
  ["v3-团队困境", "第三册 · 团队困境"],
  ["v4-设计悖论", "第四册 · 设计悖论"],
  ["v5-其他讨论", "第五册 · 其他讨论"],
  ["全书合订本", "全五册合订本"],
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function get(url) {
  return new Promise((res, rej) => {
    http
      .get(url, (r) => {
        let d = "";
        r.on("data", (c) => (d += c));
        r.on("end", () => res(d));
      })
      .on("error", rej);
  });
}

function put(url) {
  return new Promise((res, rej) => {
    const req = http.request(url, { method: "PUT" }, (r) => {
      let d = "";
      r.on("data", (c) => (d += c));
      r.on("end", () => res(d));
    });
    req.on("error", rej);
    req.end();
  });
}

class CDP {
  constructor(wsUrl) {
    this.id = 0;
    this.pending = new Map();
    this.ws = new WebSocket(wsUrl);
    this.ready = new Promise((res) => {
      this.ws.onopen = () => res();
    });
    this.ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
      } else if (msg.method && this.listeners[msg.method]) {
        this.listeners[msg.method].forEach((fn) => fn(msg.params));
        this.listeners[msg.method] = [];
      }
    };
    this.listeners = {};
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  once(method) {
    return new Promise((resolve) => {
      (this.listeners[method] = this.listeners[method] || []).push(resolve);
    });
  }
}

const headerTemplate = (title) => `
<div style="width:100%; font-size:7.5pt; color:#8a6d3b; font-family:'PingFang SC',sans-serif;
     padding:0 16mm; display:flex; justify-content:space-between; align-items:flex-end;">
  <span>程序员的进阶书</span><span>${title}</span>
</div>`;

const footerTemplate = `
<div style="width:100%; font-size:8.5pt; color:#57503f; font-family:'PingFang SC',sans-serif;
     text-align:center;">
  <span style="color:#8a6d3b">·</span>
  <span class="pageNumber" style="margin:0 4px"></span>
  <span style="color:#8a6d3b">·</span>
</div>`;

(async () => {
  fs.mkdirSync(PDF_DIR, { recursive: true });
  const profile = fs.mkdtempSync("/tmp/wb-chrome-");
  const chrome = spawn(CHROME, [
    "--headless=new",
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${profile}`,
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-gpu",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--allow-file-access-from-files",
    "--font-render-hinting=none",
    "about:blank",
  ], { stdio: "ignore" });

  try {
    let ver = null;
    for (let i = 0; i < 60; i++) {
      try { ver = JSON.parse(await get(`http://127.0.0.1:${PORT}/json/version`)); break; }
      catch { await sleep(250); }
    }
    if (!ver) throw new Error("Chrome 调试端口未就绪");
    console.log("Chrome:", ver["Browser"]);

    const target = JSON.parse(await put(`http://127.0.0.1:${PORT}/json/new?about:blank`));
    const cdp = new CDP(target.webSocketDebuggerUrl);
    await cdp.ready;
    await cdp.send("Page.enable");

    for (const [base, title] of VOLS) {
      const file = path.join(OUT, `${base}.html`);
      if (!fs.existsSync(file)) { console.log("跳过（无 HTML）：", base); continue; }
      const loaded = cdp.once("Page.loadEventFired");
      await cdp.send("Page.navigate", { url: "file://" + encodeURI(file) });
      await loaded;
      await sleep(400); // 等字体与内联 SVG 稳定
      const { data } = await cdp.send("Page.printToPDF", {
        printBackground: true,
        preferCSSPageSize: true,
        displayHeaderFooter: true,
        headerTemplate: headerTemplate(title),
        footerTemplate,
        marginTop: 0.79, marginBottom: 0.87, marginLeft: 0.63, marginRight: 0.63,
      });
      const out = path.join(PDF_DIR, `${base}.pdf`);
      fs.writeFileSync(out, Buffer.from(data, "base64"));
      console.log("已导出", path.relative(ROOT, out), (fs.statSync(out).size / 1024 / 1024).toFixed(2) + " MB");
    }

    // 封面：按 1240×1754 px 的 1:1 物理尺寸打印（96 css-px = 1in），
    // 交给 merge_cover.py 缩放到 A4 首页，矢量文字不会糊。
    fs.mkdirSync(COVER_DIR, { recursive: true });
    for (const vid of COVERS) {
      const file = path.join(ROOT, "design", "covers", `${vid}.html`);
      if (!fs.existsSync(file)) { console.log("跳过（无封面）：", vid); continue; }
      const loaded = cdp.once("Page.loadEventFired");
      await cdp.send("Page.navigate", { url: "file://" + encodeURI(file) });
      await loaded;
      await sleep(300);
      const { data } = await cdp.send("Page.printToPDF", {
        printBackground: true,
        displayHeaderFooter: false,
        marginTop: 0, marginBottom: 0, marginLeft: 0, marginRight: 0,
        paperWidth: 1240 / 96, paperHeight: 1754 / 96,
      });
      const out = path.join(COVER_DIR, `${vid}.pdf`);
      fs.writeFileSync(out, Buffer.from(data, "base64"));
      console.log("已导出封面", path.relative(ROOT, out));
    }
  } finally {
    chrome.kill("SIGTERM");
  }
})().catch((e) => { console.error(e); process.exit(1); });
