"""Spike 4b (Windows): text-to-speech through the Windows SAPI object directly, with pause, resume,
stop, repeat, and word-position tracking. Written because pyttsx3 (spike 4) could not be stopped
mid-sentence reliably.

    python spike4b_sapi.py

Listen for: does it pause and resume cleanly, does it stop when told, does the second reading work,
and does the printed word position advance while it speaks (that powers a reading-progress highlight).
"""
from __future__ import annotations

import sys
import time

if sys.platform != "win32":
    sys.exit("spike4b needs Windows (SAPI).")

try:
    import win32com.client
except ImportError:
    sys.exit("Install pywin32:  python -m pip install pywin32")

SAMPLE = ("Welcome to Ohana. Today we will review chapter three. "
          "Derivatives measure how fast a quantity changes. Take a breath, you are doing great.")

ASYNC, PURGE = 1, 2           # SpeechVoiceSpeakFlags: SVSFlagsAsync, SVSFPurgeBeforeSpeak
DONE, SPEAKING = 1, 2         # SpeechRunState: SRSEDone, SRSEIsSpeaking


def wait_done(voice, label: str, max_s: float = 30.0) -> float:
    t0 = time.perf_counter()
    while voice.Status.RunningState != DONE and time.perf_counter() - t0 < max_s:
        time.sleep(0.05)
    secs = time.perf_counter() - t0
    print(f"  {label}: finished after {secs:.1f} s")
    return secs


def main() -> None:
    t0 = time.perf_counter()
    voice = win32com.client.Dispatch("SAPI.SpVoice")
    print(f"init: {(time.perf_counter() - t0) * 1000:.0f} ms")
    voices = voice.GetVoices()
    print(f"{voices.Count} voices:")
    for i in range(voices.Count):
        print(f"  - {voices.Item(i).GetDescription()}")

    print("\nTest A: speak the sample asynchronously, printing word position.")
    voice.Speak(SAMPLE, ASYNC)
    last = -1
    t0 = time.perf_counter()
    while voice.Status.RunningState != DONE and time.perf_counter() - t0 < 30:
        pos = voice.Status.InputWordPosition
        if pos != last:
            last = pos
            print(f"  word position {pos} (len {voice.Status.InputWordLength})")
        time.sleep(0.2)
    print(f"  finished after {time.perf_counter() - t0:.1f} s")

    print("\nTest B: pause after 2 s, resume after 2 more seconds.")
    voice.Speak(SAMPLE, ASYNC | PURGE)
    time.sleep(2.0)
    voice.Pause()
    print("  paused (silence expected for 2 s)")
    time.sleep(2.0)
    voice.Resume()
    print("  resumed")
    wait_done(voice, "after resume")

    print("\nTest C: stop after 2 s (purge).")
    voice.Speak(SAMPLE, ASYNC | PURGE)
    time.sleep(2.0)
    voice.Speak("", ASYNC | PURGE)
    time.sleep(0.3)
    print(f"  state after stop: {'done' if voice.Status.RunningState == DONE else 'STILL SPEAKING'}")

    print("\nTest D: speak it again, to confirm repeat playback works.")
    voice.Speak(SAMPLE, ASYNC | PURGE)
    wait_done(voice, "repeat reading")
    print("\nReport which tests sounded right, and how the voice quality feels for study notes.")


if __name__ == "__main__":
    main()