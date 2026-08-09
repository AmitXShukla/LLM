"""
bpe_from_scratch.py
===================
Byte Pair Encoding, written out in full, with no libraries. Plus the one
measurement that tells you whether a tokenizer is any good for your language:
**fertility**.

Run it:

    pip install regex
    python bpe_from_scratch.py                    # uses the built-in sample corpus
    python bpe_from_scratch.py --corpus corpus.txt --vocab-size 500

Why write BPE by hand when `tokenizers` exists?

Because the algorithm is about forty lines and takes ten minutes to read, and
once you have read it you stop treating the tokenizer as magic. Every argument
in this book about fertility, about vocabulary size, about pre-tokenization
damage, is an argument about the loop in `train_bpe()` below. You cannot reason
about it from the outside.

The one thing to notice as you read: BPE itself is language-neutral. It just
counts pairs. **Everything that goes wrong for Devanagari goes wrong in
`pre_tokenize()`, before BPE ever runs.** That is the whole lesson of Step 3.
"""

import argparse
import unicodedata
from collections import Counter

import regex  # third-party `regex`, not stdlib `re` — we need \X and \p{...}


# ---------------------------------------------------------------------------
# 0. Normalization. Do this before anything else, always.
# ---------------------------------------------------------------------------
def normalize(text: str) -> str:
    """NFC-compose the text.

    Two Devanagari strings can look pixel-identical on screen and still be
    different code-point sequences. To you they are one word; to an
    un-normalized tokenizer they are two words competing for two vocabulary
    slots and splitting the training signal in half. NFC folds them together.
    """
    return unicodedata.normalize("NFC", text)


# ---------------------------------------------------------------------------
# 1. Pre-tokenization. This is where languages get hurt.
# ---------------------------------------------------------------------------
# The GPT-2 pattern, roughly. Written for English: it splits on spaces, keeps
# leading spaces attached, and treats letters, digits and punctuation as
# separate runs. `\p{L}` means "any Unicode letter", so it *does* match
# Devanagari — the damage is subtler than a crash.
GPT2_ISH = regex.compile(r"'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+")

# An Indic-aware pattern. Two differences that matter:
#   - `\p{M}` (combining marks: vowel signs, virama, nukta) is pulled into the
#     letter run, so a syllable never gets cut between its consonant and its
#     vowel sign.
#   - the danda (।) and double danda (॥) are treated as punctuation, because
#     that is what they are.
INDIC = regex.compile(r" ?[\p{L}\p{M}]+| ?\p{N}+| ?[\u0964\u0965]| ?[^\s\p{L}\p{M}\p{N}]+|\s+")


def pre_tokenize(text: str, pattern) -> list[str]:
    """Cut text into rough chunks *before* BPE runs. BPE never merges across
    these boundaries, so a bad cut here can never be repaired later."""
    return pattern.findall(text)


# ---------------------------------------------------------------------------
# 2. BPE training. This is the whole algorithm.
# ---------------------------------------------------------------------------
def train_bpe(text: str, vocab_size: int, pattern=INDIC, verbose: bool = False):
    """Learn a merge table.

    Start with single characters. Repeatedly find the most common adjacent
    pair and glue it into one new token. Stop when the vocabulary is big
    enough. That is it — there is no step four.
    """
    # Each pre-token becomes a tuple of characters; identical pre-tokens are
    # counted once with a frequency, which is what makes this fast enough to
    # read. (A real implementation counts bytes; characters are clearer here.)
    word_freqs = Counter(pre_tokenize(normalize(text), pattern))
    words = {tuple(w): f for w, f in word_freqs.items()}

    alphabet = sorted({ch for w in words for ch in w})
    vocab = list(alphabet)
    merges: list[tuple[str, str]] = []

    while len(vocab) < vocab_size:
        # Count every adjacent pair, weighted by how often its word appears.
        pairs = Counter()
        for word, freq in words.items():
            for a, b in zip(word, word[1:]):
                pairs[(a, b)] += freq
        if not pairs:
            break

        best, count = pairs.most_common(1)[0]
        if count < 2:
            break  # nothing left worth merging

        # Apply the merge everywhere it occurs.
        merged = best[0] + best[1]
        words = {_merge_word(word, best, merged): freq for word, freq in words.items()}
        merges.append(best)
        vocab.append(merged)

        if verbose and len(merges) <= 10:
            print(f"  merge {len(merges):>3}: {best[0]!r} + {best[1]!r} -> {merged!r}  ({count}x)")

    return vocab, merges


