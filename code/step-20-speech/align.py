"""
align.py
========
Forced alignment: you already have the text, so stop asking the model to guess it.

This is the single most useful idea in the chapter. For a podcast you need
speech recognition, because nobody knows what was said. For the Rigveda, the
Gita, the Quran or the Ramcharitmanas you *already have the words* - in print,
in several recensions. What you do not have is the link between those words and
the sound: which second of which recording is which syllable of which verse.

Forced alignment produces exactly that link. Give it audio plus the transcript
you believe is correct, and it returns a start and end time for every token.

It buys you four things at once:

  * TRAINING DATA. Timestamped audio-text pairs are what you need to fine-tune a
    speech model on Sanskrit. One three-hour recitation with a printed text
    becomes thousands of labelled clips, and you labelled none of them by hand.
  * PRONUNCIATION AND METRE. Syllable durations fall straight out of the
    timings, so you can check a recitation against the metre it claims to use.
  * WHERE THE ORAL TRADITION DIFFERS FROM THE PRINTED ONE. Alignment fails
    locally, with a low score, exactly where the reciter says something the
    edition does not have. Those failures are not noise. They are the finding.
  * A CITATION. Every clip you keep can name its verse, its edition and its
    second in the recording.

How it works
------------
A CTC speech model turns audio into a grid of scores: for each ~20 ms frame, how
likely is each letter, plus a special "blank" meaning "nothing new here". Normal
recognition searches that grid for the best *any* text. Forced alignment
searches it for the best path that spells *your* text and nothing else. It is
the same Viterbi dynamic program, with the answer pinned down.

That algorithm is ~40 lines and it is implemented below from scratch, so you can
read it rather than trust it. The acoustic model that produces the grid is
pluggable: --smoke uses a synthetic grid (no download, no GPU), and the real
path uses torchaudio's MMS forced-alignment bundle, which covers over a thousand
languages.

Run it
------
    python3 align.py --smoke
    python3 align.py --audio recitation.wav --text verses.txt --out aligned.json

verses.txt: one verse, line or pada per line. Those lines are what you get
timings for, so split it the way you want to cite it.
"""

import argparse
import json
import math
import sys
import unicodedata
from pathlib import Path

NEG = float("-inf")


# ===========================================================================
# PART 1 - The algorithm: CTC forced alignment, from scratch
# ===========================================================================
# CTC inserts an optional blank between every pair of labels, so the state
# sequence we search is  blank, l1, blank, l2, blank, ... l_N, blank  -- length
# 2N+1. From state s at frame t you may stay at s, step to s+1, or skip one
# blank to s+2, and that skip is only legal when the two labels differ (or else
# "aa" would collapse to "a", which is the whole reason blanks exist).

