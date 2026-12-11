"""
parse_lexicon.py
================
Dictionaries and nighantus as structured data - and the collision that makes
plant names hard.

Two kinds of reference work matter for this track, and they have different
shapes.

A **dictionary** entry (Monier-Williams and its relatives) is a headword
followed by senses, each sense carrying *citations*: abbreviations naming the
texts in which that sense is attested.

    ब्राह्मी brāhmī f. (fr. brahman) the wife of Brahmā, ŚBr. ; the Sarasvatī
    river, MBh. ; a medicinal plant, Suśr.

Those citation abbreviations are the valuable part and they are usually thrown
away. `ŚBr.` and `Suśr.` are *witnesses*, in exactly the sense of
[Step 24](../step-24-apparatus/): they say which text attests which meaning, so
a sense acquires an attestation chain and a rough date range. A sense attested
only in a 16th-century lexicon is a different kind of fact from one attested in
the Śatapatha Brāhmaṇa, and a flat gloss hides that completely.

A **nighantu** entry (the Ayurvedic lexical tradition) has another shape: a
headword, a list of *synonyms*, and a set of declared properties.

    ब्राह्मी - सोमवल्ली, सरस्वती, मण्डूकपर्णी | रस: तिक्त, कषाय | वीर्य: शीत

The structural insight that this whole chapter turns on
-------------------------------------------------------
**A Sanskrit plant name is not a name. It is a member of a synonym set.**

A nighantu lists ten to thirty synonyms for one plant. Different nighantus
disagree about the membership of those sets. And - this is the part that bites -
**the same synonym appears under more than one plant.** When that happens, the
two plants' names become partly interchangeable in later texts, and a reader
centuries after cannot tell which was meant.

So the tool does not assert that any name is ambiguous. It *derives* the
ambiguity, by finding synonyms shared between entries. Those collisions are
where almost every modern identification dispute comes from, and they fall out
of the data for free once the synonym sets are structured.

Run it
------
    python3 parse_lexicon.py --smoke
    python3 parse_lexicon.py --dict mw_entries.txt --source MW
    python3 parse_lexicon.py --nighantu bhavaprakasha.txt --source BPN \\
                             --out entries.jsonl
"""

import argparse
import json
import re
import sys
from pathlib import Path

# Nighantu property headings. Transliterated keys, because the whole point is
# to be queryable; the Devanagari stays in the value.
PROPERTIES = {
    "रस": "rasa",       "गुण": "guna",     "वीर्य": "virya",
    "विपाक": "vipaka",   "कर्म": "karma",   "दोष": "dosha",
    "प्रयोग": "prayoga",  "भाग": "part",
}

# Citation abbreviations: a short token ending in a full stop, usually with a
# capital or a diacritic. Deliberately conservative - a missed citation is
# better than a chunk of gloss mistaken for one.
CITATION = re.compile(
    r"\b((?:[A-ZŚṚṢṄÑṬḌṆḤṂĀĪŪṜḶ][A-Za-zŚśṚṛṢṣṄṅÑñṬṭḌḍṆṇḤḥṂṃĀāĪīŪūṜṝḶḷ]*\.)+)")

DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def parse_dictionary_entry(line, source):
    """Headword, grammar, etymology, senses, and the citation per sense."""
    raw = line.strip()
    if not raw or raw.startswith("#"):
        return None

    tokens = raw.split()
    headword = tokens[0] if tokens else None
    rest = " ".join(tokens[1:])

    # IAST transliteration, if the entry carries one after the Devanagari.
    translit = None
    if headword and DEVANAGARI.search(headword) and tokens[1:]:
        candidate = tokens[1]
        if not DEVANAGARI.search(candidate) and candidate.isalpha():
            translit = candidate
            rest = " ".join(tokens[2:])

    grammar = None
    match = re.match(r"^((?:m|f|n|mfn|ind|adj)\.)\s*", rest)
    if match:
        grammar = match.group(1)
        rest = rest[match.end():]

    etymology = None
    match = re.match(r"^\(([^)]*)\)\s*", rest)
    if match:
        etymology = match.group(1)
        rest = rest[match.end():]

    senses = []
    for chunk in rest.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        # Find citations BEFORE stripping the trailing full stop: the period is
        # part of the abbreviation, and removing it first silently deletes
        # every citation that ends the sense.
        citations = CITATION.findall(chunk)
        gloss = CITATION.sub("", chunk).strip().rstrip(".").strip(",").strip()
        senses.append({"gloss": gloss, "citations": citations})

    return {
        "kind": "dictionary",
        "source": source,
        "headword": headword,
        "translit": translit,
        "grammar": grammar,
        "etymology": etymology,
        "senses": senses,
        "raw": raw,
    }


