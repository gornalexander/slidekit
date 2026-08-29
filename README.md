# slidekit

A layout contract for the CERN-modern beamer deck, plus the tools that check
it. Written while correcting a real 25-slide talk, which it took from 20
geometry defects to 0.

The idea: a slide deck drifts because every frame invents its own geometry and
the errors are invisible until someone looks. Here the geometry lives in four
constants, the ways of getting it wrong are not expressible, and three small
scripts measure what the eye cannot.

## Layout at a glance

Every number below is read out of `slidekit.sty` by
`make_layout_diagrams.py`, so the pictures cannot drift away from the package.
Re-run it after changing a constant.

### The frame

![frame anatomy](docs/layout-frame.png)

The page is 455.2 × 256.1 pt, the text block 398.3 × 230.4 pt. What a titled
frame can actually hold is `\skBodyHeight` = 193.5 pt, found by bisection:
0.84 compiles clean, 0.86 overflows by 1.65 pt.

### The column slots

![column slots](docs/layout-slots.png)

Three slots, one gutter. The widths are derived from `\skGutter` and always
sum to `\textwidth` minus one gutter, so the separation is identical on every
frame — no hand-picked 0.52/0.44 on one slide and 0.56/0.4 on the next.

### Figure above a takeaway

![figure and takeaway](docs/layout-figtakeaway.png)

`\skfigtakeaway` measures the takeaway with `\ht`/`\dp` and hands the figure
whatever is left, so a three-line takeaway shrinks the figure rather than
pushing it off the bottom of the slide.

### Type

![type scale](docs/type-scale.png)

Headings in Helvetica Neue, body and data in IBM Plex Sans and Mono. Figures
are authored at their slot's physical size, so LaTeX never rescales them and
9 pt in matplotlib is 9 pt on the projected slide.

## The four constants

All in `slidekit.sty`, all applied deck-wide:

| constant | default | what it sets |
|---|---|---|
| `\skGutter` | `0.05\textwidth` (19.9 pt) | horizontal space between columns |
| `\skItemSep` | `4pt` | vertical space between list items |
| `\skFootGap` | `8pt` | takeaway box to the footer |
| `\skGap` | `8pt` | figure to the takeaway below it |

Column widths are **derived** from `\skGutter` and always sum to `\textwidth`
minus one gutter, so the separation is exactly `\skGutter` on every frame.
`\skColWide`/`\skColNarrow` split what is left 60/40; `\skColHalf` splits it
evenly. Change one number, the whole deck moves.

`\skBodyHeight` is the usable height inside a titled frame, `0.84\textheight`,
found by bisection: 0.84 compiles clean, 0.86 overflows by 1.65 pt.

## Usage

```latex
\usepackage{slidekit}          % after the theme
```

```latex
\begin{frame}[b]{Both families converge once the constraint is shared}
  \skwidenarrow[c]{\skfig{losses.png}}{Supporting text.}
\end{frame}

\begin{frame}[b]{The beamlet does not fit the reference optics}
  \skfigtakeaway{beamlet.png}{One sentence saying what follows from it.}
\end{frame}
```

Slots: `\skwidenarrow`, `\sknarrowwide`, `\skhalves`, `\sktwofigs`,
`\skfigalone`, `\skfigtakeaway`, `\sktakeawaybottom`. The optional first
argument of the column slots is the beamer alignment (`T` default, `c` to
centre).

**Frames that end with a takeaway need `[b]`.** beamer sets a frame body to
its natural height, so a `\vfill` inside has no slack to take up and cannot
push anything down; without `[b]` the gap to the footer floats with the amount
of content on the slide.

## Why overflow stops being reachable

- `\skfig` constrains **both** axes with `keepaspectratio`. `width=\textwidth`
  alone leaves the height unbounded, which is what pushes tall figures off the
  slide. It also centres the figure with `\makebox`, because a
  height-constrained figure comes out narrower than its column and would
  otherwise sit flush left.
- `\skfigtakeaway` measures the takeaway box and gives the figure the
  remainder, so a longer takeaway shrinks the figure instead of pushing it off
  the bottom. No tuning constant to get wrong.
- Assembly happens inside `\vbox{\offinterlineskip ...}`: interline glue is
  invisible to `\ht`/`\dp` and was costing a stubborn 1.18 pt.
