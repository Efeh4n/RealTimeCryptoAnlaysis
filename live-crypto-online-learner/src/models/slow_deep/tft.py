"""
Thin stub to host a future Temporal Fusion Transformer trainer.
For now, we do not depend on heavy DL frameworks. This module exposes an interface-compatible
predictor to slot into the ensemble later if user enables it.
"""

from __future__ import annotations

from typing import Dict


class TFTStub:
    def __init__(self) -> None:
        self.enabled = False  # flip to True once user supplies a trained model

    def predict_one(self, x: Dict[str, float]) -> float:
        # If disabled, contribute 0; the EWA will downweight this expert quickly.
        return 0.0

    def learn_one(self, x: Dict[str, float], y: float) -> None:
        return
