import pandas as pd
import pandas_ta as ta

def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or len(df) < 50:
        return df
        
    try:
        # Standard MACD defaults: fast 12, slow 26, signal 9
        macd = ta.macd(df['close'])
        if macd is not None:
            df = pd.concat([df, macd], axis=1)
            # Standardize names dynamically just in case pandas_ta changes standard output format
            # Usually output format is MACD_25_50_9, MACDh_25_50_9, MACDs_25_50_9
            # Let's map dynamically
            for col in macd.columns:
                if col.startswith('MACD_'): df['macd'] = macd[col]
                elif col.startswith('MACDh_'): df['macd_hist'] = macd[col]
                elif col.startswith('MACDs_'): df['macd_signal'] = macd[col]

        # Standard Stochastic defaults: k=14, d=3, smooth_k=3
        stoch = ta.stoch(df['high'], df['low'], df['close'])
        if stoch is not None:
            df = pd.concat([df, stoch], axis=1)
            for col in stoch.columns:
                if col.startswith('STOCHk_'): df['stoch_k'] = stoch[col]
                elif col.startswith('STOCHd_'): df['stoch_d'] = stoch[col]
        
        # EMA 200 and EMA 50 to confirm trend on high timeframes
        df['ema_50'] = ta.ema(df['close'], length=50)
        df['ema_200'] = ta.ema(df['close'], length=200)

        # ATR for dynamic stop loss calculations
        df['atr'] = ta.atr(df['high'], df['low'], df['close'], length=14)

    except Exception as e:
        print(f"Error calculating indicators: {e}")
        
    return df
