from __future__ import annotations

import os
from pydantic import BaseModel, Field


class Settings(BaseModel):
    symbol: str = Field(default=os.getenv("SYMBOL", "BTCUSDT"))
    interval: str = Field(default=os.getenv("INTERVAL", "1s"))  # 1s, 5s, 15s, 1m
    horizon: int = Field(default=int(os.getenv("HORIZON", "1")))  # kaç bar ileri
    lookback: int = Field(default=int(os.getenv("LOOKBACK", "60")))
    use_book_ticker: bool = Field(default=bool(int(os.getenv("USE_BOOK_TICKER", "1"))))
    reconnect_after_sec: int = Field(default=int(os.getenv("RECONNECT_AFTER_SEC", "82800")))  # <24h
    ws_url: str = Field(default=os.getenv("WS_URL", "wss://stream.binance.com:9443/stream"))
    # Testnet için: wss://testnet.binance.vision/stream

    # UI
    dashboard_buffer: int = Field(default=int(os.getenv("DASHBOARD_BUFFER", "3000")))

    class Config:
        extra = "ignore"


SETTINGS = Settings()
