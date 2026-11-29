"""Spike 4 (Windows): local text-to-speech with pyttsx3. Checks init time, voices, full playback and
interrupting mid-sentence (needed for a stop button). pyttsx3 has no pause/resume API; if the design
needs that, this spike's result is the reason to evaluate another route.

    python spike4_tts.py
"""
from __future__ import annotations

import time

import pyttsx3

SAMPLE = ("Welcome to Ohana. Today we will review chapter three. "
          "Derivatives measure how fast a quantity changes. Take a breath, you are doing great.")


def main() -> None:
    t0 = time.perf_counter()
    engine = pyttsx3.init()
    print(f"init: {(time.perf_counter() - t0) * 1000:.0f} ms")

    voices = engine.getProperty("voices")
    print(f"{len(voices)} voices installed:")
    for v in voices:
        print(f"  - {v.name}  ({v.id})")
    print(f"default rate: {engine.getProperty('rate')} words/min, volume: {engine.getProperty('volume')}")

    print("\nTest A: speak the whole sample.")
    t0 = time.perf_counter()
    engine.say(SAMPLE)
    engine.runAndWait()
    print(f"finished in {time.perf_counter() - t0:.1f} s")

    print("\nTest B: stop after 6 words (simulates a Stop button).")
    state = {"words": 0}

    def on_word(name, location, length):
        state["words"] += 1
        if state["words"] >= 6:
            engine.stop()

    token = engine.connect("started-word", on_word)
    t0 = time.perf_counter()
    engine.say(SAMPLE)
    engine.runAndWait()
    engine.disconnect(token)
    print(f"stopped after {state['words']} words in {time.perf_counter() - t0:.1f} s "
          f"(full sample is about {len(SAMPLE.split())} words)")
    print("\nReport: voice quality, whether Test B stopped cleanly, and whether you need pause/resume.")


if __name__ == "__main__":
    main()
