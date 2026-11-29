"""Shared helpers for the Ohana Phase 1 spikes: placeholder sprite, sprite window, resource sampler.

The sprite is an ORIGINAL placeholder blob drawn in code. It is not character art.
"""
from __future__ import annotations

import math
import os
import statistics
import time

import psutil
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import QWidget

SPRITE_SIZE = 256
ANIM_FPS = 12      # speed of the placeholder loop itself
FRAME_COUNT = 8


def make_frames(size: int = SPRITE_SIZE, count: int = FRAME_COUNT, tint: str = "#F4A6C8") -> list[QPixmap]:
    """Placeholder blob with transparent corners so click-through can be tested."""
    frames = []
    for i in range(count):
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        bob = 8 * math.sin(2 * math.pi * i / count)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#B47CD6"))
        p.drawEllipse(int(size * 0.18), int(size * 0.05 + bob), int(size * 0.20), int(size * 0.45))
        p.drawEllipse(int(size * 0.62), int(size * 0.05 - bob), int(size * 0.20), int(size * 0.45))
        p.setBrush(QColor(tint))
        p.drawEllipse(int(size * 0.20), int(size * 0.30 + bob), int(size * 0.60), int(size * 0.55))
        p.setBrush(QColor("#2B2233"))
        p.drawEllipse(int(size * 0.36), int(size * 0.50 + bob), 18, 22)
        p.drawEllipse(int(size * 0.56), int(size * 0.50 + bob), 18, 22)
        p.end()
        frames.append(pm)
    return frames


class SpriteWindow(QWidget):
    """Frameless, translucent, topmost, no taskbar button. Repaints every tick (worst case)."""

    def __init__(self, fps: int = 24, tint: str = "#F4A6C8") -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(SPRITE_SIZE, SPRITE_SIZE)
        self.frames = make_frames(tint=tint)
        self.images = [f.toImage() for f in self.frames]
        self.index = 0
        self._t0 = time.perf_counter()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._tick)
        self.timer.start(max(1, round(1000 / fps)))

    def on_frame_changed(self, index: int) -> None:
        """Hook for subclasses."""

    def _tick(self) -> None:
        idx = int((time.perf_counter() - self._t0) * ANIM_FPS) % len(self.frames)
        if idx != self.index:
            self.index = idx
            self.on_frame_changed(idx)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt naming)
        p = QPainter(self)
        p.drawPixmap(0, 0, self.frames[self.index])
        p.end()


class Sampler:
    """Samples this process's CPU and RAM once per call."""

    def __init__(self) -> None:
        self.proc = psutil.Process(os.getpid())
        self.proc.cpu_percent(None)
        self.cpu: list[float] = []
        self.rss_mb: list[float] = []

    def sample(self) -> None:
        self.cpu.append(self.proc.cpu_percent(None))
        self.rss_mb.append(self.proc.memory_info().rss / (1024 * 1024))

    def summary(self, skip: int = 2) -> dict:
        cpu = self.cpu[skip:] or self.cpu
        rss = self.rss_mb[skip:] or self.rss_mb
        cores = psutil.cpu_count(logical=True) or 1
        return {
            "samples": len(cpu),
            "cpu_median_of_one_core_pct": round(statistics.median(cpu), 1) if cpu else None,
            "cpu_max_of_one_core_pct": round(max(cpu), 1) if cpu else None,
            "cpu_median_of_total_pct": round(statistics.median(cpu) / cores, 2) if cpu else None,
            "rss_mb_median": round(statistics.median(rss), 1) if rss else None,
            "rss_mb_max": round(max(rss), 1) if rss else None,
            "logical_cores": cores,
        }
