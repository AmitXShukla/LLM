"""
train_sanskrit_bpe.py
=====================
The grapheme tokenizer in `devanagari_tokenizer.py` was the right *first*
answer: it makes invalid output unrepresentable, and it costs you one line of
code. This file is the next step — a real subword tokenizer, trained on your
corpus, with the numbers to prove it is better.

Run it:

    pip install tokenizers regex
    python train_sanskrit_bpe.py                       # built-in sample corpus
    python train_sanskrit_bpe.py --corpus corpus.txt --vocab-size 32000

Three experiments live in this file, and all three are things a large
generalist team will never bother to run on Sanskrit:

  1. Does a Devanagari-aware pre-tokenizer beat an English one? (`--pattern`)
  2. What vocabulary size is actually right? (`--sweep`)
  3. Does splitting sandhi before training help or hurt? (`--sandhi`)

Do not take the answers from this file. Take the *method*. Your corpus is not
this corpus, and the whole point of Step 3 was that you now measure instead of
guess.
"""

import argparse
import unicodedata
from pathlib import Path

import regex
from tokenizers import Tokenizer, Regex, models, trainers, pre_tokenizers, normalizers, decoders


# ---------------------------------------------------------------------------
# The pre-tokenizer, which is where the real decision lives.
# ---------------------------------------------------------------------------
# `\p{M}` is the Unicode category for combining marks — every vowel sign, the
# virama, the nukta, anusvara, visarga. Pulling `\p{M}` into the letter run is
# the single change that stops BPE from ever cutting a syllable between its
# consonant and its vowel sign.
INDIC_SPLIT = r"[\p{L}\p{M}]+|[\u0964\u0965]|\p{N}+|[^\s\p{L}\p{M}\p{N}]+"
LATIN_SPLIT = r"\p{L}+|\p{N}+|[^\s\p{L}\p{N}]+"   # the English assumption


def build_tokenizer(pattern: str = "indic") -> Tokenizer:
    tok = Tokenizer(models.BPE(unk_token="<unk>"))

    # NFC first. Always. Skip this and identical-looking aksharas take two
    # vocabulary slots and split your training signal in half.
    tok.normalizer = normalizers.NFC()

    rx = INDIC_SPLIT if pattern == "indic" else LATIN_SPLIT
    tok.pre_tokenizer = pre_tokenizers.Sequence([
        pre_tokenizers.Split(pattern=Regex(rx), behavior="isolated"),
        pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False),
    ])
    tok.decoder = decoders.ByteLevel()
    return tok


def train(texts, vocab_size: int, pattern: str = "indic") -> Tokenizer:
    tok = build_tokenizer(pattern)
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        special_tokens=["<unk>", "<s>", "</s>", "<pad>"],
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        show_progress=False,
        min_frequency=2,
    )
    tok.train_from_iterator(texts, trainer)
    return tok


# ---------------------------------------------------------------------------
# Baselines, so the numbers mean something.
# ---------------------------------------------------------------------------
class Grapheme:
    name = "grapheme (Step 1)"
    def __init__(self, text): self.units = sorted(set(self.cut(text)))
    @property
    def vocab_size(self): return len(self.units)
    def cut(self, t): return regex.findall(r"\X", unicodedata.normalize("NFC", t))


class Codepoint:
    name = "codepoint"
    def __init__(self, text): self.units = sorted(set(unicodedata.normalize("NFC", text)))
    @property
    def vocab_size(self): return len(self.units)
    def cut(self, t): return list(unicodedata.normalize("NFC", t))


class HF:
    def __init__(self, tok, name): self.tok, self.name = tok, name
    @property
    def vocab_size(self): return self.tok.get_vocab_size()
    def cut(self, t): return self.tok.encode(t).tokens


def fertility(tok, text: str) -> float:
    words = text.split()
    return len(tok.cut(text)) / len(words) if words else 0.0


def chars_per_token(tok, text: str) -> float:
    n = len(tok.cut(text))
    return len(text) / n if n else 0.0


# ---------------------------------------------------------------------------
# A deliberately naive sandhi splitter.
# ---------------------------------------------------------------------------
# Real sandhi splitting is a research problem with published tools (and Step 15
# is where we take it seriously). This handles a handful of the most common
# vowel joins and nothing else. It exists so you can run the A/B honestly on a
# *cheap* splitter before deciding whether a good one is worth the dependency.
SANDHI_RULES = [
    (regex.compile(r"ा(?=\p{L})"), "ा "),      # long-a often marks a join
    (regex.compile(r"ो(?=\s*\p{L})"), "ः "),   # visarga -> o before voiced sounds
    (regex.compile(r"श्च"), "ः च"),             # -aḥ + ca
    (regex.compile(r"द्ध(?=र्म)"), "त् ध"),      # ...ad + dharma
]


