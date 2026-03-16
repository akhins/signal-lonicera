import ccxt.async_support as ccxt
import pandas as pd
import asyncio

class BinanceClient:
    @staticmethod
    def get_usdt_perpetual_pairs_via_requests():
        import requests
        url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
        try:
            data = requests.get(url, timeout=10).json()
            usdt_perpetual_pairs = []
            for symbol in data["symbols"]:
                if symbol["quoteAsset"] == "USDT" and symbol["contractType"] == "PERPETUAL":
                    usdt_perpetual_pairs.append(symbol["symbol"])
            return usdt_perpetual_pairs
        except Exception as e:
            print(f"[BINANCE REQUESTS ERROR] {e}")
            return []

    def __init__(self):
        import os
        api_key = os.getenv('BINANCE_API_KEY', None)
        api_secret = os.getenv('BINANCE_API_SECRET', None)
        self.exchange = ccxt.binanceusdm({
            'enableRateLimit': True,
            'apiKey': api_key,
            'secret': api_secret,
            # Avoid signed endpoints during public data usage
            'options': {
                'fetchCurrencies': False,
            }
        })

    async def normalize_symbol(self, symbol: str) -> str:
        """
        Accepts Binance id (e.g. BTCUSDT) or unified symbol (e.g. BTC/USDT)
        and returns a symbol format that CCXT can fetch without requiring private endpoints.
        """
        if not symbol:
            return symbol

        # If user already passed a unified symbol, use it as-is.
        if "/" in symbol:
            return symbol

        # Simple fallback conversion for common USDT pairs
        if symbol.endswith("USDT") and len(symbol) > 4:
            base = symbol[:-4]
            return f"{base}/USDT"

        return symbol

    async def get_usd_m_futures_symbols(self):
        try:
            markets = await self.exchange.load_markets()
            symbols = []
            for symbol, market in markets.items():
                if market.get('active', False) and market.get('linear', False) and market.get('quote') == 'USDT':
                    symbols.append(symbol)
            if not symbols:
                print("[BINANCE] No symbols found. Market response:", markets)
            return symbols
        except Exception as e:
            print(f"[BINANCE ERROR] load_markets: {e}")
            return []

    async def fetch_ohlcv_df(self, symbol, timeframe, limit=300):
        try:
            sym = await self.normalize_symbol(symbol)
            ohlcv = await self.exchange.fetch_ohlcv(sym, timeframe, limit=limit)
            if not ohlcv:
                return None
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            return df
        except Exception as e:
            # Fallback to Binance Futures public REST klines (more robust than CCXT in restricted envs)
            try:
                df = await self._fetch_ohlcv_df_via_rest(symbol=symbol, timeframe=timeframe, limit=limit)
                if df is not None and len(df) > 0:
                    return df
            except Exception as _:
                pass

            print(f"Error fetching data for {symbol}: {e}")
            return None

    async def _fetch_ohlcv_df_via_rest(self, *, symbol: str, timeframe: str, limit: int = 300) -> pd.DataFrame | None:
        import requests

        interval_map = {
            "1m": "1m",
            "3m": "3m",
            "5m": "5m",
            "15m": "15m",
            "30m": "30m",
            "1h": "1h",
            "2h": "2h",
            "4h": "4h",
            "6h": "6h",
            "8h": "8h",
            "12h": "12h",
            "1d": "1d",
        }
        interval = interval_map.get(timeframe)
        if not interval:
            raise ValueError(f"Unsupported timeframe for REST fallback: {timeframe}")

        # Convert unified symbol to Binance id if needed
        sym = symbol.replace("/", "").replace(":USDT", "")
        url = "https://fapi.binance.com/fapi/v1/klines"
        params = {"symbol": sym, "interval": interval, "limit": int(limit)}

        def _do():
            r = requests.get(url, params=params, timeout=10)
            r.raise_for_status()
            return r.json()

        data = await asyncio.to_thread(_do)
        if not data:
            return None

        rows = []
        for k in data:
            # [
            #   0 openTime, 1 open, 2 high, 3 low, 4 close, 5 volume,
            #   6 closeTime, 7 quoteAssetVolume, 8 numberOfTrades,
            #   9 takerBuyBaseAssetVolume, 10 takerBuyQuoteAssetVolume, 11 ignore
            # ]
            rows.append([k[0], float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5])])

        df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        return df

    async def close(self):
        await self.exchange.close()
