"""Spike 5: PDF text extraction with PyMuPDF, including detection of scanned pages (no text layer).

    python spike5_pdf.py --make-samples          # writes sample_text.pdf and sample_scanned.pdf
    python spike5_pdf.py your_notes.pdf more.pdf # analyse real files
"""
from __future__ import annotations

import argparse
import time

try:
    import pymupdf
except ImportError:  # older PyMuPDF versions
    import fitz as pymupdf

TEXT_MIN_CHARS = 50
LOREM = ("The derivative of a function measures its instantaneous rate of change. "
         "The power rule states that d/dx of x^n equals n times x^(n-1). "
         "A limit describes the value a function approaches as the input approaches a point.\n") * 6


def make_samples() -> None:
    doc = pymupdf.open()
    for i in range(3):
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(60, 60, 540, 780), f"Chapter {i + 1}\n\n{LOREM}", fontsize=11)
    doc.save("sample_text.pdf")
    scanned = pymupdf.open()
    for page in doc:
        pix = page.get_pixmap(dpi=100)
        sp = scanned.new_page(width=page.rect.width, height=page.rect.height)
        sp.insert_image(sp.rect, pixmap=pix)
    scanned.save("sample_scanned.pdf")
    print("wrote sample_text.pdf and sample_scanned.pdf")


def analyse(path: str) -> None:
    t0 = time.perf_counter()
    doc = pymupdf.open(path)
    counts = {"text": 0, "scanned": 0, "empty": 0}
    total_chars = 0
    first_text = ""
    for page in doc:
        text = page.get_text("text").strip()
        total_chars += len(text)
        if len(text) >= TEXT_MIN_CHARS:
            counts["text"] += 1
            first_text = first_text or text
        elif page.get_images():
            counts["scanned"] += 1
        else:
            counts["empty"] += 1
    secs = time.perf_counter() - t0
    print(f"\n{path}: {doc.page_count} pages in {secs:.2f} s ({doc.page_count / max(secs, 1e-9):.0f} pages/s)")
    print(f"  text pages={counts['text']}  scanned (image only)={counts['scanned']}  empty={counts['empty']}  chars={total_chars}")
    if first_text:
        print(f"  first text: {first_text[:160]!r}")
    if counts["scanned"]:
        print("  -> image-only pages found: the study tools need OCR for these, or must say so plainly.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--make-samples", action="store_true")
    args = ap.parse_args()
    if args.make_samples:
        make_samples()
        return
    if not args.files:
        ap.error("give at least one PDF, or use --make-samples")
    for f in args.files:
        analyse(f)


if __name__ == "__main__":
    main()