def parse_nighantu_entry(line, source):
    """Headword, synonym set, declared properties."""
    raw = line.strip()
    if not raw or raw.startswith("#"):
        return None

    fields = [f.strip() for f in raw.split("|")]
    head_field = fields[0]

    if "-" not in head_field and "–" not in head_field:
        return {"kind": "nighantu", "source": source, "raw": raw, "ok": False,
                "problem": "no '-' between headword and synonyms"}

    headword, synonym_text = re.split(r"[-–]", head_field, maxsplit=1)
    synonyms = [s.strip() for s in synonym_text.split(",") if s.strip()]

    properties, unknown = {}, []
    for field in fields[1:]:
        if ":" not in field:
            unknown.append(field)
            continue
        key, _, value = field.partition(":")
        key = key.strip()
        name = PROPERTIES.get(key)
        if not name:
            unknown.append(key)
            continue
        properties[name] = [v.strip() for v in value.split(",") if v.strip()]

    return {
        "kind": "nighantu",
        "source": source,
        "headword": headword.strip(),
        "synonyms": synonyms,
        "properties": properties,
        "unknown_fields": unknown,
        "ok": True,
        "problem": (f"unrecognised field(s): {', '.join(unknown)}"
                    if unknown else None),
        "raw": raw,
    }


# ---------------------------------------------------------------------------
# The collision finder
# ---------------------------------------------------------------------------

def synonym_index(entries):
    """synonym -> the headwords that claim it.

    A synonym claimed by two headwords is the mechanism behind essentially
    every plant-identification dispute in this literature."""
    index = {}
    for entry in entries:
        if entry.get("kind") != "nighantu" or not entry.get("ok"):
            continue
        head = entry["headword"]
        for name in [head] + entry.get("synonyms", []):
            index.setdefault(name, set()).add((entry["source"], head))
    return index


def collisions(index):
    out = []
    for name, claimants in index.items():
        heads = {head for _, head in claimants}
        if len(heads) > 1:
            out.append({"name": name,
                        "claimed_by": sorted(heads),
                        "sources": sorted({s for s, _ in claimants})})
    return sorted(out, key=lambda c: (-len(c["claimed_by"]), c["name"]))


def disagreements(entries):
    """Where two sources give the same headword different synonym sets."""
    by_head = {}
    for entry in entries:
        if entry.get("kind") == "nighantu" and entry.get("ok"):
            by_head.setdefault(entry["headword"], []).append(entry)

    out = []
    for head, group in by_head.items():
        if len(group) < 2:
            continue
        sets = {e["source"]: set(e["synonyms"]) for e in group}
        shared = set.intersection(*sets.values())
        for source, names in sets.items():
            only = names - shared
            if only:
                out.append({"headword": head, "source": source,
                            "only_here": sorted(only),
                            "shared": sorted(shared)})
    return out


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def report(entries):
    dicts = [e for e in entries if e.get("kind") == "dictionary"]
    nigh = [e for e in entries if e.get("kind") == "nighantu"]

    if dicts:
        print("Dictionary entries")
        print("-" * 74)
        for entry in dicts:
            head = f"{entry['headword']} {entry['translit'] or ''}".strip()
            print(f"  {head}  [{entry['grammar'] or '?'}]"
                  + (f"  (< {entry['etymology']})" if entry["etymology"] else ""))
            for sense in entry["senses"]:
                cites = ", ".join(sense["citations"]) or "no citation"
                print(f"      {sense['gloss'][:44]:<44} {cites}")
        attested = sum(1 for e in dicts for s in e["senses"] if s["citations"])
        total = sum(len(e["senses"]) for e in dicts)
        print(f"\n  {total} sense(s), {attested} with a citation. A sense with "
              f"no citation is\n  a gloss; a sense with one is an attestation "
              f"you can date and check.")

    if nigh:
        print("\nNighantu entries")
        print("-" * 74)
        for entry in nigh:
            if not entry.get("ok"):
                print(f"  ! unparsed: {entry['raw'][:50]} - {entry['problem']}")
                continue
            print(f"  {entry['headword']} [{entry['source']}]  "
                  f"{len(entry['synonyms'])} synonym(s)")
            print(f"      syn: {', '.join(entry['synonyms'])}")
            for name, values in entry["properties"].items():
                print(f"      {name}: {', '.join(values)}")
            if entry["problem"]:
                print(f"      ! {entry['problem']}")

        index = synonym_index(nigh)
        found = collisions(index)
        print("\nSynonym collisions - one name, more than one plant")
        print("-" * 74)
        if not found:
            print("  none")
        for item in found:
            print(f"  {item['name']:<16} claimed by "
                  f"{', '.join(item['claimed_by'])}"
                  f"   [{', '.join(item['sources'])}]")
        if found:
            print("\n  These are not errors in the lexicons. They are how the "
                  "tradition works,\n  and they are where modern "
                  "identification disputes come from. A name\n  in a collision "
                  "set cannot be resolved to one plant from the name alone.")

        diff = disagreements(nigh)
        if diff:
            print("\nSources disagreeing about the same headword")
            print("-" * 74)
            for item in diff:
                print(f"  {item['headword']} - only in {item['source']}: "
                      f"{', '.join(item['only_here'])}")
            print("\n  Record which nighantu each synonym came from. A merged "
                  "synonym set\n  is a new claim that no source actually made.")


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------
# ILLUSTRATIVE DATA, hand-written in the shape of real reference works. The
# brahmi / mandukaparni synonym overlap it demonstrates is a genuine and well
# documented ambiguity in the literature; the entries themselves are not
# quotations from any edition. Nothing here is a medical statement.

