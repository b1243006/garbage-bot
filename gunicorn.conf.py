# Render 的 Start Command 填 `gunicorn app:app` 就好，gunicorn 會自動讀這個設定檔。
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = 1      # 只開一個行程：快取和流量限制都放在記憶體裡，大家共用同一份
threads = 8      # 一個人在等 AI 回答時，其他人還是可以問
timeout = 120    # 換模型重試最多要等一段時間，不要太早被砍掉
