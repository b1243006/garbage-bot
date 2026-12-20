"""呼叫 LLM 的地方。

Groq 和 Gemini 都提供「OpenAI 相容」的 API，所以兩家用同一段程式呼叫，只差網址和金鑰。
模型用「供應商:模型名稱」來寫（跟第七週 AIsuite 的寫法一樣），排成一串：
第一個模型額度用完（429）或出錯，就自動換下一個。

金鑰只從環境變數讀（在 Render 的 Environment 設定），不寫進程式。
"""
import os
import re
import time

import requests

PROVIDERS = {
    "groq": {"base": os.environ.get("GROQ_BASE_URL", "https://api.groq.com/openai/v1"), "key": "GROQ_API_KEY"},
    "gemini": {"base": os.environ.get("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai"),
               "key": "GEMINI_API_KEY"},
}

DEFAULT_CHAT = "groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b,gemini:gemini-3.5-flash-lite"
DEFAULT_VISION = "gemini:gemini-3.5-flash-lite,gemini:gemini-3.8-flash,groq:qwen/qwen3.8-27b"


class LLMError(Exception):
    pass


def _parse_chain(text):
    chain = []
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        provider, _, model = part.partition(":")
        if provider in PROVIDERS and model:
            chain.append((provider, model))
    return chain


def offline():
    """LLM_MODE=off 時強制離線（測試用）；沒有任何金鑰時也是離線。"""
    if os.environ.get("LLM_MODE", "").lower() == "off":
        return True
    return not any(os.environ.get(p["key"]) for p in PROVIDERS.values())


def chain(kind="chat"):
    """依序列出可以用的模型（只留有設定金鑰的供應商）。"""
    if os.environ.get("LLM_MODE", "").lower() == "off":
        return []
    if kind == "vision":
        text = os.environ.get("VISION_MODELS", DEFAULT_VISION)
    else:
        text = os.environ.get("CHAT_MODELS", DEFAULT_CHAT)
    return [(p, m) for p, m in _parse_chain(text) if os.environ.get(PROVIDERS[p]["key"])]


def _extra_params(provider, model, kind):
    """不同模型的推理設定：只要短短的答案，不需要想很久。"""
    if "gpt-oss" in model:
        return {"reasoning_effort": "low", "include_reasoning": False}
    if "qwen3" in model:
        return {"reasoning_effort": "none"}
    if provider == "gemini" and model.startswith("gemini-3"):
        return {"reasoning_effort": "low"}
    return {}


_THINK = re.compile(r"<think>.*?</think>", re.S)


def complete(messages, kind="chat", max_tokens=700, temperature=0.3, timeout=25, budget=55):
    """照順序試每個模型，回傳 (文字, "供應商:模型")。全部失敗就丟 LLMError。"""
    models = chain(kind)
    if not models:
        raise LLMError("沒有可以用的模型（沒有設定金鑰）")
    errors = []
    start = time.time()
    for provider, model in models:
        left = budget - (time.time() - start)
        if left < 5:
            break
        conf = PROVIDERS[provider]
        body = {"model": model, "messages": messages, "temperature": temperature}
        # Groq 用 max_completion_tokens；Gemini 的相容 API 用 max_tokens
        body["max_tokens" if provider == "gemini" else "max_completion_tokens"] = max_tokens
        body.update(_extra_params(provider, model, kind))
        try:
            r = requests.post(
                f"{conf['base']}/chat/completions",
                headers={"Authorization": f"Bearer {os.environ[conf['key']]}"},
                json=body,
                timeout=min(timeout, left),
            )
        except requests.RequestException as e:
            errors.append(f"{provider}:{model} 連線失敗（{type(e).__name__}）")
            continue
        if r.status_code != 200:
            # 429 = 額度用完；400 可能是這個模型不支援某個參數；都換下一個。印在 Render 的 Logs 方便查原因
            errors.append(f"{provider}:{model} HTTP {r.status_code}")
            print(f"[llm] {provider}:{model} HTTP {r.status_code} {r.text[:300]!r}", flush=True)
            continue
        try:
            msg = r.json()["choices"][0]["message"]
            text = msg.get("content") or ""
        except (ValueError, KeyError, IndexError, TypeError):
            errors.append(f"{provider}:{model} 回傳格式看不懂")
            continue
        text = _THINK.sub("", text).strip()
        if not text:
            errors.append(f"{provider}:{model} 回傳空白")
            continue
        return text, f"{provider}:{model}"
    raise LLMError("；".join(errors) or "沒有時間再試了")


def status():
    """給 /api/health 看的設定狀態（不會露出金鑰）。"""
    return {
        "offline": offline(),
        "providers": {name: bool(os.environ.get(p["key"])) for name, p in PROVIDERS.items()},
        "chat_models": [f"{p}:{m}" for p, m in chain("chat")],
        "vision_models": [f"{p}:{m}" for p, m in chain("vision")],
    }
