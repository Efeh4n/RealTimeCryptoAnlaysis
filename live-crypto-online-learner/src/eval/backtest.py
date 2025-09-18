from __future__ import annotations

from typing import Iterable, Tuple

import pandas as pd


def simple_directional_backtest(rows: Iterable[Tuple[float, float]], fee_bp: float = 1.0) -> pd.DataFrame:
    """
    Minimal PnL: long if pred_ret>0 else short; apply fee per trade (basis points).
    rows: iterable of (y_true_ret, y_pred_ret)
    """
    pnl = []
    pos_prev = 0
    for y, yhat in rows:
        pos = 1 if yhat > 0 else -1
        trade = int(pos != pos_prev)
        fee = trade * fee_bp * 1e-4
        r = pos * y - fee
        pnl.append(r)
        pos_prev = pos
    df = pd.DataFrame({"ret": pnl})
    df["cumret"] = (1 + df["ret"]).cumprod() - 1
    return df
