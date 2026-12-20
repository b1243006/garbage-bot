// 把大哥的回答變成畫面：條列、粗體、[1] 這種出處編號變成可以點的小圓點。
// 全部用 textContent 組，不用 innerHTML，模型回什麼字都不會變成網頁程式碼。

export function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "text") node.textContent = v;
    else if (k === "class") node.className = v;
    else node.setAttribute(k, v);
  }
  for (const c of [].concat(children)) if (c !== null && c !== undefined && c !== "") node.append(c);
  return node;
}

function inline(node, text, sources) {
  const re = /(\*\*[^*]+\*\*|\[\d+\])/g;
  let last = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > last) node.append(text.slice(last, m.index));
    const t = m[0];
    if (t.startsWith("**")) node.append(el("b", { text: t.slice(2, -2) }));
    else {
      const n = Number(t.slice(1, -1));
      const s = sources.find((x) => x.n === n);
      if (s) node.append(el("sup", {}, [el("a", { href: s.url, target: "_blank", rel: "noopener", title: `${s.title}（${s.org}）`, text: String(n) })]));
    }
    last = m.index + t.length;
  }
  if (last < text.length) node.append(text.slice(last));
}

export function renderReply(text, sources = []) {
  const frag = document.createDocumentFragment();
  let list = null;
  for (const raw of String(text || "").split(/\n+/)) {
    if (!raw.trim()) continue;
    const m = raw.match(/^\s*(?:[-*•‧]|\d+[.、)])\s*(.+)$/);
    const node = el(m ? "li" : "p");
    inline(node, m ? m[1] : raw.trim(), sources);
    if (m) {
      if (!list) { list = el("ul"); frag.append(list); }
      list.append(node);
    } else {
      list = null;
      frag.append(node);
    }
  }
  return frag;
}

export function renderSources(sources = []) {
  if (!sources.length) return null;
  return el("div", { class: "sources" }, [
    el("b", { text: "出處" }),
    el("ol", {}, sources.map((s) => el("li", {}, [
      el("a", { href: s.url, target: "_blank", rel: "noopener", text: s.title }),
      el("span", { class: "org", text: `（${s.org}）` }),
    ]))),
  ]);
}

const ROUTE = { keyword: "程式比對找到", "keyword+前文": "程式比對＋前一題", llm: "請 AI 看目錄挑", none: "沒有翻頁" };

export function renderTrace(r) {
  const pages = r.pages || [];
  const bits = [];
  if (pages.length) bits.push(`翻了 ${pages.length} 頁`);
  bits.push(ROUTE[r.route] || r.route);
  if (r.model) bits.push(r.model.replace("groq:", "Groq ").replace("gemini:", "Gemini "));
  if (r.mode === "offline") bits.push("AI 沒連上，照原文");
  if (r.cached) bits.push("之前有人問過");
  if (typeof r.ms === "number") bits.push(`${(r.ms / 1000).toFixed(1)} 秒`);
  const box = el("details", { class: "trace" }, [el("summary", { text: `大哥翻了這幾頁（${bits.join("・")}）` })]);
  if (pages.length) {
    box.append(el("ul", {}, pages.map((p) => el("li", {}, [
      el("a", { href: p.url, target: "_blank", rel: "noopener", text: p.title }),
      el("span", { class: "org", text: `　${p.path}` }),
    ]))));
  } else {
    box.append(el("p", { text: "這題沒有翻 Wiki（打招呼、跟垃圾無關，或 Wiki 裡找不到）。" }));
  }
  return box;
}
