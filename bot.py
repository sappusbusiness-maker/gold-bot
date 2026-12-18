import requests, time, os
from flask import Flask
from threading import Thread
from tradingview_ta import TA_Handler, Interval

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

def get_price(symbol, exchange):
    # TradingView 1 Min data
    h = TA_Handler(symbol=symbol, exchange=exchange, screener="america", interval=Interval.INTERVAL_1_MINUTE)
    return float(h.get_analysis().indicators["close"])

print("Bot Started...")
send_telegram("Bot Started... 15 min kazhinju first signal, pinne 15 min il check")

history = []
cooldown = 0

while True:
    try:
        dxy = get_price("DXY", "TVC")
        gold = get_price("GOLDPETAL1!", "MCX")
        history.append((dxy, gold))
        print(f"DXY: {dxy} | Gold: {gold} | Count: {len(history)}", flush=True)

        if cooldown > 0:
            cooldown -= 1

        # 1 min x 16 = 15 min decision
        if len(history) >= 16 and len(history) % 15 == 0 and cooldown == 0:
            old_dxy, old_gold = history[-16]
            dxy_diff = dxy - old_dxy
            gold_diff = gold - old_gold

            # Last 15 min Gold Range vechu TP/SL bot judge cheyyunnu
            last_15 = history[-16:]
            gold_prices = [p[1] for p in last_15]
            gold_range = max(gold_prices) - min(gold_prices)
            gold_range = max(gold_range, 5)

            dxy_strength = abs(dxy_diff)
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
                cooldown = 15
            elif dxy > old_dxy and gold < old_gold:
                msg = f"SELL SIGNAL\nEntry: {gold:.2f}\nTP: {gold-tp_points:.2f} (-{tp_points})\nSL: {gold+sl_points:.2f} (+{sl_points})\nConfidence: {confidence}\nReason: 15 min il DXY koodi (+{dxy_diff:.3f}), Gold kuranju ({gold_diff:.2f}) | Range: {gold_range:.2f}"
                send_telegram(msg)
                cooldown = 15
            else:
                msg = f"NO TRADE\nDXY Diff: {dxy_diff:.3f} | Gold Diff: {gold_diff:.2f}\nReason: 15 min il randum oru direction il alla"
                send_telegram(msg)
    except Exception as e:
        print("Error:", e, flush=True)
    time.sleep(60)
