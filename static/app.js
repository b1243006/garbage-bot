// 聊天網頁：送問題到 /chat，把回答、出處、翻了哪幾頁畫出來；也可以拍照問。
import { el, renderReply, renderSources, renderTrace } from "./render.js";

const $ = (id) => document.getElementById(id);
const IMG = (name) => `/static/img/${name}`;
const history = [];
let busy = false;

function scrollDown() { const log = $("log"); log.scrollTop = log.scrollHeight; }

function addUser(content) {
  const bubble = el("div", { class: "bubble" }, [typeof content === "string" ? el("p", { text: content }) : content]);
  $("log").append(el("div", { class: "msg user" }, [bubble]));
  scrollDown();
}

function addBot(nodes, face = "dage-ok.jpg") {
  const bubble = el("div", { class: "bubble" });
  for (const n of [].concat(nodes)) if (n) bubble.append(n);
  $("log").append(el("div", { class: "msg bot" }, [el("img", { class: "face", src: IMG(face), alt: "" }), bubble]));
  scrollDown();
  return bubble;
}

// 等待時讓流程一格一格亮起來（真正走了哪條路，回答回來後寫在「大哥翻了這幾頁」裡）
function startFlow() {
  const steps = [...document.querySelectorAll("#flow li")];
  steps.forEach((s) => s.classList.remove("on", "done"));
  let i = 0;
  const tick = () => {
    steps.forEach((s, k) => { s.classList.toggle("on", k === i); s.classList.toggle("done", k < i); });
    if (i < steps.length - 1) i += 1;
  };
  tick();
  const timer = setInterval(tick, 700);
  return () => { clearInterval(timer); steps.forEach((s) => { s.classList.remove("on"); s.classList.add("done"); }); };
}

function typing(text = "大哥翻一下 Wiki") {
  const start = Date.now();
  const p = el("p", { class: "typing", text });
  const bubble = addBot([p], "dage-think.jpg");
  const node = bubble.parentElement;
  const timer = setInterval(() => {
    const s = Math.round((Date.now() - start) / 1000);
    if (s >= 4) p.textContent = `${text}（${s} 秒）`;
  }, 1000);
  return () => { clearInterval(timer); node.remove(); };
}

async function ask(raw) {
  const text = String(raw || "").trim().slice(0, 200);
  if (!text || busy) return;
  busy = true;
  $("send").disabled = $("photo").disabled = true;
  $("input").value = "";
  addUser(text);
  const stopFlow = startFlow();
  const done = typing();
  try {
    const r = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: history.slice(-6) }),
      signal: AbortSignal.timeout(90000),
    });
    const j = await r.json().catch(() => ({}));
    done();
    stopFlow();
    if (!r.ok && !j.reply) throw new Error(r.status);
    addBot([renderReply(j.reply, j.sources), renderSources(j.sources), renderTrace(j)], j.mode === "canned" ? "dage-tip.jpg" : "dage-ok.jpg");
    if (r.ok) history.push({ role: "user", content: text }, { role: "assistant", content: j.reply });
  } catch {
    done();
    stopFlow();
    addBot([el("p", { text: "大哥現在聯絡不上（網路不穩或服務在休息），等一下再問一次。" })], "dage-think.jpg");
  } finally {
    busy = false;
    $("send").disabled = $("photo").disabled = false;
    $("input").focus({ preventScroll: true });
  }
}

function shrink(file, max = 768) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.round(img.width * k);
      c.height = Math.round(img.height * k);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      resolve(c.toDataURL("image/jpeg", 0.82));
    };
    img.onerror = (e) => { URL.revokeObjectURL(url); reject(e); };
    img.src = url;
  });
}

async function askPhoto(file) {
  if (busy) return;
  let dataUrl;
  try { dataUrl = await shrink(file); } catch { addBot([el("p", { text: "這張照片讀不出來，換一張試試。" })]); return; }
  busy = true;
  $("send").disabled = $("photo").disabled = true;
  addUser(el("img", { class: "photo", src: dataUrl, alt: "你拍的照片" }));
  const done = typing("大哥看一下照片");
  try {
    const r = await fetch("/api/photo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: dataUrl }),
      signal: AbortSignal.timeout(90000),
    });
    const j = await r.json().catch(() => ({}));
    done();
    if (!j.id) { addBot([el("p", { text: j.message || "大哥看不出來，直接打字問我。" })], "dage-think.jpg"); return; }
    const sure = { high: "", medium: "（不太確定）", low: "（只是猜的）" }[j.confidence] ?? "";
    const yes = el("button", { class: "mini", type: "button", text: "對，怎麼丟？" });
    const no = el("button", { class: "mini ghost", type: "button", text: "不是" });
    addBot([el("p", { text: `大哥看起來是「${j.name}」${sure}，對嗎？` }), el("div", { class: "actions" }, [yes, no])]);
    yes.addEventListener("click", () => { yes.disabled = no.disabled = true; ask(`${j.name}要怎麼丟？`); });
    no.addEventListener("click", () => {
      yes.disabled = no.disabled = true;
      addBot([el("p", { text: "那你直接打字跟大哥說是什麼東西，我幫你查。" })], "dage-tip.jpg");
      $("input").focus();
    });
  } catch {
    done();
    addBot([el("p", { text: "拍照辨識暫時不能用，直接打字問大哥也可以。" })], "dage-think.jpg");
  } finally {
    busy = false;
    $("send").disabled = $("photo").disabled = false;
  }
}

async function checkStatus() {
  const box = $("status");
  try {
    const h = await (await fetch("/api/health", { signal: AbortSignal.timeout(60000) })).json();
    if (h.offline) {
      box.className = "status off";
      $("status-text").textContent = "離線模式：還沒設定 AI 金鑰，大哥會直接照 Wiki 原文回答。";
    } else {
      const [first, ...rest] = h.chat_models;
      box.className = "status on";
      $("status-text").textContent = `大哥在線上。回答用 ${first}${rest.length ? `；額度用完自動換 ${rest.join(" → ")}` : ""}。${h.vision_models.length ? "" : "（拍照辨識沒開）"}`;
      if (!h.vision_models.length) $("photo").hidden = true;
    }
  } catch {
    box.className = "status off";
    $("status-text").textContent = "暫時聯絡不上大哥。";
  }
}

function greet() {
  addBot([
    el("p", { text: "我是巷口清潔隊大哥！手上的東西不知道怎麼丟，直接問我，也可以按 📷 拍照。" }),
    el("p", { text: "我只照垃圾分類 Wiki 回答，每一點都會標出處；Wiki 沒寫的，大哥會老實說。" }),
  ]);
}

$("form").addEventListener("submit", (e) => { e.preventDefault(); ask($("input").value); });
for (const b of document.querySelectorAll("#chips button, #more button")) b.addEventListener("click", () => ask(b.textContent));
$("photo").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", (e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) askPhoto(f); });
greet();
checkStatus();
const q = new URLSearchParams(location.search).get("q");
if (q) ask(q);
