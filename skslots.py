"""Figure sizing and typography matched to the CERN-modern beamer deck.

A figure is authored at the physical size of the slot it will occupy, so
LaTeX never scales it. Then a point is a point: 9 pt in matplotlib is 9 pt
on the projected slide, and figure text matches slide text.

Usage:
    from skslots import use_slide_style, slot_figure
    use_slide_style()
    fig, ax = slot_figure("wide", takeaway=True)
    ...
    fig.savefig("losses.png", dpi=300)

Slot names correspond to slidekit.sty macros:
    full    \\skfigalone / \\skfigfull      (whole text width)
    wide    \\skwidenarrow first column     (0.58)
    narrow  \\skwidenarrow second column    (0.38)
    half    \\skhalves / \\sktwofigs        (0.48)
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager

# Frame geometry of the deck, measured from a compiled probe:
#   \textwidth  = 398.3386 pt, \textheight = 230.4028 pt   (TeX pt = 1/72.27 in)
_TEX_PT = 1 / 72.27
TEXT_W_IN = 398.3386 * _TEX_PT   # 5.512 in
TEXT_H_IN = 230.4028 * _TEX_PT   # 3.188 in

# Height budgets, mirroring \skFigH and \skFigHT in slidekit.sty.
_H_ALONE = 0.70
_H_TAKEAWAY = 0.54

# Column fractions, mirroring \skWide, \skNarrow, \skHalf.
_WIDTH_FRACTION = {"full": 1.00, "wide": 0.58, "narrow": 0.38, "half": 0.48}

_PLEX_DIR = Path("/usr/local/texlive/2024/texmf-dist/fonts/opentype/ibm/plex")


def _register_plex():
    """Make the deck's body font available to matplotlib, if TeX Live has it."""
    if not _PLEX_DIR.is_dir():
        return False
    found = False
    for otf in _PLEX_DIR.glob("IBMPlexSans-*.otf"):
        font_manager.fontManager.addfont(str(otf))
        found = True
    return found


def use_slide_style():
    """Apply the slide typography. Call once before creating figures."""
    family = "IBM Plex Sans" if _register_plex() else "Helvetica Neue"
    style = Path(__file__).with_name("slides.mplstyle")
    if style.is_file():
        plt.style.use(str(style))
    matplotlib.rcParams["font.family"] = family
    return family


def slot_size(name, takeaway=False):
    """Physical size in inches of a slidekit slot."""
    try:
        frac = _WIDTH_FRACTION[name]
    except KeyError:
        raise ValueError(
            f"unknown slot {name!r}; expected one of {sorted(_WIDTH_FRACTION)}"
        ) from None
    height = (_H_TAKEAWAY if takeaway else _H_ALONE) * TEXT_H_IN
    return frac * TEXT_W_IN, height


def slot_figure(name, takeaway=False, **kwargs):
    """A figure sized exactly for its slot, so LaTeX scales it by 1.0."""
    return plt.subplots(figsize=slot_size(name, takeaway), **kwargs)


if __name__ == "__main__":
    print(f"font: {use_slide_style()}")
    for slot in _WIDTH_FRACTION:
        for tk in (False, True):
            w, h = slot_size(slot, tk)
            print(f"  {slot:7s} takeaway={str(tk):5s} {w:5.3f} x {h:5.3f} in")
