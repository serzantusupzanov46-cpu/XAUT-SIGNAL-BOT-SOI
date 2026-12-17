"""
OKX ашық (public) REST API арқылы баға деректерін жүктеу.
ccxt қолданылмайды - Android құрастыруда жиі мәселе тудырады.
API кілт қажет емес (public market data).
"""
import requests

OKX_BASE = "https://www.okx.com"


def fetch_candles(inst_id, bar="1H", limit=200):
    """
    inst_id: мыс. "XAUT-USDT"
    bar: "5m","15m","30m","1H","4H" т.б (OKX v5 форматы)
    Қайтарады: dict {opens, highs, lows, closes, volumes, timestamps} ескіден жаңаға қарай реттелген.
    """
    url = f"{OKX_BASE}/api/v5/market/candles"
    params = {"instId": inst_id, "bar": bar, "limit": str(min(limit, 300))}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != "0":
        raise RuntimeError(f"OKX API қатесі: {data.get('msg')}")

    rows = data["data"]  # жаңадан ескіге қарай келеді
    rows = list(reversed(rows))  # ескіден жаңаға аударамыз

    opens, highs, lows, closes, volumes, timestamps = [], [], [], [], [], []
    for r in rows:
        timestamps.append(int(r[0]))
        opens.append(float(r[1]))
        highs.append(float(r[2]))
        lows.append(float(r[3]))
        closes.append(float(r[4]))
        volumes.append(float(r[5]))

    return {
        "timestamps": timestamps,
        "opens": opens,
        "highs": highs,
        "lows": lows,
        "closes": closes,
        "volumes": volumes,
    }


def fetch_last_price(inst_id):
    url = f"{OKX_BASE}/api/v5/market/ticker"
    resp = requests.get(url, params={"instId": inst_id}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != "0" or not data.get("data"):
        raise RuntimeError(f"OKX ticker қатесі: {data.get('msg')}")
    return float(data["data"][0]["last"])
