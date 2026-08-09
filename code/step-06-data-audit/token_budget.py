"""
token_budget.py
===============
Counts what you actually have, works out what you actually need, and prints the
gap. That gap is the most important number in your project, and almost everyone
guesses it instead of measuring it.

Run it:

    pip install regex
    python token_budget.py --data ./data                 # your corpus
    python token_budget.py --data ./data --params 500e6  # for a specific model size

Two rules for using this file:

  1. Count with YOUR tokenizer from Step 4, not a general-purpose one. The
     numbers differ by 2-3x and yours is the one that governs your training run.

  2. Count DEDUPLICATED tokens. Raw totals are flattering and meaningless — the
     same verse appears across a dozen Sanskrit sources. This file does a cheap
     exact-duplicate pass so the headline number is not a lie; Step 7 does the
     near-duplicate pass, which usually removes considerably more.
"""

import argparse
import hashlib
import unicodedata
from pathlib import Path

import regex


def load_tokenizer(path: str | None):
    """Your Step 4 BPE if you have it; the grapheme fallback if you don't."""
    if path:
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(path)
        return ("step-4 BPE", lambda t: len(tok.encode(t).ids))
    return ("grapheme fallback", lambda t: len(regex.findall(r"\X", t)))


def count(data_dir: Path, count_tokens):
    """Return (docs, unique_docs, chars, tokens, tokens_after_exact_dedup)."""
    seen, docs, chars, toks, uniq_toks = set(), 0, 0, 0, 0
    for p in sorted(data_dir.rglob("*.txt")):
        text = unicodedata.normalize("NFC", p.read_text("utf-8"))
        n = count_tokens(text)
        docs += 1
        chars += len(text)
        toks += n
        h = hashlib.sha256(text.encode()).hexdigest()
        if h not in seen:
            seen.add(h)
            uniq_toks += n
    return docs, len(seen), chars, toks, uniq_toks


# A useful model wants roughly 5-20 tokens of training data per parameter.
# The low end is the "you can get away with it" figure; the high end is where
# results actually stop improving.
BUDGET_LOW, BUDGET_HIGH = 5, 20

SIZES = [("100M", 100e6), ("500M", 500e6), ("1B", 1e9), ("7B", 7e9)]


def human(n: float) -> str:
    for unit, scale in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if n >= scale:
            return f"{n / scale:.1f}{unit}"
    return f"{n:.0f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="folder of .txt files")
    ap.add_argument("--tokenizer", default=None, help="path to sanskrit_bpe.json from Step 4")
    ap.add_argument("--params", type=float, default=None,
                    help="the model size you have in mind, e.g. 500e6")
    args = ap.parse_args()

    name, count_tokens = load_tokenizer(args.tokenizer)
    docs, uniq, chars, toks, uniq_toks = count(Path(args.data), count_tokens)

    print(f"tokenizer: {name}")
    print(f"documents: {docs:,}  ({uniq:,} unique after exact dedup)")
    print(f"characters: {chars:,}")
    print(f"tokens (raw):        {toks:,}")
    print(f"tokens (deduped):    {uniq_toks:,}   <- the honest number\n")

    print("what different model sizes want:")
    print(f"{'model':>8} {'tokens wanted':>20} {'you have':>12} {'shortfall':>12}")
    print("-" * 56)
    targets = [(human(args.params), args.params)] if args.params else SIZES
    for label, p in targets:
        lo, hi = p * BUDGET_LOW, p * BUDGET_HIGH
        short = f"{lo / uniq_toks:,.0f}x" if uniq_toks else "inf"
        print(f"{label:>8} {human(lo) + ' - ' + human(hi):>20} "
              f"{human(uniq_toks):>12} {short:>12}")

    print("\nThe rightmost column is how many times more data you would need.")
    print("If it is a large number, that is not a failure of your search.")
    print("It is the actual state of the world. Read Step 6 and then Step 11.")


if __name__ == "__main__":
    main()
