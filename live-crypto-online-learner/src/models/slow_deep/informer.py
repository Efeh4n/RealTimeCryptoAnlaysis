from __future__ import annotations

from typing import Dict


class InformerStub:
    def __init__(self) -> None:
        self.enabled = False

    def predict_one(self, x: Dict[str, float]) -> float:
        return 0.0

    def learn_one(self, x: Dict[str, float], y: float) -> None:
        return
