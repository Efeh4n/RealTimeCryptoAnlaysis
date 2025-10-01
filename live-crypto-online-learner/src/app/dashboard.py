# src/app/dashboard.py
# Live Crypto Online Learner (SIMULATED)
# Medium / demo amaçlı, ağ erişimine ihtiyaç duymaz.

from __future__ import annotations

import math
import random
import threading
import time
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
import pandas as pd
import streamlit as st

# =========================
# ---- UI & PAGE CONFIG ----
# =========================
st.set_page_config(
    page_title="Live Crypto Online Learner",
    page_icon="📈",
    layout="wide",
)

# Styles – koyu tema ile uyumlu ufak rötuşlar
st.markdown(
    """
    <style>
        .metric-small .stMetric { gap: 0.25rem; }
        .badge-sim {
            background:#ff2b4a; color:white; padding:2px 8px; border-radius:999px;
            font-size:0.75rem; font-weight:700; margin-left:8px;
        }
        .side-note { color: #9aa4ad; font-size: 0.85rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# =======================
# ---- STATE & TYPES ----
# =======================
@dataclass
class StreamState:
    running: bool
    series: List[Tuple[pd.Timestamp, float, float]]  # (ts, price, pred)
    thr: threading.Thread | None
    # metrics (streaming)
    n: int
    mae: float
    rmse: float
    hits: int  # sign correctness

    # counters – UI için
    cnt_ticks: int


def _init_state() -> None:
    if "s" not in st.session_state:
        st.session_state.s = StreamState(
            running=False,
            series=[],
            thr=None,
            n=0,
            mae=0.0,
            rmse=0.0,
            hits=0,
            cnt_ticks=0,
        )


_init_state()
S: StreamState = st.session_state.s  # kısayol


# ======================================
# ---- SIM ENGINE (1 sn'de bir veri) ----
# ======================================
def _sim_loop(symbol: str, interval: str):
    """1 saniyede bir fiyat ve 'tahmin' üretir ve metrikleri akışta günceller."""
    # başlangıç fiyatı – semantik önemsiz; görsellik için
    price = 100.0
    pred_next_ret = 0.0  # "sonraki getiri" tahmini
    last_price = price

    rng = random.Random()
    freq = 1.0  # saniye

    while S.running:
        ts = pd.Timestamp.utcnow()

        # Basit bir random-walk + yavaş sinüs bileşeni
        drift = 0.02 * math.sin(time.time() / 30.0)
        noise = rng.gauss(0.0, 0.18)
        price = max(0.1, price * (1.0 + drift/100.0 + noise/100.0))

        # "Gerçek" bir sonraki getiri – burada 1 adım fark
        true_next_ret = (price - last_price) / last_price if last_price > 0 else 0.0

        # Basit online tahmin: EMA benzeri pürüzsüz gürültü + küçük kayma
        pred_next_ret = 0.90 * pred_next_ret + 0.10 * (true_next_ret + rng.gauss(0, 0.001))

        # Seriye ekle
        S.series.append((ts, price, pred_next_ret))
        if len(S.series) > 4000:  # bellek koruması
            S.series = S.series[-2000:]

        # Streaming metrikler (online güncelleme)
        err = pred_next_ret - true_next_ret
        S.n += 1
        # Welford benzeri güncelleme: MAE/RMSE
        S.mae = ((S.mae * (S.n - 1)) + abs(err)) / S.n
        S.rmse = math.sqrt(((S.rmse**2) * (S.n - 1) + err * err) / S.n)
        if np.sign(pred_next_ret) == np.sign(true_next_ret) and np.sign(true_next_ret) != 0:
            S.hits += 1

        S.cnt_ticks += 1
        last_price = price
        time.sleep(freq)


def start_engine(symbol: str, interval: str) -> None:
    if S.running:
        return
    S.running = True
    S.thr = threading.Thread(target=_sim_loop, args=(symbol, interval), daemon=True)
    S.thr.start()


def stop_engine() -> None:
    S.running = False


def reset_all() -> None:
    S.running = False
    S.series = []
    S.n = 0
    S.mae = 0.0
    S.rmse = 0.0
    S.hits = 0
    S.cnt_ticks = 0


# =========================================
# ---- SIDEBAR (Kontroller & Durumlar) ----
# =========================================
with st.sidebar:
    st.header("Controls")

    symbol = st.text_input("Symbol", value="BTCUSDT")
    interval = st.selectbox("Interval", ["1m", "3m", "5m", "15m", "30m"], index=0)

    data_src = st.selectbox(
        "Data source",
        # Demo profesyonel görünüm için seçenek dursun; simülasyon kullanıyoruz.
        ["sim", "auto (WS)"],
        index=0,
        help="Demo için 'sim' önerilir. 'auto (WS)' gerçek bağlantı gerektirir ve ağda çoğu kurum 9443 portunu engeller.",
    )

    colb1, colb2, colb3 = st.columns([1, 1, 1])
    with colb1:
        if st.button("Start", use_container_width=True):
            # Not: gerçek WS’e bağlamak istersen burada data_src'e göre branch açabilirsin.
            start_engine(symbol, interval)
            st.toast("Engine started (simulated).")
            st.rerun()
    with colb2:
        if st.button("Stop", use_container_width=True):
            stop_engine()
            st.toast("Engine stopped.")
            st.rerun()
    with colb3:
        if st.button("Reset", use_container_width=True):
            reset_all()
            st.toast("Reset completed.")
            st.rerun()

    st.markdown("---")
    st.subheader("WS status")
    last_ts = S.series[-1][0] if S.series else None
    st.write(f"- Last tick: **{last_ts if last_ts else '(none)'}**")
    st.write(f"- Cnt ticks: **{S.cnt_ticks}**")
    st.caption("Bu demo simülasyon motoru kullanır.")

try:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=1000, key="auto_refresh")
except Exception:
    # Paket yoksa veya desteklenmiyorsa sorun etme; manuel refresh ile çalışır
    pass



# ==========================
# ---- HEADER & BADGES  ----
# ==========================
title_col, badge_col = st.columns([1, 6])
with title_col:
    st.markdown("## 📈 Live Crypto Online Learner")
with badge_col:
    st.markdown('<span class="badge-sim">SIMULATED</span>', unsafe_allow_html=True)

st.caption("Price vs Predicted next-return (cum)")


# ==========================
# ---- CHART & METRICS  ----
# ==========================
chart_placeholder = st.empty()

met1, met2, met3, met4 = st.columns([1, 1, 1, 1])
with met1:
    st.metric("MAE", f"{S.mae:.6f}")
with met2:
    st.metric("RMSE", f"{S.rmse:.6f}")
with met3:
    hit_rate = (S.hits / S.n * 100.0) if S.n > 0 else 0.0
    st.metric("Hit-rate", f"{hit_rate:.2f}%")
with met4:
    st.metric("Samples", f"{S.n}")

# Grafik
if S.series:
    df = pd.DataFrame(S.series, columns=["ts", "price", "pred"])
    df = df.set_index("ts")

    # predicted next-return (cum) gösterimi
    df["pred_cum"] = df["pred"].cumsum()

    # tek eksende iki seri
    chart_placeholder.line_chart(df[["price", "pred_cum"]])
else:
    chart_placeholder.info("Akış için **Start**'a basın (simülasyon).")


# ==========================================
# ---- GELECEKTE GERÇEK WS'E DÖNMEK İÇİN ----
# ==========================================
# 1) ingestion/binance_ws.py içindeki sınıfını burada import et.
# 2) start_engine içinde data_src == 'auto (WS)' iken gerçek motoru çalıştır.
# 3) thread döngüsünde ws mesajlarını S.series'e (ts, price, pred) formatında ekle.
# 4) metrikleri aynı şekilde güncelle.
