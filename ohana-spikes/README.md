# Ohana Phase 1 spikes (Windows first, Python / PyQt6)

Six small throwaway scripts that answer the feasibility questions from Section 9.1 of the design doc.
They use an **original placeholder blob** drawn in code, not character art. Nothing here is the real app.

## Setup (Windows, PowerShell, inside this folder)

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

## Run order and what each one answers

| Script | Question it answers | Command |
|---|---|---|
| spike1_overlay.py | Does the transparent topmost window click through on empty pixels? Do click, drag and triple-click feel right at your DPI? Which method is better, mask or toggle? | `python spike1_overlay.py --mode mask` then `--mode toggle` |
| spike2_window_poll.py | What does foreground-window polling cost, and can we tell a PDF viewer from a distraction? | `python spike2_window_poll.py --hz 5 --seconds 30` |
| spike3_audio_loopback.py | Can we read system audio, and does tempo separate lo-fi from upbeat? | `python spike3_audio_loopback.py --seconds 24` (run once per music type) |
| spike4_tts.py | Is Windows speech good enough, and can playback be stopped mid-sentence? | `python spike4_tts.py` |
| spike5_pdf.py | Does PDF text extraction work, and can we detect scanned pages? | `python spike5_pdf.py --make-samples` then `python spike5_pdf.py your_notes.pdf` |
| spike6_resources.py | Idle CPU and RAM with one and two characters | `python spike6_resources.py --characters 1` then `--characters 2`, and `--fps 60` |

## Spike 1 checklist (the important one)

1. Click the blob once: expect `SINGLE CLICK -> poke` after about half a second.
2. Triple-click quickly: expect `TRIPLE CLICK -> Siren Song (#10)` with no poke before it.
3. Drag it: expect `DRAG START` and `DRAG END`.
4. Click the empty corners of the 256x256 square with another window behind it: does that window get the click?
5. Note flicker, lag, or blurry edges, and whether anything differs between your monitors or DPI settings.
6. Right-click the blob to quit.

## What to send back

Paste the terminal output of each script, plus anything that looked wrong. Mention your Windows version,
Python version, monitor count and display scaling (for example 150%).

## What has and has not been verified

- Verified here (Linux, headless): the click-resolver and tempo/mood logic (7 passing tests, `pytest tests`), the PDF
  extraction and scanned-page detection, the gesture wiring in spike 1, and that spike 6 runs.
- NOT verified: anything Windows-specific. spike2 and spike3 and the Win32 click-through toggle in spike1 have never
  been run, and library calls (PyAudioWPatch, pyttsx3) are from my knowledge of their APIs. Expect small fixes.
- The headless CPU/RAM numbers from spike 6 mean nothing for your machine. Run it on Windows.

## Tests

    pytest tests