def ctc_forced_align(log_probs, targets, blank=0):
    """log_probs: T frames x V log-probabilities. targets: your token ids.

    Returns (path, score): path[t] is the index into `targets` that frame t
    belongs to, or None when the frame is a blank.
    """
    T, N = len(log_probs), len(targets)
    if N == 0 or T == 0:
        return [], NEG
    S = 2 * N + 1
    labels = [blank] * S
    for i, tok in enumerate(targets):
        labels[2 * i + 1] = tok
    if T < N:
        raise ValueError(
            f"{T} frames cannot spell {N} tokens. The audio is shorter than the "
            "text - wrong file, or the text covers more than this recording."
        )

    alpha = [[NEG] * S for _ in range(T)]
    back = [[-1] * S for _ in range(T)]
    alpha[0][0] = log_probs[0][blank]        # start on a blank ...
    alpha[0][1] = log_probs[0][labels[1]]    # ... or straight on the first label

    for t in range(1, T):
        row, prev = alpha[t], alpha[t - 1]
        for s in range(S):
            best, best_s = prev[s], s                      # stay
            if s > 0 and prev[s - 1] > best:               # advance one
                best, best_s = prev[s - 1], s - 1
            if (s > 1 and labels[s] != blank
                    and labels[s] != labels[s - 2]
                    and prev[s - 2] > best):               # skip the blank
                best, best_s = prev[s - 2], s - 2
            if best == NEG:
                continue
            row[s] = best + log_probs[t][labels[s]]
            back[t][s] = best_s

    # A valid path ends on the last label or on the blank after it.
    end = S - 1 if alpha[T - 1][S - 1] >= alpha[T - 1][S - 2] else S - 2
    score = alpha[T - 1][end]
    if score == NEG:
        raise ValueError("no alignment exists - check the language and the text")

    states = [0] * T
    s = end
    for t in range(T - 1, -1, -1):
        states[t] = s
        if t:
            s = back[t][s]

    path = [None if labels[s] == blank else (s - 1) // 2 for s in states]
    return path, score / T          # per-frame score: comparable across lengths


def token_spans(path, n_tokens, frame_s):
    """Collapse a frame path into one (start, end) per token, in seconds."""
    first = [None] * n_tokens
    last = [None] * n_tokens
    for t, idx in enumerate(path):
        if idx is None:
            continue
        if first[idx] is None:
            first[idx] = t
        last[idx] = t
    spans = []
    for i in range(n_tokens):
        if first[i] is None:            # never emitted: swallowed by a neighbour
            spans.append(None)
        else:
            spans.append((first[i] * frame_s, (last[i] + 1) * frame_s))
    return spans


def group_into_lines(spans, line_lengths, lines):
    """Roll token timings up to the unit you will cite: verse, pada, line."""
    out, cursor = [], 0
    for text, count in zip(lines, line_lengths):
        chunk = [s for s in spans[cursor:cursor + count] if s]
        cursor += count
        if not chunk:
            out.append({"text": text, "start": None, "end": None,
                        "aligned_tokens": 0, "tokens": count})
            continue
        out.append({
            "text": text,
            "start": round(chunk[0][0], 3),
            "end": round(chunk[-1][1], 3),
            "aligned_tokens": len(chunk),
            "tokens": count,
            "coverage": round(len(chunk) / count, 3),
        })
    return out


# ===========================================================================
# PART 2 - Devanagari to Latin, because the aligner's alphabet is Latin
# ===========================================================================
# The MMS aligner shares one small Latin alphabet across every language, so
# Devanagari text has to be romanized before it can be aligned. This is a
# deliberately plain, sound-oriented romanization: it is never shown to a reader
# and never stored as text, it only has to be consistent. (If you can get the
# character vocabulary out of an Indic CTC model - IndicConformer's CTC head,
# for instance - you can align in Devanagari directly and skip this entirely.
# That is the better path when it is available.)

VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu",
    "ऋ": "ri", "ॠ": "rii", "ऌ": "li", "ए": "e", "ऐ": "ai", "ओ": "o",
    "औ": "au", "ऍ": "e", "ऑ": "o",
}
CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh",
    "फ़": "f", "य़": "y",
}
MATRAS = {        # these satisfy the consonant's inherent vowel
    "ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "ृ": "ri",
    "ॄ": "rii", "ॢ": "li", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॅ": "e", "ॉ": "o",
}
SIGNS = {"ं": "n", "ँ": "n", "ः": "h", "़": ""}     # these do not
VIRAMA = "्"


def romanize_devanagari(text: str) -> str:
    """Devanagari -> bare Latin letters, keeping the inherent 'a' rule."""
    text = unicodedata.normalize("NFC", text)
    out, pending_consonant = [], False
    for ch in text:
        if ch in CONSONANTS:
            if pending_consonant:
                out.append("a")          # previous consonant had no matra
            out.append(CONSONANTS[ch])
            pending_consonant = True
        elif ch in MATRAS:
            out.append(MATRAS[ch])
            pending_consonant = False
        elif ch == VIRAMA:
            pending_consonant = False    # explicitly no vowel
        elif ch in SIGNS:
            if pending_consonant:
                out.append("a")
                pending_consonant = False
            out.append(SIGNS[ch])
        else:
            if pending_consonant:
                out.append("a")
                pending_consonant = False
            if ch in VOWELS:
                out.append(VOWELS[ch])
            elif ch.isalpha():
                out.append(ch.lower())
            elif ch.isspace():
                out.append(" ")
            # punctuation, dandas and digits are dropped: they make no sound
    if pending_consonant:
        out.append("a")
    return " ".join("".join(out).split())


# ===========================================================================
# PART 3 - Getting the score grid: a real model, or a synthetic one
# ===========================================================================

def emissions_from_mms(wav_path: Path):
    """torchaudio's MMS forced-alignment model. ~1 GB download, first run only.

        pip install torch torchaudio soundfile
    """
    import torch
    import torchaudio

    bundle = torchaudio.pipelines.MMS_FA
    model = bundle.get_model(with_star=False)
    vocab = bundle.get_dict(star=None)       # {"a": 0, ...}; <blank> is index 0

    waveform, rate = torchaudio.load(str(wav_path))
    if rate != 16_000:
        waveform = torchaudio.functional.resample(waveform, rate, 16_000)
        rate = 16_000
    waveform = waveform.mean(dim=0, keepdim=True)        # mono

    with torch.inference_mode():
        emission, _ = model(waveform)
        log_probs = torch.log_softmax(emission, dim=-1)[0]

    frame_s = waveform.size(1) / log_probs.size(0) / rate
    return log_probs.tolist(), vocab, frame_s


def tokenize(lines, vocab):
    """Romanize, map to vocab ids, and remember how many tokens each line got."""
    ids, lengths, dropped = [], [], set()
    for line in lines:
        roman = romanize_devanagari(line)
        count = 0
        for ch in roman:
            if ch == " ":
                continue
            if ch in vocab:
                ids.append(vocab[ch])
                count += 1
            else:
                dropped.add(ch)
        lengths.append(count)
    return ids, lengths, dropped


