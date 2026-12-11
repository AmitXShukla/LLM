"""
audit_asr.py
============
Score a speech model on *your* audio, and catch the three failures that make a
word error rate lie to you.

Everybody quotes WER. Almost nobody checks whether the number means anything.
On Indian languages it very often does not, and in exactly three ways:

  1. SCRIPT DRIFT. The model heard the words correctly and wrote them in the
     wrong alphabet - Devanagari audio transcribed in Latin letters, or Hindi
     written in Perso-Arabic. Every word counts as wrong, so WER goes past
     100%, and the model looks useless when in fact it only needs
     transliterating. Published Indic benchmarks have measured Whisper
     large-v3-turbo at over 130% WER for this reason alone.

  2. FORMAT MISMATCH. The reference says "do hazaar" and the model writes
     "2000". Not an error - a normalisation job you have not done yet.

  3. REPETITION LOOP. Autoregressive models (the Whisper family) get stuck and
     emit the same phrase forty times, usually on long or quiet chunks. The
     transcript is garbage but the first half looked fine.

So this script reports WER and CER, *and* a verdict on whether those numbers
should be believed at all. No third-party libraries: every number here can be
traced to a line of code you can read, which is the whole point.

Run it
------
    python3 audit_asr.py --smoke
    python3 audit_asr.py --pairs pairs.jsonl --lang sa

pairs.jsonl: one JSON object per line, with at least
    {"id": "rv-1-1-a", "reference": "<what is really said>",
     "hypothesis": "<what the model wrote>"}
optionally "lang" per row, which overrides --lang.
"""

