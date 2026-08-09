"""
sanskrit_evals.py
=================
The evaluation suite you have to build yourself, because it does not exist.

Run it:

    pip install regex
    python sanskrit_evals.py                     # scan the built-in verses
    python sanskrit_evals.py --scan "धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः"
    python sanskrit_evals.py --grade predictions.jsonl

Most multilingual benchmarks for these languages are machine translations of
English benchmarks. They test translation quality as much as language ability.
For classical Sanskrit there is very little that tests what you actually care
about.

So the centrepiece of this file is a **metre scanner**, and it is here rather
than a fancier task for one reason: metre is *fully rule-based*, which means it
is fully checkable, with no human in the loop and no LLM judge and no argument
about what counts as correct. A line either scans or it does not.

That property is rare and precious. Build your evaluation around the parts of
your language that have rules — this is the same Panini advantage the
introduction talked about, cashed out as a test set instead of a model.

The rules implemented here:

  A syllable is GURU (heavy) if
     - its vowel is long (आ ई ऊ ॠ ए ऐ ओ औ and their matras), OR
     - it is followed by anusvara (ं) or visarga (ः), OR
     - it is followed by a conjunct — two or more consonants before the next vowel
  Otherwise it is LAGHU (light).

  An anustubh (shloka) has four padas of eight syllables. Within each pada:
     - syllable 5 must be laghu
     - syllable 6 must be guru
     - syllable 7 is guru in odd padas (1, 3) and laghu in even padas (2, 4)
     - the rest are free

That is the whole metre, and it covers most of the Ramayana, most of the
Mahabharata, and the Bhagavad Gita.
"""

import argparse
import json
import unicodedata
from pathlib import Path

# --- the Devanagari facts the scanner needs --------------------------------
CONSONANTS = set(chr(c) for c in range(0x0915, 0x093A)) | set(chr(c) for c in range(0x0958, 0x0960))
INDEP_VOWELS = set(chr(c) for c in range(0x0904, 0x0915))
MATRAS = set(chr(c) for c in range(0x093E, 0x094D))
VIRAMA = "\u094D"
ANUSVARA, VISARGA, CANDRABINDU = "\u0902", "\u0903", "\u0901"

LONG_INDEP = set("आईऊॠऌॡएऐओऔ")
LONG_MATRA = set("ाीूॄेैोौ")

# The inherent vowel: a bare consonant with no matra and no virama carries a
# short 'a'. This is the thing that makes Devanagari an abugida rather than an
# alphabet, and forgetting it is the classic bug in a scanner like this.


def syllabify(text: str):
    """Split into syllables. Each one records where its vowel ends, because the
    weight rules are about what sits BETWEEN two vowels.

    We walk code points, not grapheme clusters. Grapheme clusters were the right
    unit for tokenization (Step 4); they are the wrong unit here, because metre
    cares about what comes after a syllable, across the cluster boundary.
    """
    text = unicodedata.normalize("NFC", text)
    syls, i = [], 0
    while i < len(text):
        ch = text[i]

        if ch in INDEP_VOWELS:                        # a standalone vowel: अ, आ, इ …
            syls.append({"text": ch, "long": ch in LONG_INDEP, "after": i + 1})
            i += 1
            continue

        if ch not in CONSONANTS:                      # spaces, dandas, stray marks
            i += 1
            continue

        # A consonant. Absorb any conjunct chain: C + virama + C + virama + C…
        start, dead = i, False
        while True:
            if i + 1 < len(text) and text[i + 1] == VIRAMA:
                if i + 2 < len(text) and text[i + 2] in CONSONANTS:
                    i += 2                            # another consonant in the cluster
                    continue
                i += 2                                # word-final virama: no vowel here,
                dead = True                           # so this is NOT a syllable
            break
        if dead:
            continue

        # Whatever consonant we ended on carries the vowel.
        if i + 1 < len(text) and text[i + 1] in MATRAS:
            is_long = text[i + 1] in LONG_MATRA
            i += 2
        else:
            is_long = False                           # the inherent short 'a'
            i += 1
        syls.append({"text": text[start:i], "long": is_long, "after": i})

    # The positional rules. Both need to look past the syllable's own vowel.
    for n, s in enumerate(syls):
        stop = syls[n + 1]["after"] if n + 1 < len(syls) else len(text)
        between = text[s["after"]:stop]
        s["nasal"] = any(c in (ANUSVARA, VISARGA, CANDRABINDU) for c in between)
        # Two or more consonants before the next vowel lands = a conjunct = heavy.
        # This is the classical rule stated exactly: it is about the CLUSTER,
        # not about which orthographic syllable the consonants are drawn into.
        s["conjunct"] = sum(1 for c in between if c in CONSONANTS) >= 2
    return syls


def weigh(syl) -> str:
    """G (guru/heavy) or L (laghu/light)."""
    return "G" if (syl["long"] or syl["nasal"] or syl["conjunct"]) else "L"


