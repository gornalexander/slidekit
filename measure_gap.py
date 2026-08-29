#!/usr/bin/env python3
"""Measure the gap between the bottom of each takeaway box and the footer.

The takeaway is found by its accent rule (CERN blue, #0033A0) on the left of
the box; the footer by the topmost grey text below it. Distances are converted
from pixels to points using the render resolution, so the numbers are directly
comparable with the .tex lengths.
"""

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

DPI = 150
PT_PER_PX = 72.0 / DPI
ACCENT = (0x00, 0x33, 0xA0)
TOL = 40


def pages(pdf, out="gap"):
    for f in Path(".").glob(f"{out}-*.png"):
        f.unlink()
    subprocess.run(["pdftoppm", "-r", str(DPI), "-png", pdf, out], check=True)
    return sorted(Path(".").glob(f"{out}-*.png"))


def measure(png):
    im = np.array(Image.open(png).convert("RGB")).astype(int)
    h, w, _ = im.shape
    accent = (np.abs(im - np.array(ACCENT)).sum(axis=2) < TOL)
    # the takeaway rule is a tall, narrow run of accent pixels in the lower half
    cols = np.where(accent[h // 2:].sum(axis=0) > 12)[0]
    if len(cols) == 0:
        return None
    rows = np.where(accent[h // 2:, cols[0]])[0]
    if len(rows) == 0:
        return None
    rule_bottom = h // 2 + rows.max()
    # footer: any non-white pixel below the rule
    ink = (im.sum(axis=2) < 720)
    below = np.where(ink[rule_bottom + 2:].sum(axis=1) > 3)[0]
    if len(below) == 0:
        return None
    footer_top = rule_bottom + 2 + below.min()
    return (footer_top - rule_bottom) * PT_PER_PX


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else "main.pdf"
    gaps = []
    for png in pages(pdf):
        g = measure(png)
        if g is not None:
            gaps.append((int(png.stem.split("-")[-1]), g))
    for page, g in gaps:
        print(f"  page {page:2d}: {g:6.1f} pt")
    if gaps:
        v = [g for _, g in gaps]
        print(f"\n{len(v)} takeaways: min {min(v):.1f}  max {max(v):.1f}  "
              f"spread {max(v) - min(v):.1f} pt")


if __name__ == "__main__":
    main()
