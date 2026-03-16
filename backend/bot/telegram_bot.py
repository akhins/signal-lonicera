import requests
from backend.database import SessionLocal
from backend.models import Settings

def send_telegram_message(message: str):
    db = SessionLocal()
    settings = db.query(Settings).first()
    db.close()
    
    if not settings or not settings.telegram_token or not settings.telegram_chat_id:
        return False
        
    url = f"https://api.telegram.org/bot{settings.telegram_token}/sendMessage"
    payload = {
        "chat_id": settings.telegram_chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Telegram error: {e}")
        return False
