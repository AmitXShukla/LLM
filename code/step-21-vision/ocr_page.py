"""
ocr_page.py
===========
Read a manuscript page with a model that runs on your own machine - and put a
leash on it.

The pipeline is the same shape as the speech one in Step 20: cut the input into
pieces the model was trained for, run the model, write provenance beside the
text. The new part is the leash.

Why a leash
-----------
Generative OCR (the vision-language-model family) has a failure that classical
OCR does not: it does not misread, it *invents*. Given a page it cannot parse,
it will cheerfully emit the same phrase two hundred times, or hallucinate
plausible Sanskrit that is not on the page at all. A 2026 Devanagari benchmark
measured one specialised OCR-VLM producing **71 times** the reference length on
some images, with a median error rate that was the best of any system tested.
Both facts were true of the same model.

That cannot be fixed by scoring afterwards. It has to be bounded at generation
time and flagged at write time, which is what the three guards below do:

  1. A CHARACTER BUDGET per line, estimated from the ink in the image itself.
     The page knows roughly how much text is on it; the model should not be
     allowed to exceed that by more than a factor of three.
  2. NO-REPEAT, at generation time, plus a check for a phrase that repeats back
     to back afterwards.
  3. A SCRIPT CHECK: output that is not in the script you asked for is marked
     as drift, not as error. (See ocr_eval.py for why that distinction matters
     so much.)

A flagged page is not deleted. It is written with `"flags"` set, so it never
enters the corpus silently and you can look at it.

Run it
------
    python3 ocr_page.py --smoke
    python3 ocr_page.py --page folio_12.png --backend tesseract --lang san
    python3 ocr_page.py --page folio_12.png --backend qwen-vl --lang sa
    python3 ocr_page.py --pages ./scans --backend kraken --model mymodel.mlmodel
"""

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

import pageops
from pngio import Image, read_image, write_png

TOOL_VERSION = "1.0"


# ---------------------------------------------------------------------------
# The guards
# ---------------------------------------------------------------------------

def character_budget(band_mask, width, top, bottom):
    """Roughly how many characters can fit in this line, from its own ink.

    Not an estimate of the text, just a ceiling. We take the horizontal extent
    of the ink and divide by a little over half the line height, which is about
    the advance width of a Devanagari letter. Wrong by 30% and still useful,
    because it is only ever used as a 3x bound.
    """
    height = max(1, bottom - top)
    first = last = None
    for x in range(width):
        column = any(band_mask[(y - top) * width + x] for y in range(top, bottom))
        if column:
            if first is None:
                first = x
            last = x
    if first is None:
        return 0
    return max(1, int((last - first + 1) / (height * 0.55)))


def looks_repetitive(text: str, max_ngram=4, min_repeats=4):
    tokens = text.split()
    for size in range(1, max_ngram + 1):
        i = 0
        while i + size <= len(tokens):
            gram = tokens[i:i + size]
            repeats, j = 1, i + size
            while tokens[j:j + size] == gram:
                repeats += 1
                j += size
            if repeats >= min_repeats:
                return " ".join(gram), repeats
            i = max(i + 1, j - size)
    return None, 0


