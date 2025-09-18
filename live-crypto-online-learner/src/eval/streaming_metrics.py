from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StreamMetrics:
    mae: float
    rmse: float
    hit_rate: float
    count: int

    @classmethod
    def from_engine(cls, engine) -> "StreamMetrics":
        count = max(1, engine.total)
        return cls(
            mae=engine.mae.get(),
            rmse=engine.rmse.get(),
            hit_rate=engine.hits / count,
            count=count,
        )
