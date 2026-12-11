"""
ocr_eval.py
===========
Score OCR on Devanagari the way the script actually works - and refuse to
report an average that a single runaway page has already destroyed.

Three things here that a normal OCR scorer does not do.

1. CER PER AKSHARA, NOT PER CODE POINT
   One Devanagari letter-as-written - an *akshara* - is usually several Unicode
   code points: a consonant, maybe a nukta, maybe a virama joining it to
   another consonant, and a matra for the vowel. क्षे is four code points and
   one akshara. So code-point CER *understates* exactly the errors that matter
   on a manuscript: a dropped vowel sign costs one code point out of four and
   scores 25% on that letter, when a reader would say the letter is wrong.
   This is the same grapheme-vs-code-point distinction as the tokenizer in
   [Step 4], and it has the same answer: count the way a reader reads.
   A published 2026 Devanagari OCR benchmark names grapheme-aware scoring as a
   known limitation and future work. This file is that scoring.

2. MEDIAN AND CATASTROPHIC RATE, NOT THE MEAN
   Generative OCR models (the VLM family) fail rarely and enormously: a page
   enters a repetition loop and emits a hundred times the text that is on it.
   The same benchmark measured a model with the *best median* CER of any system
   (1.5%) and a corpus mean of 73.7%, because 2% of pages looped - one of them
   producing 71x the reference length. A mean over that is not a summary, it is
   an artefact. So: report median CER, the fraction of pages above 50% CER, and
   the worst length ratio.

3. AN ERROR TAXONOMY THAT MATCHES THE SCRIPT
   Classical OCR engines and VLMs fail in opposite ways, and a single number
   cannot tell you which you have. Classical engines get the surface wrong -
   numerals and punctuation. VLMs get the *structure* wrong - conjuncts,
   matras, nukta. Knowing which you have tells you what to fix: a numeral
   problem is a normalisation rule, a conjunct problem needs a different model
   or more training data.

Run it
------
    python3 ocr_eval.py --smoke
    python3 ocr_eval.py --pairs pairs.jsonl

pairs.jsonl: one JSON object per line,
    {"id": "folio-012", "reference": "<the true text>", "hypothesis": "<OCR>"}
"""

import argparse
import json
import statistics
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Devanagari, in the pieces this file needs
# ---------------------------------------------------------------------------
VIRAMA = "्"
NUKTA = "़"
DANDA, DOUBLE_DANDA = "।", "॥"
ZWJ, ZWNJ = "‍", "‌"

MATRAS = set("ऺऻािीुूृॄ"
             "ॅॆेैॉॊोौॎॏ"
             "ॕॖॗॢॣ")
# Anusvara, candrabindu, visarga and the other signs that hang off a syllable.
SIGNS = set("ऀँंः")
COMBINING = MATRAS | SIGNS | {VIRAMA, NUKTA, ZWJ, ZWNJ}

DEV_DIGITS = "०१२३४५६७८९"

# The confusions the published Devanagari error taxonomy found to recur across
# every system. They are visual and phonetic at once, which is why they persist.
LOOK_ALIKE = [("ब", "व"),   # ba  / va   ब व
              ("घ", "ध"),   # gha / dha  घ ध
              ("म", "भ"),   # ma  / bha  म भ
              ("द", "ध"),   # da  / dha  द ध
              ("त", "ट")]   # ta  / Ta   त ट
LOOK_ALIKE_SET = {frozenset(pair) for pair in LOOK_ALIKE}


def is_devanagari(ch: str) -> bool:
    return 0x0900 <= ord(ch) <= 0x097F or 0xA8E0 <= ord(ch) <= 0xA8FF


# ---------------------------------------------------------------------------
# 1. Aksharas: grouping code points the way a reader groups them
# ---------------------------------------------------------------------------

def aksharas(text: str):
    """Split Devanagari into letters-as-written.

    Two rules do all the work:
      * a combining mark joins the cluster before it (matra, nukta, anusvara);
      * a consonant *after a virama* joins it too, because that is what a
        conjunct is - क + virama + ष is one written letter, क्ष.
    """
    text = unicodedata.normalize("NFC", text)
    clusters = []
    for ch in text:
        if clusters and ch in COMBINING:
            clusters[-1] += ch
            continue
        if clusters and is_devanagari(ch):
            tail = clusters[-1].rstrip(ZWJ + ZWNJ)
            if tail.endswith(VIRAMA):            # ... so this consonant joins
                clusters[-1] += ch
                continue
        clusters.append(ch)
    return clusters


