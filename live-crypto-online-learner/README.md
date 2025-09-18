📈 Live Crypto Online Learner

Live, online machine-learning for crypto streams.
This app connects to Binance WebSocket feeds, engineers microstructure features, and updates an online model on every new bar. A Streamlit dashboard shows price vs. predicted next-return, streaming error metrics, and drift alerts in real time.

⚠️ Note on Binance Spot intervals: the smallest kline interval on Spot is 1m. That means the first “closed kline” arrives when the minute ends. (Futures supports smaller klines; alternatively we can aggregate bookTicker to pseudo-10s bars—see Roadmap.)

✨ What you get

Real-time ingestion from Binance (kline + optional bookTicker)

Feature pipeline combining candle stats & order-book microstructure

Online learning engine (incremental updates, no batch retrains)

Concept-drift watcher with automatic model reset on shift

Live dashboard (Streamlit): chart + MAE/RMSE/Hit-rate + sample count

Backtest utilities for offline evaluation

🧠 How it works (high level)

Ingestion subscribes to Binance WebSocket streams (Spot).

Feature engineering builds lagged/rolling features + order-book signals.

Online learner performs prequential updates:

predict → observe actual → update weights.

Drift detection monitors error distribution; if it shifts, we reset.

Dashboard renders live charts & metrics and handles restarts safely.

🏗 Architecture (by module, not a file dump)

ingestion/ – WebSocket client(s) for Binance Spot (kline + bookTicker), with reconnect logic and thread-safe posting into an asyncio queue.

features/ – Featurizer for candle stats (OHLCV, returns, rolling windows) and MicrostructureState for order-book signals (bid/ask, imbalance, spread).

models/ –

online_fast.py → lightweight online regressor (fast, incremental).

drift.py → simple, robust drift detector triggering resets.

slow_deep/ → optional deep baselines (Informer / N-BEATS / TFT).

eval/ – streaming_metrics.py (MAE/RMSE/Hit-rate) + backtest helpers.

app/ – Streamlit dashboard (dashboard.py) orchestrating the background event loop and rendering UI.

config.py – single place to tweak symbol, interval, lookback, buffers.

🧩 Requirements

Python ≥ 3.10 (project tested with 3.12)

A network that allows wss://stream.binance.com (9443/443)

No Binance API key is needed for public WebSocket streams

⚙️ Installation
# 1) Clone
git clone https://github.com/Efeh4n/live-crypto-online-learner.git
cd live-crypto-online-learner

# 2) Create virtualenv
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\activate

# 3) Install
pip install -U pip
pip install -e .


Windows tip: after activating the venv, always use python -m ... so you’re sure you’re using the venv interpreter.

▶️ Running the dashboard
python -m streamlit run src/app/dashboard.py


Open the link (usually http://localhost:8501).
In the left sidebar:

Symbol: e.g. BTCUSDT

Interval: 1m, 3m, 5m, 15m, 30m (Spot klines)

Hit Restart engine if you change settings.

Expect the first closed kline at the end of the first minute. The bookTicker status should update every few seconds if enabled.

🔧 Configuration

Configuration lives in src/config.py. Typical knobs:

SETTINGS = SimpleNamespace(
    symbol="BTCUSDT",
    interval="1m",                 # Spot minimum is 1m
    lookback=50,                   # Bars for rolling features
    dashboard_buffer=500,          # Points kept in the chart
    use_book_ticker=True           # Order-book signals on/off
)


Optional environment override for WebSocket base (in case of firewall issues):

# Default tries :9443 then :443; you can force one:
export BINANCE_WSS_BASE="wss://stream.binance.com/ws"
# Windows PowerShell:
# $env:BINANCE_WSS_BASE="wss://stream.binance.com/ws"

🧪 Tests
pytest -q

🐳 Docker (optional)
docker compose up --build
# or
docker build -t live-crypto-online-learner -f docker/Dockerfile .
docker run -p 8501:8501 live-crypto-online-learner

🛠 Troubleshooting

No data / WS status stays “(none)”

Wait for the minute to close (Spot 1m klines).

Try a different network/VPN: some networks block wss://stream.binance.com.

Set BINANCE_WSS_BASE="wss://stream.binance.com/ws" to force 443.

“Python requires >=3.10” error when pip install -e .

Recreate the venv with py -3.12 -m venv .venv (Windows) or python3.12 -m venv .venv.

Streamlit rerun loop confusion

We keep an internal background loop and post to st.session_state; use the sidebar Restart engine to reset cleanly.

❓ FAQ

Q: Can I get 5s/10s bars on Spot?
A: Spot klines are ≥1m. Two options:

Aggregate bookTicker into pseudo-10s candles (on roadmap).

Switch to Futures WS where 1s/5s klines exist (requires separate endpoints).

Q: Is there trading logic/PNL?
A: This repo focuses on nowcasting (prediction + drift). A PnL simulator can be added on top of predictions (see Roadmap).

🗺 Roadmap

Pseudo-10s bars by aggregating bookTicker (sub-minute online learning)

Futures WS support (1s/5s native klines)

Portfolio view (multi-symbol) & cross-asset features

Richer feature sets (depth-of-book levels, imbalance dynamics)

Advanced online models (ensembles, online boosted trees)

Optional PnL simulator & trade execution sandbox