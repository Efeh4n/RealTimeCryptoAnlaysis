from __future__ import annotations

from src.ingestion.binance_ws import KlineBar, BookTicker


def test_kline_parse():
    # Minimal kline payload (closed)
    payload = {
        "e": "kline",
        "E": 1710000000000,
        "k": {
            "t": 1710000000000,
            "T": 1710000001000,
            "s": "BTCUSDT",
            "i": "1s",
            "o": "100.0",
            "h": "101.0",
            "l": "99.0",
            "c": "100.5",
            "v": "10.0",
            "q": "1000.0",
            "V": "5.0",
            "Q": "500.0",
            "x": True
        }
    }
    kb = KlineBar.from_msg(payload)
    assert kb.is_closed and kb.interval == "1s"

def test_book_parse():
    payload = {
        "e": "bookTicker",
        "E": 1710000000000,
        "s": "BTCUSDT",
        "b": "100.0",
        "B": "1.2",
        "a": "100.1",
        "A": "0.8"
    }
    bt = BookTicker.from_msg(payload)
    assert bt.best_ask > bt.best_bid