def _merge_word(word: tuple, pair: tuple, merged: str) -> tuple:
    """Replace every occurrence of `pair` inside one word with `merged`."""
    out, i = [], 0
    while i < len(word):
        if i < len(word) - 1 and (word[i], word[i + 1]) == pair:
            out.append(merged)
            i += 2
        else:
            out.append(word[i])
            i += 1
    return tuple(out)


# ---------------------------------------------------------------------------
# 3. A tokenizer that uses the merge table.
# ---------------------------------------------------------------------------
class BPETokenizer:
    name = "bpe"

    def __init__(self, vocab, merges, pattern=INDIC):
        self.pattern = pattern
        self.units = list(vocab)
        self.stoi = {u: i for i, u in enumerate(self.units)}
        self.itos = {i: u for u, i in self.stoi.items()}
        # Merge rank = the order a merge was learned. Applying merges in rank
        # order at encode time is what makes encoding match training.
        self.ranks = {pair: i for i, pair in enumerate(merges)}

    @property
    def vocab_size(self) -> int:
        return len(self.units)

    def _encode_chunk(self, chunk: str) -> list[str]:
        parts = list(chunk)
        while len(parts) > 1:
            # Of all adjacent pairs present, apply the one learned earliest.
            candidates = [(self.ranks[p], i)
                          for i, p in enumerate(zip(parts, parts[1:]))
                          if p in self.ranks]
            if not candidates:
                break
            _, i = min(candidates)
            parts[i:i + 2] = [parts[i] + parts[i + 1]]
        return parts

    def tokenize(self, text: str) -> list[str]:
        out = []
        for chunk in pre_tokenize(normalize(text), self.pattern):
            out.extend(self._encode_chunk(chunk))
        return out

    def encode(self, text: str) -> list[int]:
        return [self.stoi[t] for t in self.tokenize(text) if t in self.stoi]

    def decode(self, ids) -> str:
        return "".join(self.itos[int(i)] for i in ids)


# ---------------------------------------------------------------------------
# 4. The measurement. This is your real deliverable for Step 3.
# ---------------------------------------------------------------------------
def fertility(tokenizer, text: str) -> float:
    """Average number of tokens per whitespace-separated word.

    English on a normal tokenizer sits near 1.3. If Sanskrit sits at 3.5 on the
    same tokenizer, every Sanskrit user is paying roughly 2.7x more per word —
    in context window, in training cost, and in serving cost, forever.
    """
    words = normalize(text).split()
    if not words:
        return 0.0
    return len(tokenizer.tokenize(text)) / len(words)


def compression(tokenizer, text: str) -> float:
    """Characters per token. Higher is better. Useful because it does not
    depend on whitespace, which matters for compounding languages where
    'one word' is a slippery idea."""
    tokens = tokenizer.tokenize(text)
    return len(normalize(text)) / len(tokens) if tokens else 0.0


# ---------------------------------------------------------------------------
# Two baselines to measure against, so the BPE numbers mean something.
# ---------------------------------------------------------------------------
class CodepointTokenizer:
    """One token per Unicode code point. Shatters Devanagari syllables."""
    name = "codepoint"

    def __init__(self, text): self.units = sorted(set(normalize(text)))
    @property
    def vocab_size(self): return len(self.units)
    def tokenize(self, text): return list(normalize(text))


class GraphemeTokenizer:
    """One token per grapheme cluster (~ one akshara). From Step 4."""
    name = "grapheme"

    def __init__(self, text): self.units = sorted(set(self.tokenize(text)))
    @property
    def vocab_size(self): return len(self.units)
    def tokenize(self, text): return regex.findall(r"\X", normalize(text))


