from __future__ import annotations

import random

from src.models.online_fast import OnlineEngine


def test_online_engine_learns():
    eng = OnlineEngine()
    # synthetic: y = 0.1 * x["ret"]
    for _ in range(200):
        x = {"ret": random.uniform(-0.01, 0.01), "range": 0.0, "vwap": 100, "z_ret": 0.0, "z_rng": 0.0, "taker_ratio": 0.0, "spread":0.0, "imbalance":0.0}
        y = 0.1 * x["ret"]
        yhat, _ = eng.step(x, y)
    assert eng.mae.get() < 0.005
