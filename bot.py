import pandas as pd
import numpy as np
import pandas_ta as ta
import requests
import time

# --- AYARLAR (Sənin Pinescript parametrlərin) ---
SYMBOL = "INJUSDT"        # İşlədiyin cütlük
INTERVAL = "30m"         # Skrinşotunda 30 dəqiqə idi
PERIOD = 40              # Regression Period
THRESHOLD = 0.002        # priceFarEnough üçün (0.2%)
SLOPE_THRESHOLD = 0.00005 # Trendin gücü üçün

# Bybit-dən kopyaladığın Webhook URL
BYBIT_WEBHOOK_URL = "https://api2.bybit.com/fmkt/tv/webhook?userId=hdj3FyOV/Jt7shDncnkw3g==&type=trading"

def get_data():
    # Binance API-dən pulsuz qiymət datası çəkirik
    url = f"https://api.binance.com/api/v3/klines?symbol={SYMBOL}&interval={INTERVAL}&limit=100"
    data = requests.get(url).json()
    df = pd.DataFrame(data, columns=['ts', 'o', 'h', 'l', 'c', 'v', 'cts', 'qv', 'nt', 'tbb', 'tbq', 'i'])
    df['close'] = df['c'].astype(float)
    return df

def calculate_strategy(df):
    # 1. Linear Regression Hesablanması (ta.linreg ilə eyni)
    # pandas_ta kitabxanası TradingView ilə 99% eyni nəticəni verir
    df['linreg'] = ta.linreg(df['close'], length=PERIOD)
    
    # 2. Slope (Meyillilik) hesablama
    df['slope'] = df['linreg'].diff()
    
    curr_price = df['close'].iloc[-1]
    curr_linreg = df['linreg'].iloc[-1]
    curr_slope = df['slope'].iloc[-1]
    
    # 3. Şərtlər (Sənin Pinescript-dəki məntiqin)
    price_far_enough = abs(curr_price - curr_linreg) / curr_price > THRESHOLD
    
    buy_signal = (curr_slope > SLOPE_THRESHOLD) and price_far_enough
    sell_signal = (curr_slope < -SLOPE_THRESHOLD) and price_far_enough
    
    return curr_price, curr_linreg, curr_slope, buy_signal, sell_signal

def send_to_bybit(action):
    # Bybit-in istədiyi JSON formatı
    payload = {
        "symbol": SYMBOL,
        "side": "Buy" if action == "buy" else "Sell",
        "qty": "0.001", # Bura öz həcmini yaz və ya Bybit panelindən nizamla
        "price": "market"
    }
    res = requests.post(BYBIT_WEBHOOK_URL, json=payload)
    print(f"Bybit-ə siqnal göndərildi: {res.status_code}")

# --- BOTUN İŞLƏMƏSİ ---
print("Bot işə düşdü... TradingView ilə rəqəmləri yoxla.")

while True:
    try:
        df = get_data()
        price, lr, slope, buy, sell = calculate_strategy(df)
        
        print("-" * 30)
        print(f"Hazırkı Qiymət: {price}")
        print(f"LinReg (TV ilə yoxla): {lr:.2f}")
        print(f"Slope: {slope:.6f}")
        
        if buy:
            print(">>> AL SİQNALI! (Bybit-ə göndərilir)")
            send_to_bybit("buy")
            time.sleep(1800) # 30 dəqiqə gözlə (cooldown)
        elif sell:
            print(">>> SAT SİQNALI! (Bybit-ə göndərilir)")
            send_to_bybit("sell")
            time.sleep(1800)
            
    except Exception as e:
        print(f"Xəta baş verdi: {e}")
    
    time.sleep(60) # Hər dəqiqə yoxla
