from __future__ import annotations

from typing import Optional

from river.drift import ADWIN
from river.drift.page_hinkley import PageHinkley


class DriftWatch:
    """Wraps ADWIN + Page-Hinkley for robust drift alarms on error series."""

    def __init__(self, adwin_delta: float = 0.002, ph_delta: float = 0.005, ph_lambda: float = 50.0) -> None:
        self.adwin = ADWIN(delta=adwin_delta)  # https://riverml.xyz/dev/api/drift/ADWIN/
        self.ph = PageHinkley(delta=ph_delta, threshold=ph_lambda)

    def update(self, err: float) -> Optional[str]:
        changed = False
        which = None
        if self.adwin.update(err):
            changed = True
            which = "adwin"
        if self.ph.update(err):
            changed = True
            which = (which + "+ph") if which else "ph"
        return which if changed else None
