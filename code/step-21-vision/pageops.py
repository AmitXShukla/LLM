"""
pageops.py
==========
The page-image operations every tool in this folder needs: find the ink, find
the lines, find the tilt. Standard library only.

None of this is machine learning, and that is the point. On a manuscript page
the work that decides whether OCR succeeds or fails happens before any model
runs, and it is all arithmetic you can check by hand.

One idea underpins the whole file: **a page of text is a striped picture**. Ink
rows and paper rows alternate. Count dark pixels per row and you get a wave -
the *horizontal projection profile*. Peaks are text, troughs are the gaps
between lines. Almost everything below is a question asked of that wave.

Devanagari makes the wave unusually clean, because of the **shirorekha**: the
horizontal headline joining the letters of a word. It gives one strong, sharp
peak per line. It also creates the trap that catches everyone - the matras
(vowel signs) sit *above* that headline and below the baseline, so the peak is
not the line. Cut at the peak and you slice the vowels off every word.
"""

import math

from pngio import Image


# ---------------------------------------------------------------------------
# Ink and paper
# ---------------------------------------------------------------------------

def histogram(image: Image):
    counts = [0] * 256
    for value in image.pixels:
        counts[value] += 1
    return counts


def otsu_threshold(image: Image) -> int:
    """The grey level that best separates ink from paper.

    Otsu's method, 1979: try every threshold, keep the one where the two groups
    are internally most alike. A few lines of arithmetic, still the right
    default for a clean scan fifty years later. (A stained palm leaf wants a
    *local* threshold instead - see SAUVOLA_HINT at the bottom of this file.)
    """
    counts = histogram(image)
    total = sum(counts)
    sum_all = sum(i * c for i, c in enumerate(counts))
    best_threshold, best_variance = 128, -1.0
    weight_bg, sum_bg = 0, 0
    for t in range(256):
        weight_bg += counts[t]
        if weight_bg == 0:
            continue
        weight_fg = total - weight_bg
        if weight_fg == 0:
            break
        sum_bg += t * counts[t]
        mean_bg = sum_bg / weight_bg
        mean_fg = (sum_all - sum_bg) / weight_fg
        between = weight_bg * weight_fg * (mean_bg - mean_fg) ** 2
        if between > best_variance:
            best_variance, best_threshold = between, t
    return best_threshold


def ink_mask(image: Image, threshold=None):
    """1 where there is ink, 0 where there is paper."""
    if threshold is None:
        threshold = otsu_threshold(image)
    return bytearray(1 if v <= threshold else 0 for v in image.pixels), threshold


def ink_coverage(mask, width, height) -> float:
    return sum(mask) / (width * height)


def ink_points(mask, width, height, budget=120_000):
    """The coordinates of the ink, as a flat list of (x, y).

    Page operations that ask "what if the page were tilted?" only need to know
    where the ink *is*, not where it is not - and on a text page that is about
    a tenth of the pixels. Collecting them once turns every later question into
    a pass over a short list. If there are more than `budget` of them we take
    an even sample: an angle estimated from 120,000 ink pixels is the same
    angle as one estimated from two million, and it arrives in a second.
    """
    points = []
    for y in range(height):
        base = y * width
        for x in range(width):
            if mask[base + x]:
                points.append((x, y))
    if len(points) > budget:
        stride = len(points) // budget + 1
        points = points[::stride]
    return points


# ---------------------------------------------------------------------------
# The projection profile, and the tilt
# ---------------------------------------------------------------------------

def projection(mask, width, height):
    """Ink pixels per row, on the page as it is."""
    return [sum(mask[y * width:(y + 1) * width]) for y in range(height)]


def projection_tilted(points, width, height, slope):
    """The row profile the page *would* have if it were tilted by `slope`.

    `slope` is rise over run: a column at distance d from the centre is moved
    up or down by `slope * d`. That is a **vertical** shear, and it has to be
    vertical. Sliding each row sideways would leave the row counts untouched -
    the profile would not change at all, and the search below would find
    nothing. Tilt is only visible when pixels move *between* rows.
    """
    rows = [0] * height
    centre = width / 2
    for x, y in points:
        ny = y + int(round(slope * (x - centre)))
        if 0 <= ny < height:
            rows[ny] += 1
    return rows


