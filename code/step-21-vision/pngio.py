"""
pngio.py
========
Read and write PNG images using nothing but Python's standard library.

The only shared file in this folder. It exists so that every `--smoke` run here
works on a clean machine with no `pip install` at all - no Pillow, no numpy, no
OpenCV. For real manuscript scans (JPEG, TIFF, JPEG 2000) it falls back to
Pillow if you have it.

A PNG is simpler than its reputation: a signature, then a list of chunks. We
need three of them.

  IHDR - width, height, bit depth, colour type
  pHYs - how many pixels per metre, which is the only honest source of DPI
  IDAT - the pixel data, zlib-compressed, with one filter byte per row

The filter byte is the part worth reading below. PNG predicts each byte from its
neighbours before compressing, so decoding means adding the prediction back.
There are five ways it predicts, and Paeth - the fifth - is the one that looks
strange until you see that it just picks whichever neighbour is closest to a
simple gradient guess.

Everything in this folder works on 8-bit grayscale, because that is what every
page-image operation here wants: ink is dark, paper is light, colour is a
distraction.
"""

import struct
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# Bytes per pixel, per PNG colour type, at 8 bits per channel.
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}      # gray, RGB, palette, gray+A, RGBA


class Image:
    """An 8-bit grayscale image. `pixels` is a bytearray of width*height."""

    __slots__ = ("width", "height", "pixels", "dpi", "source")

    def __init__(self, width, height, pixels, dpi=None, source=None):
        self.width = width
        self.height = height
        self.pixels = pixels
        self.dpi = dpi               # None when the file does not say
        self.source = source

    def at(self, x, y):
        return self.pixels[y * self.width + x]

    def row(self, y):
        return self.pixels[y * self.width:(y + 1) * self.width]

    def crop(self, x0, y0, x1, y1):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.width, x1), min(self.height, y1)
        out = bytearray()
        for y in range(y0, y1):
            out += self.pixels[y * self.width + x0:y * self.width + x1]
        return Image(x1 - x0, y1 - y0, out, self.dpi, self.source)


def _paeth(a, b, c):
    """a = left, b = above, c = upper-left. Pick the closest to a+b-c."""
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _unfilter(raw, width, height, bpp):
    """Undo PNG's per-row prediction. One filter byte precedes each row."""
    stride = width * bpp
    out = bytearray(stride * height)
    pos = 0
    for y in range(height):
        filter_type = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        up_start = (y - 1) * stride
        for i in range(stride):
            left = line[i - bpp] if i >= bpp else 0
            up = out[up_start + i] if y > 0 else 0
            upper_left = out[up_start + i - bpp] if (y > 0 and i >= bpp) else 0
            if filter_type == 0:
                value = line[i]
            elif filter_type == 1:
                value = line[i] + left
            elif filter_type == 2:
                value = line[i] + up
            elif filter_type == 3:
                value = line[i] + ((left + up) >> 1)
            elif filter_type == 4:
                value = line[i] + _paeth(left, up, upper_left)
            else:
                raise ValueError(f"unknown PNG filter {filter_type}")
            line[i] = value & 0xFF
        out[y * stride:(y + 1) * stride] = line
    return out


def read_png(path) -> Image:
    data = Path(path).read_bytes()
    if data[:8] != PNG_SIGNATURE:
        raise ValueError(f"{path}: not a PNG")

    pos = 8
    idat = bytearray()
    width = height = depth = colour = None
    dpi = None
    palette = None

    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length                      # 4 len + 4 type + body + 4 CRC

        if kind == b"IHDR":
            width, height, depth, colour, _, _, interlace = struct.unpack(
                ">IIBBBBB", body)
            if interlace:
                raise ValueError("interlaced PNG: re-save without interlacing")
            if depth != 8:
                raise ValueError(f"{depth}-bit PNG; this reader wants 8-bit")
        elif kind == b"pHYs":
            px_x, _px_y, unit = struct.unpack(">IIB", body)
            if unit == 1 and px_x:              # unit 1 means metres
                dpi = round(px_x * 0.0254)
        elif kind == b"PLTE":
            palette = body
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break

    if width is None:
        raise ValueError(f"{path}: no IHDR")
    bpp = CHANNELS[colour]
    raw = _unfilter(zlib.decompress(bytes(idat)), width, height, bpp)

    # Flatten to one grayscale byte per pixel.
    if colour == 0:
        gray = bytearray(raw)
    elif colour == 3:
        gray = bytearray(
            # Rec. 601 luma, integer arithmetic.
            (palette[p * 3] * 299 + palette[p * 3 + 1] * 587
             + palette[p * 3 + 2] * 114) // 1000
            for p in raw
        )
    else:
        gray = bytearray(width * height)
        for i in range(width * height):
            o = i * bpp
            if colour == 4:                      # gray + alpha
                gray[i] = raw[o]
            else:                                # RGB or RGBA
                gray[i] = (raw[o] * 299 + raw[o + 1] * 587
                           + raw[o + 2] * 114) // 1000
    return Image(width, height, gray, dpi, str(path))


def write_png(path, image: Image):
    """8-bit grayscale, filter 0. Small and obvious beats small and clever."""
    raw = bytearray()
    for y in range(image.height):
        raw.append(0)                            # filter type: none
        raw += image.row(y)

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    out = bytearray(PNG_SIGNATURE)
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", image.width, image.height,
                                      8, 0, 0, 0, 0))
    if image.dpi:
        per_metre = int(round(image.dpi / 0.0254))
        out += chunk(b"pHYs", struct.pack(">IIB", per_metre, per_metre, 1))
    out += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    out += chunk(b"IEND", b"")
    Path(path).write_bytes(bytes(out))


def read_image(path) -> Image:
    """PNG with the standard library; anything else through Pillow if present."""
    path = Path(path)
    if path.suffix.lower() == ".png":
        return read_png(path)
    try:
        from PIL import Image as PILImage
    except ImportError:
        raise SystemExit(
            f"{path.name}: only PNG works without extra packages.\n"
            f"  pip install pillow       # to read JPEG/TIFF directly, or\n"
            f"  magick {path.name} page.png"
        )
    with PILImage.open(path) as im:
        dpi = im.info.get("dpi", (None,))[0]
        im = im.convert("L")
        return Image(im.width, im.height, bytearray(im.tobytes()),
                     round(dpi) if dpi else None, str(path))