MW_ENTRIES = [
    "ब्राह्मी brāhmī f. (fr. brahman) the wife of Brahmā, ŚBr. ; "
    "the Sarasvatī river, MBh. ; a medicinal plant, Suśr.",
    "मण्डूकपर्णी maṇḍūkaparṇī f. a plant with leaves like a frog's foot, Suśr. ; "
    "a creeping herb, Bhpr.",
    "सञ्जीवनी sañjīvanī f. (fr. sam-jīv) that which restores to life ; "
    "a fabulous herb, MBh.",
]

NIGHANTU_ENTRIES = [
    # Two nighantus, deliberately not agreeing.
    ("BPN", "ब्राह्मी - सोमवल्ली, सरस्वती, मण्डूकपर्णी | "
            "रस: तिक्त, कषाय | वीर्य: शीत | कर्म: मेध्य, रसायन"),
    ("RVN", "ब्राह्मी - सोमवल्ली, सरस्वती, दिव्या | "
            "रस: तिक्त | वीर्य: शीत | भाग: पञ्चाङ्ग"),
    ("BPN", "मण्डूकपर्णी - त्वाष्ट्री, माण्डूकी, ब्राह्मी | "
            "रस: तिक्त, मधुर | वीर्य: शीत | कर्म: मेध्य"),
    ("BPN", "वचा - उग्रगन्धा, षड्ग्रन्था | रस: कटु, तिक्त | वीर्य: उष्ण | "
            "कर्म: मेध्य"),
    ("BPN", "अश्वगन्धा - वराहकर्णी, बलदा | रस: तिक्त, कषाय | वीर्य: उष्ण | "
            "शक्ति: unknown-heading"),
    ("BPN", "a line with no dash at all"),
]


def smoke():
    entries = [parse_dictionary_entry(line, "MW") for line in MW_ENTRIES]
    entries += [parse_nighantu_entry(text, source)
                for source, text in NIGHANTU_ENTRIES]
    entries = [e for e in entries if e]
    report(entries)

    nigh = [e for e in entries if e.get("kind") == "nighantu"]
    index = synonym_index(nigh)
    found = collisions(index)
    collided = {c["name"] for c in found}
    brahmi = next(e for e in entries
                  if e.get("kind") == "dictionary" and e["headword"] == "ब्राह्मी")

    checks = {
        "dictionary senses split on ';'":
            len(brahmi["senses"]) == 3,
        "citations pulled out of the gloss":
            [s["citations"] for s in brahmi["senses"]]
            == [["ŚBr."], ["MBh."], ["Suśr."]],
        "gloss no longer contains its citation":
            all("Br." not in s["gloss"] for s in brahmi["senses"]),
        "etymology and gender read":
            brahmi["etymology"] == "fr. brahman" and brahmi["grammar"] == "f.",
        "transliteration kept beside the headword":
            brahmi["translit"] == "brāhmī",
        "nighantu properties transliterated into keys":
            next(e for e in nigh if e.get("headword") == "वचा"
                 and e["source"] == "BPN")["properties"]["virya"] == ["उष्ण"],
        "unrecognised property heading flagged, not dropped":
            any(e.get("problem") and "शक्ति" in e["problem"] for e in nigh),
        "unparseable nighantu line reported":
            any(not e.get("ok") for e in nigh),
        "the brahmi/mandukaparni collision is derived, not asserted":
            "ब्राह्मी" in collided and "मण्डूकपर्णी" in collided,
        "a collision names both claimants":
            sorted(next(c for c in found
                        if c["name"] == "ब्राह्मी")["claimed_by"])
            == ["ब्राह्मी", "मण्डूकपर्णी"],
        "a non-colliding synonym is left alone":
            "उग्रगन्धा" not in collided,
        "two sources disagreeing about one headword surfaced":
            any(d["headword"] == "ब्राह्मी" and d["only_here"] == ["दिव्या"]
                for d in disagreements(nigh)),
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Parse dictionaries and nighantus.")
    p.add_argument("--dict", dest="dictionary", type=Path)
    p.add_argument("--nighantu", type=Path)
    p.add_argument("--source", default="unnamed",
                   help="which reference work this is - required for every row")
    p.add_argument("--out", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.dictionary or args.nighantu):
        p.error("give --dict or --nighantu, or --smoke")

    entries = []
    if args.dictionary:
        entries += [parse_dictionary_entry(line, args.source) for line
                    in args.dictionary.read_text(encoding="utf-8").splitlines()]
    if args.nighantu:
        entries += [parse_nighantu_entry(line, args.source) for line
                    in args.nighantu.read_text(encoding="utf-8").splitlines()]
    entries = [e for e in entries if e]
    report(entries)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"\n-> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
