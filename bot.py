import requests, time, os
from flask import Flask
from threading import Thread

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot Running - No Error"
Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))).start()

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=10)
    except Exception as e:
        print("Telegram Error:", e, flush=True)

def get_price_tv(symbol):
    url = f"https://scanner.tradingview.com/symbol?symbol={symbol}&fields=close"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=10).json()
    return float(r["close"])

def get_price_yahoo(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=10).json()
    return float(r["chart"]["result"][0]["meta"]["regularMarketPrice"])

def get_dxy():
    # 1st try TradingView, fail aayal Yahoo
    try:
        return get_price_tv("TVC:DXY")
    except:
        print("TV DXY fail, Yahoo try...", flush=True)
        return get_price_yahoo("DX-Y.NYB")

def get_gold():
    # 1st try TradingView MCX, fail aayal Yahoo Gold
    try:
        return get_price_tv("MCX:GOLDPETAL")
    except:
        print("TV Gold fail, Yahoo try...", flush=True)
        # Yahoo il Gold Petal illa, COMEX Gold edukku - trend same aanu
        return get_price_yahoo("GC=F")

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

        # 15 min aayal mathram decision
        if count % 15 == 0 and count >= 15 and cooldown == 0:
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
        print("Error, next minute try cheyyum:", e, flush=True)
    time.sleep(60)