# ---------------------------------------------------------------------------
# Normalisation, applied identically to both sides
# ---------------------------------------------------------------------------
def normalise(text: str, keep_punctuation=False) -> str:
    text = unicodedata.normalize("NFC", text)
    if not keep_punctuation:
        text = "".join(
            " " if (ch in (DANDA, DOUBLE_DANDA)
                    or unicodedata.category(ch).startswith("P")) else ch
            for ch in text
        )
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# Alignment: one edit distance, with a backtrace so we can classify the edits
# ---------------------------------------------------------------------------
def align(ref, hyp):
    """Levenshtein with a path. Returns (distance, ops).

    ops is a list of ("match"|"sub"|"del"|"ins", ref_item, hyp_item).
    """
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
    for j in range(1, m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1,
                           dp[i - 1][j - 1] + cost)

    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            if dp[i][j] == dp[i - 1][j - 1] + cost:
                ops.append(("match" if cost == 0 else "sub",
                            ref[i - 1], hyp[j - 1]))
                i, j = i - 1, j - 1
                continue
        if i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("del", ref[i - 1], None))
            i -= 1
            continue
        ops.append(("ins", None, hyp[j - 1]))
        j -= 1
    ops.reverse()
    return dp[n][m], ops


def error_rate(ref_items, hyp_items) -> float:
    if not ref_items:
        return 0.0 if not hyp_items else 1.0
    distance, _ = align(ref_items, hyp_items)
    return distance / len(ref_items)


# ---------------------------------------------------------------------------
# 3. Classifying each edit
# ---------------------------------------------------------------------------
def parts(cluster: str):
    """Split one akshara into (base letters, matras, signs, has_nukta)."""
    bases, matras, signs, nukta = [], [], [], False
    for ch in cluster or "":
        if ch == NUKTA:
            nukta = True
        elif ch in MATRAS:
            matras.append(ch)
        elif ch in SIGNS:
            signs.append(ch)
        elif ch in (VIRAMA, ZWJ, ZWNJ):
            continue
        else:
            bases.append(ch)
    return "".join(bases), "".join(matras), "".join(signs), nukta


CATEGORIES = ["conjunct", "matra", "nukta", "anusvara", "numeral",
              "punctuation", "look-alike", "other"]


def classify(kind, ref_cluster, hyp_cluster) -> str:
    cluster = ref_cluster if ref_cluster is not None else hyp_cluster
    if cluster and all(ch in DEV_DIGITS or ch.isdigit() for ch in cluster):
        return "numeral"
    if cluster and all(
            ch in (DANDA, DOUBLE_DANDA)
            or unicodedata.category(ch).startswith("P") for ch in cluster):
        return "punctuation"

    if kind in ("ins", "del"):
        base, matras, signs, nukta = parts(cluster)
        if not base and matras:
            return "matra"
        if not base and signs:
            return "anusvara"
        if not base and nukta:
            return "nukta"
        return "conjunct" if len(base) > 1 else "other"

    r_base, r_matra, r_sign, r_nukta = parts(ref_cluster)
    h_base, h_matra, h_sign, h_nukta = parts(hyp_cluster)

    # Mixed digit systems: Devanagari digits written as Latin ones, or vice
    # versa. The commonest classical-engine error, and never a reading error.
    if (any(c in DEV_DIGITS for c in ref_cluster or "")
            or any(c in DEV_DIGITS for c in hyp_cluster or "")):
        return "numeral"

    if len(r_base) != len(h_base):
        return "conjunct"                       # a conjunct split or merged
    if r_base != h_base:
        if frozenset((r_base, h_base)) in LOOK_ALIKE_SET:
            return "look-alike"
        return "other"
    if r_matra != h_matra:
        return "matra"
    if r_nukta != h_nukta:
        return "nukta"
    if r_sign != h_sign:
        return "anusvara"
    return "other"


def script_share(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if is_devanagari(ch)) / len(letters)


