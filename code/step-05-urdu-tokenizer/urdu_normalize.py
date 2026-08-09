"""
urdu_normalize.py
=================
Everything Sanskrit did not teach you.

Sanskrit taught you about morphology — how words are built and joined. Urdu
teaches you about **script and encoding**, and it catches almost everyone the
first time, because the failures are *invisible*. Two strings that render
identically on your screen can be different code points, and your tokenizer
treats them as different words.

Run it:

    pip install regex
    python urdu_normalize.py                 # uses the built-in sample
    python urdu_normalize.py --corpus urdu.txt

This file does five things, in the order you should do them:

  1. Fold Arabic-form letters onto their Urdu equivalents (the big one).
  2. Handle the zero-width non-joiner consistently.
  3. Decide, explicitly, what to do about short-vowel diacritics.
  4. Detect Roman Urdu, so the choice to keep or drop it is a *decision*.
  5. Measure what all of that bought you.

Note what this file does NOT do: nothing about letter shaping. Urdu letters
change form depending on position in the word — initial, medial, final,
isolated. That is *rendering*, done by your font at display time. Unicode
stores one base letter regardless of shape, and your tokenizer never sees the
shapes. People lose days here solving their font's problem.
"""

import argparse
import unicodedata
from collections import Counter

import regex


# ---------------------------------------------------------------------------
# 1. The Arabic/Urdu confusion. This is the real encoding problem.
# ---------------------------------------------------------------------------
# Urdu and Arabic share a script but not a character inventory. Web-scraped
# Urdu is full of Arabic-form letters — from Arabic keyboards, from copy-paste,
# from bad OCR, from software that assumed "Arabic script" means "Arabic".
# They look nearly identical. They are different code points. To your model,
# `کرو` and `كرو` are two unrelated words.
ARABIC_TO_URDU = {
    "\u064A": "\u06CC",  # ي ARABIC YEH        -> ی FARSI YEH        (the most common by far)
    "\u0649": "\u06CC",  # ى ALEF MAKSURA      -> ی FARSI YEH
    "\u0643": "\u06A9",  # ك ARABIC KAF        -> ک KEHEH
    "\u0647": "\u06C1",  # ه ARABIC HEH        -> ہ HEH GOAL
    "\u0629": "\u06C3",  # ة TEH MARBUTA       -> ۃ TEH MARBUTA GOAL
    "\u06BE": "\u06BE",  # ھ DOACHASHMEE HEH   -> itself (listed so you don't "fix" it)
    "\u0660": "\u06F0", "\u0661": "\u06F1", "\u0662": "\u06F2",  # Arabic-Indic digits
    "\u0663": "\u06F3", "\u0664": "\u06F4", "\u0665": "\u06F5",  # -> Extended (Urdu) forms
    "\u0666": "\u06F6", "\u0667": "\u06F7", "\u0668": "\u06F8",
    "\u0669": "\u06F9",
    "\u060C": "\u060C",  # ، Arabic comma is correct for Urdu; kept deliberately
}

# Short-vowel diacritics (harakat). Urdu normally omits them; they appear in
# poetry, religious text, and teaching material. Same word, two spellings.
DIACRITICS = "".join([
    "\u064B", "\u064C", "\u064D",   # tanween
    "\u064E", "\u064F", "\u0650",   # zabar, pesh, zer
    "\u0651", "\u0652",             # tashdeed, jazm/sukun
    "\u0653", "\u0654", "\u0655",   # maddah, hamza above/below
    "\u0670",                       # superscript alef
])

ZWNJ = "\u200C"   # zero-width non-joiner: stops two letters joining
ZWJ = "\u200D"    # zero-width joiner: forces them to join
ZWSP = "\u200B"   # zero-width space: almost always accidental


def normalize_urdu(text: str, strip_diacritics: bool = True, keep_zwnj: bool = False) -> str:
    """Fold everything onto one canonical form.

    The two flags are the two real decisions of this step. There is no
    universally right answer — but there is a universally wrong one, which is
    letting different files make different choices by accident.
    """
    text = unicodedata.normalize("NFC", text)
    text = "".join(ARABIC_TO_URDU.get(ch, ch) for ch in text)

    if strip_diacritics:
        text = "".join(ch for ch in text if ch not in DIACRITICS)

    text = text.replace(ZWSP, "")          # never intentional
    text = text.replace(ZWJ, "")           # rendering hint, not content
    text = text.replace(ZWNJ, ZWNJ if keep_zwnj else "")

    text = regex.sub(r"[ \t]+", " ", text)
    return "\n".join(line.strip() for line in text.splitlines())


# ---------------------------------------------------------------------------
# 2. Roman Urdu. Decide on purpose, not by accident.
# ---------------------------------------------------------------------------
ARABIC_SCRIPT = regex.compile(r"[\p{Script=Arabic}]")
LATIN = regex.compile(r"[A-Za-z]")


