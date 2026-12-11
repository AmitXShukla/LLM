"""
parse_apparatus.py
==================
Get the variant readings out of a critical edition's footnote band.

A critical edition has two parts. The big type at the top is the editor's
reconstructed text. The dense band at the foot of the page is the **critical
apparatus**, and for the questions this book cares about, the apparatus is the
more valuable half - because it is the only place that records what the
manuscripts *actually said*, as opposed to what one editor concluded they
originally said.

An entry looks like this:

    1.1c समवेता ] समुपेता B1 B2 Dn ; समवेताः K ; om. S

Read it as: at verse 1.1, line c, where this edition prints समवेता, the
manuscripts B1, B2 and Dn read समुपेता instead, K reads समवेताः, and S does not
have the word at all. Four readings, eight facts, one line of 6-point type.

Why this needs its own tool
---------------------------
[Step 21](../step-21-vision/) will OCR the main text of a printed edition
tolerably well. It will make a mess of the apparatus, and even a *perfect* OCR
of it gives you a flat string, which is useless: you cannot ask a flat string
which witnesses omit a verse.

Three things make the apparatus hard, and all three are structural rather than
visual:

1. **It is usually negative.** Only deviations are listed. Silence means
   agreement - but *only* for witnesses the editor collated for that passage.
   Silence from an uncollated witness means nothing at all, and the apparatus
   does not distinguish the two cases. You have to supply that from the
   edition's front matter, which is why `collated` is a required field here and
   not a nicety.

2. **Sigla are edition-specific.** `B1` in one edition is not `B1` in another.
   Merge two editions' apparatus without namespacing the sigla and you have
   produced confident nonsense.

3. **The vocabulary is Latin abbreviations** carrying real logical weight.
   `om.` (omits) matters more than any substitution for the questions in this
   book: a verse *absent* from a family of witnesses is the strongest textual
   evidence of interpolation that exists.

The sigla table is the parser's dictionary
------------------------------------------
There is no way to tell where a reading ends and its witnesses begin without
knowing the witness symbols. `समुपेता B1 B2 Dn` splits after `समुपेता` only
because you know B1, B2 and Dn are sigla. So this parser *requires* a sigla
table, and flags every symbol it meets that is not in it. Those flags are how
you discover your sigla table is incomplete - which it will be.

Run it
------
    python3 parse_apparatus.py --smoke
    python3 parse_apparatus.py --app apparatus.txt --sigla sigla.json \\
                               --out variants.jsonl
"""

import argparse
import json
import re
import sys
from pathlib import Path

# The Latin vocabulary, with what each one actually asserts.
MARKERS = {
    "om.":    ("omission",     "the witness does not have the lemma"),
    "add.":   ("addition",     "the witness has extra text here"),
    "tr.":    ("transposition", "the witness has the words in another order"),
    "corr.":  ("correction",   "corrected in the manuscript itself"),
    "illeg.": ("illegible",    "present but unreadable - NOT an omission"),
    "lac.":   ("lacuna",       "physical gap in the manuscript - NOT an omission"),
    "des.":   ("desinit",      "the witness breaks off here"),
    "inc.":   ("incipit",      "the witness begins here"),
}
# Hand markers: a manuscript corrected by a later scribe holds two readings.
HANDS = {"ac": "before correction", "pc": "after correction",
         "mg": "in the margin", "sl": "above the line"}

LOCUS = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)*[a-z]?(?:-[0-9a-z.]+)?)\s+")
SEPARATOR = "]"


def parse_sigla(data):
    """A witness table: siglum -> what it is. Dates and places matter later,
    for grouping; the parser only needs the keys."""
    if isinstance(data, dict):
        return data
    return {entry["siglum"]: entry for entry in data}


def split_witnesses(text, sigla):
    """Peel sigla off the end of a reading, right to left.

    Returns (reading, witnesses, unknown). A witness may carry a hand marker
    (`B1ac`, `K pc`), and a reading may itself contain spaces, so this has to
    work backwards from the end."""
    tokens = text.split()
    witnesses, unknown = [], []

    while tokens:
        token = tokens[-1].strip(",")
        hand = None
        base = token
        for suffix in HANDS:
            if token.endswith(suffix) and token[:-len(suffix)] in sigla:
                base, hand = token[:-len(suffix)], suffix
                break
        if base in sigla:
            witnesses.append({"siglum": base, **({"hand": hand} if hand else {})})
            tokens.pop()
            continue
        # A capitalised short token that is not in the table is a suspect
        # siglum, not part of a Devanagari reading. Flag it; do not consume it.
        if re.fullmatch(r"[A-ZÀ-ſ][A-Za-z0-9À-ſ]{0,3}", base):
            unknown.append(base)
        break

    witnesses.reverse()
    return " ".join(tokens).strip(), witnesses, unknown


