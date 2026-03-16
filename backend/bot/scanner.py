import asyncio
from datetime import datetime
from backend.bot.binance_api import BinanceClient
from backend.bot.indicators import calculate_indicators
from backend.bot.telegram_bot import send_telegram_message
from backend.bot.logger import log_event
from backend.database import SessionLocal
from backend.models import Settings, Signal

RECENT_ANALYSIS = []
RECENT_ANALYSIS_LIMIT = 50


class Scanner:
    def __init__(self):
        self.client = BinanceClient()

    async def check_trend(self, symbol):
        df_1h = await self.client.fetch_ohlcv_df(symbol, '1h', limit=300)
        df_4h = await self.client.fetch_ohlcv_df(symbol, '4h', limit=300)
        
        if df_1h is None or df_4h is None: return None
            
        df_1h = calculate_indicators(df_1h)
        df_4h = calculate_indicators(df_4h)
        
        if 'ema_50' not in df_1h.columns or 'ema_200' not in df_1h.columns: return None
        if 'ema_50' not in df_4h.columns or 'ema_200' not in df_4h.columns: return None

        last_1h = df_1h.iloc[-1]
        last_4h = df_4h.iloc[-1]

        bullish_1h = last_1h['close'] > last_1h['ema_200'] and last_1h['ema_50'] > last_1h['ema_200']
        bullish_4h = last_4h['close'] > last_4h['ema_200'] and last_4h['ema_50'] > last_4h['ema_200']
        
        bearish_1h = last_1h['close'] < last_1h['ema_200'] and last_1h['ema_50'] < last_1h['ema_200']
        bearish_4h = last_4h['close'] < last_4h['ema_200'] and last_4h['ema_50'] < last_4h['ema_200']

        if bullish_1h and bullish_4h: return 'LONG'
        if bearish_1h and bearish_4h: return 'SHORT'
        return None

    def check_trigger(self, df, trend):
        if len(df) < 3:
            return False, None, {
                "reason": "not_enough_candles",
                "trend": trend,
            }
        
        prev2 = df.iloc[-3]
        prev = df.iloc[-2]
        curr = df.iloc[-1]
        
        # MACD Crossover must happen recently (last 2 candles)
        macd_up_cross = (prev2['macd'] <= prev2['macd_signal'] and curr['macd'] > curr['macd_signal'])
        macd_down_cross = (prev2['macd'] >= prev2['macd_signal'] and curr['macd'] < curr['macd_signal'])
        
        # Stoch must be leaving oversold/overbought areas AND crossing
        stoch_up_cross = prev['stoch_k'] < 20 and curr['stoch_k'] > curr['stoch_d'] and prev['stoch_k'] <= prev['stoch_d']
        stoch_down_cross = prev['stoch_k'] > 80 and curr['stoch_k'] < curr['stoch_d'] and prev['stoch_k'] >= prev['stoch_d']
        
        atr = curr['atr']
        entry_price = curr['close']

        debug = {
            "trend": trend,
            "macd_up_cross": bool(macd_up_cross),
            "macd_down_cross": bool(macd_down_cross),
            "stoch_up_cross": bool(stoch_up_cross),
            "stoch_down_cross": bool(stoch_down_cross),
            "atr": float(atr) if atr is not None else None,
            "entry_price": float(entry_price),
        }

        if trend == 'LONG' and macd_up_cross and stoch_up_cross:
            stop_loss = entry_price - (atr * 2.0)
            take_profit = entry_price + ((entry_price - stop_loss) * 3) 
            return True, {'entry': entry_price, 'sl': stop_loss, 'tp': take_profit}, debug
            
        if trend == 'SHORT' and macd_down_cross and stoch_down_cross:
            stop_loss = entry_price + (atr * 2.0)
            take_profit = entry_price - ((stop_loss - entry_price) * 3) 
            return True, {'entry': entry_price, 'sl': stop_loss, 'tp': take_profit}, debug
            
        return False, None, debug

    async def scan_markets(self, force: bool = False, cancel_event: asyncio.Event | None = None):
        mode = "MANUAL" if force else "AUTO"
        log_event("INFO", f"Market scan started. Mode={mode}")
        try:
            db = SessionLocal()
            settings = db.query(Settings).first()
            is_active = settings.is_active if settings else True
            db.close()
            if not is_active and not force:
                log_event("INFO", "Bot is inactive. Skipping auto scan.")
                return
            # Canlı sembol listesi requests ile çekiliyor
            symbols = BinanceClient.get_usdt_perpetual_pairs_via_requests()
            if not symbols:
                log_event("WARNING", "No symbols retrieved from Binance.")
                return
            log_event("INFO", f"Found {len(symbols)} USDT.P symbols to scan.")
            batch_size = 5
            signals_found = 0
            for i in range(0, len(symbols), batch_size):
                if cancel_event and cancel_event.is_set():
                    log_event("WARNING", "Market scan cancelled by user request.")
                    return
                batch = symbols[i:i+batch_size]
                tasks = [self.analyze_symbol(sym) for sym in batch]
                results = await asyncio.gather(*tasks)
                for res in results:
                    if res:
                        signals_found += 1
                await asyncio.sleep(1)
            log_event("INFO", f"Market scan finished. Signals found: {signals_found}")
        finally:
            await self.client.close()

    async def analyze_symbol(self, symbol):
        try:
            trend = await self.check_trend(symbol)
            if not trend:
                return False
                
            df_15m = await self.client.fetch_ohlcv_df(symbol, '15m', limit=100)
            if df_15m is None: return False
            
            df_15m = calculate_indicators(df_15m)
            if 'macd' not in df_15m.columns or 'stoch_k' not in df_15m.columns: return False

            triggered, details, debug = self.check_trigger(df_15m, trend)

            # Keep last N analyzed symbols in memory for dashboard
            RECENT_ANALYSIS.append({
                "timestamp": datetime.utcnow().isoformat(),
                "symbol": symbol,
                "trend": debug.get("trend"),
                "triggered": bool(triggered),
                "macd_up_cross": debug.get("macd_up_cross"),
                "macd_down_cross": debug.get("macd_down_cross"),
                "stoch_up_cross": debug.get("stoch_up_cross"),
                "stoch_down_cross": debug.get("stoch_down_cross"),
                "atr": debug.get("atr"),
                "entry_price": debug.get("entry_price"),
            })
            if len(RECENT_ANALYSIS) > RECENT_ANALYSIS_LIMIT:
                del RECENT_ANALYSIS[0:len(RECENT_ANALYSIS) - RECENT_ANALYSIS_LIMIT]

            if triggered:
                log_event(
                    "INFO",
                    f"Trigger matched for {symbol} (trend={trend}) "
                    f"[MACD_up={debug['macd_up_cross']} MACD_down={debug['macd_down_cross']} "
                    f"STOCH_up={debug['stoch_up_cross']} STOCH_down={debug['stoch_down_cross']} ATR={debug['atr']}]"
                )
                self.record_and_notify_signal(symbol, trend, details)
                return True
            else:
                # High-signal debug: only log for symbols that passed trend check
                log_event(
                    "INFO",
                    f"No trigger for {symbol} (trend={trend}) "
                    f"[MACD_up={debug['macd_up_cross']} MACD_down={debug['macd_down_cross']} "
                    f"STOCH_up={debug['stoch_up_cross']} STOCH_down={debug['stoch_down_cross']} ATR={debug['atr']}]"
                )
                
        except Exception as e:
            log_event("ERROR", f"Error analyzing {symbol}: {e}")
            
        return False

    def record_and_notify_signal(self, symbol, trend, details):
        db = SessionLocal()
        new_signal = Signal(
            symbol=symbol,
            direction=trend,
            entry_price=details['entry'],
            stop_loss=details['sl'],
            take_profit=details['tp']
        )
        db.add(new_signal)
        db.commit()
        db.close()
        
        msg = (
            f"🚀 <b>NEW SIGNAL</b> 🚀\n"
            f"<b>Symbol:</b> {symbol}\n"
            f"<b>Direction:</b> {trend}\n"
            f"<b>Entry:</b> {details['entry']:.5f}\n"
            f"<b>Stop Loss:</b> {details['sl']:.5f}\n"
            f"<b>Take Profit:</b> {details['tp']:.5f}\n"
            f"<b>RR:</b> 1:3\n"
        )
        send_telegram_message(msg)
        log_event("INFO", f"Signal mapped for {symbol}: {trend}")
