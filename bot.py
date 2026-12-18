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
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

def get_price(symbol):
    url = f"https://scanner.tradingview.com/symbol?symbol={symbol}&fields=close"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=10).json()
    return float(r["close"])

print("Bot Started...")
send_telegram("Bot Started... 15 min kazhinju first signal, pinne 15 min il check")

history = []
count = 0
cooldown = 0

while True:
    try:
        dxy = get_price("TVC:DXY")
        gold = get_price("MCX:GOLDPETAL1!")
        history.append((dxy, gold))
        print(f"[{count}] DXY: {dxy} | Gold: {gold}", flush=True)
        count += 1
        if cooldown > 0:
            cooldown -= 1

        # 20 sec x 45 = 15 min
        if len(history) >= 46 and count % 45 == 0 and cooldown == 0:
            old_dxy, old_gold = history[-46]
            dxy_diff = dxy - old_dxy
            gold_diff = gold - old_gold

            # Bot thanne TP/SL decide cheyyunnu - fixed ratio illa
            # Last 15 min il Gold nte range
            last_15 = history[-46:]
            gold_prices = [p[1] for p in last_15]
            gold_range = max(gold_prices) - min(gold_prices)
            gold_range = max(gold_range, 5)

            # DXY strength vechu bot ratio decide cheyyunnu
            dxy_strength = abs(dxy_diff)
            # DXY kooduthal move cheythal confidence kooduthal
            if dxy_strength > 0.15:
                tp_mult = 2.2
                sl_mult = 0.8
                confidence = "HIGH"
            elif dxy_strength > 0.07:
                tp_mult = 1.6
                sl_mult = 1.0
                confidence = "MEDIUM"
            else:
                tp_mult = 1.2
                sl_mult = 1.2
                confidence = "LOW"

            tp_points = round(gold_range * tp_mult, 2)
            sl_points = round(gold_range * sl_mult, 2)

            if dxy < old_dxy and gold > old_gold:
                msg = f"BUY SIGNAL\nEntry: {gold:.2f}\nTP: {gold+tp_points:.2f} (+{tp_points})\nSL: {gold-sl_points:.2f} (-{sl_points})\nConfidence: {confidence}\nReason: 15 min il DXY kuranju ({dxy_diff:.3f}), Gold koodi (+{gold_diff:.2f}) | Range: {gold_range:.2f}"
                send_telegram(msg)
                cooldown = 45
            elif dxy > old_dxy and gold < old_gold:
                msg = f"SELL SIGNAL\nEntry: {gold:.2f}\nTP: {gold-tp_points:.2f} (-{tp_points})\nSL: {gold+sl_points:.2f} (+{sl_points})\nConfidence: {confidence}\nReason: 15 min il DXY koodi (+{dxy_diff:.3f}), Gold kuranju ({gold_diff:.2f}) | Range: {gold_range:.2f}"
                send_telegram(msg)
                cooldown = 45
            else:
                msg = f"NO TRADE\nDXY Diff: {dxy_diff:.3f} | Gold Diff: {gold_diff:.2f}\nReason: 15 min il randum oru direction il alla"
                send_telegram(msg)
    except Exception as e:
        print("Error:", e, flush=True)
    time.sleep(20)
