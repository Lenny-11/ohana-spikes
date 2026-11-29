"""Spike 3 (Windows only): WASAPI loopback loudness and tempo estimate. Audio is analysed in memory
and never written to disk.

    python spike3_audio_loopback.py --seconds 24 --window 8

Play a slow lo-fi track for one run and an upbeat track for another, and compare the printed mood.
"""
from __future__ import annotations

import argparse
import sys
import time

if sys.platform != "win32":
    sys.exit("spike3 needs Windows (WASAPI loopback).")

import numpy as np
import psutil

try:
    import pyaudiowpatch as pyaudio
except ImportError:
    sys.exit("Install PyAudioWPatch:  pip install PyAudioWPatch")

from tempo import estimate_bpm, mood_from, rms_dbfs


def find_loopback(p):
    wasapi = p.get_host_api_info_by_type(pyaudio.paWASAPI)
    speakers = p.get_device_info_by_index(wasapi["defaultOutputDevice"])
    if speakers.get("isLoopbackDevice"):
        return speakers
    for lb in p.get_loopback_device_info_generator():
        if speakers["name"] in lb["name"]:
            return lb
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=24.0)
    ap.add_argument("--window", type=float, default=8.0)
    args = ap.parse_args()

    p = pyaudio.PyAudio()
    dev = find_loopback(p)
    if dev is None:
        sys.exit("No loopback device found for the default output.")
    rate, channels = int(dev["defaultSampleRate"]), int(dev["maxInputChannels"])
    print(f"Loopback device: {dev['name']}  rate={rate}  channels={channels}")

    me = psutil.Process()
    me.cpu_percent(None)
    stream = p.open(format=pyaudio.paInt16, channels=channels, rate=rate, frames_per_buffer=1024,
                    input=True, input_device_index=dev["index"])
    try:
        done = 0.0
        while done < args.seconds:
            chunks, need = [], int(rate * args.window)
            got = 0
            while got < need:
                data = stream.read(1024, exception_on_overflow=False)
                chunks.append(data)
                got += 1024
            raw = np.frombuffer(b"".join(chunks), dtype=np.int16).reshape(-1, channels).astype(np.float32) / 32768.0
            mono = raw.mean(axis=1)
            level = rms_dbfs(mono)
            bpm = estimate_bpm(mono, rate)
            mood = mood_from(level, bpm)
            bpm_txt = f"{bpm[0]:.0f} BPM (confidence {bpm[1]:.2f})" if bpm else "no rhythm found"
            print(f"window {done:4.0f}-{done + args.window:.0f}s  level={level:6.1f} dBFS  tempo={bpm_txt}  -> mood={mood}")
            done += args.window
    finally:
        stream.stop_stream()
        stream.close()
        p.terminate()
    print(f"this script's CPU over the run: {me.cpu_percent(None):.1f}% of one core")


if __name__ == "__main__":
    main()
