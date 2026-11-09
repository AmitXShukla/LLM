"""
normalize.py — clean Urdu text before it reaches the model (or the eval)
========================================================================

Two kinds of mess show up in every Urdu business dataset:

1. URDU SCRIPT that looks right but uses the wrong code points.
   Text pasted from Arabic keyboards, old websites or PDFs often uses Arabic
   letters that LOOK like Urdu letters: Arabic yeh (ي) instead of Urdu yeh (ی),
   Arabic kaf (ك) instead of Urdu keheh (ک), Arabic heh (ه) instead of Urdu
   heh goal (ہ). A search for "کارڈ" will not match "كارڈ". Tokenizers split
   them differently too. We map them to the Urdu forms.

2. ROMAN URDU, where every customer spells the same word differently:
   "bohat / bohot / bht", "nahi / nai / nahin", "hai / hy / he". We collapse
   the most common variants so intent detection and analytics see one word.

This is a STARTER normalizer. Grow the tables with your client's data, and
always run the same normalizer on training data, eval data and live traffic.

    python normalize.py "mera card gum ho gya hy, bht pareshan hun"
    python normalize.py --file tickets.txt > tickets.clean.txt
"""

import argparse
import re
import sys
import unicodedata

# --- 1. Urdu script -----------------------------------------------------------
ARABIC_TO_URDU = str.maketrans({
    "ي": "ی",  # ي Arabic yeh        -> ی Farsi/Urdu yeh
    "ى": "ی",  # ى alef maksura      -> ی
    "ك": "ک",  # ك Arabic kaf        -> ک keheh
    "ه": "ہ",  # ه Arabic heh        -> ہ heh goal (Urdu's normal 'h')
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
})
# Short-vowel marks (zabar, zer, pesh, tanween, shadda, sukun, superscript alef).
# Most Urdu text omits them; a few sources include them. Mixed data confuses
# the model, so we strip them everywhere.
DIACRITICS = re.compile("[ً-ْٰ]")
TATWEEL = "ـ"   # ـ decorative stretching, carries no meaning


def normalize_urdu(text):
    text = unicodedata.normalize("NFC", text)
    text = text.translate(ARABIC_TO_URDU)
    text = DIACRITICS.sub("", text).replace(TATWEEL, "")
    text = text.replace("‌", " ").replace("‍", "")   # stray zero-width joiners
    return re.sub(r"\s+", " ", text).strip()


# --- 2. Roman Urdu -----------------------------------------------------------
ROMAN_VARIANTS = {
    "nahi": ["nai", "nhi", "nahin", "nahee", "nae"],
    "hai": ["hy", "hae", "hay"],   # not "he"/"h": too ambiguous with English
    "hain": ["hn", "hen"],
    "bohat": ["bohot", "bht", "bahut", "bhot"],
    "kya": ["kia", "kyaa"],
    "gaya": ["gya", "gyaa"],
    "hoon": ["hun", "hu", "hon"],
    "kaise": ["kese", "kaisay", "kesay"],
    "paisay": ["paise", "pese", "paisey"],
    "please": ["plz", "pls", "plzz"],
    "shukriya": ["shukria", "thx"],
    "mujhe": ["mujhy", "mjhe", "mujhay"],
}
_LOOKUP = {v: k for k, vs in ROMAN_VARIANTS.items() for v in vs}


def normalize_roman(text):
    text = text.lower()
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)     # "bohattt" -> "bohatt"; keeps real doubles like "aap"
    words = re.findall(r"[a-z]+|[^a-z\s]+", text)
    out = [_LOOKUP.get(w, w) for w in words]
    return re.sub(r"\s+([,.!?])", r"\1", " ".join(out)).strip()


def normalize(text):
    """Pick the right normalizer by looking at which script dominates."""
    arabic = sum(1 for c in text if "؀" <= c <= "ۿ")
    latin = sum(1 for c in text if c.isascii() and c.isalpha())
    return normalize_urdu(text) if arabic >= latin else normalize_roman(text)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("text", nargs="?")
    p.add_argument("--file")
    args = p.parse_args(argv)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            for line in f:
                print(normalize(line.rstrip("\n")))
    elif args.text:
        print(normalize(args.text))
    else:
        for line in sys.stdin:
            print(normalize(line.rstrip("\n")))


if __name__ == "__main__":
    main()