# ---------------------------------------------------------------------------
# Scoring one page
# ---------------------------------------------------------------------------
def score_page(reference: str, hypothesis: str):
    ref_n = normalise(reference)
    hyp_n = normalise(hypothesis)

    ref_cp = list(ref_n.replace(" ", ""))
    hyp_cp = list(hyp_n.replace(" ", ""))
    ref_ak = [a for a in aksharas(ref_n) if not a.isspace()]
    hyp_ak = [a for a in aksharas(hyp_n) if not a.isspace()]

    cer_cp = error_rate(ref_cp, hyp_cp)
    cer_ak = error_rate(ref_ak, hyp_ak)
    wer = error_rate(ref_n.split(), hyp_n.split())
    length_ratio = (len(hyp_cp) / len(ref_cp)) if ref_cp else 0.0

    # Count errors by category, but only on pages that are not runaway output:
    # a looping page would swamp the taxonomy with meaningless insertions.
    share = script_share(hypothesis)
    counts = {name: 0 for name in CATEGORIES}
    # Classify the edits only when there is something to classify. A looping
    # page or a transliterated one would fill the taxonomy with noise and hide
    # the real pattern across the rest of the corpus.
    if length_ratio <= 3.0 and share >= 0.5:
        _, ops = align(ref_ak, hyp_ak)
        for kind, r, h in ops:
            if kind != "match":
                counts[classify(kind, r, h)] += 1

    structural = counts["conjunct"] + counts["matra"] + counts["nukta"]
    surface = counts["numeral"] + counts["punctuation"]
    confusions = counts["look-alike"]

    if share < 0.5 and hypothesis.strip():
        verdict, because = "SCRIPT DRIFT", (
            f"only {share:.0%} of the letters are Devanagari - the model "
            f"transliterated instead of transcribing")
    elif cer_ak > 0.5 or length_ratio > 3.0:
        verdict, because = "CATASTROPHIC", (
            f"output is {length_ratio:.1f}x the reference length - a repetition "
            f"loop, not a reading")
    elif cer_ak <= 0.02:
        verdict, because = "OK", "publishable after a spot check"
    elif confusions > structural and confusions > surface:
        verdict, because = "LOOK-ALIKE CONFUSION", (
            f"{confusions} letter(s) swapped for a visually similar one "
            f"(ba/va, gha/dha, ma/bha, da/dha, ta/Ta) - more pixels per line, "
            f"or a model that has seen this hand")
    elif structural > surface and structural > 0:
        verdict, because = "STRUCTURAL ERRORS", (
            f"{counts['conjunct']} conjunct, {counts['matra']} matra, "
            f"{counts['nukta']} nukta - the model is guessing at the script")
    elif surface > 0:
        verdict, because = "SURFACE ERRORS", (
            f"{counts['numeral']} numeral, {counts['punctuation']} punctuation "
            f"- fix with a normalisation rule, not a bigger model")
    else:
        verdict, because = "WEAK", "usable as a draft for human correction"

    return {
        "cer_codepoint": round(cer_cp, 4),
        "cer_akshara": round(cer_ak, 4),
        "wer": round(wer, 4),
        "ref_codepoints": len(ref_cp),
        "ref_aksharas": len(ref_ak),
        "length_ratio": round(length_ratio, 2),
        "devanagari_share": round(share, 3),
        "errors": counts,
        "verdict": verdict,
        "because": because,
    }


def corpus_summary(rows):
    cers = [r["cer_akshara"] for r in rows]
    catastrophic = [r for r in rows if r["verdict"] == "CATASTROPHIC"]
    totals = {name: sum(r["errors"][name] for r in rows) for name in CATEGORIES}
    return {
        "pages": len(rows),
        "mean_cer_akshara": round(statistics.fmean(cers), 4) if cers else None,
        "median_cer_akshara": round(statistics.median(cers), 4) if cers else None,
        "catastrophic_rate": round(len(catastrophic) / len(rows), 4) if rows else 0,
        "max_length_ratio": round(max((r["length_ratio"] for r in rows),
                                      default=0), 2),
        "errors_by_category": totals,
    }


