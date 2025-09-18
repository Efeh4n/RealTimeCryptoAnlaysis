from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from river import compose, linear_model, metrics, optim, preprocessing

# Progressive validation (prequential) motivasyonu:
# https://riverml.xyz/dev/api/evaluate/progressive-val-score/


@dataclass
class OnlineState:
    model: compose.Pipeline
    metric_mae: metrics.MAE
    metric_rmse: metrics.RMSE
    hits: int
    total: int

    def update_hits(self, y_true: float, y_pred: float) -> None:
        self.total += 1
        self.hits += int((y_pred - y_true) * (1.0) >= 0.0 if abs(y_pred - y_true) > 0 else 1)  # tolerance


def make_pipeline(lr: float = 1e-3) -> compose.Pipeline:
    # Standardize → LinearRegression (SGD)
    return preprocessing.StandardScaler() | linear_model.LinearRegression(optimizer=optim.SGD(lr=lr))


class EWAEnsemble:
    """
    Simple exponentially-weighted aggregation over a dict of models.
    Each model gets weight ~ exp(-eta * last_error). We renormalize after each update.
    """

    def __init__(self, eta: float = 0.1) -> None:
        self.models: Dict[str, compose.Pipeline] = {
            "lin_slow": make_pipeline(lr=5e-4),
            "lin_fast": make_pipeline(lr=2e-3),
        }
        self.weights: Dict[str, float] = {k: 1.0 / len(self.models) for k in self.models}
        self.eta = eta

    def predict_one(self, x: dict) -> float:
        preds = {k: m.predict_one(x) for k, m in self.models.items()}
        s = sum(self.weights.values()) + 1e-12
        agg = sum(self.weights[k] * preds[k] for k in self.models) / s
        return agg

    def learn_one(self, x: dict, y: float) -> Dict[str, float]:
        # update experts, and reweight by exp(-eta * abs error)
        new_w = {}
        errs = {}
        for k, m in self.models.items():
            yhat = m.predict_one(x)
            errs[k] = abs(y - yhat)
            m.learn_one(x, y)
            new_w[k] = self.weights[k] * pow(2.718281828, -self.eta * errs[k])
        # renormalize
        z = sum(new_w.values()) + 1e-12
        self.weights = {k: new_w[k] / z for k in new_w}
        return errs


class OnlineEngine:
    """Holds EWA ensemble and streaming metrics."""

    def __init__(self) -> None:
        self.ens = EWAEnsemble()
        self.mae = metrics.MAE()
        self.rmse = metrics.RMSE()
        self.hits = 0
        self.total = 0

        self._pending_x = None
        self._pending_y = None

    def step(self, x_t: dict, y_t: float) -> Tuple[float, Dict[str, float]]:
        """
        Prequential step:
          1) predict y_t (before learning on it),
          2) learn on (pending_x, pending_y) if exists,
          3) store (x_t,y_t) for next tick.
        Return: (y_pred, expert_errors_on_learned_tick)
        """
        y_pred = self.ens.predict_one(x_t)
        # metrics
        self.mae.update(y_t, y_pred)
        self.rmse.update(y_t, y_pred)
        self.total += 1
        self.hits += int((y_pred > 0) == (y_t > 0))

        errs = {}
        if self._pending_x is not None and self._pending_y is not None:
            errs = self.ens.learn_one(self._pending_x, self._pending_y)

        self._pending_x, self._pending_y = x_t, y_t
        return y_pred, errs

    def reset_models(self) -> None:
        self.__init__()  # simple reset
