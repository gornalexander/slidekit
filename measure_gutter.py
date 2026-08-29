#!/usr/bin/env python3
"""Measure the widest vertical white channel between the two columns.

Looks only at the band between the title rule and the takeaway, so the full
width rule and the footer do not close the channel. Reports the gap in points
and where its edges sit, which is what tells you whether the space comes from
the gutter itself or from slack left inside a column.
"""

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

DPI = 150
PT = 72.0 / DPI


def channel(png):
    im = np.array(Image.open(png).convert("L"))
    h, w = im.shape
    band = im[int(0.18 * h):int(0.78 * h), :]
    empty = (band > 245).all(axis=0)
    # widest run of empty columns that does not touch either page edge
    best, run, start = (0, 0, 0), 0, 0
    for x in range(w):
        if empty[x]:
            if run == 0:
                start = x
            run += 1
        else:
            if run > best[0] and start > 0.12 * w and x < 0.92 * w:
                best = (run, start, x)
            run = 0
    return best


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else "main.pdf"
    for f in Path(".").glob("gut-*.png"):
        f.unlink()
    subprocess.run(["pdftoppm", "-r", str(DPI), "-png", pdf, "gut"], check=True)
    for png in sorted(Path(".").glob("gut-*.png")):
        run, a, b = channel(png)
        if run * PT > 12:
            print(f"  page {png.stem.split('-')[-1]}: gap {run * PT:5.1f} pt "
                  f"({a * PT:.0f} pt to {b * PT:.0f} pt across the page)")


if __name__ == "__main__":
    main()
