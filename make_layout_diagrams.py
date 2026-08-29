#!/usr/bin/env python3
"""Draw the layout diagrams for README.md.

Every number here is read from the same source as slidekit.sty, so the
pictures cannot drift away from the package: the frame geometry is what a
compiled probe reported, and the derived lengths use the package's own
formulas. Re-run after changing a constant.

    python make_layout_diagrams.py
"""

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

from skslots import use_slide_style

# Measured from a compiled probe of aspectratio=169, 11pt, metropolis.
PAPER_W, PAPER_H = 455.244, 256.075
TEXT_W, TEXT_H = 398.3386, 230.4028

INK, ACCENT, MUTED, TINT = "#131C26", "#0033A0", "#6B7783", "#EEF3F9"
FIG_FILL, EDGE = "#DCE4F2", "#B8C4DA"


def constants():
    """Read the four constants out of slidekit.sty rather than repeating them."""
    src = Path(__file__).with_name("slidekit.sty").read_text()

    def length(name, unit):
        m = re.search(rf"\\setlength\{{\\{name}\}}\{{([0-9.]+){unit}\}}", src)
        if not m:
            raise SystemExit(f"cannot find \\{name} in slidekit.sty")
        return float(m.group(1))

    body_frac = float(re.search(r"\\setlength\{\\skBodyHeight\}\{([0-9.]+)\\textheight\}",
                                src).group(1))
    return dict(
        gutter=length("skGutter", r"\\textwidth") * TEXT_W,
        item_sep=length("skItemSep", "pt"),
        foot_gap=length("skFootGap", "pt"),
        gap=length("skGap", "pt"),
        body=body_frac * TEXT_H,
        body_frac=body_frac,
    )


def frame(ax, x, y, w, h, fill="white", edge=EDGE, lw=1.0, z=1, **kw):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=edge,
                           linewidth=lw, zorder=z, **kw))


def dim(ax, x0, x1, y, label, vertical=False, colour=ACCENT, pad=4, size=7):
    """A dimension line with its measurement."""
    a, b = ((y, x0), (y, x1)) if vertical else ((x0, y), (x1, y))
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>", mutation_scale=6,
                                 color=colour, linewidth=0.8, zorder=6,
                                 shrinkA=0, shrinkB=0))
    if vertical:
        ax.text(y - pad, (x0 + x1) / 2, label, ha="right", va="center",
                rotation=90, color=colour, fontsize=size, zorder=6)
    else:
        ax.text((x0 + x1) / 2, y + pad, label, ha="center", va="bottom",
                color=colour, fontsize=size, zorder=6)


def base_axes(title, w=PAPER_W, h=PAPER_H, extra_left=0, extra_bottom=0):
    fig, ax = plt.subplots(figsize=(w / 72 * 1.6, h / 72 * 1.6))
    ax.set_xlim(-34 - extra_left, w + 12)
    ax.set_ylim(-16 - extra_bottom, h + 30)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=10, color=INK, loc="left", pad=6)
    return fig, ax


def paper_and_text(ax, c):
    """The page, the text block, the frametitle band and the footer."""
    mx, my = (PAPER_W - TEXT_W) / 2, (PAPER_H - TEXT_H) / 2
    frame(ax, 0, 0, PAPER_W, PAPER_H, fill="white", edge=MUTED, lw=1.2)
    frame(ax, mx, my, TEXT_W, TEXT_H, fill=TINT, edge=EDGE)
    title_h = TEXT_H - c["body"]
    frame(ax, mx, my + c["body"], TEXT_W, title_h, fill="#FFFFFF", edge=EDGE)
    ax.text(mx + 6, my + c["body"] + title_h / 2, "frametitle", va="center",
            fontsize=7.5, color=INK, zorder=5)
    return mx, my


