# 問清潔隊大哥（garbage-bot）

垃圾不知道怎麼丟？問巷口的清潔隊大哥。大哥**只根據垃圾分類 Wiki 回答**，每一點都標出處；Wiki 沒寫的，就老實說沒寫。也可以拍照問。

- 💬 網址：https://garbage-bot-6fqb.onrender.com/
- 🧪 自我測試頁：https://garbage-bot-6fqb.onrender.com/test
- 🎮 遊戲（裡面的「問大哥」就是連到這裡）：https://b1243006.github.io/garbage-game/

> Render 免費方案沒人用 15 分鐘會睡著，第一次打開要等大約一分鐘。

## 怎麼回答：照助教課的四步，但「挑頁面」先讓程式做

```
問題 ─▶ ① 翻目錄 wiki/index.md
        ② 挑頁面 ── 程式比對（物品名稱、別名、關鍵字）找得到 ─▶ 直接用
                 └─ 找不到有把握的頁面 ─▶ 請 AI 看目錄挑（可能回「跟垃圾無關」或「Wiki 沒有」）
        ③ 讀那幾頁（最多 4 頁）
        ④ AI 只根據那幾頁回答，每一點標 [doc_XX]；程式把出處換成 [1][2] 並附上原始網址
```

為什麼不每一題都請 AI 挑頁面？Groq 免費方案的 `openai/gpt-oss-120b` 一天只有 100 次請求、每分鐘 8,000 token（2026 年 12 月 Groq 文件寫的上限）。助教課的做法每一題要呼叫 AI 兩次；先用程式比對，大部分問題只要呼叫一次，能回答的題數多一倍，也比較快。程式沒把握的問題才請 AI 挑，兩種方法各用在擅長的地方。

### 防止大哥亂講

- **只給 AI 看挑出來的頁面**，系統提示要求「參考資料沒寫的就說沒寫，不要用自己的知識補充」。
- **出處由程式核對**：AI 標的 `[doc_XX]` 一定要出現在交給它的頁面裡，不然刪掉；網址由程式從來源頁查，不讓 AI 自己寫網址。
- **有爭議的兩邊都講**：例如蛋殼算不算廚餘（各縣市不同）、罰鍰上限（修法前 6,000 元、修法後 10 萬元）。
- **跟垃圾無關、想改大哥設定的問題直接拒絕**；想騙大哥說出系統提示的，不用問 AI，程式直接擋。
- **AI 連不上時**（額度用完、服務掛掉），大哥改成「照 Wiki 原文唸」：直接把那幾頁寫的內容列出來，不會整個壞掉。

### 換模型

模型寫在環境變數，格式跟第七週 AIsuite 一樣是「供應商:模型」，用逗號排成一串，前一個額度用完（HTTP 429）或出錯就自動換下一個：

| 環境變數 | 預設 | 用途 |
|---|---|---|
| `GROQ_API_KEY` | （必填） | Groq 金鑰 |
| `GEMINI_API_KEY` | （選填） | Gemini 金鑰：多一個備援，拍照辨識也比較準 |
| `CHAT_MODELS` | `groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b,gemini:gemini-3.5-flash-lite` | 回答用 |
| `VISION_MODELS` | `gemini:gemini-3.5-flash-lite,gemini:gemini-3.8-flash,groq:qwen/qwen3.8-27b` | 拍照辨識用 |

沒有設定金鑰的供應商會自動跳過；一個金鑰都沒有時，大哥用離線模式（照 Wiki 原文）。

## 拍照問

照片在手機上先縮到 768 像素再送出。看圖模型只能從小百科的 63 樣物品裡選一樣（回答 id 和信心），使用者按「對」之後，才用文字問題去查 Wiki 回答。照片只用來辨識，不會存下來。

## Wiki 內容

- `wiki/concepts`、`disputes`、`myths`、`sources`、`index.md`：第十週的 [垃圾分類 LLM Wiki](https://github.com/b1243006/garbage-llm-wiki)（49 頁）。
- `wiki/items.json`：由第九週 [垃圾分類小百科](https://github.com/b1243006/garbage-wiki) 的 63 樣物品轉換（`tools/build_items.py`），每樣物品一頁 Markdown，大哥啟動時當成 `items/<id>.md` 頁面讀；目錄加在 `index.md` 最後面。放在同一個檔案，是為了讓 repo 少 63 個檔案（GitHub 網頁上傳一次最多 100 個）。
- `wiki/sources/doc_19.md`：小百科才有的來源，一起轉過來，出處才對得起來。

小百科更新後：

```bash
python tools/build_items.py ../garbage-wiki
```

## 檔案

```
app.py              Flask：網頁、/chat、/api/chat、/api/photo、/api/health、/test
bot.py              找頁面、組提示、整理出處、離線備援、拍照辨識
llm.py              呼叫 Groq／Gemini（OpenAI 相容 API）、自動換模型
gunicorn.conf.py    上線設定（Render 的 Start Command 只要填 gunicorn app:app）
requirements.txt    flask、gunicorn、requests
wiki/               LLM Wiki（第十週）＋ items.json 物品頁（第九週轉換）
templates/          聊天頁、自我測試頁
static/             畫面（style.css、app.js、render.js、test.js）和大哥的圖
tools/build_items.py
tests/cases.json    15 題自我測試（/test 頁和 pytest 共用）
tests/test_bot.py   離線測試：不用金鑰、不呼叫真的 AI
```

## 本機執行

```bash
pip install -r requirements.txt
python app.py                       # 沒有金鑰：離線模式
GROQ_API_KEY=你的金鑰 python app.py  # 有金鑰（Windows PowerShell：$env:GROQ_API_KEY="你的金鑰"; python app.py）
# 打開 http://127.0.0.1:5000
```

## 測試

```bash
pip install pytest
python -m pytest -q      # 29 個測試：找頁面、出處、換模型、備援、網址、流量限制
```

上線後打開 `/test`，按「開始測試」，會把 `tests/cases.json` 的 15 題真的問一次大哥並自動檢查（基本題、口語、接著問、爭議、數字、Wiki 沒有的、無關的、想騙設定的）。

## 部署到 Render

1. New → Web Service → 連 GitHub、選這個 repo。
2. Build Command：`pip install -r requirements.txt`；Start Command：`gunicorn app:app`。
3. Environment：`GROQ_API_KEY`（必填）、`GEMINI_API_KEY`（選填）。**金鑰只放這裡，不寫進程式。**
4. 選 Free，Deploy。網址如果不是 `garbage-bot.onrender.com`，記得改遊戲的 `js/config.js`。

## 限制

- 各縣市規定不同；Wiki 只整理了部分縣市的公開資料，大哥會提醒以當地公告為準。
- 免費額度有限：同一個 IP 每分鐘最多 12 題、每天 150 題；常見問題的答案會暫存（重新部署或服務睡著後清掉）。
- AI 還是可能講錯，請以出處原文為準。
