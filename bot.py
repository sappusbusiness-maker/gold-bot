import os, time, requests
from flask import Flask
from threading import Thread
from tradingview_ta import TA_Handler, Interval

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

# --- TradingView il ninnu price edukkan ---
def get_tv_price(symbol, exchange, screener):
    handler = TA_Handler(
        symbol=symbol,
        exchange=exchange,
        screener=screener,
        interval=Interval.INTERVAL_1_MINUTE,
        timeout=None
    )
    analysis = handler.get_analysis()
    return float(analysis.indicators['close'])

# History vech range / change calculate cheyyan
gold_hist = []
dxy_hist = []

def get_data_tv(kind):
    global gold_hist, dxy_hist
    try:
        if kind == "gold":
            price = get_tv_price("GOLDPETAL", "MCX", "india")
            gold_hist.append(price)
            gold_hist = gold_hist[-20:]
            hist = gold_hist
        else:
            price = get_tv_price("DXY", "TVC", "america")
            dxy_hist.append(price)
            dxy_hist = dxy_hist[-20:]
            hist = dxy_hist

        if len(hist) < 16:
            return None

        return {
            "price": float(hist[-1]),
            "prev": float(hist[-16]),
            "range": float(max(hist[-15:]) - min(hist[-15:]))
        }
    except Exception as e:
        print(f"TV Error {kind}:", e)
        return None

send("🤖 *Bot Started...*\nTradingView Mode ON - MCX Gold Petal + DXY - 1 min check")

last_signal_time = 0
last_direction = None
last_entry = 0
last_tp = 0
last_sl = 0
cooldown = 15 * 60

while True:
    try:
        dxy = get_data_tv("dxy")
        gold = get_data_tv("gold")
        if not dxy or not gold:
            time.sleep(60); continue

        dxy_chg = dxy["price"] - dxy["prev"]
        gold_chg = gold["price"] - gold["prev"]
        rng = gold["range"]
        cur_price = gold["price"]
        now = time.time()
        time_since_last = now - last_signal_time

        # TP / SL adichal cooldown theerum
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

        # Range cheruthanel NO TRADE - Gold Petal nu 10 rs
        if rng < 10:
            time.sleep(60); continue

        direction = None
        confidence = "LOW"
        # Gold Petal scale: 1 gram = ~12500, athu kondu change kooduthal aakanam
        if dxy_chg < -0.02 and gold_chg > 5:
            direction = "BUY"
            confidence = "HIGH" if abs(dxy_chg) > 0.05 and gold_chg > 12 else "MEDIUM"
        elif dxy_chg > 0.02 and gold_chg < -5:
            direction = "SELL"
            confidence = "HIGH" if abs(dxy_chg) > 0.05 and abs(gold_chg) > 12 else "MEDIUM"

        if not direction:
            time.sleep(60); continue

        if confidence == "LOW":
            time.sleep(60); continue

        tp_dist = round(rng * 0.7, 2)
        sl_dist = round(rng * 1.2, 2)
        entry = round(cur_price, 2)
        if direction == "BUY":
            tp = round(entry + tp_dist, 2)
            sl = round(entry - sl_dist, 2)
        else:
            tp = round(entry - tp_dist, 2)
            sl = round(entry + sl_dist, 2)

        # Opposite strong vannal EXIT
        if last_direction and direction != last_direction and time_since_last < cooldown:
            if confidence == "HIGH":
                send(f"⚠️ *EXIT {last_direction}!*\nOpposite strong {direction} vannu.\nIppo exit cheythal loss ozhivakkam.\n\nPuthiya Signal: *{direction}*\nEntry: {entry}\nTP: {tp} (+{tp_dist})\nSL: {sl} (-{sl_dist})\nConfidence: {confidence}")
                last_direction = direction
                last_signal_time = now
                last_entry, last_tp, last_sl = entry, tp, sl
                time.sleep(60); continue
            else:
                time.sleep(60); continue

        # Same direction 15 min wait
        if time_since_last < cooldown and last_direction:
            time.sleep(60); continue

        send(f"📊 *{direction} SIGNAL - Gold Petal*\nEntry: {entry}\nTP: {tp} (+{tp_dist})\nSL: {sl} (-{sl_dist})\nRange: {round(rng,2)}\nConfidence: {confidence}\nDXY Chg: {round(dxy_chg,4)} | Gold Chg: {round(gold_chg,2)}")
        last_direction = direction
        last_signal_time = now
        last_entry, last_tp, last_sl = entry, tp, sl

    except Exception as e:
        print("Error:", e)

    time.sleep(60)