def parse_variant(chunk, sigla):
    chunk = chunk.strip()
    if not chunk:
        return None

    marker_type, marker_note = None, None
    for marker, (name, note) in MARKERS.items():
        if chunk.startswith(marker):
            marker_type, marker_note = name, note
            chunk = chunk[len(marker):].strip()
            break

    reading, witnesses, unknown = split_witnesses(chunk, sigla)

    return {
        "reading": reading or None,
        "type": marker_type or ("substitution" if reading else "unknown"),
        "note": marker_note,
        "witnesses": witnesses,
        "unknown_sigla": unknown,
    }


def parse_entry(line, sigla, edition):
    """One apparatus entry -> one structured record, or a refusal."""
    raw = line.strip()
    if not raw or raw.startswith("#"):
        return None

    match = LOCUS.match(raw)
    locus = match.group(1) if match else None
    body = raw[match.end():] if match else raw

    if SEPARATOR not in body:
        # Never silently drop. An apparatus line you cannot parse is a line you
        # must read yourself, and the only way to be sure you do is to make the
        # tool complain.
        return {"locus": locus, "raw": raw, "ok": False,
                "problem": f"no {SEPARATOR!r} separator: not an entry, or a "
                           f"continuation of the line above"}

    lemma_part, variants_part = body.split(SEPARATOR, 1)
    lemma, lemma_witnesses, lemma_unknown = split_witnesses(
        lemma_part.strip(), sigla)

    variants, unknown = [], list(lemma_unknown)
    for chunk in re.split(r"[;|]", variants_part):
        variant = parse_variant(chunk, sigla)
        if variant:
            variants.append(variant)
            unknown += variant["unknown_sigla"]

    problems = []
    if not locus:
        problems.append("no verse reference at the start of the line")
    if not lemma:
        problems.append("empty lemma")
    if unknown:
        problems.append(f"siglum not in the table: {', '.join(sorted(set(unknown)))}"
                        f" - your sigla table is incomplete")
    for variant in variants:
        if not variant["witnesses"] and variant["type"] != "unknown":
            problems.append(f"reading {variant['reading']!r} has no witness: "
                            f"a variant nobody attests is not a variant")

    return {
        "edition": edition,          # sigla are only meaningful within this
        "locus": locus,
        "lemma": lemma,
        "lemma_witnesses": lemma_witnesses,
        "variants": variants,
        "ok": not problems,
        "problem": "; ".join(problems) or None,
        "raw": raw,
    }


def parse_apparatus(lines, sigla, edition):
    entries = []
    for line in lines:
        entry = parse_entry(line, sigla, edition)
        if entry:
            entries.append(entry)
    return entries


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def report(entries, sigla):
    print(f"{'locus':<8} {'lemma':<22} variants")
    print("-" * 78)
    for entry in entries:
        if not entry.get("ok") and entry.get("lemma") is None:
            print(f"{'?':<8} {'(unparsed)':<22} ! {entry['problem']}")
            print(f"{'':<8} {'':<22}   {entry['raw'][:48]}")
            continue
        lemma = entry["lemma"] or "(empty)"
        support = ("=" + ",".join(w["siglum"] for w in entry["lemma_witnesses"])
                   if entry["lemma_witnesses"] else "")
        print(f"{entry['locus'] or '?':<8} {lemma[:22]:<22} {support}")
        for variant in entry["variants"]:
            witnesses = ",".join(
                w["siglum"] + (f"({w['hand']})" if w.get("hand") else "")
                for w in variant["witnesses"]) or "-"
            reading = variant["reading"] or f"({variant['type']})"
            flag = "  <- " + variant["type"] if variant["type"] != "substitution" else ""
            print(f"{'':<8}   {reading[:30]:<30} {witnesses}{flag}")
        if entry["problem"]:
            print(f"{'':<8}   ! {entry['problem']}")

    print("-" * 78)
    ok = [e for e in entries if e.get("ok")]
    omissions = sum(1 for e in entries for v in e.get("variants", [])
                    if v["type"] == "omission")
    facts = sum(len(v["witnesses"]) for e in entries
                for v in e.get("variants", []))
    print(f"{len(entries)} line(s): {len(ok)} parsed, "
          f"{len(entries) - len(ok)} need reading by hand")
    print(f"{facts} witness-level fact(s) recovered, "
          f"{omissions} of them omissions")
    print(f"sigla table: {len(sigla)} witness(es) declared")
    unknown = sorted({u for e in entries for v in e.get("variants", [])
                      for u in v["unknown_sigla"]})
    if unknown:
        print(f"! sigla met but not declared: {', '.join(unknown)}")


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------
# INVENTED DATA. The sigla, readings and verse numbers below are made up for
# this demonstration; they are shaped like a real apparatus but they are not
# from any edition, and nothing about any actual text should be concluded from
# them. Real apparatus data comes from a real edition, with its front matter.

