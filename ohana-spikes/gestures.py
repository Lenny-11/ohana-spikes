"""Pure-Python multi-click resolver (no Qt), so the timing rules can be unit tested.

Rules (PROPOSED in the Ohana design doc, section 6.5):
- Consecutive presses within `interval_ms` and `tolerance_px` of the previous press extend the count.
- A single click is DEFERRED: the caller starts a timer for `interval_ms` and calls resolve() when
  it fires. A second or third press cancels that pending poke.
- Three presses fire the triple-click (Siren Song) immediately.
"""
from __future__ import annotations


class ClickResolver:
    def __init__(self, interval_ms: int = 500, tolerance_px: int = 6) -> None:
        self.interval_ms = interval_ms
        self.tolerance_px = tolerance_px
        self.count = 0
        self._last_t = 0
        self._last_x = 0
        self._last_y = 0

    def press(self, t_ms: float, x: int, y: int) -> int:
        """Register a mouse-down and return the consecutive click count so far."""
        too_late = t_ms - self._last_t > self.interval_ms
        too_far = abs(x - self._last_x) > self.tolerance_px or abs(y - self._last_y) > self.tolerance_px
        if self.count and (too_late or too_far):
            self.count = 0
        self.count += 1
        self._last_t, self._last_x, self._last_y = t_ms, x, y
        return self.count

    def resolve(self) -> int:
        """Called when the multi-click window closes. Returns the final click count and resets."""
        n = self.count
        self.count = 0
        return n

    def reset(self) -> None:
        self.count = 0