def report(rows, summary):
    print(f"{'id':<16} {'CER cp':>7} {'CER ak':>7} {'WER':>7} {'len×':>6} "
          f"{'dev':>5}  verdict")
    print("-" * 82)
    for r in rows:
        print(f"{r['id'][:16]:<16} {r['cer_codepoint'] * 100:6.1f}% "
              f"{r['cer_akshara'] * 100:6.1f}% {r['wer'] * 100:6.1f}% "
              f"{r['length_ratio']:6.1f} {r['devanagari_share'] * 100:4.0f}%  "
              f"{r['verdict']}")
        if r["verdict"] != "OK":
            print(f"{'':<16} {'':>7} {'':>7} {'':>7} {'':>6} {'':>5}  "
                  f"-> {r['because']}")

    print("-" * 82)
    print(f"pages {summary['pages']}   "
          f"mean CER {summary['mean_cer_akshara'] * 100:.1f}%   "
          f"MEDIAN CER {summary['median_cer_akshara'] * 100:.1f}%   "
          f"catastrophic {summary['catastrophic_rate']:.0%}   "
          f"worst length {summary['max_length_ratio']:.0f}x")
    if summary["mean_cer_akshara"] > 2 * summary["median_cer_akshara"]:
        print("  ! the mean is more than twice the median: a few runaway pages "
              "are setting it.\n    Quote the median and the catastrophic rate.")

    errors = {k: v for k, v in summary["errors_by_category"].items() if v}
    if errors:
        print("\nerrors by category: "
              + "  ".join(f"{k} {v}" for k, v in sorted(
                  errors.items(), key=lambda kv: -kv[1])))
        structural = sum(errors.get(k, 0) for k in ("conjunct", "matra", "nukta"))
        surface = sum(errors.get(k, 0) for k in ("numeral", "punctuation"))
        confusions = errors.get("look-alike", 0)
        if confusions > structural and confusions > surface:
            print("  mostly LOOK-ALIKE confusions - a resolution problem more "
                  "often than a model problem. Check px/line first.")
        elif structural > surface:
            print("  mostly STRUCTURAL - the engine is guessing at the script. "
                  "Different model, or fine-tune on this hand.")
        elif surface:
            print("  mostly SURFACE - numerals and punctuation. Normalise, "
                  "do not retrain.")


# ---------------------------------------------------------------------------
# Smoke: one page per failure mode this file exists to separate
# ---------------------------------------------------------------------------
TRUE_LINE = "क्षेत्रे धर्मस्य संख्या ५६ विद्यते ॥"

SMOKE = [
    {"id": "clean", "reference": TRUE_LINE, "hypothesis": TRUE_LINE},
    # Every vowel sign dropped: cheap in code points, ruinous in aksharas.
    {"id": "matras-gone", "reference": TRUE_LINE,
     "hypothesis": "क्षत्र धर्मस्य सख्या ५६ वद्यत ॥"},
    # The conjunct क्ष split into two separate letters.
    {"id": "conjunct-split", "reference": TRUE_LINE,
     "hypothesis": "कषेत्रे धर्मस्य संख्या ५६ विद्यते ॥"},
    # Devanagari digits rewritten as Latin ones: a format problem, not a
    # reading problem.
    {"id": "numerals", "reference": TRUE_LINE,
     "hypothesis": "क्षेत्रे धर्मस्य संख्या 56 विद्यते ॥"},
    # Look-alike confusions: ba/va and da/dha.
    {"id": "look-alikes", "reference": "बदले वधू दान",
     "hypothesis": "वदले बधू धान"},
    # The VLM repetition loop.
    {"id": "loop", "reference": TRUE_LINE,
     "hypothesis": "क्षेत्रे धर्मस्य " * 24},
    # Transliterated instead of transcribed.
    {"id": "romanised", "reference": TRUE_LINE,
     "hypothesis": "kshetre dharmasya sankhya 56 vidyate"},
]


def main(argv=None):
    p = argparse.ArgumentParser(description="Score Devanagari OCR honestly.")
    p.add_argument("--pairs", type=Path)
    p.add_argument("--json", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        raw = SMOKE
    elif args.pairs:
        raw = [json.loads(line) for line in
               args.pairs.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        p.error("give --pairs FILE.jsonl, or --smoke")

    rows = []
    for i, item in enumerate(raw):
        row = score_page(item["reference"], item["hypothesis"])
        row["id"] = item.get("id", f"page-{i}")
        rows.append(row)
    summary = corpus_summary(rows)
    report(rows, summary)

    if args.json:
        args.json.write_text(
            json.dumps({"pages": rows, "summary": summary},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nfull report -> {args.json}")

    if args.smoke:
        print("\n--- what the two CER columns are for ---")
        matras = next(r for r in rows if r["id"] == "matras-gone")
        print(f"'matras-gone' loses every vowel sign:")
        print(f"  code-point CER {matras['cer_codepoint']:.1%}  "
              f"-> looks like a small problem")
        print(f"  akshara CER    {matras['cer_akshara']:.1%}  "
              f"-> what a reader sees: {matras['errors']['matra']} wrong letters")
        want = ["OK", "STRUCTURAL ERRORS", "STRUCTURAL ERRORS",
                "SURFACE ERRORS", "LOOK-ALIKE CONFUSION", "CATASTROPHIC",
                "SCRIPT DRIFT"]
        got = [r["verdict"] for r in rows]
        ok = (got == want
              and matras["cer_akshara"] > matras["cer_codepoint"])
        print("\nSMOKE PASS" if ok else f"\nSMOKE FAIL: {got} != {want}")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