# ---------------------------------------------------------------------------
# A tiny built-in corpus so the file runs with zero setup.
# ---------------------------------------------------------------------------
SAMPLE = """
धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः ।
मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥
सर्वे भवन्तु सुखिनः सर्वे सन्तु निरामयाः ।
सर्वे भद्राणि पश्यन्तु मा कश्चिद्दुःखभाग्भवेत् ॥
विद्या ददाति विनयं विनयाद्याति पात्रताम् ।
पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥
यदा यदा हि धर्मस्य ग्लानिर्भवति भारत ।
अभ्युत्थानमधर्मस्य तदात्मानं सृजाम्यहम् ॥
सत्यमेव जयते नानृतं सत्येन पन्था विततो देवयानः ।
अहिंसा परमो धर्मः सर्वभूतहिते रताः ।
ॐ सह नाववतु सह नौ भुनक्तु सह वीर्यं करवावहै ।
उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत ।
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=None, help="text file; omit to use the built-in sample")
    ap.add_argument("--vocab-size", type=int, default=300)
    ap.add_argument("--pattern", default="indic", choices=["indic", "gpt2"],
                    help="which pre-tokenizer regex to use")
    args = ap.parse_args()

    text = open(args.corpus, encoding="utf-8").read() if args.corpus else SAMPLE
    pattern = INDIC if args.pattern == "indic" else GPT2_ISH

    print(f"corpus: {len(text)} chars, {len(text.split())} words\n")

    print(f"training BPE to vocab_size={args.vocab_size} with the '{args.pattern}' pre-tokenizer:")
    vocab, merges = train_bpe(text, args.vocab_size, pattern, verbose=True)
    print(f"  ... {len(merges)} merges learned, final vocab {len(vocab)}\n")

    bpe = BPETokenizer(vocab, merges, pattern)
    cp = CodepointTokenizer(text)
    gr = GraphemeTokenizer(text)

    held_out = "धर्मस्य तत्त्वं ज्ञानेन प्राप्यते श्रीगणेशाय नमः"
    print(f"held-out text: {held_out}\n")

    print(f"{'tokenizer':<12} {'vocab':>7} {'tokens':>8} {'fertility':>10} {'chars/token':>12}")
    print("-" * 53)
    for tok in (cp, gr, bpe):
        print(f"{tok.name:<12} {tok.vocab_size:>7} {len(tok.tokenize(held_out)):>8} "
              f"{fertility(tok, held_out):>10.2f} {compression(tok, held_out):>12.2f}")

    print("\nhow each one cuts the first two words:")
    for tok in (cp, gr, bpe):
        cut = tok.tokenize("धर्मस्य तत्त्वं")
        print(f"  {tok.name:<12} {' | '.join(cut)}")

    # Prove the round trip, because a tokenizer that cannot rebuild its input
    # is a silent data-loss bug.
    assert bpe.decode(bpe.encode(held_out)) == normalize(held_out), "BPE round-trip failed!"
    print("\nBPE round-trip (encode -> decode) is lossless. OK")

    # -----------------------------------------------------------------------
    # The A/B that matters: same algorithm, same vocab size, same corpus.
    # The ONLY difference is the regex that runs before BPE.
    # -----------------------------------------------------------------------
    print("\n=== pre-tokenizer A/B (same BPE, same vocab size, only the regex differs) ===")
    print(f"{'pre-tokenizer':<16} {'pre-tokens':>11} {'fertility':>10} {'chars/token':>12}")
    print("-" * 52)
    for label, pat in (("gpt2-ish", GPT2_ISH), ("indic-aware", INDIC)):
        v, m = train_bpe(text, args.vocab_size, pat)
        t = BPETokenizer(v, m, pat)
        print(f"{label:<16} {len(pre_tokenize(text, pat)):>11} "
              f"{fertility(t, held_out):>10.2f} {compression(t, held_out):>12.2f}")
    print("\nSame algorithm. Different cut. That gap is free performance.")


if __name__ == "__main__":
    main()