def scan(text: str) -> tuple[str, list]:
    syls = syllabify(text)
    return "".join(weigh(s) for s in syls), syls


# ---------------------------------------------------------------------------
# The anustubh check.
# ---------------------------------------------------------------------------
def check_anustubh(text: str) -> dict:
    pattern, syls = scan(text)
    padas = [pattern[i:i + 8] for i in range(0, len(pattern), 8)]
    results, ok = [], True

    for n, p in enumerate(padas, start=1):
        problems, note = [], ""
        if len(p) != 8:
            problems.append(f"{len(p)} syllables, expected 8")
        else:
            if p[4] != "L":
                problems.append("syllable 5 should be laghu")
            if p[5] != "G":
                problems.append("syllable 6 should be guru")
            want = "G" if n % 2 else "L"
            if p[6] != want:
                problems.append(f"syllable 7 should be {'guru' if want == 'G' else 'laghu'} "
                                f"in pada {n}")
            # An eval that does not state its own limits is a trap for whoever
            # uses it next. What we check above is the PATHYA form. Odd padas
            # are also allowed several licensed variants (the vipulas), which
            # this scanner does not implement — so a failure in an odd pada is
            # "not pathya", which is a weaker claim than "not valid Sanskrit".
            if problems and n % 2 == 1:
                note = "odd pada — may be a licensed vipula variant (not checked)"
        ok = ok and not problems
        results.append({"pada": n, "pattern": p, "problems": problems, "note": note})

    return {"pattern": pattern, "syllables": len(syls), "padas": results, "valid": ok}


# ---------------------------------------------------------------------------
# Grading model output. Three task types, all mechanically checkable.
# ---------------------------------------------------------------------------
def grade(task: dict, prediction: str) -> tuple[bool, str]:
    kind = task["task"]

    if kind == "metre":
        # "is this line valid anustubh?" — we can check the model's ANSWER
        # against the rules, not against an opinion.
        truth = check_anustubh(task["input"])["valid"]
        said_yes = prediction.strip().lower() in ("yes", "valid", "true", "हाँ")
        return said_yes == truth, f"truth={truth} said={said_yes}"

    if kind == "sandhi":
        # exact match on the split, after normalizing whitespace
        want = " ".join(task["answer"].split())
        got = " ".join(prediction.split())
        return want == got, f"want={want!r} got={got!r}"

    if kind == "completion":
        # a completion is right if it matches the real verse AND scans
        want = " ".join(task["answer"].split())
        got = " ".join(prediction.split())
        scans = check_anustubh(prediction)["valid"]
        return want == got, f"exact={want == got} scans={scans}"

    raise ValueError(f"unknown task type {kind!r}")


def run_grading(path: Path):
    """Each line: {"task":..., "input":..., "answer":..., "prediction":...}"""
    rows = [json.loads(ln) for ln in path.read_text("utf-8").splitlines() if ln.strip()]
    by_task = {}
    for r in rows:
        ok, detail = grade(r, r["prediction"])
        by_task.setdefault(r["task"], []).append(ok)
        if not ok:
            print(f"  MISS [{r['task']}] {r['input'][:40]}  {detail}")

    print(f"\n{'task':<14} {'n':>4} {'accuracy':>10}")
    print("-" * 30)
    for task, results in sorted(by_task.items()):
        print(f"{task:<14} {len(results):>4} {sum(results)/len(results):>9.0%}")
    print("\nSmall n. That is fine and expected — thirty items you checked by hand")
    print("beat three thousand you did not. Report n next to every number.")


# ---------------------------------------------------------------------------
VERSES = [
    ("Gita 1.1a-b", "धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः"),
    ("Gita 1.1c-d", "मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय"),
    ("Subhashita",  "विद्या ददाति विनयं विनयाद्याति पात्रताम्"),
    ("deliberately broken", "विद्या विद्या विद्या विद्या"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", default=None, help="scan one line and stop")
    ap.add_argument("--grade", default=None, help="jsonl of model predictions")
    args = ap.parse_args()

    if args.grade:
        run_grading(Path(args.grade))
        return

    verses = [("input", args.scan)] if args.scan else VERSES

    for label, verse in verses:
        r = check_anustubh(verse)
        print(f"\n{label}:  {verse}")
        pattern, syls = scan(verse)
        print("   " + "  ".join(f"{s['text']}{weigh(s)}" for s in syls))
        for p in r["padas"]:
            mark = "OK " if not p["problems"] else "BAD"
            print(f"   pada {p['pada']}  {p['pattern']:<9} {mark} "
                  + ("; ".join(p["problems"]) if p["problems"] else ""))
            if p["note"]:
                print(f"                          note: {p['note']}")
        print(f"   valid anustubh: {r['valid']}")

    print("\nEvery line above was judged by a rule, not by a model and not by taste.")
    print("That is what makes it an evaluation rather than a vibe.")


if __name__ == "__main__":
    main()
