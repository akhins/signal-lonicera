from datetime import datetime
from backend.database import SessionLocal
from backend.models import Log

def log_event(level: str, message: str):
    try:
        db = SessionLocal()
        new_log = Log(level=level, message=message, timestamp=datetime.utcnow())
        db.add(new_log)
        db.commit()
        db.close()
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[LOGGER ERROR] Could not save log: {e}")
