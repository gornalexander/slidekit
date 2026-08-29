#!/usr/bin/env python3
"""Turn a LaTeX log into a per-slide defect list.

The compiler already measures every overflow to a hundredth of a point and
records the line that caused it. This maps those lines onto frames, so the
report says which slide to open rather than which line of the log to read.

    python check_slides.py main.tex        # or main.log, or the directory

Exit status is 1 if any hard defect is found, so it can gate a build.
"""

import re
import sys
from pathlib import Path

# "Overfull \vbox (64.57912pt too high) detected at line 96"
_BOX = re.compile(
    r"^(?P<kind>Over|Under)full \\(?P<box>[hv])box "
    r"\((?P<amount>[\d.]+)pt too (?:wide|high|deep)\)"
    r"(?:.*?(?:at lines? (?P<line>\d+)))?",
    re.MULTILINE,
)
_UNDEF = re.compile(
    r"^LaTeX Warning: (?P<what>Reference|Citation) `(?P<key>[^']+)' "
    r"(?:on page \S+ )?undefined",
    re.MULTILINE,
)
_FRAME = re.compile(r"\\begin\{frame\}(?:<[^>]*>)?(?:\[[^\]]*\])?(?:\{(?P<title>.*)\})?")
_SECTIONFRAME = re.compile(r"\\sectionframe(?:\[[^\]]*\])?\{(?P<title>.*)\}")

# A vbox overflow under this is a rounding artefact of interline glue, not a
# visible defect; it is still listed, but as a nudge rather than a defect.
_NOISE_PT = 2.0


def _strip_tex(text):
    """Drop comments so a commented-out frame is not counted."""
    return re.sub(r"(?<!\\)%.*", "", text)


def frames_of(tex_path):
    """[(start_line, end_line, index, title)] in source order."""
    lines = _strip_tex(tex_path.read_text(errors="replace")).splitlines()
    frames, open_at, index = [], None, 0
    for n, line in enumerate(lines, start=1):
        section = _SECTIONFRAME.search(line)
        if section:
            index += 1
            frames.append([n, n, index, section.group("title").replace("\\\\", " ")])
            continue
        match = _FRAME.search(line)
        if match:
            index += 1
            title = match.group("title")
            if title is None:  # title given on a following \frametitle
                title = ""
            open_at = [n, None, index, title]
        if r"\end{frame}" in line and open_at:
            open_at[1] = n
            frames.append(open_at)
            open_at = None
    if open_at:  # unterminated frame: extend to end of file
        open_at[1] = len(lines)
        frames.append(open_at)
    return frames


def locate(frames, line):
    """Frame containing `line`, else the nearest one starting before it.

    The fallback matters because a warning raised inside a macro (a section
    divider, say) is reported at the line that called it, which can sit
    between frames rather than inside one.
    """
    if line is None:
        return None, None
    best = None
    for start, end, index, title in frames:
        if start <= line <= end:
            return index, title
        if start <= line and (best is None or start > best[0]):
            best = (start, index, title)
    return (best[1], best[2]) if best else (None, None)


def tidy(title, width=52):
    title = re.sub(r"\\[a-zA-Z]+\s*", "", title or "").replace("{", "").replace("}", "")
    title = re.sub(r"\s+", " ", title).strip()
    return (title[: width - 1] + "…") if len(title) > width else title


def main(argv):
    target = Path(argv[1] if len(argv) > 1 else ".")
    if target.is_dir():
        candidates = sorted(target.glob("*.log"))
        if not candidates:
            sys.exit(f"no .log in {target}")
        log_path = candidates[0]
    else:
        log_path = target.with_suffix(".log")
    tex_path = log_path.with_suffix(".tex")
    if not log_path.is_file():
        sys.exit(f"{log_path} not found — compile the deck first")

    log = log_path.read_text(errors="replace")
    frames = frames_of(tex_path) if tex_path.is_file() else []

    findings = []
    for m in _BOX.finditer(log):
        line = int(m.group("line")) if m.group("line") else None
        index, title = locate(frames, line)
        amount = float(m.group("amount"))
        axis = "past the bottom edge" if m.group("box") == "v" else "past the side margin"
        findings.append(
            dict(
                severity=amount if m.group("kind") == "Over" else 0.0,
                amount=amount,
                kind=m.group("kind").lower() + "full",
                axis=axis,
                line=line,
                index=index,
                title=title,
            )
        )

    undefined = [(m.group("what"), m.group("key")) for m in _UNDEF.finditer(log)]

    hard = [f for f in findings if f["kind"] == "overfull" and f["amount"] >= _NOISE_PT]
    soft = [f for f in findings if f not in hard]

    print(f"{log_path.name}: {len(frames)} frames in source, "
          f"{len(hard)} defects, {len(soft)} minor, {len(undefined)} undefined refs\n")

    for f in sorted(hard, key=lambda f: -f["severity"]):
        where = f"frame {f['index']}" if f["index"] else f"line {f['line']}"
        print(f"  {f['amount']:8.1f} pt  {where:>9}  {f['axis']:22s} {tidy(f['title'])}")
    if soft:
        print(f"\n  {len(soft)} below {_NOISE_PT} pt or underfull (cosmetic):")
        for f in sorted(soft, key=lambda f: -f["amount"])[:5]:
            where = f"frame {f['index']}" if f["index"] else f"line {f['line']}"
            print(f"  {f['amount']:8.1f} pt  {where:>9}  {f['kind']}")
    for what, key in undefined:
        print(f"  undefined {what.lower()}: {key}")

    return 1 if hard or undefined else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