def diagram_frame(c):
    fig, ax = base_axes("Frame anatomy — aspectratio=169, 11pt, metropolis")
    mx, my = paper_and_text(ax, c)

    ax.text(mx + TEXT_W / 2, my + c["body"] / 2,
            r"body — \skBodyHeight" + f"\n{c['body_frac']}" + r"$\times$\textheight"
            + f" = {c['body']:.1f} pt",
            ha="center", va="center", fontsize=8, color=INK, zorder=5)

    dim(ax, 0, PAPER_W, PAPER_H + 8, f"paper {PAPER_W:.1f} pt")
    dim(ax, mx, mx + TEXT_W, my - 12, rf"\textwidth  {TEXT_W:.1f} pt")
    dim(ax, my, my + TEXT_H, mx - 10, rf"\textheight  {TEXT_H:.1f} pt", vertical=True)
    dim(ax, my, my + c["body"], mx - 26, f"body {c['body']:.1f} pt", vertical=True)

    ax.text(mx, -12, "0.84 is the largest value that compiles clean; "
                     "0.86 overflows by 1.65 pt",
            fontsize=7, color=MUTED, va="top")
    fig.savefig("docs/layout-frame.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def diagram_slots(c):
    g = c["gutter"]
    half = (TEXT_W - g) / 2
    wide = 0.6 * (TEXT_W - g)
    narrow = TEXT_W - g - wide
    rows = [("\\skwidenarrow", [(wide, "\\skColWide"), (narrow, "\\skColNarrow")]),
            ("\\sknarrowwide", [(narrow, "\\skColNarrow"), (wide, "\\skColWide")]),
            ("\\skhalves", [(half, "\\skColHalf"), (half, "\\skColHalf")])]

    row_h, pitch = 46, 66
    fig, ax = base_axes("Column slots — every width derives from one gutter",
                        w=TEXT_W, h=pitch * len(rows) + 6)
    ax.set_xlim(-14, TEXT_W + 90)
    ax.set_ylim(-26, pitch * len(rows) + 10)

    for i, (name, cols) in enumerate(rows):
        y = (len(rows) - 1 - i) * pitch
        x = 0.0
        for w, label in cols:
            frame(ax, x, y, w, row_h, fill=FIG_FILL, edge=EDGE)
            ax.text(x + w / 2, y + row_h / 2, f"{label}\n{w:.1f} pt", ha="center",
                    va="center", fontsize=7.5, color=INK, zorder=5)
            x += w + g
        frame(ax, cols[0][0], y, g, row_h, fill="#F6D9D4", edge="#E0B4AC")
        ax.text(TEXT_W + 8, y + row_h / 2, name, va="center", fontsize=8,
                color=ACCENT, family="monospace", zorder=5)

    y0 = (len(rows) - 1) * pitch
    dim(ax, wide, wide + g, y0 + row_h + 4, f"\\skGutter  {g:.1f} pt", pad=2)
    dim(ax, 0, TEXT_W, -16, rf"\textwidth  {TEXT_W:.1f} pt")
    ax.text(0, -24, "widths sum to \\textwidth minus one gutter, so the "
                    "separation is exactly \\skGutter on every frame",
            fontsize=7, color=MUTED, va="top")
    fig.savefig("docs/layout-slots.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def diagram_figtakeaway(c):
    fig, ax = base_axes(r"\skfigtakeaway — the takeaway is measured, "
                        "the figure gets the remainder", extra_bottom=16)
    ax.set_xlim(-34, PAPER_W + 120)
    mx, my = paper_and_text(ax, c)

    tk_h = 30.0
    fig_h = c["body"] - tk_h - c["gap"] - c["foot_gap"]
    y_fig = my + c["foot_gap"] + tk_h + c["gap"]

    frame(ax, mx, y_fig, TEXT_W, fig_h, fill=FIG_FILL, edge=EDGE, z=3)
    ax.text(mx + TEXT_W / 2, y_fig + fig_h / 2,
            "figure — bounded on BOTH axes,\n"
            f"given the {fig_h:.1f} pt that are left",
            ha="center", va="center", fontsize=8, color=INK, zorder=5)

    y_tk = my + c["foot_gap"]
    frame(ax, mx, y_tk, TEXT_W, tk_h, fill="white", edge=EDGE, z=3)
    ax.add_patch(Rectangle((mx, y_tk), 2.2, tk_h, facecolor=ACCENT,
                           edgecolor="none", zorder=4))
    ax.text(mx + 10, y_tk + tk_h / 2,
            r"takeaway — its height is measured with \ht and \dp",
            va="center", fontsize=8, color=INK, zorder=5)

    # Leader lines out to the right; the gaps are 8 pt and too thin to label
    # in place at this scale.
    for y0, y1, label in [(y_tk + tk_h, y_fig, f"\\skGap  {c['gap']:.0f} pt"),
                          (my, y_tk, f"\\skFootGap  {c['foot_gap']:.0f} pt")]:
        ymid = (y0 + y1) / 2
        ax.plot([mx + TEXT_W, PAPER_W + 12], [ymid, ymid], color=ACCENT,
                linewidth=0.6, zorder=6)
        ax.text(PAPER_W + 15, ymid, label, va="center", fontsize=7,
                color=ACCENT, zorder=6)

    dim(ax, my, my + c["body"], mx - 12, f"body {c['body']:.1f} pt", vertical=True)
    ax.text(0, -22,
            "a longer takeaway shrinks the figure instead of pushing it off the "
            "slide — there is no tuning constant to get wrong",
            fontsize=7, color=MUTED, va="top")
    fig.savefig("docs/layout-figtakeaway.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def diagram_type(c):
    """The three families and the size scale, set in the actual fonts."""
    from matplotlib import font_manager
    plex = Path("/usr/local/texlive/2024/texmf-dist/fonts/opentype/ibm/plex")
    if plex.is_dir():
        for otf in plex.glob("IBMPlex*-*.otf"):
            font_manager.fontManager.addfont(str(otf))
    head, body, mono = "Helvetica Neue", "IBM Plex Sans", "IBM Plex Mono"

    # (sample, pt on the slide, family, weight, where it is used)
    scale = [
        ("Presentation title",            25,   head, "medium", r"\title  — Helvetica Neue Medium"),
        ("A frame title is an assertion", 14.4, head, "bold",   r"frametitle, \Large bold"),
        ("14.98 mm",                      20,   body, "bold",   r"\stat — the headline number"),
        ("Body text and bullets",         11,   body, "normal", "document base size"),
        ("One-sentence takeaway",         10,   body, "normal", r"\takeaway, \small"),
        ("supporting bullet",             9,    body, "normal", r"\footnotesize; also figure labels"),
        ("dense constraint list",         8,    body, "normal", r"\scriptsize"),
        ("rematch2026_s4v3local",         9,    mono, "normal", r"\texttt — data, paths, knob names"),
        ("SHORT TITLE            12 / 23", 8,   mono, "normal", "footer"),
    ]

    fig, ax = plt.subplots(figsize=(7.6, 5.6))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    ax.set_title("Type — three families, one scale", fontsize=10, color=INK,
                 loc="left", pad=10)

    y, step = 92.0, 8.6
    for sample, pt, fam, weight, where in scale:
        ax.text(2, y, sample, fontsize=pt * 0.62, family=fam, weight=weight,
                color=INK, va="center")
        ax.text(52, y, f"{pt:g} pt", fontsize=7.5, family=body, color=ACCENT,
                va="center")
        ax.text(61, y, where, fontsize=7.5, family=body, color=MUTED, va="center")
        y -= step

    ax.text(2, y - 1, "Headings are Helvetica Neue (macOS); body and data are "
                      "IBM Plex Sans / Mono, both shipped with TeX Live.",
            fontsize=7.5, family=body, color=MUTED, va="top")
    ax.text(2, y - 6, "Figures are authored at their slot's physical size, so "
                      "LaTeX never scales them and 9 pt in matplotlib is 9 pt "
                      "on the slide.",
            fontsize=7.5, family=body, color=MUTED, va="top")

    swatches = [("ink", INK), ("body", "#3C4854"), ("muted", MUTED),
                ("accent", ACCENT), ("tint", TINT)]
    for i, (name, colour) in enumerate(swatches):
        x = 2 + i * 15
        ax.add_patch(Rectangle((x, y - 22), 12, 5, facecolor=colour,
                               edgecolor=EDGE, linewidth=0.5))
        ax.text(x, y - 23.5, f"{name}  {colour}", fontsize=6.5, family=mono,
                color=MUTED, va="top")

    fig.savefig("docs/type-scale.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    Path("docs").mkdir(exist_ok=True)
    use_slide_style()
    matplotlib.rcParams["axes.grid"] = False
    c = constants()
    print("constants read from slidekit.sty: "
          + ", ".join(f"{k}={v:.2f}" for k, v in c.items()))
    diagram_frame(c)
    diagram_slots(c)
    diagram_figtakeaway(c)
    diagram_type(c)
    print("wrote docs/layout-frame.png, docs/layout-slots.png, "
          "docs/layout-figtakeaway.png, docs/type-scale.png")
