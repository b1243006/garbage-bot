# 給 AI 助手的規則（garbage-bot）

這個 repo 是「問清潔隊大哥」聊天機器人（Flask，部署在 Render）。改程式前請先讀完這份。

## 內容規則

- 大哥只能根據 `wiki/` 回答。不要在提示詞或程式裡加入任何 Wiki 沒有的分類知識（例如「口罩丟一般垃圾」）。
- `wiki/` 的第十週頁面不要手動改；物品頁 `wiki/items.json` 和 `wiki/sources/doc_19.md` 只能由 `tools/build_items.py` 產生。
- `bot.py` 的 `SYNONYMS` 只能放「日常說法 → Wiki 用詞」，幫忙找頁面，不能放答案。
- 出處只能由程式從 `wiki/sources/*.md` 查網址，不讓模型自己寫網址。

## 安全

- 金鑰只從環境變數讀（`GROQ_API_KEY`、`GEMINI_API_KEY`），不能寫進程式、測試、README 或任何檔案，也不要印在 log 裡。
- `/api/health` 只能回報「有沒有設定」，不能回傳金鑰內容。
- 前端一律用 `static/render.js` 畫回答（只用 textContent），不用 innerHTML。
- CORS 只開給 `ALLOWED_ORIGINS`（預設遊戲的 GitHub Pages 網址和本機測試）。

## 改完要跑

```bash
python -m pytest -q          # 要全部通過；不用金鑰
python tools/build_items.py ../garbage-wiki   # 小百科有更新時
```

新增或修改回答流程時，在 `tests/cases.json` 加一題（`/test` 頁和 pytest 共用），並在 `tests/test_bot.py` 用假的 LLM 測流程。

## 額度

Groq 免費方案很緊（`openai/gpt-oss-120b` 每天 100 次請求、每分鐘 8,000 token）。不要加「每題都多呼叫一次 AI」的功能；能用程式做的（比對、核對出處、拒絕無關問題）就用程式。

## 紀錄

遇到問題、改了什麼，寫進 `DEVLOG.md`。
