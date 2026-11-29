"""Spike 2 (Windows only): active-window polling cost and a first study/distraction rule check.

    python spike2_window_poll.py --hz 5 --seconds 30

Switch between a PDF viewer, a browser and other apps while it runs. It prints an event each time the
foreground window changes, plus timing for the poll itself and for a full EnumWindows pass.
"""
from __future__ import annotations

import argparse
import statistics
import sys
import time

if sys.platform != "win32":
    sys.exit("spike2 needs Windows (Win32 API).")

import ctypes
from ctypes import wintypes

import psutil

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]

# PROPOSED starter rules; real ones become user-editable settings (design doc section 3.2 / Focus Guardian).
STUDY_HINTS = (".pdf", "acrobat", "sumatra", "foxit")
DISTRACTION_HINTS = ("youtube", "netflix", "twitch", "tiktok", "instagram", "facebook")

_proc_cache: dict[int, str] = {}


def process_name(pid: int) -> str:
    if pid not in _proc_cache:
        try:
            _proc_cache[pid] = psutil.Process(pid).name()
        except psutil.Error:
            _proc_cache[pid] = "?"
    return _proc_cache[pid]


def window_info(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return buf.value, process_name(pid.value), (rect.left, rect.top, rect.right, rect.bottom)


def foreground():
    hwnd = user32.GetForegroundWindow()
    return (hwnd, *window_info(hwnd)) if hwnd else None


def enum_visible_titled() -> int:
    count = 0

    def cb(hwnd, _lparam):
        nonlocal count
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            window_info(hwnd)
            count += 1
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return count


def classify(title: str, proc: str) -> str:
    text = f"{title} {proc}".lower()
    if any(h in text for h in STUDY_HINTS):
        return "STUDY_DOCUMENT"
    if any(h in text for h in DISTRACTION_HINTS):
        return "DISTRACTION"
    return "OTHER"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hz", type=float, default=5.0)
    ap.add_argument("--seconds", type=float, default=30.0)
    args = ap.parse_args()

    me = psutil.Process()
    me.cpu_percent(None)
    poll_ms: list[float] = []
    last_key = None
    end = time.perf_counter() + args.seconds
    period = 1.0 / args.hz
    print(f"Polling foreground window at {args.hz} Hz for {args.seconds} s. Switch windows now.")
    while time.perf_counter() < end:
        t0 = time.perf_counter()
        info = foreground()
        poll_ms.append((time.perf_counter() - t0) * 1000.0)
        if info:
            hwnd, title, proc, rect = info
            key = (hwnd, title)
            if key != last_key:
                last_key = key
                print(f"ActiveWindowChanged -> {classify(title, proc):15s} proc={proc:20s} rect={rect} title={title[:60]!r}")
        time.sleep(max(0.0, period - (time.perf_counter() - t0)))

    t0 = time.perf_counter()
    n = enum_visible_titled()
    enum_ms = (time.perf_counter() - t0) * 1000.0
    poll_ms.sort()
    p95 = poll_ms[int(len(poll_ms) * 0.95) - 1] if len(poll_ms) > 1 else poll_ms[0]
    print("\n--- results ---")
    print(f"foreground poll: mean={statistics.mean(poll_ms):.3f} ms  p95={p95:.3f} ms  samples={len(poll_ms)}")
    print(f"EnumWindows pass over {n} visible titled windows: {enum_ms:.1f} ms (one pass)")
    print(f"this script's CPU over the run: {me.cpu_percent(None):.1f}% of one core")


if __name__ == "__main__":
    main()
