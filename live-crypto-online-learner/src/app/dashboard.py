from __future__ import annotations

import asyncio
import contextlib
import threading
import time
from collections import deque
from datetime import datetime
from typing import Deque, Optional, Tuple

import numpy as np
import pandas as pd
import streamlit as st

from src.config import SETTINGS
from src.eval.streaming_metrics import StreamMetrics
from src.features.featurizer import Featurizer
from src.features.microstructure import MicrostructureState
from src.ingestion.binance_ws import WSRunner
from src.models.drift import DriftWatch
from src.models.online_fast import OnlineEngine
import logging; logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="Live Crypto Online Learner", layout="wide")


@st.cache_resource
def get_state():
    """Tek bir global durum sakla (Streamlit yeniden çalıştırmalarında korunur)."""
    return {
        "engine": OnlineEngine(),
        "fe": Featurizer(lookback=SETTINGS.lookback),
        "micro": MicrostructureState(),
        "drift": DriftWatch(),
        "hist": deque(maxlen=SETTINGS.dashboard_buffer),  # (ts, close, yhat)
        "alerts": deque(maxlen=200),                     # arka plan → UI mesaj kuyruğu
        "last_kline_ts": None,
        "last_book_ts": None,
    }


def ensure_loop():
    """Streamlit tekrarlarında kalıcı bir asyncio loop’u oluşturup arka planda çalıştır."""
    if "loop" not in st.session_state:
        loop = asyncio.new_event_loop()
        st.session_state.loop = loop
        t = threading.Thread(target=loop.run_forever, name="st-async-loop", daemon=True)
        t.start()
    return st.session_state.loop


async def event_loop(symbol: str, interval: str):
    """WS’den veri tüket, özellikleri çıkar, prequential güncelle ve UI için kuyrukları doldur."""
    queue: asyncio.Queue = asyncio.Queue()
    loop = ensure_loop()
    ws = WSRunner(
        symbol=symbol,
        interval=interval,
        q=queue,
        use_book_ticker=True,
        loop=loop,
    )

    ws.start()

    state = get_state()
    engine: OnlineEngine = state["engine"]
    fe: Featurizer = state["fe"]
    micro: MicrostructureState = state["micro"]
    drift: DriftWatch = state["drift"]
    hist: Deque[Tuple[float, float, float]] = state["hist"]
    alerts: Deque[str] = state["alerts"]

    last_close: Optional[float] = None

    try:
        while True:
            evt = await queue.get()

            if evt["type"] == "book":
                d = evt["data"]
                micro.update_book(d["best_bid"], d["best_bid_qty"], d["best_ask"], d["best_ask_qty"])
                state["last_book_ts"] = d["event_time"] / 1000.0
                continue

            if evt["type"] == "kline":
                k = evt["data"]
                if not k["is_closed"]:
                    continue

                # WS status anında güncellensin
                state["last_kline_ts"] = k["close_time"] / 1000.0

                # İlk kapalı bar: grafikte başlangıç noktası (y_pred = 0)
                if last_close is None:
                    last_close = k["close"]
                    hist.append((k["close_time"] / 1000.0, k["close"], 0.0))
                    continue

                # Özellikler
                fx = fe.push_and_features(
                    k["open"], k["high"], k["low"], k["close"], k["volume"],
                    k["quote_volume"], k["taker_buy_base"], k["taker_buy_quote"]
                )
                fx.update(micro.features())

                # Hedef ve adım
                y_t = np.log(max(1e-12, k["close"]) / max(1e-12, last_close))
                last_close = k["close"]

                y_pred, _errs = engine.step(fx, y_t)

                # Drift izle → uyarıyı UI threade bırak
                err = abs(y_pred - y_t)
                alarm = drift.update(err)
                if alarm:
                    alerts.append(f"Drift detected ({alarm}) → model reset")
                    engine.reset_models()

                # Çizim için geçmiş
                hist.append((k["close_time"] / 1000.0, k["close"], y_pred))

    finally:
        ws.stop()


def main():
    st.title("📈 Live Crypto Online Learner")

    # ── Sidebar ──────────────────────────────────────────────────────────────────
    with st.sidebar:
        symbol = st.text_input("Symbol", value=SETTINGS.symbol).upper()
        interval = st.selectbox(
            "Interval",
            options=["1m", "3m", "5m", "15m", "30m"],
            index=["1m", "3m", "5m", "15m", "30m"].index(
                SETTINGS.interval if SETTINGS.interval in ["1m", "3m", "5m", "15m", "30m"] else "1m"
            ),
        )
        st.caption("Spot kline için en küçük interval 1m’dir. Bar kapanınca veri gelir (1m/3m/5m/15m/30m).")

        if st.button("Restart engine", type="primary"):
            state = get_state()
            state["engine"] = OnlineEngine()
            state["fe"] = Featurizer(lookback=SETTINGS.lookback)
            state["micro"] = MicrostructureState()
            state["drift"] = DriftWatch()
            state["hist"].clear()
            state["alerts"].clear()
            state["last_kline_ts"] = None
            state["last_book_ts"] = None
            st.toast("Engine restarted", icon="✅")

        # WS durum göstergesi
        state = get_state()
        lk = state["last_kline_ts"]
        lb = state["last_book_ts"]

        def fmt(ts):
            return datetime.utcfromtimestamp(ts).strftime("%H:%M:%S") + "Z" if ts else "(none)"

        st.divider()
        st.markdown(
            f"**WS status**  \n- Last kline: {fmt(lk)}  \n- Last book: {fmt(lb)}"
        )

    # ── BG coroutine (tek sefer) ─────────────────────────────────────────────────
    loop = ensure_loop()
    if "bg_future" not in st.session_state or st.session_state["bg_future"].done():
        st.session_state["bg_future"] = asyncio.run_coroutine_threadsafe(
            event_loop(symbol, interval),
            loop,
        )

    # Arka plandan gelen uyarıları tüket (UI thread)
    alerts = get_state()["alerts"]
    while alerts:
        st.toast(alerts.popleft(), icon="⚠️")

    # ── Ana paneller ─────────────────────────────────────────────────────────────
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Price vs Predicted next-return (cum)")
        state = get_state()
        hist = list(state["hist"])
        if len(hist) >= 1:  # tek barla bile çiz
            ts = pd.to_datetime([h[0] for h in hist], unit="s", utc=True)
            price = pd.Series([h[1] for h in hist], index=ts, name="close")
            pred = pd.Series([h[2] for h in hist], index=ts, name="pred_logret")
            df = pd.concat([price, pred], axis=1)
            st.line_chart(df)
        else:
            st.info("Akış bekleniyor...")

    with col2:
        st.subheader("Streaming metrics")
        engine = get_state()["engine"]
        m = StreamMetrics.from_engine(engine)
        st.metric("MAE", f"{m.mae:.6f}")
        st.metric("RMSE", f"{m.rmse:.6f}")
        st.metric("Hit-rate", f"{m.hit_rate:.2%}")
        st.metric("Samples", f"{m.count}")

    # Küçük auto-refresh
    time.sleep(0.5)
    st.rerun()


if __name__ == "__main__":
    with contextlib.suppress(RuntimeError):
        asyncio.get_running_loop()
    main()
