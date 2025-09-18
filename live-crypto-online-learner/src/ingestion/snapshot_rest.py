from __future__ import annotations

from typing import Iterable, Literal

import pandas as pd
from binance.spot import Spot as SpotREST

# Binance REST klines snapshot — backfill & ön-ısıtma için
# https://github.com/binance/binance-connector-python


def fetch_klines(
    symbol: str,
    interval: Literal["1s", "1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"],
    limit: int = 1000,
) -> pd.DataFrame:
    """
    Spot REST ile Kline snapshot'ı al. (Not: 1s endpoint'i bazı bölgelerde kapalı olabilir;
    1m ve üstü her zaman mevcuttur.)
    """
    client = SpotREST()
    # REST API klines endpoint'i: 1m ve üstü için garantili
    rows: Iterable[list] = client.klines(symbol=symbol.upper(), interval=interval, limit=limit)
    cols = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_asset_volume",
        "number_of_trades",
        "taker_buy_base_asset_volume",
        "taker_buy_quote_asset_volume",
        "ignore",
    ]
    df = pd.DataFrame(rows, columns=cols)
    for c in ["open", "high", "low", "close", "volume", "quote_asset_volume", "taker_buy_base_asset_volume", "taker_buy_quote_asset_volume"]:
        df[c] = df[c].astype(float)
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)
    return df.drop(columns=["ignore"])