def profile_sharpness(rows) -> float:
    """How striped is this page? Higher means crisper line separation.

    The sum of squared row-to-row differences. A straight page has tall peaks
    and deep troughs between lines; tilt it by two degrees and the lines smear
    into each other, flattening this number. So: maximise it to find the tilt.
    """
    return sum((rows[i + 1] - rows[i]) ** 2 for i in range(len(rows) - 1))


def estimate_skew(points, width, height, max_degrees=4.0, step=0.25):
    """Find the tilt. Returns (degrees, gain), ready to pass to `untilt`.

    `gain` is how much sharper the profile got. A gain near 1.0 means the page
    was already straight - or that the method found nothing, which on a page
    with no straight lines of text is the same answer.
    """
    straight = profile_sharpness(projection_tilted(points, width, height, 0.0))
    best_angle, best_score = 0.0, straight
    steps = int(max_degrees / step)
    for k in range(-steps, steps + 1):
        angle = k * step
        if abs(angle) < 1e-9:
            continue
        score = profile_sharpness(projection_tilted(
            points, width, height, math.tan(math.radians(angle))))
        if score > best_score:
            best_score, best_angle = score, angle
    return best_angle, (best_score / straight if straight else 1.0)


def untilt(image: Image, degrees: float) -> Image:
    """Straighten by sliding whole columns up or down.

    Pass it exactly what `estimate_skew` returned. Cheap, lossless and good to
    about a quarter of a degree, which is all line segmentation needs. Use a
    real rotation only if you are going to show the page to a human.
    """
    if abs(degrees) < 1e-9:
        return image
    slope = math.tan(math.radians(degrees))
    centre = image.width / 2
    w, h = image.width, image.height
    out = bytearray([255]) * (w * h)
    for x in range(w):
        # Moving the ink the same way projection_tilted() counts it, so that
        # the angle the search found is the angle you hand straight back here.
        offset = int(round(slope * (x - centre)))
        for y in range(h):
            sy = y - offset
            if 0 <= sy < h:
                out[y * w + x] = image.pixels[sy * w + x]
    return Image(w, h, out, image.dpi, image.source)


# ---------------------------------------------------------------------------
# Lines
# ---------------------------------------------------------------------------

def smooth(values, window=3):
    if window < 2:
        return list(values)
    half = window // 2
    out = []
    for i in range(len(values)):
        lo, hi = max(0, i - half), min(len(values), i + half + 1)
        out.append(sum(values[lo:hi]) / (hi - lo))
    return out


def find_line_bands(rows, min_height=4, min_gap=2, cut=0.12, grow=0.30):
    """Turn the profile into (top, bottom) bands, one per text line.

    Four numbers matter, and the last is the one people get wrong:

      cut      a row counts as text when it holds more than this fraction of
               the busiest row's ink. Low, because a line of Devanagari is
               mostly thin matras with one dense headline.
      min_gap  bands closer than this are one line.
      min_height  anything shorter is a speck, not a line.
      grow     **grow each band outwards by this fraction of its height.**
               Without it you cut through the matras above the shirorekha and
               below the baseline, and the OCR silently loses every vowel.
    """
    if not rows:
        return []
    peak = max(rows)
    if peak == 0:
        return []
    threshold = peak * cut
    smoothed = smooth(rows, 3)

    bands, start = [], None
    for y, value in enumerate(smoothed):
        if value > threshold and start is None:
            start = y
        elif value <= threshold and start is not None:
            bands.append([start, y])
            start = None
    if start is not None:
        bands.append([start, len(smoothed)])

    merged = []
    for band in bands:
        if merged and band[0] - merged[-1][1] <= min_gap:
            merged[-1][1] = band[1]
        else:
            merged.append(band)

    out = []
    for top, bottom in merged:
        if bottom - top < min_height:
            continue
        pad = int((bottom - top) * grow / 2)
        out.append((max(0, top - pad), min(len(rows), bottom + pad)))
    return out


# ---------------------------------------------------------------------------
# Is this scan sharp enough?
# ---------------------------------------------------------------------------

