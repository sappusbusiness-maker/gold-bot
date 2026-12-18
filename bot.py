import os, time, requests, yfinance as yf
from flask import Flask
from threading import Thread

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# Render alive aayi irikkan Flask
app = Flask(__name__)
@app.route('/')
def home():
    return "Bot Running"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

Thread(target=run_flask, daemon=True).start()

def send(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print("Send Error:", e)

def get_data(symbol):
    df = yf.download(symbol, period="1d", interval="1m", progress=False, auto_adjust=False)
    if df.empty: return None
    last = df.tail(15)
    # yfinance column fix
    close = df['Close'].iloc[:, 0] if hasattr(df['Close'], 'iloc') and len(df['Close'].shape) > 1 else df['Close']
    high = last['High'].iloc[:, 0] if len(last['High'].shape) > 1 else last['High']
    low = last['Low'].iloc[:, 0] if len(last['Low'].shape) > 1 else last['Low']
    return {
        "price": float(close.iloc[-1]),
        "prev": float(close.iloc[-16]) if len(close) > 16 else float(close.iloc[0]),
        "range": float(high.max() - low.min())
    }

send("🤖 *Bot Started...*\nSmart Mode ON - 1 min check, setup varumbol mathram signal")

last_signal_time = 0
last_direction = None
last_entry = 0
last_tp = 0
last_sl = 0
cooldown = 15 * 60

while True:
    try:
        dxy = get_data("^DXY")
        gold = get_data("GC=F")
        if not dxy or not gold:
            time.sleep(60); continue

        dxy_chg = dxy["price"] - dxy["prev"]
        gold_chg = gold["price"] - gold["prev"]
        rng = gold["range"]
        cur_price = gold["price"]
        now = time.time()
        time_since_last = now - last_signal_time

        # FIX: TP / SL adichal cooldown theerum
        if last_direction:
            tp_hit = False
            sl_hit = False
            if last_direction == "BUY":
                if cur_price >= last_tp: tp_hit = True
                if cur_price <= last_sl: sl_hit = True
            else:
                if cur_price <= last_tp: tp_hit = True
                if cur_price >= last_sl: sl_hit = True

            if tp_hit or sl_hit:
                result = "TP HIT ✅" if tp_hit else "SL HIT ❌"
                send(f"🏁 *Trade Closed - {result}*\nDirection: {last_direction}\nEntry: {last_entry}\nClosed @ {cur_price}\nIppo puthiya setup nokkum...")
                last_direction = None
                last_signal_time = 0
                time.sleep(60); continue

        # 3. Range cheruthanel NO TRADE
        if rng < 8:
            time.sleep(60); continue

        direction = None
        confidence = "LOW"
        if dxy_chg < -0.02 and gold_chg > 2:
            direction = "BUY"
            confidence = "HIGH" if abs(dxy_chg) > 0.05 and gold_chg > 5 else "MEDIUM"
        elif dxy_chg > 0.02 and gold_chg < -2:
            direction = "SELL"
            confidence = "HIGH" if abs(dxy_chg) > 0.05 and abs(gold_chg) > 5 else "MEDIUM"

        if not direction:
            time.sleep(60); continue

        # 2. LOW aanenkil NO TRADE
        if confidence == "LOW":
            time.sleep(60); continue

        # 1. TP cheruthu, SL apadi
        tp_dist = round(rng * 0.7, 2)
        sl_dist = round(rng * 1.2, 2)
        entry = round(cur_price, 2)
        if direction == "BUY":
            tp = round(entry + tp_dist, 2)
            sl = round(entry - sl_dist, 2)
        else:
            tp = round(entry - tp_dist, 2)
            sl = round(entry + sl_dist, 2)

        # 5. Opposite strong vannal EXIT
        if last_direction and direction != last_direction and time_since_last < cooldown:
            if confidence == "HIGH":
                send(f"⚠️ *EXIT {last_direction}!*\nOpposite strong {direction} vannu.\nIppo exit cheythal loss ozhivakkam.\n\nPuthiya Signal: *{direction}*\nEntry: {entry}\nTP: {tp} ({tp_dist})\nSL: {sl} ({sl_dist})\nConfidence: {confidence}")
                last_direction = direction
                last_signal_time = now
                last_entry, last_tp, last_sl = entry, tp, sl
                time.sleep(60); continue
            else:
                time.sleep(60); continue

        # Same direction 15 min wait
        if time_since_last < cooldown and last_direction:
            time.sleep(60); continue

        send(f"📊 *{direction} SIGNAL*\nEntry: {entry}\nTP: {tp} (+{tp_dist})\nSL: {sl} (-{sl_dist})\nRange: {round(rng,2)}\nConfidence: {confidence}\nDXY Chg: {round(dxy_chg,4)} | Gold Chg: {round(gold_chg,2)}")
        last_direction = direction
        last_signal_time = now
        last_entry, last_tp, last_sl = entry, tp, sl

    except Exception as e:
        print("Error:", e)

    time.sleep(60)