SCRIPT_RANGES = {
    "devanagari": [(0x0900, 0x097F), (0xA8E0, 0xA8FF)],
    "tamil": [(0x0B80, 0x0BFF)], "telugu": [(0x0C00, 0x0C7F)],
    "kannada": [(0x0C80, 0x0CFF)], "malayalam": [(0x0D00, 0x0D7F)],
    "bengali": [(0x0980, 0x09FF)], "gujarati": [(0x0A80, 0x0AFF)],
    "oriya": [(0x0B00, 0x0B7F)], "gurmukhi": [(0x0A00, 0x0A7F)],
    "arabic": [(0x0600, 0x06FF), (0x0750, 0x077F),
               (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],
}
LANG_SCRIPT = {
    "sa": "devanagari", "san": "devanagari", "hi": "devanagari",
    "hin": "devanagari", "mr": "devanagari", "mar": "devanagari",
    "ne": "devanagari", "awa": "devanagari",
    "ta": "tamil", "tam": "tamil", "te": "telugu", "tel": "telugu",
    "kn": "kannada", "kan": "kannada", "ml": "malayalam", "mal": "malayalam",
    "bn": "bengali", "ben": "bengali", "gu": "gujarati", "guj": "gujarati",
    "or": "oriya", "pa": "gurmukhi",
    "ur": "arabic", "urd": "arabic", "fa": "arabic", "ar": "arabic",
}


def script_share(text: str, script: str) -> float:
    ranges = SCRIPT_RANGES.get(script)
    if not ranges:
        return 1.0
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    hits = sum(1 for ch in letters
               if any(lo <= ord(ch) <= hi for lo, hi in ranges))
    return hits / len(letters)


def check_line(text, budget, language):
    """Return (cleaned_text, flags)."""
    flags = []
    text = unicodedata.normalize("NFC", " ".join(text.split()))
    if budget and len(text) > 3 * budget:
        flags.append(f"over-long: {len(text)} chars for a line that holds "
                     f"about {budget} - truncated")
        text = text[:3 * budget]
    phrase, repeats = looks_repetitive(text)
    if phrase:
        flags.append(f"repetition loop: \"{phrase}\" x{repeats}")
    script = LANG_SCRIPT.get(language)
    if script and text:
        share = script_share(text, script)
        if share < 0.5:
            flags.append(f"script drift: {share:.0%} of letters are {script}")
    return text, flags


# ---------------------------------------------------------------------------
# Backends. One contract: give me a line image, I give you text.
# ---------------------------------------------------------------------------

class MockBackend:
    name, model_id = "mock", "mock-v1"

    def __init__(self, misbehave=False):
        self.misbehave = misbehave
        self.calls = 0

    def read_line(self, image: Image, language, budget):
        self.calls += 1
        if self.misbehave and self.calls == 2:
            return "क्षेत्रे धर्मस्य " * 60        # the loop, on purpose
        if self.misbehave and self.calls == 3:
            return "kshetre dharmasya sankhya"     # the drift, on purpose
        # Devanagari, so that a well-behaved mock line does not itself trip
        # the script-drift guard.
        return (f"\u092e\u0949\u0915 \u092a\u0902\u0915\u094d\u0924\u093f "
                f"{self.calls} \u2013 {image.width}x{image.height} \u2013 "
                f"~{budget} \u0905\u0915\u094d\u0937\u0930")


class TesseractBackend:
    """The classical engine. Install the language data, not just the binary.

        sudo apt install tesseract-ocr tesseract-ocr-san tesseract-ocr-hin

    Honest expectations: on clean *printed* Devanagari it is respectable and it
    costs nothing. On manuscripts it is weak, and on Urdu Nastaliq - where
    letters overlap and cascade - it is weak enough that it is not the right
    starting point. Its errors are the surface kind: Devanagari numerals
    written as Latin digits, danda read as a full stop. Those are cheap to fix
    with a normalisation rule, which is exactly why it still earns its place as
    the baseline you must beat.
    """

    name = "tesseract"

    def __init__(self, language="san", psm=7):
        self.model_id = f"tesseract:{language}"
        self.language = language
        self.psm = psm          # 7 = treat the image as a single text line

    def read_line(self, image: Image, language, budget):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "line.png"
            write_png(path, image)
            out = subprocess.run(
                ["tesseract", str(path), "stdout", "-l", self.language,
                 "--psm", str(self.psm)],
                capture_output=True, text=True, check=False)
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip()[:300])
        return out.stdout


