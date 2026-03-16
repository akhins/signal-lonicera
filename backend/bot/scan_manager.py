import asyncio
from dataclasses import dataclass
from datetime import datetime

from backend.bot.logger import log_event
from backend.bot.scanner import Scanner


@dataclass
class ScanState:
    scanning: bool = False
    last_mode: str | None = None  # "AUTO" | "MANUAL"
    last_started_at: datetime | None = None
    last_finished_at: datetime | None = None
    last_message: str | None = None


class ScanManager:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._task: asyncio.Task | None = None
        self._cancel_event: asyncio.Event | None = None
        self.state = ScanState()

    async def start_scan(self, *, mode: str, force: bool) -> dict:
        async with self._lock:
            if self._task and not self._task.done():
                return {"status": "busy", "message": "A scan is already running."}

            self._cancel_event = asyncio.Event()
            self.state.scanning = True
            self.state.last_mode = mode
            self.state.last_started_at = datetime.utcnow()
            self.state.last_message = "Scan started."

            log_event("INFO", f"ScanManager: starting scan. mode={mode}")
            scanner = Scanner()
            self._task = asyncio.create_task(self._run(scanner, force=force))
            return {"status": "ok", "message": f"{mode} scan started."}

    async def stop_scan(self) -> dict:
        async with self._lock:
            if not self._task or self._task.done():
                return {"status": "ok", "message": "No running scan to stop."}

            if self._cancel_event:
                self._cancel_event.set()

            self._task.cancel()
            log_event("WARNING", "ScanManager: stop requested by user.")
            return {"status": "ok", "message": "Stop requested. Cancelling scan..."}

    async def _run(self, scanner: Scanner, *, force: bool):
        try:
            await scanner.scan_markets(force=force, cancel_event=self._cancel_event)
            self.state.last_message = "Scan completed."
        except asyncio.CancelledError:
            self.state.last_message = "Scan cancelled."
            log_event("WARNING", "ScanManager: scan cancelled.")
            raise
        except Exception as e:
            self.state.last_message = f"Scan error: {e}"
            log_event("ERROR", f"ScanManager: scan crashed: {e}")
        finally:
            self.state.scanning = False
            self.state.last_finished_at = datetime.utcnow()