SIGLA = {
    "B1": {"siglum": "B1", "place": "Bengal", "date": "1575",
           "script": "Bengali"},
    "B2": {"siglum": "B2", "place": "Bengal", "date": "1602",
           "script": "Bengali"},
    "Dn": {"siglum": "Dn", "place": "Deccan", "date": "1690",
           "script": "Devanagari"},
    "K":  {"siglum": "K",  "place": "Kashmir", "date": "1489",
           "script": "Sarada"},
    "S":  {"siglum": "S",  "place": "South", "date": "1710",
           "script": "Grantha"},
    "M1": {"siglum": "M1", "place": "Malayalam", "date": "1655",
           "script": "Malayalam"},
    "M2": {"siglum": "M2", "place": "Malayalam", "date": "1668",
           "script": "Malayalam"},
}

APPARATUS = [
    "# invented apparatus, in the usual shape",
    "1.1c समवेता ] समुपेता B1 B2 Dn ; समवेताः K ; om. S",
    "2.4a सागरम् ] महासागरम् B1 B2 ; अर्णवम् K ; सागरम् M1 M2",
    "3.7  उत्प्लुत्य ] उत्पत्य K ; आप्लुत्य B1 ; om. M1 M2 S",
    "3.8  व्योम्नि ] add. गगनमार्गेण B1 B2 Dn",
    "4.2  हनूमान् K S ] हनुमान् B1 B2 Dn M1 M2",
    "4.9  तीर्त्वा ] तीर्णः B1ac ; तीर्त्वा B1pc ; illeg. K",
    "5.1  लङ्काम् ] लङ्कापुरीम् Dn Z1 ; om. K",
    "a continuation line with no bracket at all, as really happens",
    "6.3  ] रामः B1",
]


def smoke():
    sigla = parse_sigla(SIGLA)
    entries = parse_apparatus(APPARATUS, sigla, edition="INVENTED-DEMO")
    report(entries, sigla)

    by_locus = {e["locus"]: e for e in entries if e.get("locus")}

    checks = {
        "substitution with three witnesses":
            [v for v in by_locus["1.1c"]["variants"]
             if v["reading"] == "समुपेता"][0]["witnesses"]
            == [{"siglum": "B1"}, {"siglum": "B2"}, {"siglum": "Dn"}],
        "omission recognised as its own type":
            any(v["type"] == "omission" for v in by_locus["1.1c"]["variants"]),
        "omission across a whole family":
            sorted(w["siglum"] for v in by_locus["3.7"]["variants"]
                   if v["type"] == "omission" for w in v["witnesses"])
            == ["M1", "M2", "S"],
        "addition recognised":
            by_locus["3.8"]["variants"][0]["type"] == "addition"
            and by_locus["3.8"]["variants"][0]["reading"] == "गगनमार्गेण",
        "positive apparatus: lemma's own witnesses read":
            [w["siglum"] for w in by_locus["4.2"]["lemma_witnesses"]]
            == ["K", "S"],
        "two hands of one manuscript kept apart":
            {(w["siglum"], w.get("hand"))
             for v in by_locus["4.9"]["variants"] for w in v["witnesses"]}
            == {("B1", "ac"), ("B1", "pc"), ("K", None)},
        "illegible is not an omission":
            [v["type"] for v in by_locus["4.9"]["variants"]
             if not v["witnesses"] or v["witnesses"][0]["siglum"] == "K"][-1]
            == "illegible",
        "undeclared siglum flagged, not swallowed":
            "Z1" in by_locus["5.1"]["problem"],
        "unparseable line reported, never dropped":
            any(not e.get("ok") and "separator" in (e.get("problem") or "")
                for e in entries),
        "empty lemma caught":
            "empty lemma" in (by_locus["6.3"]["problem"] or ""),
        "edition namespaced on every record":
            all(e.get("edition") == "INVENTED-DEMO"
                for e in entries if e.get("locus")),
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Parse a critical apparatus.")
    p.add_argument("--app", type=Path, help="apparatus, one entry per line")
    p.add_argument("--sigla", type=Path, help="JSON witness table")
    p.add_argument("--edition", default="unnamed-edition",
                   help="sigla are only meaningful inside one edition")
    p.add_argument("--out", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.app and args.sigla):
        p.error("give --app and --sigla, or --smoke")

    sigla = parse_sigla(json.loads(args.sigla.read_text(encoding="utf-8")))
    lines = args.app.read_text(encoding="utf-8").splitlines()
    entries = parse_apparatus(lines, sigla, args.edition)
    report(entries, sigla)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"\n-> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
