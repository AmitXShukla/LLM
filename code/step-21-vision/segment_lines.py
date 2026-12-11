"""
segment_lines.py
================
Cut a page into lines, without cutting the vowels off.

Almost every OCR and handwriting model works on **one line at a time**. So the
page has to be cut up first, and how you cut decides your ceiling: a model
cannot read a matra that your crop threw away.

The method here is the classical one, and on a single-column page of Devanagari
it is hard to beat: straighten the page, count ink per row, and cut in the
troughs. It is fast, it has no model, and you can see exactly why it did what
it did.

It also has one failure that this script measures rather than hides.

The trap
--------
Devanagari hangs from a headline (the **shirorekha**), not from a baseline like
Latin. The headline is the densest row of the line, so a naive cut lands right
on it, and the vowel signs that sit *above* the headline and *below* the
baseline fall outside the crop. The text still looks fine to a glance. Every
vowel is gone.

So this script reports `ink_outside_bands`: the fraction of the page's ink that
your crops would throw away. With the band-growing turned off you can watch
that number jump, which is the whole argument for `grow` in one measurement.

Where this method stops working
-------------------------------
A projection profile assumes one column of text. It fails on exactly the pages
you most want: marginal notes beside the main text, interlinear commentary
between the lines, two columns, a second hand added later. For those you need a
layout model that finds *regions* first - this is what the Indiscapes /
Palmira line of work on Indic manuscripts is for - and then you run this on
each region. Start here, measure, and move up only when the measurement says
you must.

Run it
------
    python3 segment_lines.py --smoke
    python3 segment_lines.py --page folio_12.png --out lines/
    python3 segment_lines.py --page folio_12.png --out lines/ --no-grow   # see the trap
"""

import argparse
import json
import sys
from pathlib import Path

import pageops
from pngio import Image, read_image, write_png


def segment(image: Image, grow=0.30, cut=0.12):
    mask, threshold = pageops.ink_mask(image)
    points = pageops.ink_points(mask, image.width, image.height)
    tilt, gain = pageops.estimate_skew(points, image.width, image.height)

    straight = pageops.untilt(image, tilt)
    straight_mask, _ = pageops.ink_mask(straight, threshold)
    rows = pageops.projection(straight_mask, straight.width, straight.height)
    bands = pageops.find_line_bands(rows, cut=cut, grow=grow)

    # How much ink would the crops throw away? This is the number that catches
    # a bad cut, and it is the reason `grow` exists.
    total_ink = sum(rows)
    kept = sum(sum(rows[a:b]) for a, b in bands)
    outside = (total_ink - kept) / total_ink if total_ink else 0.0

    return {
        "tilt_degrees": round(tilt, 2),
        "tilt_gain": round(gain, 2),
        "lines": len(bands),
        "bands": [{"i": i, "top": a, "bottom": b, "height": b - a}
                  for i, (a, b) in enumerate(bands)],
        "ink_outside_bands": round(outside, 4),
        "grow": grow,
    }, straight, bands


def write_lines(straight: Image, bands, out_dir: Path, stem: str, pad_x=4):
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for i, (top, bottom) in enumerate(bands):
        crop = straight.crop(max(0, 0 - pad_x), top,
                             straight.width + pad_x, bottom)
        name = f"{stem}_line{i:03d}.png"
        write_png(out_dir / name, crop)
        written.append(name)
    return written


def smoke():
    expected_lines = 6
    image = pageops.make_synthetic_page(lines=expected_lines, tilt_degrees=1.5)
    print(f"synthetic page {image.width}x{image.height}, "
          f"{expected_lines} lines, tilted 1.5°")

    grown, straight, bands = segment(image, grow=0.30)
    naive, _, _ = segment(image, grow=0.0)

    print(f"\ndetected tilt: {grown['tilt_degrees']:+.2f}° "
          f"(profile {grown['tilt_gain']:.1f}x sharper after straightening)")
    print(f"lines found:   {grown['lines']}")
    print(f"\n{'band':>4} {'top':>5} {'bottom':>7} {'height':>7}")
    for band in grown["bands"]:
        print(f"{band['i']:>4} {band['top']:>5} {band['bottom']:>7} "
              f"{band['height']:>7}")

    print(f"\nink thrown away by the crops:")
    print(f"  grow=0.00 (cut at the trough):  {naive['ink_outside_bands']:.2%}"
          f"   <- these are the matras")
    print(f"  grow=0.30 (bands widened):      {grown['ink_outside_bands']:.2%}")

    ok = (grown["lines"] == expected_lines
          and naive["lines"] == expected_lines
          and grown["ink_outside_bands"] < naive["ink_outside_bands"]
          and abs(abs(grown["tilt_degrees"]) - 1.5) < 0.3)
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Cut a page into line images.")
    p.add_argument("--page", type=Path, help="one page image")
    p.add_argument("--out", type=Path, default=Path("lines"))
    p.add_argument("--cut", type=float, default=0.12,
                   help="ink fraction that counts as a text row")
    p.add_argument("--no-grow", action="store_true",
                   help="do NOT widen the bands - shows the matra-clipping trap")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not args.page:
        p.error("give --page FILE, or --smoke")

    image = read_image(args.page)
    grow = 0.0 if args.no_grow else 0.30
    result, straight, bands = segment(image, grow=grow, cut=args.cut)
    result["page"] = args.page.name
    result["files"] = write_lines(straight, bands, args.out, args.page.stem)

    (args.out / f"{args.page.stem}_lines.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{args.page.name}: {result['lines']} lines, "
          f"tilt {result['tilt_degrees']:+.2f}°, "
          f"{result['ink_outside_bands']:.2%} of the ink falls outside the crops")
    if result["ink_outside_bands"] > 0.02:
        print("  ! more than 2% of the ink is outside the crops. Raise --cut's "
              "sensitivity or the grow factor, or the page needs a layout "
              "model (marginalia, two columns, interlinear notes).")
    print(f"wrote {len(result['files'])} line images to {args.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
