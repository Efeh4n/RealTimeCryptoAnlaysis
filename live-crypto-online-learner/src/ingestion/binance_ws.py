import asyncio
import json
import threading
import websockets
from dataclasses import dataclass, asdict
from typing import Any, Optional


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
    is_closed: bool

    @classmethod
    def from_msg(cls, d: dict[str, Any]) -> "KlineBar":
        k = d["k"]
        return cls(
            event_time=d["E"],
            start_time=k["t"],
            close_time=k["T"],
            symbol=k["s"],
            interval=k["i"],
            open=float(k["o"]),
            high=float(k["h"]),
            low=float(k["l"]),
            close=float(k["c"]),
            volume=float(k["v"]),
            is_closed=k["x"],
        )


class WSRunner:
    def __init__(self, symbol: str, interval: str, q: asyncio.Queue, loop: asyncio.AbstractEventLoop, use_book_ticker: bool = True):
        self.symbol = symbol.lower()
        self.interval = interval
        self.q = q
        self.loop = loop
        self.use_book_ticker = use_book_ticker
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    async def _listen(self):
        streams = [f"{self.symbol}@kline_{self.interval}"]
        if self.use_book_ticker:
            streams.append(f"{self.symbol}@bookTicker")

        uri = f"wss://stream.binance.com/stream?streams={'/'.join(streams)}"
        async with websockets.connect(uri, ping_interval=20) as ws:
            while not self._stop.is_set():
                msg = await ws.recv()
                d = json.loads(msg)

                # Combined stream format: { "stream": "...", "data": {...} }
                payload = d.get("data", d)
                event = payload.get("e")

                if event == "kline":
                    kb = KlineBar.from_msg(payload)
                    if kb.is_closed:
                        asyncio.run_coroutine_threadsafe(
                            self.q.put({"type": "kline", "data": asdict(kb)}),
                            self.loop,
                        )

                elif event == "bookTicker":
                    asyncio.run_coroutine_threadsafe(
                        self.q.put({"type": "book", "data": payload}),
                        self.loop,
                    )

    def _run(self):
        asyncio.run(self._listen())

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
