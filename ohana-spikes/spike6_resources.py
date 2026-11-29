"""Spike 6: idle CPU and RAM with one or two animated transparent windows.

    python spike6_resources.py --characters 1 --fps 24 --seconds 20
    python spike6_resources.py --characters 2 --fps 24 --seconds 20
    python spike6_resources.py --characters 2 --fps 60 --seconds 20

The sprite repaints every tick (worst case). The real app repaints only when a frame changes.
"""
from __future__ import annotations

import argparse
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from common import Sampler, SpriteWindow


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--characters", type=int, choices=[1, 2], default=1)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--seconds", type=int, default=20)
    args = ap.parse_args()

    app = QApplication(sys.argv)
    tints = ["#F4A6C8", "#7FB2F0"]
    windows = []
    for i in range(args.characters):
        w = SpriteWindow(fps=args.fps, tint=tints[i])
        w.move(150 + i * 300, 150)
        w.show()
        windows.append(w)

    sampler = Sampler()
    tick = QTimer()
    tick.timeout.connect(sampler.sample)
    tick.start(1000)
    QTimer.singleShot(args.seconds * 1000, app.quit)
    app.exec()

    print(f"\ncharacters={args.characters} fps={args.fps} seconds={args.seconds}")
    for k, v in sampler.summary().items():
        print(f"  {k}: {v}")
    print("Budgets proposed in the design doc: idle CPU < 2% of total, RAM <= 150 MB (one) / 250 MB (two).")


if __name__ == "__main__":
    main()
