"""清潔隊大哥聊天機器人（Flask）。

路由：
  GET  /            聊天網頁
  GET  /test        自我測試頁（把 tests/cases.json 的 15 題一題一題問大哥，看答案對不對）
  GET  /api/health  檢查服務醒著沒、用哪些模型（不會露出金鑰）
  POST /chat        問問題（跟助教課一樣的路徑）；/api/chat 也可以
  POST /api/photo   拍照辨識是哪一樣垃圾

本機執行：  python app.py         （沒有設定金鑰也能跑，會用「照 Wiki 原文」的離線模式）
上線（Render）： gunicorn app:app   （設定在 gunicorn.conf.py）
"""
import json
import os
import re
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from flask import Flask, jsonify, render_template, request

import bot as botlib
import llm

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
app.json.ensure_ascii = False

BOT = botlib.Bot()
CASES = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))
LINKS = {
    "game": os.environ.get("GAME_URL", "https://b1243006.github.io/garbage-game/"),
    "wiki": os.environ.get("WIKI_URL", "https://b1243006.github.io/garbage-wiki/"),
    "repo": os.environ.get("REPO_URL", "https://github.com/b1243006/garbage-bot"),
}
ALLOWED = [o.strip() for o in os.environ.get(
    "ALLOWED_ORIGINS", "https://b1243006.github.io,http://localhost:8765,http://127.0.0.1:8765").split(",") if o.strip()]
IMAGE = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


class Limiter:
    """很簡單的流量限制：同一個 IP 一分鐘、一天最多問幾次，避免免費額度被一個人用光。"""

    def __init__(self):
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key, limits):
        now = time.time()
        longest = max(s for _, s in limits)
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > longest:
                q.popleft()
            for count, seconds in limits:
                if sum(1 for t in q if now - t <= seconds) >= count:
                    return False
            q.append(now)
            if len(self.hits) > 5000:
                for k in [k for k, v in self.hits.items() if not v]:
                    del self.hits[k]
            return True


LIMITER = Limiter()
CHAT_LIMITS = [(int(os.environ.get("CHAT_PER_MINUTE", 12)), 60), (int(os.environ.get("CHAT_PER_DAY", 150)), 86400)]
TEST_LIMITS = [(16, 60), (64, 86400)]   # 自我測試頁一次會連問 15 題，另外算
PHOTO_LIMITS = [(4, 60), (40, 86400)]


def client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    return (forwarded.split(",")[0].strip() if forwarded else request.remote_addr) or "?"


@app.after_request
def cors(resp):
    origin = request.headers.get("Origin")
    if origin and (origin in ALLOWED or "*" in ALLOWED):
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Vary"] = "Origin"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Self-Test"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        resp.headers["Access-Control-Max-Age"] = "86400"
    return resp


@app.get("/")
def home():
    return render_template("index.html", links=LINKS, examples=botlib.EXAMPLES, pages=len(BOT.wiki.pages))


@app.get("/test")
def test_page():
    return render_template("test.html", links=LINKS, cases=CASES)


@app.get("/api/health")
def health():
    return jsonify(ok=True, pages=len(BOT.wiki.pages), items=len(BOT.wiki.items),
                   docs=len(BOT.wiki.docs), **llm.status())


@app.route("/chat", methods=["POST", "OPTIONS"])
@app.route("/api/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return "", 204
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", ""))[:300]
    raw = data.get("history") if isinstance(data.get("history"), list) else []
    history = [{"role": "user" if h.get("role") == "user" else "assistant",
                "content": str(h.get("content", ""))[:300]} for h in raw[-6:] if isinstance(h, dict)]
    selftest = request.headers.get("X-Self-Test") == "1"
    bucket, limits = ("test", TEST_LIMITS) if selftest else ("chat", CHAT_LIMITS)
    if not LIMITER.allow((bucket, client_ip()), limits):
        return jsonify(reply="大哥一次回答不了這麼多題啦，休息一分鐘再問喔！", sources=[], pages=[],
                       mode="limited"), 429
    return jsonify(BOT.ask(message, history))


@app.route("/api/photo", methods=["POST", "OPTIONS"])
def photo():
    if request.method == "OPTIONS":
        return "", 204
    data = request.get_json(silent=True) or {}
    image = str(data.get("image", ""))
    if len(image) > 2_000_000:
        return jsonify(id=None, message="照片太大了，換一張小一點的。"), 413
    if not IMAGE.match(image):
        return jsonify(id=None, message="這不是照片喔（只收 JPG、PNG、WebP）。"), 400
    if not LIMITER.allow(("photo", client_ip()), PHOTO_LIMITS):
        return jsonify(id=None, message="拍太快了，大哥看不過來，等一分鐘再拍。"), 429
    return jsonify(BOT.identify(image))


@app.errorhandler(413)
def too_large(_):
    return jsonify(id=None, reply="資料太大了。", message="照片太大了，換一張小一點的。"), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
