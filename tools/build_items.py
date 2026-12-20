"""把第九週「垃圾分類小百科」的 63 樣物品，轉成 Wiki 的物品頁，讓大哥也能回答「這一樣東西怎麼丟」。

用法：
    python tools/build_items.py ../garbage-wiki

會產生：
- wiki/items.json      63 個物品頁（每頁一段 Markdown：部件、去處、做法、原文引句、來源），
                       也是拍照辨識用的候選清單（id、名稱、別名）。
                       放在同一個檔案，是為了讓 repo 少 63 個檔案，GitHub 網頁一次就能上傳完；
                       大哥啟動時會把它們當成 wiki/items/<id>.md 這些頁面來讀。
- wiki/index.md        在「物品頁」那一段（兩行標記之間）重寫目錄，其他段落不動

內容全部照抄小百科，不新增任何分類知識。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / "wiki"
START = "<!-- items:start -->"
END = "<!-- items:end -->"
SITE = "https://b1243006.github.io/garbage-wiki/"


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "garbage-wiki").resolve() / "data"
    items = json.loads((src / "items.json").read_text(encoding="utf-8"))
    meta = json.loads((src / "meta.json").read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in json.loads((src / "sources.json").read_text(encoding="utf-8"))}
    bins = {b["id"]: b for b in meta["bins"]}
    cats = {c["id"]: c["name"] for c in meta.get("categories", [])}

    lines = []
    cand = []
    for it in items:
        alias = "、".join(it.get("aliases", []))
        md = ["---", "type: item", f"title: {it['name']}", f"aliases: [{', '.join(it.get('aliases', []))}]",
              f"sources: [{', '.join(sorted({d for p in it['parts'] for d in p.get('docs', [])}))}]", "---",
              f"# {it['name']}", ""]
        if alias:
            md += [f"別名：{alias}", ""]
        md += [f"類別：{cats.get(it['category'], it['category'])}", "", "## 怎麼丟"]
        summary = []
        for p in it["parts"]:
            b = bins[p["bin"]]
            docs = "".join(f"[{d}]" for d in p.get("docs", []))
            md.append(f"- **{p['part']}** → {b['name']}（{b['where']}）：{p['how']}。{docs}")
            for q in p.get("quotes", []):
                md.append(f"  - 原文：「{q}」")
            summary.append(f"{p['part']}{b['name']}" if len(it["parts"]) > 1 else b["name"])
        if it.get("mistake"):
            md += ["", "## 常見錯誤", f"- {it['mistake']}"]
        if it.get("local_note"):
            md += ["", "## 各地不同", f"- {it['local_note']}"]
        if it.get("brother"):
            md += ["", "## 大哥提醒", f"- {it['brother']}"]
        used = sorted({d for p in it["parts"] for d in p.get("docs", [])})
        md += ["", "## 來源"]
        for d in used:
            s = sources.get(d, {})
            link = (s.get("links") or [{}])[0].get("url", "")
            md.append(f"- [{d}] {s.get('title', '')}（{s.get('org', '')}）{link}")
        md += ["", f"小百科頁面：{SITE}item.html?id={it['id']}", ""]
        name_part = f"{it['name']}（{alias}）" if alias else it["name"]
        lines.append(f"- [{name_part}](items/{it['id']}.md)：{'、'.join(summary)}。")
        cand.append({"id": it["id"], "name": it["name"], "aliases": it.get("aliases", []),
                     "url": f"{SITE}item.html?id={it['id']}", "markdown": "\n".join(md)})

    # 小百科有、但第十週 Wiki 沒有來源頁的資料（doc_19），補一頁來源頁，出處才對得起來
    extra = []
    for d, s in sources.items():
        page = WIKI / "sources" / f"{d}.md"
        if page.exists() and "由第九週小百科" not in page.read_text(encoding="utf-8"):
            continue
        links = "\n".join(f"- 網址：{l['url']}" for l in s.get("links", [])[:1])
        sentences = [x.strip() + "。" for x in s.get("summary", "").replace("\n", "").split("。") if x.strip()]
        first = sentences[0] if sentences else ""
        page.write_text("\n".join([
            "---", "type: source", f"title: {s['title']}", f"sources: [{d}]", "---",
            f"# {s['title']}（{d}）", "", f"> {first}", "", "## 重點",
            *[f"- {x}[{d}]" for x in sentences], "", "## 原始資料",
            f"- 單位：{s.get('org', '')}", links, "- 這一頁由第九週小百科的 sources.json 轉換", ""]), encoding="utf-8")
        extra.append(f"- [{s['title']}](sources/{d}.md)：{first}")

    (WIKI / "items.json").write_text(json.dumps(cand, ensure_ascii=False, indent=1), encoding="utf-8")
    index = (WIKI / "index.md").read_text(encoding="utf-8")
    block_lines = [START, "## 物品頁（由第九週垃圾分類小百科轉換）", "", *lines]
    if extra:
        block_lines += ["", "## 補充來源頁（第九週小百科才有）", "", *extra]
    block = "\n".join([*block_lines, END])
    if START in index:
        head, rest = index.split(START, 1)
        index = head + block + rest.split(END, 1)[1]
    else:
        index = index.rstrip() + "\n\n" + block + "\n"
    (WIKI / "index.md").write_text(index, encoding="utf-8")
    old = WIKI / "items"
    if old.is_dir():  # 舊版是一頁一個檔案，現在都放在 items.json
        for f in old.glob("*.md"):
            f.unlink()
        old.rmdir()
    print(f"OK：{len(items)} 個物品頁（wiki/items.json）、目錄已更新")


if __name__ == "__main__":
    main()
