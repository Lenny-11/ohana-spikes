"""Loudness and rough tempo estimation for the audio-mood feature (no Qt, no OS calls).

Tempo uses autocorrelation of an onset-strength envelope. It is deliberately crude: it can land on
half or double the real tempo (octave errors), which is acceptable for a sleepy / neutral / hyper mood.
"""
from __future__ import annotations

import numpy as np


def rms_dbfs(samples: np.ndarray) -> float:
    """Loudness of float samples in [-1, 1] as dB relative to full scale."""
    if samples.size == 0:
        return -120.0
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))
    return 20.0 * float(np.log10(max(rms, 1e-6)))


def envelope(samples: np.ndarray, sample_rate: int, hop_s: float = 0.01) -> tuple[np.ndarray, float]:
    hop = max(1, int(sample_rate * hop_s))
    n = samples.size // hop
    if n == 0:
        return np.zeros(0), hop_s
    frames = samples[: n * hop].reshape(n, hop).astype(np.float64)
    return np.sqrt(np.mean(frames ** 2, axis=1)), hop / sample_rate


def estimate_bpm(samples: np.ndarray, sample_rate: int, min_bpm: int = 60, max_bpm: int = 180):
    """Return (bpm, confidence 0..1) or None when there is too little audio or no rhythm."""
    env, hop_s = envelope(samples, sample_rate)
    if env.size < int(4.0 / hop_s):  # need at least 4 s
        return None
    onset = np.maximum(np.diff(env), 0.0)
    onset = onset - onset.mean()
    if not np.any(np.abs(onset) > 1e-9):
        return None
    ac = np.correlate(onset, onset, mode="full")[onset.size - 1:]
    if ac[0] <= 0:
        return None
    lo = int(60.0 / max_bpm / hop_s)
    hi = min(int(60.0 / min_bpm / hop_s), ac.size - 1)
    if hi <= lo:
        return None
    lag = lo + int(np.argmax(ac[lo: hi + 1]))
    return 60.0 / (lag * hop_s), float(ac[lag] / ac[0])


def mood_from(level_db: float, bpm_result) -> str:
    """PROPOSED thresholds, to be tuned with real music: silent / sleepy / hyper / neutral."""
    if level_db < -55:
        return "silent"
    if bpm_result is None:
        return "neutral"
    bpm, conf = bpm_result
    if conf < 0.1:
        return "neutral"
    if bpm < 95 and level_db < -25:
        return "sleepy"
    if bpm >= 120:
        return "hyper"
    return "neutral"
