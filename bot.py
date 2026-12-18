import requests, time, os
from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot Running"

Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))).start()

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=10)
    except Exception as e:
        print("Telegram Error:", e, flush=True)

def get_yahoo_price(symbol):
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{symbol}"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=15)
    data = r.json()
    return float(data["chart"]["result"][0]["meta"]["regularMarketPrice"])

def get_stooq_price(symbol):
    url = f"https://stooq.com/q/l/?s={symbol}&f=sd2t2ohlcv&h&e=csv"
    r = requests.get(url, timeout=15)
    lines = r.text.strip().split("\n")
    return float(lines[1].split(",")[6])

def get_dxy():
    try:
        return get_yahoo_price("DX-Y.NYB")
    except Exception as e:
        print("Yahoo DXY fail, Stooq try:", e, flush=True)
        return get_stooq_price("dx.f")

def get_gold():
    try:
        return get_yahoo_price("GC=F")
    except Exception as e:
        print("Yahoo Gold fail, Stooq try:", e, flush=True)
        return get_stooq_price("gc.f")

print("Bot Started...", flush=True)
send_telegram("Bot Started... 15 min kazhinju first signal")

history = []
count = 0
cooldown = 0

while True:
    try:
        dxy = get_dxy()
        gold = get_gold()
        history.append((dxy, gold))
        count += 1
        print(f"[{count}] DXY: {dxy} | Gold: {gold}", flush=True)

        if cooldown > 0:
            cooldown -= 1

        if count >= 15 and count % 15 == 0 and cooldown == 0:
            old_dxy, old_gold = history[-15]
            dxy_diff = dxy - old_dxy
            gold_diff = gold - old_gold

            last_15 = history[-15:]
            prices = [p[1] for p in last_15]
            gold_range = max(max(prices) - min(prices), 5)

            s = abs(dxy_diff)
            if s > 0.15:
                tp_m, sl_m, conf = 2.2, 0.8, "HIGH"
            elif s > 0.07:
                tp_m, sl_m, conf = 1.6, 1.0, "MEDIUM"
            else:
                tp_m, sl_m, conf = 1.2, 1.2, "LOW"

            tp = round(gold_range * tp_m, 2)
            sl = round(gold_range * sl_m, 2)

            if dxy < old_dxy and gold > old_gold:
                send_telegram(f"BUY SIGNAL\nEntry: {gold:.2f}\nTP: {gold+tp:.2f} (+{tp})\nSL: {gold-sl:.2f} (-{sl})\nConfidence: {conf}\nReason: DXY kuranju ({dxy_diff:.3f}), Gold koodi (+{gold_diff:.2f})")
                cooldown = 15
            elif dxy > old_dxy and gold < old_gold:
                send_telegram(f"SELL SIGNAL\nEntry: {gold:.2f}\nTP: {gold-tp:.2f} (-{tp})\nSL: {gold+sl:.2f} (+{sl})\nConfidence: {conf}\nReason: DXY koodi (+{dxy_diff:.3f}), Gold kuranju ({gold_diff:.2f})")
                cooldown = 15
            else:
                send_telegram(f"NO TRADE\nDXY Diff: {dxy_diff:.3f} | Gold Diff: {gold_diff:.2f}")
    except Exception as e:
        print("Error, next minute try:", e, flush=True)
    time.sleep(60)
