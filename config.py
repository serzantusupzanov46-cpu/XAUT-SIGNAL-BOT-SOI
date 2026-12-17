"""
XAUT/USDT Signal Bot - Configuration
Барлық баптауларды осы жерден өзгерт.
"""

# --- Сауда жұбы (OKX-тағы форматы) ---
SYMBOL = "XAUT-USDT"
BTC_SYMBOL = "BTC-USDT"   # корреляция сүзгісі үшін

# --- Таймфреймдер (OKX v5 форматы) ---
TIMEFRAMES = ["5m", "15m", "30m", "1H", "4H"]
TIMEFRAME_WEIGHTS = {       # ұзын таймфреймге көбірек салмақ
    "5m": 1.0,
    "15m": 1.0,
    "30m": 1.5,
    "1H": 2.0,
    "4H": 3.0,
}
CANDLES_LIMIT = 300          # әр таймфреймге қанша шам жүктеу (OKX максимумы)

# --- Индикатор параметрлері ---
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

EMA_FAST = 50
EMA_SLOW = 200

BB_PERIOD = 20
BB_STDDEV = 2.0

STOCH_RSI_PERIOD = 14
STOCH_K_SMOOTH = 3
STOCH_D_SMOOTH = 3

ATR_PERIOD = 14

PIVOT_LOOKBACK = 20          # Support/Resistance үшін соңғы N шам

# --- Сигнал шегі ---
SIGNAL_SCORE_THRESHOLD = 0.55   # -1..1 аралығында; осыдан асса BUY/SELL шығады
BTC_CORR_LOOKBACK = 100          # корреляцияны есептейтін шам саны
BTC_CORR_WARN = 0.6              # алтынға тән емес жоғары корреляция - сенімділікті төмендетеді

# --- Тәуекел менеджменті ---
ACCOUNT_BALANCE_USDT = 1000.0    # өз балансыңызды қойыңыз (позиция өлшемін есептеу үшін)
RISK_PER_TRADE_PCT = 1.0         # сауда басына тәуекел, % (баланстан)
ATR_SL_MULTIPLIER = 1.5          # Stop-Loss = ATR * осы коэффициент
MIN_RISK_REWARD = 2.0            # минималды Take-Profit қатынасы (1:2)

# --- Автоматты сканерлеу ---
AUTO_SCAN_INTERVAL_SEC = 300     # қосымша ашық тұрғанда әр 5 минут сайын тексереді

# --- Баптауларды сақтайтын файл (app ашылғанда UI-дан өзгертуге болады) ---
SETTINGS_FILENAME = "xaut_bot_settings.json"