- Centring uses `\hfil`, never `\hss`. `\hss` shrinks infinitely and would
  hide a too-wide box instead of letting the compiler report it.

## Two beamer traps this works around

**The takeaway box.** The deck's `\takeaway` sets `text width=0.97\textwidth`
and then adds `inner xsep` on top, so the node ends up 11.25 pt past the right
margin — on twelve frames of that deck, invisibly. `\sktakeawaybox`
subtracts the padding from the text width instead, in absolute units so it
cannot drift with the ambient font size.

**List spacing.** Neither documented route works under metropolis:
`\AtBeginEnvironment{itemize}` runs before `\list` installs the parameters,
and beamer's `itemize/enumerate body begin` template fires before it too —
both hooks run (checked with `\typeout`) and `\itemsep` still comes back as
metropolis's 3 pt. Patching `\list` itself does work and destroys the deck
(288 errors), because beamer builds columns and blocks on `\list`. Appending
to `\itemize` puts the assignment after its own `\list` call and touches
nothing else.

## The tools

```
python check_slides.py main.tex        # overfull boxes, mapped to frames
python measure_gap.py main.pdf         # takeaway box to footer, per page
python measure_gutter.py main.pdf      # the white channel between columns
python make_layout_diagrams.py         # regenerate the pictures above
```

`check_slides.py` exits non-zero when it finds a defect, so it can gate a
build. `skslots.py` and `slides.mplstyle` size matplotlib figures to the
physical size of the slot they will occupy, so LaTeX scales them by 1.0 and
9 pt in the figure is 9 pt on the slide.

## What the tools cannot do

Three limits, all found the hard way:

1. **They miss content that disappears.** A brace group opening a frame body
   is swallowed by beamer as the frame *subtitle*. Two lines vanished from a
   deck and the log said nothing. A `pdftotext` word-level diff against the
   previous PDF is the check that catches this, and it belongs beside the log
   parser.
2. **They over-report.** metropolis's title page overruns its frame by 15.6 pt
   whatever the content, and `\titlegraphic` stacks its full height on top
   with no reserve — 64.6 pt in total, and nothing is clipped in the render.
   An overfull box is a signal to look, not a verdict.
3. **They cannot tell you what is too small.** An attempt to maximise figure
   height budgets automatically reported gains up to "+102%" while the
   rendered figures did not move by a pixel: the budgets were not the binding
   constraint, the column widths were. Measure the placed images
   (`pdfimages -list`), not the parameters in the source.

## example/

`test_old.tex` and `test_new.tex` are the same three slides with the same
figures, before and after: 3 overfull boxes (one of 998 pt) against 0.
`stress.tex` puts every slot through every aspect ratio (3:9, 4:1, 1:1) with
takeaways of one to five lines — 14 frames, zero defects. `demo.tex` shows
figures authored at slot size through `skslots.py`.

The rendered PDFs are committed, so the before/after is visible without a
LaTeX install. To rebuild from inside `example/`:

```
ln -sf ../slidekit.sty slidekit.sty
xelatex demo.tex && python ../check_slides.py demo.tex
```

## Relation to the scientific-slides skill

This repository is the single source. It is deliberately **not** copied into
`~/.claude/skills/scientific-slides` — that skill is a plain directory, not a
checkout, so a copy there would be a second version to keep in sync and would
be lost on a reinstall.

To use it with `assets/beamer_template_cern.tex`, copy or symlink
`slidekit.sty` next to `main.tex` alongside the two logos and add
`\usepackage{slidekit}` after the theme.

Two things in that template are worth fixing at the same time, and both are
already handled here if you route through slidekit:

- its `\takeaway` sets `text width=0.97\textwidth` and then adds `inner xsep`
  on top, so the box hangs 11.25 pt past the right margin on every slide that
  uses it — replace the body with `\sktakeawaybottom`;
- its six example frames use three different column pairs (0.52/0.44,
  0.56/0.4, 0.5/0.5) and `width=\textwidth` with no height bound, which is the
  pattern that produces drifting layouts and figures off the bottom of the
  slide — express them with the slots instead.

## Rebuilding the working copy

```
ln -sf ../slidekit.sty example/slidekit.sty
```

Gitignored, along with build products. The deck this was developed against is
not part of the repository.