def script_profile(line: str) -> str:
    """Classify one line as urdu-script, roman/latin, mixed, or other.

    A very large share of Urdu online is typed in English letters. There is no
    standard spelling for it. Ask yourself directly: is that your language or
    not? If your users type Roman Urdu, you must support it. If you want script
    Urdu only, you must filter it out deliberately.
    """
    arabic = len(ARABIC_SCRIPT.findall(line))
    latin = len(LATIN.findall(line))
    total = arabic + latin
    if total == 0:
        return "other"
    r = arabic / total
    if r > 0.9:
        return "urdu-script"
    if r < 0.1:
        return "roman/latin"
    return "mixed"


# ---------------------------------------------------------------------------
# 3. Tokenizers, so we can measure the effect.
# ---------------------------------------------------------------------------
class GraphemeTokenizer:
    name = "grapheme"

    def __init__(self, text): self.units = sorted(set(self.tokenize(text)))
    @property
    def vocab_size(self): return len(self.units)
    def tokenize(self, text): return regex.findall(r"\X", text)


class WordTokenizer:
    """Whitespace words. Not for training — for *counting the vocabulary*,
    which is how we see the Arabic/Urdu duplication problem directly."""
    name = "word"

    def __init__(self, text): self.units = sorted(set(text.split()))
    @property
    def vocab_size(self): return len(self.units)
    def tokenize(self, text): return text.split()


def fertility(tokenizer, text: str) -> float:
    words = text.split()
    return len(tokenizer.tokenize(text)) / len(words) if words else 0.0


# ---------------------------------------------------------------------------
# A sample with the mess deliberately baked in.
# ---------------------------------------------------------------------------
# Same four sentences twice: once spelled with correct Urdu letters, once with
# Arabic-form yeh/kaf/heh — exactly what you get from a real web scrape.
SAMPLE = (
    "علم حاصل کرو چاہے تمہیں چین جانا پڑے\n"
    "کتاب انسان کی بہترین دوست ہے\n"
    "محنت کا پھل ہمیشہ میٹھا ہوتا ہے\n"
    "وقت کی قدر کرنا سیکھو\n"
    # --- the same lines, Arabic-form letters (ي ك ه instead of ی ک ہ) ---
    "علم حاصل كرو چاهے تمهيں چين جانا پڑے\n"
    "كتاب انسان كي بهترين دوست هے\n"
    "محنت كا پهل هميشہ ميٹها هوتا هے\n"
    "وقت كي قدر كرنا سيكهو\n"
    # --- diacritics, as you'd find in poetry or a textbook ---
    "عِلم حاصِل کَرو\n"
    # --- Roman Urdu, which is a decision, not an accident ---
    "ilm hasil karo chahe tumhe cheen jana pare\n"
    "kitab insan ki behtareen dost hai\n"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=None)
    ap.add_argument("--keep-diacritics", action="store_true")
    ap.add_argument("--keep-zwnj", action="store_true")
    args = ap.parse_args()

    raw = open(args.corpus, encoding="utf-8").read() if args.corpus else SAMPLE

    # --- Step A: what is even in this file? -------------------------------
    print("=== script profile (before anything) ===")
    profile = Counter(script_profile(ln) for ln in raw.splitlines() if ln.strip())
    for kind, n in profile.most_common():
        print(f"  {kind:<12} {n:>3} lines")

    script_only = "\n".join(ln for ln in raw.splitlines()
                            if script_profile(ln) in ("urdu-script", "mixed"))

    # --- Step B: the effect of normalization ------------------------------
    clean = normalize_urdu(script_only,
                           strip_diacritics=not args.keep_diacritics,
                           keep_zwnj=args.keep_zwnj)

    print("\n=== what normalization actually bought you ===")
    print(f"{'':<22} {'chars':>7} {'unique chars':>13} {'unique words':>13}")
    print("-" * 58)
    for label, t in (("before", script_only), ("after", clean)):
        print(f"{label:<22} {len(t):>7} {len(set(t)):>13} {WordTokenizer(t).vocab_size:>13}")

    dropped = WordTokenizer(script_only).vocab_size - WordTokenizer(clean).vocab_size
    print(f"\n{dropped} 'words' disappeared. They were never different words —")
    print("they were the same words spelled with Arabic-form letters.")

    # --- Step C: show one pair, in hex, because eyes lie ------------------
    print("\n=== why you must not trust your eyes ===")
    a, b = "کرو", "كرو"          # Urdu keheh vs Arabic kaf
    print(f"  {a}  ->  {[hex(ord(c)) for c in a]}")
    print(f"  {b}  ->  {[hex(ord(c)) for c in b]}")
    print(f"  equal on screen? yes.   equal to Python? {a == b}")
    print(f"  after normalize_urdu?   {normalize_urdu(a) == normalize_urdu(b)}")

    # --- Step D: fertility, honestly --------------------------------------
    held_out = normalize_urdu("علم حاصل کرو چاہے تمہیں چین جانا پڑے")
    gr = GraphemeTokenizer(clean)
    print("\n=== fertility on held-out Urdu ===")
    print(f"  grapheme tokenizer: {fertility(gr, held_out):.2f} tokens/word "
          f"(vocab {gr.vocab_size})")
    print("  Expect smaller gains than Sanskrit. Urdu already tokenizes")
    print("  reasonably well under general-purpose tokenizers. Report that.")


if __name__ == "__main__":
    main()
