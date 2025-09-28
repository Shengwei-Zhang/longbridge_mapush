# src/notifiers/telegram.py
import requests
from .. import config

def send_telegram_message(message: str) -> bool:
    token = (config.TELEGRAM_BOT_TOKEN or "").strip()
    chat_id = (str(config.TELEGRAM_CHAT_ID or "")).strip()
    if not token or ":" not in token:
        print("配置错误：TELEGRAM_BOT_TOKEN 不是有效的完整 token（缺少冒号）")
        return False
    if not chat_id:
        print("配置错误：TELEGRAM_CHAT_ID 为空")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown", "disable_web_page_preview": True}
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code == 200 and r.json().get("ok"):
            print("消息成功发送到 Telegram！")
            return True
        # 常见报错提示
        if r.status_code == 404:
            print("发送失败：404 Not Found —— 通常是 bot token 错误或为空。")
        elif r.status_code == 401:
            print("发送失败：401 Unauthorized —— token 无效。")
        elif r.status_code == 400 and "chat not found" in r.text.lower():
            print("发送失败：400 chat not found —— chat_id 不正确，或 bot 不在该群/频道。")
        else:
            print(f"发送失败，HTTP {r.status_code}: {r.text}")
        return False
    except Exception as e:
        print(f"发送 Telegram 消息时发生网络错误: {e}")
        return False
