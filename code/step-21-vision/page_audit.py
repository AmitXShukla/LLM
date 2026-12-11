"""
page_audit.py
=============
Before you OCR 40,000 pages, find out which of them can be read at all.

This is [Step 6]'s data audit, moved to images. The lesson there was that a
project does not get stuck on the neural network, it gets stuck on getting
clean text out of a PDF. For manuscripts the same thing is true one level
earlier: most OCR disasters are **scan** problems, and they are visible in
seconds if you measure the right four things.

The four things, in the order they matter:

  1. LINE HEIGHT IN PIXELS - not DPI. Everyone asks about DPI, and DPI is the
     wrong question: 300 DPI of a postcard-sized palm leaf and 300 DPI of a
     folio are completely different jobs. What an OCR model actually needs is
     enough pixels per line of text. Below about 20 pixels a line, Devanagari
     conjuncts and matras are physically not in the file, and no model will
     recover them. 30+ is comfortable.
  2. FOCUS. The variance of the Laplacian: big on crisp edges, small on a soft
     scan. A page that is out of focus must be re-shot, not post-processed.
  3. TILT. A two-degree tilt merges neighbouring lines into one another, which
     breaks line segmentation before OCR ever runs. Cheap to detect, cheap to
     fix.
  4. INK COVERAGE. Too little means a blank or a faded page; too much means a
     dark scan, bleed-through from the other side, or a stain.

The output is a verdict per page: RESCAN, PREPROCESS, or READY. Spending an
afternoon on this before you spend a week on OCR is the highest-return hour in
the whole step.

Run it
------
    python3 page_audit.py --smoke
    python3 page_audit.py --pages ./scans --json audit.json
"""

import argparse
import json
import sys
from pathlib import Path

import pageops
from pngio import read_image

# What the thresholds mean, in one place so you can argue with them.
MIN_LINE_PX_HARD = 20        # below this, the detail is not in the file
MIN_LINE_PX_GOOD = 30        # above this, conjuncts and matras are comfortable
MIN_FOCUS = 120.0            # Laplacian variance on an 8-bit page
MAX_TILT_DEGREES = 0.5
INK_LOW, INK_HIGH = 0.01, 0.35


def audit(image, name="page"):
    mask, threshold = pageops.ink_mask(image)
    coverage = pageops.ink_coverage(mask, image.width, image.height)
    focus = pageops.laplacian_variance(image)
    points = pageops.ink_points(mask, image.width, image.height)
    tilt, tilt_gain = pageops.estimate_skew(points, image.width, image.height)

    # Measure the lines on the straightened page: tilt would flatten the
    # profile and make every line look taller than it is.
    straight = pageops.untilt(image, tilt)
    straight_mask, _ = pageops.ink_mask(straight, threshold)
    rows = pageops.projection(straight_mask, straight.width, straight.height)
    bands = pageops.find_line_bands(rows)
    heights = sorted(b - a for a, b in bands)
    median_line = heights[len(heights) // 2] if heights else 0

    problems, fixes = [], []
    if median_line and median_line < MIN_LINE_PX_HARD:
        problems.append(f"lines are only {median_line} px tall "
                        f"(need {MIN_LINE_PX_HARD}+, want {MIN_LINE_PX_GOOD}+)")
    if focus < MIN_FOCUS:
        problems.append(f"out of focus (sharpness {focus:.0f} "
                        f"< {MIN_FOCUS:.0f})")
    if not bands:
        problems.append("no text lines found at all")
    if coverage < INK_LOW:
        problems.append(f"almost no ink ({coverage:.1%}) - blank or faded page")

    if abs(tilt) > MAX_TILT_DEGREES:
        fixes.append(f"tilted {tilt:+.2f}° - straighten before segmenting")
    if coverage > INK_HIGH:
        fixes.append(f"very dark ({coverage:.0%} ink) - bleed-through, a stain, "
                     f"or an over-exposed scan; try a local threshold")
    if median_line and median_line < MIN_LINE_PX_GOOD and not problems:
        fixes.append(f"lines are {median_line} px: usable, but expect conjunct "
                     f"and matra errors")

    verdict = "RESCAN" if problems else ("PREPROCESS" if fixes else "READY")
    return {
        "page": name,
        "width": image.width,
        "height": image.height,
        "dpi_in_file": image.dpi,
        "ink_threshold": threshold,
        "ink_coverage": round(coverage, 4),
        "focus": round(focus, 1),
        "tilt_degrees": round(tilt, 2),
        "tilt_gain": round(tilt_gain, 3),
        "lines_found": len(bands),
        "median_line_px": median_line,
        "verdict": verdict,
        "problems": problems,
        "fixes": fixes,
    }


def report(rows):
    print(f"{'page':<22} {'size':>11} {'lines':>5} {'px/line':>7} "
          f"{'tilt':>7} {'focus':>7} {'ink':>6}  verdict")
    print("-" * 86)
    for r in rows:
        print(f"{r['page'][:22]:<22} {r['width']:>5}x{r['height']:<5} "
              f"{r['lines_found']:>5} {r['median_line_px']:>7} "
              f"{r['tilt_degrees']:>+6.2f}° {r['focus']:>7.0f} "
              f"{r['ink_coverage']:>5.1%}  {r['verdict']}")
        for problem in r["problems"]:
            print(f"{'':<22} {'':>11} {'':>5} {'':>7} {'':>7} {'':>7} {'':>6}  "
                  f"! {problem}")
        for fix in r["fixes"]:
            print(f"{'':<22} {'':>11} {'':>5} {'':>7} {'':>7} {'':>7} {'':>6}  "
                  f". {fix}")
    print("-" * 86)
    counts = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print("  ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    if counts.get("RESCAN"):
        print(f"\n{counts['RESCAN']} page(s) need re-shooting. OCR cannot add "
              "detail that the camera did not capture.")


def smoke():
    cases = [
        ("good.png", dict(), "READY"),
        ("tilted.png", dict(tilt_degrees=2.0), "PREPROCESS"),
        ("blurred.png", dict(blur=10), "RESCAN"),
        ("tiny.png", dict(line_height=14, gap=18), "RESCAN"),
    ]
    rows, verdicts = [], []
    for name, kwargs, _ in cases:
        image = pageops.make_synthetic_page(**kwargs)
        rows.append(audit(image, name))
        verdicts.append(rows[-1]["verdict"])
    report(rows)

    want = [expected for _, _, expected in cases]
    print("\nexpected:", want)
    print("got:     ", verdicts)
    ok = verdicts == want
    print("SMOKE PASS" if ok else "SMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Is this scan worth OCR-ing?")
    p.add_argument("--pages", type=Path, help="folder of page images")
    p.add_argument("--json", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not args.pages:
        p.error("give --pages FOLDER, or --smoke")

    files = sorted(f for f in args.pages.iterdir()
                   if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif",
                                           ".tiff", ".bmp"))
    if not files:
        raise SystemExit(f"no images in {args.pages}")

    rows = [audit(read_image(f), f.name) for f in files]
    report(rows)
    if args.json:
        args.json.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        print(f"\nfull audit -> {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
