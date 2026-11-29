import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from gestures import ClickResolver  # noqa: E402
from tempo import estimate_bpm, mood_from, rms_dbfs  # noqa: E402


def click_track(bpm: float, seconds: float = 12.0, sr: int = 22050) -> np.ndarray:
    n = int(seconds * sr)
    out = np.zeros(n, dtype=np.float32)
    period = int(sr * 60.0 / bpm)
    burst = (np.random.default_rng(0).standard_normal(int(0.03 * sr)) * np.exp(-np.linspace(0, 8, int(0.03 * sr)))).astype(np.float32)
    for start in range(0, n - burst.size, period):
        out[start:start + burst.size] += burst * 0.8
    return out


def test_triple_click_counts_and_resets():
    r = ClickResolver(interval_ms=500, tolerance_px=6)
    assert r.press(0, 100, 100) == 1
    assert r.press(200, 102, 101) == 2
    assert r.press(400, 101, 100) == 3


def test_slow_clicks_do_not_chain():
    r = ClickResolver(interval_ms=500, tolerance_px=6)
    assert r.press(0, 10, 10) == 1
    assert r.press(700, 10, 10) == 1


def test_moved_clicks_do_not_chain():
    r = ClickResolver(interval_ms=500, tolerance_px=6)
    assert r.press(0, 10, 10) == 1
    assert r.press(100, 40, 10) == 1


def test_resolve_returns_count_and_resets():
    r = ClickResolver()
    r.press(0, 5, 5)
    assert r.resolve() == 1
    assert r.resolve() == 0


def test_tempo_120_and_80():
    for bpm in (120, 80):
        result = estimate_bpm(click_track(bpm), 22050)
        assert result is not None
        # octave errors (half/double) are a known limitation, so accept the true tempo only here
        assert abs(result[0] - bpm) <= 4, (bpm, result)


def test_silence_has_no_tempo_and_is_silent_mood():
    silence = np.zeros(22050 * 8, dtype=np.float32)
    assert estimate_bpm(silence, 22050) is None
    assert mood_from(rms_dbfs(silence), None) == "silent"


def test_mood_mapping():
    assert mood_from(-30, (140.0, 0.5)) == "hyper"
    assert mood_from(-35, (80.0, 0.5)) == "sleepy"
    assert mood_from(-20, (80.0, 0.5)) == "neutral"
