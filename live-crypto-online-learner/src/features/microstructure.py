from __future__ import annotations

from typing import Dict, Optional


class MicrostructureState:
    """Keeps last bookTicker to compute microstructure signals."""

    def __init__(self) -> None:
        self.best_bid: Optional[float] = None
        self.best_ask: Optional[float] = None
        self.bid_qty: Optional[float] = None
        self.ask_qty: Optional[float] = None

    def update_book(self, best_bid: float, bid_qty: float, best_ask: float, ask_qty: float) -> None:
        self.best_bid, self.bid_qty, self.best_ask, self.ask_qty = best_bid, bid_qty, best_ask, ask_qty

    def features(self) -> Dict[str, float]:
        if self.best_bid is None or self.best_ask is None:
            return {"spread": 0.0, "imbalance": 0.0}
        spread = self.best_ask - self.best_bid
        denom = (self.bid_qty or 0.0) + (self.ask_qty or 0.0)
        imb = 0.0
        if denom > 0:
            imb = ((self.bid_qty or 0.0) - (self.ask_qty or 0.0)) / denom
        return {"spread": spread, "imbalance": imb}
