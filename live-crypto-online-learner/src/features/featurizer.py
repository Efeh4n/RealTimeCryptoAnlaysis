from __future__ import annotations

import math
from collections import deque
from typing import Deque, Dict, List, Tuple


class Featurizer:
    """
    Rolling feature builder over OHLCV. Keeps a fixed-size window of bars.
    Computes returns, range, volatility proxy, and z-scores.
    """

    def __init__(self, lookback: int = 60) -> None:
        self.lookback = lookback
        self._buf: Deque[Tuple[float, float, float, float, float, float, float, float]] = deque(maxlen=lookback)
        # store: (o, h, l, c, v, q, taker_base, taker_quote)

    def push_and_features(
        self, open_: float, high: float, low: float, close: float, vol: float, qvol: float, tbb: float, tbq: float
    ) -> Dict[str, float]:
        self._buf.append((open_, high, low, close, vol, qvol, tbb, tbq))
        if len(self._buf) < 5:
            return {"ret": 0.0, "range": 0.0, "vwap": close, "z_ret": 0.0, "z_rng": 0.0, "taker_ratio": 0.0}

        rets: List[float] = []
        rngs: List[float] = []
        vwaps: List[float] = []
        for i in range(1, len(self._buf)):
            _, _, _, c_prev, _, q_prev, _, _ = self._buf[i - 1]
            _, h, l, c, v, q, _, _ = self._buf[i]
            rets.append(math.log(c / c_prev))
            rngs.append((h - l) / max(1e-12, c))
            vwap = (q / max(1e-12, v)) if v > 0 else c
            vwaps.append(vwap)

        def zscore(xs: List[float]) -> float:
            if len(xs) < 2:
                return 0.0
            m = sum(xs) / len(xs)
            v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
            return (xs[-1] - m) / (math.sqrt(v) + 1e-12)

        taker_ratio = (tbq / max(1e-12, vol)) if vol > 0 else 0.0
        return {
            "ret": rets[-1],
            "range": rngs[-1],
            "vwap": vwaps[-1],
            "z_ret": zscore(rets),
            "z_rng": zscore(rngs),
            "taker_ratio": taker_ratio,
        }