# ---------------------------------------------------------------------------
# The synthetic grid, for --smoke: we invent a true timing, build a score grid
# that agrees with it, add noise, and check the aligner recovers it.
# ---------------------------------------------------------------------------
def synthetic_emissions(targets, vocab_size, frames_per_token=4, blank_every=5):
    import random
    rng = random.Random(7)
    truth, frames = [], []
    for i, tok in enumerate(targets):
        for k in range(frames_per_token):
            frames.append(tok)
            truth.append(i)
        if i % blank_every == blank_every - 1:          # occasional pause
            frames.append(0)
            truth.append(None)
    log_probs = []
    for want in frames:
        row = [math.log(0.02 + 0.01 * rng.random()) for _ in range(vocab_size)]
        row[want] = math.log(0.85)
        log_probs.append(row)
    return log_probs, truth


def smoke():
    verse = [
        "अग्निमीळे पुरोहितं",
        "यज्ञस्य देवमृत्विजम्",
        "होतारं रत्नधातमम्",
    ]
    print("verse lines:")
    for line in verse:
        print(f"  {line}   ->  {romanize_devanagari(line)}")

    # A toy vocabulary built from the text itself; <blank> must be id 0.
    letters = sorted({c for line in verse
                      for c in romanize_devanagari(line) if c != " "})
    vocab = {"<blank>": 0}
    for i, c in enumerate(letters, start=1):
        vocab[c] = i
    print(f"\ntoy vocab: {len(vocab)} symbols, blank at 0")

    targets, lengths, dropped = tokenize(verse, vocab)
    assert not dropped, dropped
    log_probs, truth = synthetic_emissions(targets, len(vocab))
    frame_s = 0.02

    path, score = ctc_forced_align(log_probs, targets, blank=0)
    spans = token_spans(path, len(targets), frame_s)
    aligned = group_into_lines(spans, lengths, verse)

    print(f"\n{len(log_probs)} frames, {len(targets)} tokens, "
          f"per-frame score {score:.3f}")
    print(f"{'start':>7} {'end':>7}  {'cov':>5}  line")
    for row in aligned:
        print(f"{row['start']:7.2f} {row['end']:7.2f}  {row['coverage']:5.0%}  "
              f"{row['text']}")

    # Did we recover the timing we invented? Compare frame by frame.
    matched = sum(1 for a, b in zip(path, truth) if a == b or b is None)
    accuracy = matched / len(truth)
    monotonic = all(
        aligned[i]["end"] <= aligned[i + 1]["start"] + 1e-9
        for i in range(len(aligned) - 1)
    )
    print(f"\nframe accuracy vs. the planted truth: {accuracy:.1%}")
    print(f"lines in order and non-overlapping: {monotonic}")
    ok = accuracy > 0.95 and monotonic
    print("SMOKE PASS" if ok else "SMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Align audio to text you already have.")
    p.add_argument("--audio", type=Path, help="16 kHz mono WAV")
    p.add_argument("--text", type=Path, help="one verse/line per line")
    p.add_argument("--out", type=Path, default=Path("aligned.json"))
    p.add_argument("--min-score", type=float, default=-1.5,
                   help="per-frame score below this means the text and the "
                        "recitation disagree - look at it by hand")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.audio and args.text):
        p.error("give --audio FILE.wav --text FILE.txt, or --smoke")

    lines = [ln.strip() for ln in
             args.text.read_text(encoding="utf-8").splitlines() if ln.strip()]
    log_probs, vocab, frame_s = emissions_from_mms(args.audio)
    targets, lengths, dropped = tokenize(lines, vocab)
    if dropped:
        print(f"  ! dropped {len(dropped)} symbol(s) the aligner has no letter "
              f"for: {''.join(sorted(dropped))}")

    path, score = ctc_forced_align(log_probs, targets, blank=0)
    spans = token_spans(path, len(targets), frame_s)
    aligned = group_into_lines(spans, lengths, lines)

    result = {
        "audio_file": args.audio.name,
        "text_file": args.text.name,
        "aligner": "torchaudio MMS_FA",
        "frame_seconds": round(frame_s, 5),
        "per_frame_score": round(score, 4),
        "trustworthy": score >= args.min_score,
        "lines": aligned,
    }
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                        encoding="utf-8")

    print(f"{len(lines)} lines, {len(targets)} tokens, "
          f"per-frame score {score:.3f}")
    for row in aligned:
        flag = "" if row.get("coverage", 0) > 0.8 else "   <- check this one"
        print(f"  {row['start']:8.2f} {row['end']:8.2f}  {row['text'][:40]}{flag}")
    if score < args.min_score:
        print("\n! low score overall: the recitation and this edition probably "
              "do not match. That disagreement is a finding - record it.")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
