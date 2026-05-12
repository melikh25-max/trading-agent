import os
import ccxt
import pandas as pd
import requests
import schedule
import time
from telegram import Bot

# === AYARLAR ===
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
BINANCE_API_KEY = os.environ.get("BINANCE_API_KEY")
BINANCE_SECRET = os.environ.get("BINANCE_SECRET")

# === BINANCE ===
exchange = ccxt.binance({
    'apiKey': BINANCE_API_KEY,
    'secret': BINANCE_SECRET,
    'enableRateLimit': True,
    'options': {'defaultType': 'future'}
})

def send_telegram(msg):
    bot = Bot(token=TELEGRAM_TOKEN)
    bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=msg)

def get_data(symbol, timeframe='1h', limit=100):
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=['time','open','high','low','close','volume'])
    return df

def find_support_resistance(df, window=10):
    highs = df['high'].rolling(window).max()
    lows = df['low'].rolling(window).min()
    resistance = highs.iloc[-1]
    support = lows.iloc[-1]
    return support, resistance

def analyze(symbol):
    df = get_data(symbol)
    support, resistance = find_support_resistance(df)
    price = df['close'].iloc[-1]
    
    signal = None
    sl = tp = entry = None

    # Destekten alım
    if abs(price - support) / support < 0.005:
        signal = "LONG"
        entry = price
        sl = round(support * 0.99, 4)
        tp = round(price + (price - sl), 4)

    # Dirençten satım
    elif abs(price - resistance) / resistance < 0.005:
        signal = "SHORT"
        entry = price
        sl = round(resistance * 1.01, 4)
        tp = round(price - (sl - price), 4)

    if signal:
        msg = f"""
🎯 {symbol} — {signal}
💰 Giriş: {entry}
🛑 SL: {sl}
✅ TP: {tp}
📊 Destek: {support} | Direnc: {resistance}
"""
        send_telegram(msg)

def run():
    symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT']
    for s in symbols:
        try:
            analyze(s)
        except Exception as e:
            print(f"Xeta {s}: {e}")

schedule.every(30).minutes.do(run)

if __name__ == "__main__":
    print("Agent başladı...")
    run()
    while True:
        schedule.run_pending()
        time.sleep(1)
