from __future__ import annotations

from src.features.featurizer import Featurizer


def test_featurizer_basic():
    fe = Featurizer(lookback=10)
    out = None
    for i in range(12):
        out = fe.push_and_features(100+i, 101+i, 99+i, 100.5+i, 10+i, 1000+i, 5+i, 500+i)
    assert out is not None
    assert "ret" in out and "z_ret" in out
