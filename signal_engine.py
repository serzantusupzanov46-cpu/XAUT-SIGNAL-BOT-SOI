"""
XAUT/USDT үшін көп-таймфреймді сигнал генерациясы.
Бұл модуль сауда ЖАСАМАЙДЫ - тек сигнал (BUY/SELL/HOLD) + сенімділік % +
Stop-Loss/Take-Profit/позиция өлшемін есептеп шығарады.
"""
import config
import data_fetcher
import indicators as ind


def _score_timeframe(candles):
    """Бір таймфрейм үшін -1..+1 аралығындағы сигнал ұпайын қайтарады."""
    closes = candles["closes"]
    highs = candles["highs"]
    lows = candles["lows"]

    if len(closes) < max(config.EMA_SLOW, config.BB_PERIOD, config.RSI_PERIOD) + 5:
        return 0.0, {}

    price = closes[-1]
    rsi_val = ind.rsi_series(closes, config.RSI_PERIOD)[-1]
    _, _, macd_hist = ind.macd(closes, config.MACD_FAST, config.MACD_SLOW, config.MACD_SIGNAL)
    hist_now, hist_prev = macd_hist[-1], macd_hist[-2] if len(macd_hist) > 1 else None
    ema_fast = ind.ema_last(closes, config.EMA_FAST)
    ema_slow = ind.ema_last(closes, config.EMA_SLOW)
    upper, mid, lower = ind.bollinger_bands(closes, config.BB_PERIOD, config.BB_STDDEV)
    bb_upper, bb_lower = upper[-1], lower[-1]
    k, d = ind.stoch_rsi(closes, config.STOCH_RSI_PERIOD, config.STOCH_K_SMOOTH, config.STOCH_D_SMOOTH)
    stoch_k, stoch_d = k[-1], d[-1]

    votes = []  # әрқайсысы -1..+1

    # 1) EMA трендi
    if ema_fast is not None and ema_slow is not None:
        votes.append(1.0 if ema_fast > ema_slow else -1.0)

    # 2) RSI
    if rsi_val is not None:
        if rsi_val < config.RSI_OVERSOLD:
            votes.append(1.0)
        elif rsi_val > config.RSI_OVERBOUGHT:
            votes.append(-1.0)
        else:
            votes.append((50 - rsi_val) / 50 * 0.3)  # әлсіз көмекші дауыс

    # 3) MACD гистограммасы (бағыты + өсу/кему)
    if hist_now is not None:
        vote = 1.0 if hist_now > 0 else -1.0
        if hist_prev is not None:
            if hist_now > hist_prev:
                vote *= 1.0
            else:
                vote *= 0.5
        votes.append(vote)

    # 4) Bollinger Bands (шеттен қайту)
    if bb_upper is not None and bb_lower is not None:
        if price <= bb_lower:
            votes.append(1.0)
        elif price >= bb_upper:
            votes.append(-1.0)
        else:
            votes.append(0.0)

    # 5) Stochastic RSI
    if stoch_k is not None and stoch_d is not None:
        if stoch_k < 20 and stoch_k > stoch_d:
            votes.append(1.0)
        elif stoch_k > 80 and stoch_k < stoch_d:
            votes.append(-1.0)
        else:
            votes.append(0.0)

    score = sum(votes) / len(votes) if votes else 0.0
    details = {
        "price": price, "rsi": rsi_val, "macd_hist": hist_now,
        "ema_fast": ema_fast, "ema_slow": ema_slow,
        "bb_upper": bb_upper, "bb_lower": bb_lower,
        "stoch_k": stoch_k, "stoch_d": stoch_d,
    }
    return score, details