def laplacian_variance(image: Image) -> float:
    """Blur detector. Edges make a big number; a soft scan makes a small one.

    The Laplacian is the second derivative of brightness: near zero on flat
    paper, large where ink meets paper. If a page has almost no strong edges it
    is either blank or out of focus, and neither can be fixed downstream.
    """
    w, h = image.width, image.height
    if w < 3 or h < 3:
        return 0.0
    px = image.pixels
    total = 0
    total_sq = 0
    count = 0
    for y in range(1, h - 1):
        base = y * w
        for x in range(1, w - 1):
            i = base + x
            v = -4 * px[i] + px[i - 1] + px[i + 1] + px[i - w] + px[i + w]
            total += v
            total_sq += v * v
            count += 1
    mean = total / count
    return total_sq / count - mean * mean


SAUVOLA_HINT = """
A single global threshold fails on real manuscripts: a palm leaf is darker at
its edges than at its centre, so one number cannot separate ink from paper
everywhere. The fix is a *local* threshold - Sauvola's, computed over a window
about the height of one line. OpenCV does it in a line
(`cv2.adaptiveThreshold`) and scikit-image has `threshold_sauvola`. Reach for
it the moment a page audit reports uneven ink.
"""


# ---------------------------------------------------------------------------
# A synthetic page, for the --smoke runs
# ---------------------------------------------------------------------------
# Not a model of handwriting. It only has to be *striped like Devanagari*: a
# dense headline per line, consonant bodies hanging below it, vowel signs
# floating above and below. That is enough to exercise every function above,
# and it means the tools in this folder are testable with no download, no GPU
# and no real manuscript.

def make_synthetic_page(width=720, lines=6, line_height=34, gap=20, margin=36,
                        tilt_degrees=0.0, blur=0, seed=11, dpi=300) -> Image:
    import random
    rng = random.Random(seed)
    height = margin * 2 + lines * line_height + (lines - 1) * gap
    px = bytearray([248]) * (width * height)

    # Every glyph size is a fraction of the line height, so shrinking the text
    # shrinks the detail too - which is what low resolution really does.
    unit = line_height / 34.0
    head_thick = max(1, round(3 * unit))
    body_h = max(2, round(16 * unit))
    body_w = max(1, round(12 * unit))
    advance = max(3, round(18 * unit))
    matra_h = max(1, round(5 * unit))
    word_space = max(2, round(12 * unit))

    def dark(x, y, w, h, value=40):
        for yy in range(max(0, y), min(height, y + h)):
            row = yy * width
            for xx in range(max(0, x), min(width, x + w)):
                px[row + xx] = value

    for line in range(lines):
        top = margin + line * (line_height + gap)
        head_y = top + round(9 * unit)          # the shirorekha sits high up
        x = margin
        limit = width - margin - rng.randint(0, round(120 * unit))
        while x < limit:
            letters = rng.randint(2, 5)
            word_px = letters * advance
            if x + word_px > limit:
                break
            dark(x, head_y, word_px - max(1, round(3 * unit)), head_thick)
            for k in range(letters):
                cx = x + k * advance
                dark(cx + round(2 * unit), head_y + head_thick, body_w, body_h)
                if rng.random() < 0.45:         # matra ABOVE the headline
                    dark(cx + round(5 * unit), top + max(1, round(2 * unit)),
                         max(1, round(6 * unit)), matra_h)
                if rng.random() < 0.30:         # matra BELOW the baseline
                    dark(cx + round(4 * unit), head_y + head_thick + body_h + 1,
                         max(1, round(5 * unit)), matra_h)
            x += word_px + word_space
    image = Image(width, height, px, dpi, "synthetic")

    if tilt_degrees:
        image = untilt(image, -tilt_degrees)    # tilt it the wrong way
    for _ in range(blur):                       # cheap plus-shaped box blur
        src = image.pixels
        out = bytearray(src)
        for y in range(1, height - 1):
            base = y * width
            for xx in range(1, width - 1):
                i = base + xx
                out[i] = (src[i] + src[i - 1] + src[i + 1]
                          + src[i - width] + src[i + width]) // 5
        image = Image(width, height, out, dpi, image.source)
    return image
