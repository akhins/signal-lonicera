import asyncio
import os
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database import engine, Base, get_db
from backend.models import Settings, Signal, Log
from backend.bot.logger import log_event
from backend.bot.scan_manager import ScanManager
from backend.bot.scanner import RECENT_ANALYSIS

from dotenv import load_dotenv

# Initialize DB structure
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Crypto Signal Bot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SettingsUpdate(BaseModel):
    telegram_token: str
    telegram_chat_id: str
    is_active: bool

scan_manager = ScanManager()

async def run_scanner_periodically():
    while True:
        try:
            # Auto scan: respects Settings.is_active; manager prevents overlap
            await scan_manager.start_scan(mode="AUTO", force=False)
        except Exception as e:
            log_event("ERROR", f"Auto scan loop error: {e}")
        await asyncio.sleep(300)

@app.on_event("startup")
async def startup_event():
    load_dotenv()
    # Ensure default settings row exists in DB
    db = next(get_db())
    settings = db.query(Settings).first()
    if not settings:
        new_settings = Settings()
        db.add(new_settings)
        db.commit()
    log_event("INFO", "Bot backend started.")
    # Add scanner loop to asyncio background tasks
    asyncio.create_task(run_scanner_periodically())

@app.get("/api/settings")
def get_settings(db: Session = Depends(get_db)):
    settings = db.query(Settings).first()
    return settings

@app.post("/api/settings")
def save_settings(data: SettingsUpdate, db: Session = Depends(get_db)):
    settings = db.query(Settings).first()
    if not settings:
        settings = Settings()
        db.add(settings)
    settings.telegram_token = data.telegram_token
    settings.telegram_chat_id = data.telegram_chat_id
    settings.is_active = data.is_active
    db.commit()
    return {"status": "ok", "message": "Settings updated"}

@app.get("/api/signals")
def get_signals(db: Session = Depends(get_db), limit: int = 50):
    signals = db.query(Signal).order_by(Signal.timestamp.desc()).limit(limit).all()
    return signals

@app.post("/api/signals/clear")
def clear_signals(db: Session = Depends(get_db)):
    try:
        db.query(Signal).delete()
        db.commit()
        log_event("INFO", "All signals cleared by user.")
        return {"status": "ok", "message": "All signals cleared"}
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}

@app.post("/api/scan")
async def force_scan(force: bool = True):
    # Manual scan (default force=True): runs even if Settings.is_active is false.
    return await scan_manager.start_scan(mode="MANUAL", force=force)

@app.post("/api/scan/stop")
async def stop_scan():
    return await scan_manager.stop_scan()

@app.get("/api/logs")
def get_logs(db: Session = Depends(get_db), limit: int = 50):
    logs = db.query(Log).order_by(Log.timestamp.desc()).limit(limit).all()
    return logs

@app.get("/api/status")
def get_status(db: Session = Depends(get_db)):
    settings = db.query(Settings).first()
    signals_count = db.query(Signal).count()
    active_count = db.query(Signal).filter(Signal.is_active == True).count()
    return {
        "is_active": settings.is_active if settings else False,
        "total_signals": signals_count,
        "active_signals": active_count,
        "scanning": scan_manager.state.scanning,
        "last_scan_mode": scan_manager.state.last_mode,
        "last_scan_started_at": scan_manager.state.last_started_at,
        "last_scan_finished_at": scan_manager.state.last_finished_at,
        "last_scan_message": scan_manager.state.last_message,
    }


@app.get("/api/scan/last")
def get_last_scan_analysis():
    # Return recent analysis in reverse chronological order
    return list(reversed(RECENT_ANALYSIS))

@app.get("/api/chart/{symbol}")
async def get_chart_data(symbol: str):
    from backend.bot.binance_api import BinanceClient
    client = BinanceClient()
    df = await client.fetch_ohlcv_df(symbol, '15m', limit=100)
    await client.close()
    if df is None:
        return []
    
    data = []
    for _, row in df.iterrows():
        data.append({
            "time": int(row['timestamp'].timestamp()),
            "open": row['open'],
            "high": row['high'],
            "low": row['low'],
            "close": row['close']
        })
    return data

# Serve static frontend folder using React/Vanilla structure
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