import argparse
import json
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Unicode blocks, so "is this the right script?" is a question we can answer.
# ---------------------------------------------------------------------------
SCRIPT_RANGES = {
    "devanagari": [(0x0900, 0x097F), (0xA8E0, 0xA8FF)],   # + Devanagari Extended
    "bengali":    [(0x0980, 0x09FF)],
    "gurmukhi":   [(0x0A00, 0x0A7F)],
    "gujarati":   [(0x0A80, 0x0AFF)],
    "oriya":      [(0x0B00, 0x0B7F)],
    "tamil":      [(0x0B80, 0x0BFF)],
    "telugu":     [(0x0C00, 0x0C7F)],
    "kannada":    [(0x0C80, 0x0CFF)],
    "malayalam":  [(0x0D00, 0x0D7F)],
    "arabic":     [(0x0600, 0x06FF), (0x0750, 0x077F),
                   (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],
    "latin":      [(0x0041, 0x005A), (0x0061, 0x007A), (0x00C0, 0x024F)],
}

# Which script each language is written in, for the codes these models use.
LANG_SCRIPT = {
    "sa": "devanagari", "hi": "devanagari", "mr": "devanagari",
    "ne": "devanagari", "kok": "devanagari", "mai": "devanagari",
    "doi": "devanagari", "brx": "devanagari", "awa": "devanagari",
    "bn": "bengali", "as": "bengali",
    "ta": "tamil", "te": "telugu", "kn": "kannada", "ml": "malayalam",
    "gu": "gujarati", "pa": "gurmukhi", "or": "oriya",
    "ur": "arabic", "sd": "arabic", "ks": "arabic",
    "en": "latin",
}

# The Sanskrit full stops. They carry no sound, so they must not count as errors.
DANDA, DOUBLE_DANDA = "।", "॥"

# Spoken numbers, in the languages this chapter uses, for the format check.
NUMBER_WORDS = {
    "devanagari": ["एक", "दो", "तीन", "चार", "पाँच", "पांच", "छह", "सात", "आठ",
                   "नौ", "दस", "शत", "सहस्र", "हज़ार", "हजार", "लाख", "करोड़",
                   "द्वि", "त्रि", "प्रथम", "द्वितीय", "तृतीय"],
    "tamil": ["ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "பத்து", "நூறு", "ஆயிரம்"],
    "telugu": ["ఒకటి", "రెండు", "మూడు", "నాలుగు", "ఐదు", "పది", "వంద", "వేయి"],
    "arabic": ["ایک", "دو", "تین", "چار", "پانچ", "دس", "سو", "ہزار", "لاکھ"],
}


def script_of(ch: str):
    code = ord(ch)
    for name, ranges in SCRIPT_RANGES.items():
        for lo, hi in ranges:
            if lo <= code <= hi:
                return name
    return None


def script_profile(text: str):
    """Which scripts is this text actually in, as fractions of letters seen?"""
    counts, total = {}, 0
    for ch in text:
        name = script_of(ch)
        if name is None:
            continue
        counts[name] = counts.get(name, 0) + 1
        total += 1
    if not total:
        return {}, 0
    return {k: v / total for k, v in sorted(
        counts.items(), key=lambda kv: -kv[1])}, total


# ---------------------------------------------------------------------------
# Normalisation. Do this identically to reference and hypothesis, or your
# numbers compare two different things.
# ---------------------------------------------------------------------------
KEEP_PUNCT_OUT = set(",.;:!?\"'()[]{}<>-–—…`|/\\" + DANDA + DOUBLE_DANDA + "॰،؍؎؏؛؟")


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text)      # same codepoints for same letter
    text = "".join(" " if ch in KEEP_PUNCT_OUT else ch for ch in text)
    # Strip the Unicode punctuation categories too, so we do not have to list
    # every mark every script uses.
    text = "".join(
        " " if unicodedata.category(ch).startswith("P") else ch for ch in text
    )
    return " ".join(text.split()).casefold()


# ---------------------------------------------------------------------------
# Edit distance, once, used for both word and character rates.
# ---------------------------------------------------------------------------
def edit_distance(a, b) -> int:
    """Levenshtein, two rows at a time so a long verse does not blow up memory."""
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(min(
                previous[j] + 1,            # deletion
                current[j - 1] + 1,         # insertion
                previous[j - 1] + (ca != cb),  # substitution
            ))
        previous = current
    return previous[-1]


def error_rate(reference, hypothesis, unit="word") -> float:
    ref = reference.split() if unit == "word" else list(reference.replace(" ", ""))
    hyp = hypothesis.split() if unit == "word" else list(hypothesis.replace(" ", ""))
    if not ref:
        return 0.0 if not hyp else 1.0
    return edit_distance(ref, hyp) / len(ref)


# ---------------------------------------------------------------------------
# The three checks that decide whether the rates above mean anything.
# ---------------------------------------------------------------------------
def check_script(hypothesis: str, expected_script: str):
    profile, letters = script_profile(hypothesis)
    share = profile.get(expected_script, 0.0)
    drifted_to = next((k for k in profile if k != expected_script), None)
    return {
        "expected_script": expected_script,
        "share_in_expected_script": round(share, 3),
        "letters_seen": letters,
        "drifted_to": drifted_to if share < 0.9 else None,
        "profile": {k: round(v, 3) for k, v in profile.items()},
    }


def check_numerals(reference: str, hypothesis: str, expected_script: str):
    """Reference spells numbers out, model writes digits (or the reverse)."""
    words = NUMBER_WORDS.get(expected_script, [])
    ref_has_words = any(w in reference for w in words)
    hyp_has_words = any(w in hypothesis for w in words)
    hyp_digits = sum(ch.isdigit() for ch in hypothesis)
    ref_digits = sum(ch.isdigit() for ch in reference)
    mismatch = (ref_has_words and not hyp_has_words and hyp_digits > 0) or \
               (ref_digits > 0 and hyp_digits == 0 and hyp_has_words)
    return {"format_mismatch": mismatch,
            "ref_digits": ref_digits, "hyp_digits": hyp_digits}


def check_repetition(hypothesis: str, n=3, min_repeats=4):
    """Find an n-gram repeated back to back - the classic Whisper loop."""
    tokens = hypothesis.split()
    worst = 1
    phrase = None
    for size in range(1, n + 1):
        i = 0
        while i + size <= len(tokens):
            gram = tokens[i:i + size]
            repeats, j = 1, i + size
            while tokens[j:j + size] == gram:
                repeats += 1
                j += size
            if repeats > worst:
                worst, phrase = repeats, " ".join(gram)
            i = max(i + 1, j - size)
    return {"max_consecutive_repeats": worst,
            "looped": worst >= min_repeats,
            "phrase": phrase if worst >= min_repeats else None}


def verdict(row):
    """What a reader should conclude. Order matters: drift beats everything."""
    if row["script"]["letters_seen"] == 0:
        return "EMPTY", "the model returned no letters at all"
    if row["script"]["share_in_expected_script"] < 0.5:
        return "SCRIPT DRIFT", (
            f"only {row['script']['share_in_expected_script']:.0%} of letters are "
            f"{row['script']['expected_script']}"
            + (f", mostly {row['script']['drifted_to']}"
               if row["script"]["drifted_to"] else "")
            + " - the error rates below are meaningless"
        )
    if row["repetition"]["looped"]:
        return "REPETITION LOOP", (
            f"\"{row['repetition']['phrase']}\" repeats "
            f"{row['repetition']['max_consecutive_repeats']}x in a row"
        )
    if row["numerals"]["format_mismatch"]:
        return "FORMAT MISMATCH", "digits vs. spelled-out numbers; normalise first"
    if row["cer"] <= 0.10:
        return "OK", "usable as corpus after a spot check"
    if row["cer"] <= 0.25:
        return "WEAK", "usable as a draft for human correction, not as truth"
    return "POOR", "wrong model, wrong language code, or wrong audio quality"


def audit_pair(reference: str, hypothesis: str, lang: str):
    expected = LANG_SCRIPT.get(lang, "latin")
    ref_n, hyp_n = normalise(reference), normalise(hypothesis)
    row = {
        "lang": lang,
        "wer": round(error_rate(ref_n, hyp_n, "word"), 4),
        "cer": round(error_rate(ref_n, hyp_n, "char"), 4),
        "script": check_script(hypothesis, expected),
        "numerals": check_numerals(reference, hypothesis, expected),
        "repetition": check_repetition(hyp_n),
    }
    row["verdict"], row["because"] = verdict(row)
    return row


def report(rows):
    print(f"{'id':<16} {'lang':<5} {'WER':>7} {'CER':>7} {'script':>7}  verdict")
    print("-" * 78)
    for r in rows:
        print(f"{r['id'][:16]:<16} {r['lang']:<5} {r['wer'] * 100:6.1f}% "
              f"{r['cer'] * 100:6.1f}% "
              f"{r['script']['share_in_expected_script'] * 100:6.0f}%  "
              f"{r['verdict']}")
        if r["verdict"] != "OK":
            print(f"{'':<16} {'':<5} {'':>7} {'':>7} {'':>7}  -> {r['because']}")

    usable = [r for r in rows if r["verdict"] in ("OK", "WEAK")]
    print("-" * 78)
    if usable:
        print(f"comparable rows: {len(usable)}/{len(rows)}   "
              f"mean CER {sum(r['cer'] for r in usable) / len(usable) * 100:.1f}%   "
              f"mean WER {sum(r['wer'] for r in usable) / len(usable) * 100:.1f}%")
    else:
        print(f"comparable rows: 0/{len(rows)} - do not quote an average from this")
    broken = len(rows) - len(usable)
    if broken:
        print(f"{broken} row(s) excluded. Fix the cause, do not average over it.")


# ---------------------------------------------------------------------------
# Smoke test: four hand-made cases, one for each failure plus a good one.
# ---------------------------------------------------------------------------
SMOKE = [
    {"id": "good", "lang": "sa",
     "reference": "अग्निमीळे पुरोहितं यज्ञस्य देवमृत्विजम् ॥",
     "hypothesis": "अग्निमीळे पुरोहितं यज्ञस्य देवम् ऋत्विजम्"},
    {"id": "script-drift", "lang": "sa",
     "reference": "अग्निमीळे पुरोहितं यज्ञस्य देवमृत्विजम् ॥",
     "hypothesis": "agnim ile purohitam yajnasya devam rtvijam"},
    {"id": "repetition", "lang": "hi",
     "reference": "यह पाठ प्रतिदिन किया जाता है और इससे मन शांत होता है",
     "hypothesis": "यह पाठ प्रतिदिन किया जाता है " + "शांत होता है " * 6},
    {"id": "numerals", "lang": "hi",
     "reference": "इस अध्याय में दो सौ तीन श्लोक हैं",
     "hypothesis": "इस अध्याय में 203 श्लोक हैं"},
]


def main(argv=None):
    p = argparse.ArgumentParser(description="Audit an ASR model honestly.")
    p.add_argument("--pairs", type=Path, help="JSONL with reference + hypothesis")
    p.add_argument("--lang", default="sa", help="default language code")
    p.add_argument("--json", type=Path, help="also write the full report here")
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
        row = audit_pair(item["reference"], item["hypothesis"],
                         item.get("lang", args.lang))
        row["id"] = item.get("id", f"row-{i}")
        rows.append(row)

    report(rows)
    if args.json:
        args.json.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        print(f"\nfull report -> {args.json}")

    if args.smoke:
        want = ["OK", "SCRIPT DRIFT", "REPETITION LOOP", "FORMAT MISMATCH"]
        got = [r["verdict"] for r in rows]
        print("\nSMOKE PASS" if got == want else f"\nSMOKE FAIL: {got} != {want}")
        return 0 if got == want else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
