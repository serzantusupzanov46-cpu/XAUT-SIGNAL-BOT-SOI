"""
Таза Python-мен жазылған техникалық индикаторлар.
numpy/pandas әдейі қолданылмады - себебі Android-қа (buildozer/python-for-android)
құрастырғанда ccxt, pandas, ta сияқты кітапханалар жиі құрастыру қатесін береді.
Осы модуль тек стандартты тізімдермен (list) жұмыс істейді.
"""
import math


def ema_series(values, period):
    """Толық EMA қатары. values: float тізімі (ескіден жаңаға қарай)."""
    if len(values) < period:
        return [None] * len(values)
    k = 2 / (period + 1)
    result = [None] * (period - 1)
    sma = sum(values[:period]) / period
    result.append(sma)
    prev = sma
    for price in values[period:]:
        prev = price * k + prev * (1 - k)
        result.append(prev)
    return result


def ema_last(values, period):
    series = ema_series(values, period)
    return series[-1] if series else None


def rsi_series(values, period=14):
    if len(values) <= period:
        return [None] * len(values)
    gains, losses = [], []
    for i in range(1, len(values)):
        change = values[i] - values[i - 1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))

    result = [None] * period
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    rs = avg_gain / avg_loss if avg_loss != 0 else float("inf")
    result.append(100 - (100 / (1 + rs)))

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        rs = avg_gain / avg_loss if avg_loss != 0 else float("inf")
        result.append(100 - (100 / (1 + rs)))
    return result


def macd(values, fast=12, slow=26, signal=9):
    ema_fast = ema_series(values, fast)
    ema_slow = ema_series(values, slow)
    macd_line = []
    for f, s in zip(ema_fast, ema_slow):
        if f is None or s is None:
            macd_line.append(None)
        else:
            macd_line.append(f - s)
    clean = [v for v in macd_line if v is not None]
    if len(clean) < signal:
        return macd_line, [None] * len(macd_line), [None] * len(macd_line)
    signal_series = ema_series(clean, signal)
    offset = len(macd_line) - len(clean)
    signal_full = [None] * offset + signal_series
    hist = []
    for m, s in zip(macd_line, signal_full):
        if m is None or s is None:
            hist.append(None)
        else:
            hist.append(m - s)
    return macd_line, signal_full, hist


def bollinger_bands(values, period=20, stddev=2.0):
    upper, mid, lower = [None] * len(values), [None] * len(values), [None] * len(values)
    for i in range(period - 1, len(values)):
        window = values[i - period + 1:i + 1]
        mean = sum(window) / period
        variance = sum((x - mean) ** 2 for x in window) / period
        sd = math.sqrt(variance)
        mid[i] = mean
        upper[i] = mean + stddev * sd
        lower[i] = mean - stddev * sd
    return upper, mid, lower


def stoch_rsi(values, period=14, smooth_k=3, smooth_d=3):
    rsi_vals = rsi_series(values, period)
    clean_idx = [i for i, v in enumerate(rsi_vals) if v is not None]
    stoch = [None] * len(values)
    for i in clean_idx:
        window_idx = [j for j in clean_idx if i - period < j <= i]
        if len(window_idx) < period:
            continue
        window_vals = [rsi_vals[j] for j in window_idx]
        lo, hi = min(window_vals), max(window_vals)
        if hi - lo == 0:
            stoch[i] = 0.0
        else:
            stoch[i] = (rsi_vals[i] - lo) / (hi - lo) * 100

    def _smooth(series, n):
        out = [None] * len(series)
        for i in range(len(series)):
            window = [v for v in series[max(0, i - n + 1):i + 1] if v is not None]
            if len(window) == n:
                out[i] = sum(window) / n
        return out

    k = _smooth(stoch, smooth_k)
    d = _smooth(k, smooth_d)
    return k, d


def atr(highs, lows, closes, period=14):
    trs = [highs[0] - lows[0]]
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    result = [None] * (period - 1)
    prev_atr = sum(trs[:period]) / period
    result.append(prev_atr)
    for tr in trs[period:]:
        prev_atr = (prev_atr * (period - 1) + tr) / period
        result.append(prev_atr)
    return result


def support_resistance(highs, lows, lookback=20):
    """Соңғы lookback шамнан қарапайым swing high/low негізінде S/R деңгейлері."""
    recent_highs = highs[-lookback:]
    recent_lows = lows[-lookback:]
    resistance = max(recent_highs) if recent_highs else None
    support = min(recent_lows) if recent_lows else None
    return support, resistance


def pearson_correlation(series_a, series_b):
    """Екі баға қатарының табыстар (returns) бойынша корреляциясы."""
    n = min(len(series_a), len(series_b))
    if n < 3:
        return 0.0
    a = series_a[-n:]
    b = series_b[-n:]
    ret_a = [(a[i] - a[i - 1]) / a[i - 1] for i in range(1, n) if a[i - 1] != 0]
    ret_b = [(b[i] - b[i - 1]) / b[i - 1] for i in range(1, n) if b[i - 1] != 0]
    m = min(len(ret_a), len(ret_b))
    if m < 3:
        return 0.0
    ret_a, ret_b = ret_a[-m:], ret_b[-m:]
    mean_a = sum(ret_a) / m
    mean_b = sum(ret_b) / m
    cov = sum((ret_a[i] - mean_a) * (ret_b[i] - mean_b) for i in range(m))
    var_a = sum((x - mean_a) ** 2 for x in ret_a)
    var_b = sum((x - mean_b) ** 2 for x in ret_b)
    denom = math.sqrt(var_a * var_b)
    return cov / denom if denom != 0 else 0.0
