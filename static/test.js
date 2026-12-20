// 自我測試：把 tests/cases.json 的題目一題一題送到 /chat，檢查回答。
const cases = JSON.parse(document.getElementById("cases").textContent);
const $ = (id) => document.getElementById(id);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ROUTE = { keyword: "程式比對", "keyword+前文": "程式比對＋前文", llm: "AI 看目錄挑", none: "不用翻" };

function check(c, r) {
  const reply = r.reply || "";
  const ids = (r.sources || []).map((s) => s.id);
  const problems = [];
  for (const w of c.all || []) if (!reply.includes(w)) problems.push(`沒提到「${w}」`);
  if (c.any && !c.any.some((w) => reply.includes(w))) problems.push(`沒提到${c.any.map((w) => `「${w}」`).join("或")}`);
  if (c.sources && !c.sources.some((s) => ids.includes(s))) problems.push(`出處裡沒有 ${c.sources.join("、")}`);
  if (c.no_sources && ids.length) problems.push("不該附出處");
  return problems;
}

async function run() {
  $("run").disabled = true;
  const health = await (await fetch("/api/health")).json().catch(() => ({}));
  const gap = health.offline ? 300 : 4000;
  const started = Date.now();
  let pass = 0;
  const models = {};
  for (const [i, c] of cases.entries()) {
    const row = document.querySelector(`tr[data-i="${i}"]`);
    row.classList.add("running");
    row.querySelector(".res").textContent = "問大哥中…";
    let r = {};
    let problems;
    try {
      const resp = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Self-Test": "1" },
        body: JSON.stringify({ message: c.q, history: c.history || [] }),
      });
      r = await resp.json();
      problems = resp.ok ? check(c, r) : [`HTTP ${resp.status}`];
    } catch (e) {
      problems = [`連不上（${e.message}）`];
    }
    const ok = problems.length === 0;
    if (ok) pass += 1;
    if (r.model) models[r.model] = (models[r.model] || 0) + 1;
    const res = row.querySelector(".res");
    res.className = `res ${ok ? "ok" : "bad"}`;
    res.textContent = ok ? "✅ 通過" : "❌ 沒過";
    for (const p of problems) res.append(Object.assign(document.createElement("span"), { className: "prob", textContent: p }));
    row.querySelector(".route").textContent = ROUTE[r.route] || r.route || "";
    const pretty = (m) => (m || "").replace("groq:", "Groq ").replace("gemini:", "Gemini ").replace("openai/", "");
    row.querySelector(".model").textContent = r.mode === "offline" ? "（離線，照原文）" : (pretty(r.model) || (r.mode === "canned" ? "（不用 AI）" : ""));
    row.querySelector(".ms").textContent = typeof r.ms === "number" ? (r.ms / 1000).toFixed(1) : "";
    const src = (r.sources || []).map((s) => `[${s.n}] ${s.id} ${s.title}`).join("\n");
    const full = (r.reply || "") + (src ? `\n—\n${src}` : "");
    const flat = (r.reply || "").replace(/\s+/g, " ").trim();
    const cell = row.querySelector(".reply");
    cell.textContent = "";
    const box = document.createElement("details");
    const sum = document.createElement("summary");
    sum.textContent = flat.length > 46 ? `${flat.slice(0, 46)}…` : flat;
    const body = document.createElement("div");
    body.textContent = full;
    box.append(sum, body);
    cell.append(box);
    row.classList.remove("running");
    $("summary").textContent = `通過 ${pass} / ${i + 1}`;
    if (i < cases.length - 1) await sleep(r.mode === "canned" || r.cached ? 300 : gap);
  }
  const secs = Math.round((Date.now() - started) / 1000);
  $("summary").textContent = `通過 ${pass} / ${cases.length}`;
  $("summary").className = `summary ${pass === cases.length ? "pass" : "fail"}`;
  const used = Object.entries(models).map(([m, n]) => `${m} × ${n}`).join("、") || "沒有用到 AI";
  $("meta").textContent = `測試時間：${new Date().toLocaleString("zh-TW")}・總共 ${secs} 秒・用到的模型：${used}`;
  $("run").disabled = false;
  $("run").textContent = "再測一次";
}

$("run").addEventListener("click", run);
if (new URLSearchParams(location.search).has("auto")) run();
