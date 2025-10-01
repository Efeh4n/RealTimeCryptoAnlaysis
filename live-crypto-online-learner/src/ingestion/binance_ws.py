from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
from dataclasses import dataclass, asdict
from typing import Any, Optional

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@dataclass
class KlineBar:
    event_time: int
    start_time: int
    close_time: int
    symbol: str
    interval: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float
    taker_buy_base: float
    taker_buy_quote: float
    is_closed: bool

    @classmethod
    def from_msg(cls, payload: dict[str, Any]) -> "KlineBar":
        k = payload["k"]
        return cls(
            event_time=payload["E"],
            start_time=k["t"],
            close_time=k["T"],
            symbol=k["s"],
            interval=k["i"],
            open=float(k["o"]),
            high=float(k["h"]),
            low=float(k["l"]),
            close=float(k["c"]),
            volume=float(k["v"]),
            quote_volume=float(k["q"]),
            taker_buy_base=float(k.get("V", 0.0)),
            taker_buy_quote=float(k.get("Q", 0.0)),
            is_closed=bool(k["x"]),
        )


@dataclass
class BookTicker:
    event_time: int
    symbol: str
    best_bid: float
    best_bid_qty: float
    best_ask: float
    best_ask_qty: float

    @classmethod
    def from_msg(cls, payload: dict[str, Any]) -> "BookTicker":
        return cls(
            event_time=payload["E"],
            symbol=payload["s"],
            best_bid=float(payload["b"]),
            best_bid_qty=float(payload["B"]),
            best_ask=float(payload["a"]),
            best_ask_qty=float(payload["A"]),
        )


class WSRunner:
    """
    Single combined websocket (kline + bookTicker).
    Parses messages and pushes {'type': 'kline'|'book', 'data': {...}} into an asyncio.Queue
    running on the provided `loop`. Threaded, auto-reconnects (<24h).
    """

    def __init__(
        self,
        symbol: str,
        interval: str,
        q: "asyncio.Queue[dict[str, Any]]",
        loop: asyncio.AbstractEventLoop,
        use_book_ticker: bool = True,
        reconnect_after_sec: int = 82800,
    ) -> None:
        import websockets  # local import avoids hard dep if unused

        self._websockets = websockets

        self.symbol = symbol.lower()
        self.interval = interval
        self.q = q
        self.loop = loop
        self.use_book_ticker = use_book_ticker
        self.reconnect_after_sec = reconnect_after_sec

        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    # ---- internal helpers -------------------------------------------------

    def _stream_url(self) -> str:
        parts = [f"{self.symbol}@kline_{self.interval}"]
        if self.use_book_ticker:
            parts.append(f"{self.symbol}@bookTicker")
        return f"wss://stream.binance.com:9443/stream?streams={'/'.join(parts)}"

    def _push(self, item: dict[str, Any]) -> None:
        # schedule coroutine thread-safely into target loop
        asyncio.run_coroutine_threadsafe(self.q.put(item), self.loop)

    # ---- message pump -----------------------------------------------------

    async def _pump(self) -> None:
        url = self._stream_url()
        logger.info("WS connect: %s", url)

        # throttled debug for book
        last_book_log = 0.0

        async with self._websockets.connect(url, ping_interval=20) as ws:
            logger.info("WS connected: %s", url)
            while not self._stop.is_set():
                raw = await ws.recv()
                m = json.loads(raw)

                # combined stream shape: {'stream': 'btcusdt@kline_1m', 'data': {...}}
                payload = m.get("data", m)
                e = payload.get("e")

                if e == "kline":
                    kb = KlineBar.from_msg(payload)
                    # yalnız kapanış barlarını işliyoruz (model hedefi next return)
                    if kb.is_closed:
                        self._push({"type": "kline", "data": asdict(kb)})

                elif e == "bookTicker":
                    bt = BookTicker.from_msg(payload)
                    now = time.time()
                    # terminali boğmamak için ~0.5s’de bir logla
                    if now - last_book_log > 0.5:
                        logger.info("BOOK bid=%.2f ask=%.2f", bt.best_bid, bt.best_ask)
                        last_book_log = now
                    self._push({"type": "book", "data": asdict(bt)})

                # diğer event’ler yok sayılır

    # ---- public API -------------------------------------------------------

    def _run(self) -> None:
        start_t = time.time()
        while not self._stop.is_set():
            try:
                # run a pump session
                self.loop.call_soon_threadsafe(lambda: None)  # ensure loop alive
                asyncio.run(self._pump())
            except Exception as exc:  # noqa: BLE001
                logger.exception("WS error, reconnecting: %s", exc)
                time.sleep(2.0)

            # 24h politikası için arada kopar/yapış
            if time.time() - start_t > self.reconnect_after_sec:
                start_t = time.time()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="ws-runner", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