def split_sandhi_naive(text: str) -> str:
    for rx, repl in SANDHI_RULES:
        text = rx.sub(repl, text)
    return regex.sub(r" +", " ", text)


SAMPLE = """धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः ।
मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥
विद्या ददाति विनयं विनयाद्याति पात्रताम् ।
पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥
सर्वे भवन्तु सुखिनः सर्वे सन्तु निरामयाः ।
सर्वे भद्राणि पश्यन्तु मा कश्चिद्दुःखभाग्भवेत् ॥
यदा यदा हि धर्मस्य ग्लानिर्भवति भारत ।
अभ्युत्थानमधर्मस्य तदात्मानं सृजाम्यहम् ॥
सत्यमेव जयते नानृतं सत्येन पन्था विततो देवयानः ।
अहिंसा परमो धर्मः सर्वभूतहिते रताः ।
उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत ।
वसुधैव कुटुम्बकम् इति उदारचरितानां भावना ।
ज्ञानं परमं ध्येयं तपसा च विवर्धते ।
न हि ज्ञानेन सदृशं पवित्रमिह विद्यते ।"""

HELD_OUT = "धर्मस्य तत्त्वं ज्ञानेन प्राप्यते श्रीगणेशाय नमः सत्यमेव जयते"


def report(rows, title):
    print(f"\n=== {title} ===")
    print(f"{'tokenizer':<24} {'vocab':>7} {'tokens':>7} {'fertility':>10} {'chars/token':>12}")
    print("-" * 64)
    for tok in rows:
        print(f"{tok.name:<24} {tok.vocab_size:>7} {len(tok.cut(HELD_OUT)):>7} "
              f"{fertility(tok, HELD_OUT):>10.2f} {chars_per_token(tok, HELD_OUT):>12.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=None)
    ap.add_argument("--vocab-size", type=int, default=800)
    ap.add_argument("--sweep", action="store_true", help="try several vocabulary sizes")
    ap.add_argument("--sandhi", action="store_true", help="A/B the naive sandhi splitter")
    args = ap.parse_args()

    text = Path(args.corpus).read_text("utf-8") if args.corpus else SAMPLE
    lines = [ln for ln in text.splitlines() if ln.strip()]
    print(f"corpus: {len(text):,} chars, {len(text.split()):,} words, {len(lines)} lines")
    print(f"held-out: {HELD_OUT}")

    # --- Experiment 1: does the pre-tokenizer matter? ---------------------
    report([
        Codepoint(text),
        Grapheme(text),
        HF(train(lines, args.vocab_size, "latin"), f"BPE latin-split"),
        HF(train(lines, args.vocab_size, "indic"), f"BPE indic-split"),
    ], f"experiment 1 — pre-tokenizer, vocab_size={args.vocab_size}")

    # --- Experiment 2: how big should the vocabulary be? ------------------
    if args.sweep:
        report([HF(train(lines, v, "indic"), f"BPE indic v={v}")
                for v in (300, 600, 1200, 2400)],
               "experiment 2 — vocabulary size sweep")
        print("\nWatch for the point where fertility stops improving. Past it you are")
        print("buying embedding-table parameters and getting nothing back — and in a")
        print("small model that table can be most of your weights.")

    # --- Experiment 3: split sandhi first? --------------------------------
    if args.sandhi:
        split_lines = [split_sandhi_naive(ln) for ln in lines]
        report([
            HF(train(lines, args.vocab_size, "indic"), "BPE on raw text"),
            HF(train(split_lines, args.vocab_size, "indic"), "BPE on sandhi-split"),
        ], "experiment 3 — sandhi splitting")
        print("\nThe splitter above is deliberately crude. If a crude splitter already")
        print("moves the number, a good one is worth the dependency. If it does not,")
        print("you just saved yourself a component that can be wrong at inference time.")

    # A tokenizer that cannot rebuild its input is a silent data-loss bug.
    best = train(lines, args.vocab_size, "indic")
    assert best.decode(best.encode(HELD_OUT).ids) == HELD_OUT, "round-trip failed!"
    print("\nround-trip (encode -> decode) is lossless. OK")

    best.save("sanskrit_bpe.json")
    print("saved -> sanskrit_bpe.json  (publish this file; it is a real contribution)")


if __name__ == "__main__":
    main()