def generate_signal():
    """
    Барлық таймфреймдерді жинап, салмақталған ұпай есептеп,
    BUY/SELL/HOLD сигналын + тәуекел деңгейлерін қайтарады.
    """
    tf_scores = {}
    tf_details = {}
    for tf in config.TIMEFRAMES:
        candles = data_fetcher.fetch_candles(config.SYMBOL, bar=tf, limit=config.CANDLES_LIMIT)
        score, details = _score_timeframe(candles)
        tf_scores[tf] = score
        tf_details[tf] = details

    total_weight = sum(config.TIMEFRAME_WEIGHTS[tf] for tf in config.TIMEFRAMES)
    weighted_score = sum(
        tf_scores[tf] * config.TIMEFRAME_WEIGHTS[tf] for tf in config.TIMEFRAMES
    ) / total_weight

    # BTC корреляция сүзгісі - алтынға тән емес жоғары оң корреляция сенімділікті төмендетеді
    xaut_candles = data_fetcher.fetch_candles(config.SYMBOL, bar="1H", limit=config.BTC_CORR_LOOKBACK)
    btc_candles = data_fetcher.fetch_candles(config.BTC_SYMBOL, bar="1H", limit=config.BTC_CORR_LOOKBACK)
    corr = ind.pearson_correlation(xaut_candles["closes"], btc_candles["closes"])
    confidence_penalty = 0.0
    if abs(corr) > config.BTC_CORR_WARN:
        confidence_penalty = 0.15

    confidence = max(0.0, min(1.0, abs(weighted_score) - confidence_penalty))

    direction = "HOLD"
    if weighted_score >= config.SIGNAL_SCORE_THRESHOLD:
        direction = "BUY"
    elif weighted_score <= -config.SIGNAL_SCORE_THRESHOLD:
        direction = "SELL"

    result = {
        "symbol": config.SYMBOL,
        "direction": direction,
        "weighted_score": round(weighted_score, 3),
        "confidence_pct": round(confidence * 100, 1),
        "btc_correlation": round(corr, 3),
        "timeframe_scores": {tf: round(s, 3) for tf, s in tf_scores.items()},
        "price": tf_details[config.TIMEFRAMES[-1]].get("price"),
    }

    if direction != "HOLD":
        result.update(_risk_management(tf_details, direction))

    return result


def _risk_management(tf_details, direction):
    """ATR негізінде SL/TP және 1%-тәуекелге сай позиция өлшемін есептейді."""
    candles_1h = data_fetcher.fetch_candles(config.SYMBOL, bar="1H", limit=config.CANDLES_LIMIT)
    atr_series = ind.atr(candles_1h["highs"], candles_1h["lows"], candles_1h["closes"], config.ATR_PERIOD)
    atr_val = atr_series[-1]
    price = candles_1h["closes"][-1]
    support, resistance = ind.support_resistance(
        candles_1h["highs"], candles_1h["lows"], config.PIVOT_LOOKBACK
    )

    if atr_val is None:
        return {}

    sl_distance = atr_val * config.ATR_SL_MULTIPLIER
    if direction == "BUY":
        stop_loss = price - sl_distance
        take_profit = price + sl_distance * config.MIN_RISK_REWARD
    else:
        stop_loss = price + sl_distance
        take_profit = price - sl_distance * config.MIN_RISK_REWARD

    risk_amount = config.ACCOUNT_BALANCE_USDT * (config.RISK_PER_TRADE_PCT / 100)
    position_size = risk_amount / sl_distance if sl_distance > 0 else 0

    return {
        "entry": round(price, 3),
        "stop_loss": round(stop_loss, 3),
        "take_profit": round(take_profit, 3),
        "risk_reward": config.MIN_RISK_REWARD,
        "position_size_xaut": round(position_size, 4),
        "risk_amount_usdt": round(risk_amount, 2),
        "support": round(support, 3) if support else None,
        "resistance": round(resistance, 3) if resistance else None,
    }


def format_signal_message(sig):
    if sig["direction"] == "HOLD":
        return (
            f"⚪ {sig['symbol']} — HOLD (нақты сигнал жоқ)\n"
            f"Баға: {sig['price']}\n"
            f"Ұпай: {sig['weighted_score']} | Сенімділік: {sig['confidence_pct']}%\n"
            f"BTC корреляция: {sig['btc_correlation']}"
        )
    emoji = "🟢" if sig["direction"] == "BUY" else "🔴"
    return (
        f"{emoji} <b>{sig['symbol']} — {sig['direction']}</b>\n"
        f"Кіру (Entry): {sig['entry']}\n"
        f"Stop-Loss: {sig['stop_loss']}\n"
        f"Take-Profit: {sig['take_profit']} (R:R 1:{sig['risk_reward']})\n"
        f"Позиция өлшемі: {sig['position_size_xaut']} XAUT (тәуекел ${sig['risk_amount_usdt']})\n"
        f"Сенімділік: {sig['confidence_pct']}% | Ұпай: {sig['weighted_score']}\n"
        f"Қолдау/Кедергі: {sig.get('support')} / {sig.get('resistance')}\n"
        f"BTC корреляция: {sig['btc_correlation']}\n"
        f"Таймфреймдер: {sig['timeframe_scores']}"
    )