class QwenVLBackend:
    """A general vision-language model, prompted to transcribe verbatim.

        pip install torch torchvision transformers accelerate pillow

    Why a *general* VLM and not a specialised OCR model: on real Devanagari
    scans the generic open Qwen3-VL-8B was measured at chrF++ 75.2, beating a
    frontier API model, while two specialised OCR-VLMs collapsed to 10-25 with
    catastrophic repetition. Strong English OCR does not predict Indic OCR. Fits
    on one 24 GB GPU; use the 4B variant on 12 GB.

    Note the generation settings. They are not decoration - they are the leash.
    """

    name = "qwen-vl"
    PROMPT = (
        "Transcribe the text in this image exactly as written, in its original "
        "script. Do not translate. Do not transliterate. Do not explain. "
        "Do not add or complete any text that is not visible. "
        "If a character is unreadable, write □."
    )

    def __init__(self, model_id="Qwen/Qwen3-VL-8B-Instruct"):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.model_id = model_id
        self._torch = torch
        self._processor = AutoProcessor.from_pretrained(model_id)
        self._model = AutoModelForImageTextToText.from_pretrained(
            model_id,
            dtype=torch.bfloat16,       # bf16, never fp16 - see the appendix
            device_map="auto",
        )

    def read_line(self, image: Image, language, budget):
        from PIL import Image as PILImage

        pil = PILImage.frombytes("L", (image.width, image.height),
                                 bytes(image.pixels)).convert("RGB")
        messages = [{"role": "user", "content": [
            {"type": "image"}, {"type": "text", "text": self.PROMPT}]}]
        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = self._processor(text=[text], images=[pil],
                                return_tensors="pt").to(self._model.device)
        with self._torch.inference_mode():
            out = self._model.generate(
                **inputs,
                do_sample=False,                 # never sample for OCR
                num_beams=1,
                no_repeat_ngram_size=8,          # guard 2, at the source
                repetition_penalty=1.05,
                max_new_tokens=max(32, min(512, 4 * (budget or 64))),  # guard 1
            )
        reply = self._processor.batch_decode(
            out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        return reply


class KrakenBackend:
    """Kraken: the engine behind eScriptorium, built for historical material.

        pip install kraken

    This is the one you end up with for real manuscripts, because it is the one
    you can **train on your own hand**. There is no good off-the-shelf Sanskrit
    manuscript model - a digitisation team at Penn Libraries looked and said so
    publicly - so the realistic path is: transcribe 50 to 100 pages by hand in
    eScriptorium, train a model on them, and use it to draft the next thousand.
    Kraken reads and writes ALTO and PAGE XML, so the layout and the text stay
    together and move between tools.
    """

    name = "kraken"

    def __init__(self, model_path):
        if not model_path:
            raise SystemExit("--model is required for the kraken backend: "
                             "a .mlmodel trained on your hand")
        self.model_id = f"kraken:{Path(model_path).name}"
        self.model_path = model_path

    def read_line(self, image: Image, language, budget):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "line.png", Path(tmp) / "line.txt"
            write_png(src, image)
            out = subprocess.run(
                ["kraken", "-i", str(src), str(dst), "binarize", "segment",
                 "ocr", "-m", self.model_path],
                capture_output=True, text=True, check=False)
            if out.returncode != 0:
                raise RuntimeError(out.stderr.strip()[:300])
            return dst.read_text(encoding="utf-8")


def build_backend(args):
    if args.backend == "mock":
        return MockBackend(misbehave=args.misbehave)
    if args.backend == "tesseract":
        return TesseractBackend(args.lang)
    if args.backend == "qwen-vl":
        return QwenVLBackend(args.model or "Qwen/Qwen3-VL-8B-Instruct")
    if args.backend == "kraken":
        return KrakenBackend(args.model)
    raise SystemExit(f"unknown backend: {args.backend}")


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------

def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_page(image: Image, backend, language, name="page", rights_id=None):
    mask, threshold = pageops.ink_mask(image)
    points = pageops.ink_points(mask, image.width, image.height)
    tilt, _ = pageops.estimate_skew(points, image.width, image.height)

    straight = pageops.untilt(image, tilt)
    straight_mask, _ = pageops.ink_mask(straight, threshold)
    rows = pageops.projection(straight_mask, straight.width, straight.height)
    bands = pageops.find_line_bands(rows)

    lines, all_flags = [], []
    for i, (top, bottom) in enumerate(bands):
        crop = straight.crop(0, top, straight.width, bottom)
        band_mask, _ = pageops.ink_mask(crop, threshold)
        budget = character_budget(band_mask, crop.width, 0, crop.height)
        raw = backend.read_line(crop, language, budget)
        text, flags = check_line(raw, budget, language)
        if flags:
            all_flags += [f"line {i}: {f}" for f in flags]
        lines.append({"i": i, "top": top, "bottom": bottom,
                      "budget_chars": budget, "text": text,
                      "flags": flags})

    return {
        "provenance": {
            "page_image": name,
            "sha256": sha256_of_bytes(bytes(image.pixels)),
            "width": image.width,
            "height": image.height,
            "dpi_in_file": image.dpi,
            "tilt_corrected_degrees": round(tilt, 2),
            "lines": len(bands),
            "ocr_backend": backend.name,
            "ocr_model": backend.model_id,
            "language_asked": language,
            "read_utc": datetime.datetime.now(datetime.timezone.utc)
            .isoformat(timespec="seconds"),
            "tool": f"ocr_page.py/{TOOL_VERSION}",
            "machine_generated": True,
            "human_checked": False,
            "rights_id": rights_id,
        },
        "flags": all_flags,
        "lines": lines,
        "text": "\n".join(line["text"] for line in lines),
    }


def smoke():
    image = pageops.make_synthetic_page(lines=4, tilt_degrees=1.0)
    backend = MockBackend(misbehave=True)
    result = read_page(image, backend, "sa", "synthetic.png",
                       rights_id="example-001")

    print(f"synthetic page: {result['provenance']['lines']} lines, "
          f"tilt {result['provenance']['tilt_corrected_degrees']:+.2f}° corrected")
    print(f"\n{'line':>4} {'budget':>7}  text")
    for line in result["lines"]:
        print(f"{line['i']:>4} {line['budget_chars']:>7}  "
              f"{line['text'][:52]}")
    print(f"\nflags raised: {len(result['flags'])}")
    for flag in result["flags"]:
        print(f"  ! {flag}")

    # The mock backend misbehaves on purpose, twice. Both must be caught.
    caught_loop = any("repetition loop" in f for f in result["flags"])
    caught_drift = any("script drift" in f for f in result["flags"])
    caught_long = any("over-long" in f for f in result["flags"])
    print(f"\ncaught the repetition loop: {caught_loop}")
    print(f"caught the script drift:    {caught_drift}")
    print(f"caught the over-long line:  {caught_long}")
    ok = caught_loop and caught_drift and caught_long and len(result["lines"]) == 4
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="OCR a page locally, with guards.")
    p.add_argument("--page", type=Path)
    p.add_argument("--pages", type=Path, help="a folder of page images")
    p.add_argument("--out", type=Path, default=Path("out"))
    p.add_argument("--backend", default="mock",
                   choices=["mock", "tesseract", "qwen-vl", "kraken"])
    p.add_argument("--model", default=None)
    p.add_argument("--lang", default="san")
    p.add_argument("--rights-id", default=None,
                   help="the row in your rights ledger that covers this page")
    p.add_argument("--misbehave", action="store_true",
                   help="mock backend only: make it loop and drift, to test "
                        "that the guards fire")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    files = []
    if args.page:
        files = [args.page]
    elif args.pages:
        files = sorted(f for f in args.pages.iterdir()
                       if f.suffix.lower() in (".png", ".jpg", ".jpeg",
                                               ".tif", ".tiff"))
    if not files:
        p.error("give --page FILE or --pages FOLDER, or --smoke")

    backend = build_backend(args)
    args.out.mkdir(parents=True, exist_ok=True)
    flagged = 0
    for path in files:
        result = read_page(read_image(path), backend, args.lang, path.name,
                           args.rights_id)
        dest = args.out / (path.stem + ".json")
        dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        marks = len(result["flags"])
        flagged += 1 if marks else 0
        print(f"{path.name}: {result['provenance']['lines']} lines, "
              f"{marks} flag(s) -> {dest}")
        for flag in result["flags"]:
            print(f"  ! {flag}")

    if flagged:
        print(f"\n{flagged}/{len(files)} page(s) carry flags. They are written "
              "but must not enter the corpus unreviewed.")
    print("\nNext: ocr_eval.py against pages you transcribed by hand.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
