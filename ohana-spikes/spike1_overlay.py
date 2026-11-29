"""Spike 1: transparent topmost overlay, selective click-through, drag, and click gestures.

Run on Windows:
    python spike1_overlay.py --mode mask      # Qt setMask from the sprite's alpha channel
    python spike1_overlay.py --mode toggle    # toggle WS_EX_TRANSPARENT by testing the cursor against alpha

What to try: click the blob (poke), triple-click it fast, drag it, then click the EMPTY corners of the
256x256 square and confirm the window underneath receives the click. Right-click the blob to quit.
Everything is printed to the terminal.
"""
from __future__ import annotations

import argparse
import sys
import time

from PyQt6.QtCore import QPoint, QTimer, Qt
from PyQt6.QtGui import QCursor, QRegion
from PyQt6.QtWidgets import QApplication

from common import SPRITE_SIZE, SpriteWindow
from gestures import ClickResolver

ALPHA_THRESHOLD = 10
DRAG_START_PX = 6
IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    GWL_EXSTYLE = -20
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_LAYERED = 0x00080000
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    _user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    _user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t

    def set_click_through(hwnd: int, enabled: bool) -> None:
        style = _user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        style |= WS_EX_LAYERED
        style = (style | WS_EX_TRANSPARENT) if enabled else (style & ~WS_EX_TRANSPARENT)
        _user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)
else:
    def set_click_through(hwnd: int, enabled: bool) -> None:  # not testable off Windows
        pass


def now_ms() -> float:
    return time.perf_counter() * 1000.0


class OverlayWindow(SpriteWindow):
    def __init__(self, mode: str, fps: int) -> None:
        super().__init__(fps=fps)
        self.mode = mode
        self.resolver = ClickResolver(interval_ms=QApplication.doubleClickInterval(), tolerance_px=DRAG_START_PX)
        self.pending = QTimer(self)
        self.pending.setSingleShot(True)
        self.pending.timeout.connect(self._resolve_clicks)
        self.dragging = False
        self.press_global: QPoint | None = None
        self.grab_offset = QPoint(0, 0)
        self.stats = {"toggles": 0, "setmask_calls": 0, "setmask_ms_total": 0.0, "events": 0}
        self._click_through = False

        if mode == "mask":
            t0 = time.perf_counter()
            self.regions = [QRegion(f.mask()) for f in self.frames]   # precomputed once per frame
            print(f"precomputed {len(self.regions)} click-through regions in {(time.perf_counter() - t0) * 1000:.1f} ms")
            self._apply_mask(0)
        else:
            self.poll = QTimer(self)
            self.poll.setTimerType(Qt.TimerType.PreciseTimer)
            self.poll.timeout.connect(self._poll_cursor)
            self.poll.start(16)

        self.report = QTimer(self)
        self.report.timeout.connect(self._print_stats)
        self.report.start(5000)

    # ---- click-through -------------------------------------------------------------------
    def _apply_mask(self, index: int) -> None:
        t0 = time.perf_counter()
        self.setMask(self.regions[index])
        self.stats["setmask_calls"] += 1
        self.stats["setmask_ms_total"] += (time.perf_counter() - t0) * 1000.0

    def on_frame_changed(self, index: int) -> None:
        if self.mode == "mask":
            self._apply_mask(index)

    def _poll_cursor(self) -> None:
        if self.dragging:
            self._set_ct(False)
            return
        local = QCursor.pos() - self.frameGeometry().topLeft()
        inside = 0 <= local.x() < SPRITE_SIZE and 0 <= local.y() < SPRITE_SIZE
        opaque = inside and self.images[self.index].pixelColor(local.x(), local.y()).alpha() > ALPHA_THRESHOLD
        self._set_ct(not opaque)

    def _set_ct(self, enabled: bool) -> None:
        if enabled == self._click_through:
            return
        self._click_through = enabled
        self.stats["toggles"] += 1
        set_click_through(int(self.winId()), enabled)

    # ---- gestures ------------------------------------------------------------------------
    def enterEvent(self, _event) -> None:  # noqa: N802
        print("HOVER  (tail wag #2 would play)")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.RightButton:
            print("RIGHT CLICK -> quit")
            QApplication.quit()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        local = event.position().toPoint()
        if 0 <= local.x() < SPRITE_SIZE and 0 <= local.y() < SPRITE_SIZE:
            if self.images[self.index].pixelColor(local.x(), local.y()).alpha() <= ALPHA_THRESHOLD:
                print(f"WARNING: press received on a TRANSPARENT pixel ({local.x()},{local.y()}): "
                      f"click-through is NOT working there")
        gp = event.globalPosition().toPoint()
        self.press_global = gp
        self.grab_offset = gp - self.frameGeometry().topLeft()
        count = self.resolver.press(now_ms(), gp.x(), gp.y())
        self.pending.stop()
        if count >= 3:
            print("TRIPLE CLICK -> Siren Song (#10)")
            self.resolver.reset()
        else:
            self.pending.start(self.resolver.interval_ms)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if not (event.buttons() & Qt.MouseButton.LeftButton) or self.press_global is None:
            return
        gp = event.globalPosition().toPoint()
        if not self.dragging:
            delta = gp - self.press_global
            if abs(delta.x()) > DRAG_START_PX or abs(delta.y()) > DRAG_START_PX:
                self.dragging = True
                self.pending.stop()
                self.resolver.reset()
                print("DRAG START (#22 dangle)")
        if self.dragging:
            self.move(gp - self.grab_offset)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.dragging:
            self.dragging = False
            print(f"DRAG END at {self.pos().x()},{self.pos().y()}")

    def _resolve_clicks(self) -> None:
        n = self.resolver.resolve()
        print({1: "SINGLE CLICK -> poke", 2: "DOUBLE CLICK"}.get(n, f"{n} clicks"))

    def _print_stats(self) -> None:
        s = self.stats
        avg = s["setmask_ms_total"] / s["setmask_calls"] if s["setmask_calls"] else 0.0
        print(f"[stats] mode={self.mode} click-through toggles={s['toggles']} "
              f"setMask calls={s['setmask_calls']} avg setMask={avg:.3f} ms")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["mask", "toggle"], default="mask")
    ap.add_argument("--fps", type=int, default=24)
    args = ap.parse_args()

    app = QApplication(sys.argv)
    screen = app.primaryScreen()
    print(f"platform={sys.platform} screen={screen.name()} devicePixelRatio={screen.devicePixelRatio()} "
          f"logicalDPI={screen.logicalDotsPerInch():.0f} doubleClickInterval={QApplication.doubleClickInterval()} ms")
    if not IS_WINDOWS and args.mode == "toggle":
        print("NOTE: toggle mode only changes real click-through on Windows.")
    w = OverlayWindow(args.mode, args.fps)
    w.move(200, 200)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()