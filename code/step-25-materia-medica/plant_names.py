"""
plant_names.py
==============
Sanskrit plant name -> *candidate* modern taxa. Never an identification.

This is the bridge between a text and the physical world, and it is the most
dangerous tool in this book. Not because it can break anything, but because its
output looks like an answer.

The temptation it exists to resist
----------------------------------
You read a passage that names a herb. You look the name up. A table says
ब्राह्मी = *Bacopa monnieri*. You now have a Latin binomial, which feels like a
fact, and three steps later you are reading pharmacology papers about *Bacopa
monnieri* as though the text had named it.

Each of those steps loses something:

1. **The name is a synonym-set member, not a name.** See
   `parse_lexicon.py`: nighantus share synonyms between plants, so one name can
   belong to several plants and often does.
2. **The correspondence is somebody's claim, with a date and a method.** A
   1908 colonial survey, a 1978 pharmacopoeia and a 2015 ethnobotanical paper
   are three different kinds of evidence, and they disagree more often than
   anyone admits.
3. **Even a correct correspondence says nothing about whether the text's
   claim is true.** That a text names a plant that exists is not evidence that
   the plant does what the text says.

So this tool returns a **candidate set** with the evidence attached, and its
output carries `identification: null` always. There is no flag to make it
decide. A botanist, working with a specimen, decides - and this is their input,
not their replacement.

Verdicts
--------
    NO DATA            nobody in your sources has made a claim about this name
    SINGLE CANDIDATE   one taxon proposed - still a candidate, not a match
    AMBIGUOUS          several taxa, each with support
    CONTESTED          a source explicitly rejects another's identification
    UNIDENTIFIED       claims exist but all are proposals with no agreement

Run it
------
    python3 plant_names.py --smoke
    python3 plant_names.py --claims claims.jsonl --taxa taxa.json \\
                           --name ब्राह्मी
"""

import argparse
import json
import sys
from pathlib import Path

# How much weight a kind of source carries for *this* question. Not a quality
# ranking of the scholarship - a statement about what each method can see.
SOURCE_WEIGHT = {
    "specimen-voucher":  4,   # a named herbarium sheet: the only hard link
    "ethnobotanical":    3,   # a living tradition, recorded in place
    "pharmacopoeial":    2,   # official, but often standardising a guess
    "lexicographic":     1,   # a dictionary quoting a dictionary
    "colonial-survey":   1,   # early, wide, and frequently wrong
}


def load_taxa(data):
    """Accepted names plus synonymy. A botanical name has its own history:
    *Herpestis monniera* and *Bacopa monnieri* are one plant under two names,
    and a claim table built over decades will contain both."""
    accepted, synonym_of = {}, {}
    for entry in data:
        name = entry["name"]
        accepted[name] = entry
        for synonym in entry.get("synonyms", []):
            synonym_of[synonym] = name
    return accepted, synonym_of


def canonical(taxon, accepted, synonym_of):
    """Resolve a botanical synonym to its accepted name."""
    if taxon in accepted:
        return taxon, None
    if taxon in synonym_of:
        return synonym_of[taxon], f"{taxon} is a synonym of {synonym_of[taxon]}"
    return taxon, f"{taxon} is not in the taxon table - unverified name"


def resolve(name, claims, accepted, synonym_of, collisions=None):
    relevant = [c for c in claims if c["name"] == name]
    if not relevant:
        return {
            "name": name, "verdict": "NO DATA", "identification": None,
            "candidates": [],
            "note": "No source in your table makes a claim about this name. "
                    "That is a gap in your sources, not evidence that the name "
                    "has no referent.",
        }

    groups, notes = {}, []
    for claim in relevant:
        taxon, note = canonical(claim["taxon"], accepted, synonym_of)
        if note and note not in notes:
            notes.append(note)
        entry = groups.setdefault(taxon, {"taxon": taxon, "support": [],
                                          "rejections": []})
        (entry["rejections"] if claim.get("status") == "rejected"
         else entry["support"]).append(claim)

    candidates = []
    for taxon, entry in groups.items():
        support = entry["support"]
        sources = {c["source"] for c in support}
        weight = sum(SOURCE_WEIGHT.get(c.get("source_type"), 1)
                     for c in support)
        proposals = [c for c in support if c.get("status") == "proposal"]
        candidates.append({
            "taxon": taxon,
            "common_name": accepted.get(taxon, {}).get("common_name"),
            "independent_sources": len(sources),
            "weight": weight,
            "all_proposals": bool(support) and len(proposals) == len(support),
            "best_evidence": max((c.get("source_type", "?") for c in support),
                                 key=lambda t: SOURCE_WEIGHT.get(t, 0),
                                 default=None),
            "support": [f"{c['source']} ({c.get('year', '?')}, "
                        f"{c.get('source_type', '?')})" for c in support],
            "rejected_by": [f"{c['source']} ({c.get('year', '?')})"
                            for c in entry["rejections"]],
        })
    candidates.sort(key=lambda c: (-c["weight"], -c["independent_sources"],
                                   c["taxon"]))

    with_support = [c for c in candidates if c["support"]]
    if any(c["rejected_by"] for c in candidates):
        verdict = "CONTESTED"
    elif not with_support:
        verdict = "NO DATA"
    elif all(c["all_proposals"] for c in with_support):
        verdict = "UNIDENTIFIED"
    elif len(with_support) == 1:
        verdict = "SINGLE CANDIDATE"
    else:
        verdict = "AMBIGUOUS"

    if collisions and name in collisions:
        notes.append(
            f"{name} is in a nighantu synonym collision set with "
            f"{', '.join(n for n in collisions[name] if n != name)}: "
            f"resolving it from the name alone is unsafe whatever the verdict")

    return {"name": name, "verdict": verdict, "identification": None,
            "candidates": candidates, "notes": notes}


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

BANNER = {
    "NO DATA":          "no claim in your sources",
    "SINGLE CANDIDATE": "one candidate - a candidate, not a match",
    "AMBIGUOUS":        "more than one taxon, each with support",
    "CONTESTED":        "sources actively disagree",
    "UNIDENTIFIED":     "claims exist, none agreed",
}


def print_result(result):
    print(f"\n{result['name']}  ->  {result['verdict']}")
    print(f"  ({BANNER[result['verdict']]})")
    print("  " + "-" * 68)
    for candidate in result["candidates"]:
        common = f" [{candidate['common_name']}]" if candidate["common_name"] else ""
        print(f"  {candidate['taxon']}{common}")
        print(f"      {candidate['independent_sources']} independent source(s), "
              f"weight {candidate['weight']}, "
              f"best evidence: {candidate['best_evidence']}")
        for item in candidate["support"]:
            print(f"      + {item}")
        for item in candidate["rejected_by"]:
            print(f"      - rejected by {item}")
        if candidate["all_proposals"]:
            print(f"      ! every source calls this a proposal")
    for note in result.get("notes", []):
        print(f"  ! {note}")
    if result.get("note"):
        print(f"  {result['note']}")
    print(f"  identification: {result['identification']}  "
          f"<- always null, by design")


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------
# ILLUSTRATIVE DATA. The source names and years below are placeholders; the
# *patterns* are real and well documented - the brahmi / mandukaparni overlap
# between Bacopa monnieri and Centella asiatica is a genuine long-running
# ambiguity, and sanjivani genuinely has no agreed botanical identification.
# Nothing here is a medical statement, and none of it is a basis for using any
# plant for any purpose.

TAXA = [
    {"name": "Bacopa monnieri (L.) Pennell", "common_name": "water hyssop",
     "synonyms": ["Herpestis monniera L.", "Gratiola monnieri L."]},
    {"name": "Centella asiatica (L.) Urb.", "common_name": "Asiatic pennywort",
     "synonyms": ["Hydrocotyle asiatica L."]},
    {"name": "Acorus calamus L.", "common_name": "sweet flag", "synonyms": []},
    {"name": "Withania somnifera (L.) Dunal", "common_name": "winter cherry",
     "synonyms": ["Physalis somnifera L."]},
    {"name": "Selaginella bryopteris (L.) Baker", "common_name": None,
     "synonyms": []},
]

CLAIMS = [
    # brahmi: the classic ambiguity, with both taxa genuinely supported.
    {"name": "ब्राह्मी", "taxon": "Bacopa monnieri (L.) Pennell",
     "source": "Pharmacopoeia-A", "year": 1978, "source_type": "pharmacopoeial"},
    {"name": "ब्राह्मी", "taxon": "Herpestis monniera L.",
     "source": "Survey-B", "year": 1908, "source_type": "colonial-survey"},
    {"name": "ब्राह्मी", "taxon": "Bacopa monnieri (L.) Pennell",
     "source": "Herbarium-C", "year": 2011, "source_type": "specimen-voucher"},
    {"name": "ब्राह्मी", "taxon": "Centella asiatica (L.) Urb.",
     "source": "Fieldwork-D", "year": 2015, "source_type": "ethnobotanical"},
    {"name": "ब्राह्मी", "taxon": "Centella asiatica (L.) Urb.",
     "source": "Lexicon-E", "year": 1890, "source_type": "lexicographic"},

    # mandukaparni: the mirror image, plus an explicit rejection.
    {"name": "मण्डूकपर्णी", "taxon": "Centella asiatica (L.) Urb.",
     "source": "Pharmacopoeia-A", "year": 1978, "source_type": "pharmacopoeial"},
    {"name": "मण्डूकपर्णी", "taxon": "Bacopa monnieri (L.) Pennell",
     "source": "Lexicon-E", "year": 1890, "source_type": "lexicographic"},
    {"name": "मण्डूकपर्णी", "taxon": "Bacopa monnieri (L.) Pennell",
     "source": "Review-F", "year": 2019, "source_type": "ethnobotanical",
     "status": "rejected"},

    # Straightforward, as far as anything here is.
    {"name": "वचा", "taxon": "Acorus calamus L.",
     "source": "Pharmacopoeia-A", "year": 1978, "source_type": "pharmacopoeial"},
    {"name": "वचा", "taxon": "Acorus calamus L.",
     "source": "Herbarium-C", "year": 2011, "source_type": "specimen-voucher"},
    {"name": "अश्वगन्धा", "taxon": "Physalis somnifera L.",
     "source": "Survey-B", "year": 1908, "source_type": "colonial-survey"},

    # sanjivani: proposals only. No agreed identification exists.
    {"name": "सञ्जीवनी", "taxon": "Selaginella bryopteris (L.) Baker",
     "source": "Note-G", "year": 1999, "source_type": "ethnobotanical",
     "status": "proposal"},
    {"name": "सञ्जीवनी", "taxon": "Cressa cretica L.",
     "source": "Note-H", "year": 2004, "source_type": "lexicographic",
     "status": "proposal"},
]

# From parse_lexicon.py's collision finder, in the shape it produces.
COLLISIONS = {"ब्राह्मी": ["ब्राह्मी", "मण्डूकपर्णी"],
              "मण्डूकपर्णी": ["ब्राह्मी", "मण्डूकपर्णी"]}


def smoke():
    accepted, synonym_of = load_taxa(TAXA)
    names = ["ब्राह्मी", "मण्डूकपर्णी", "वचा", "अश्वगन्धा", "सञ्जीवनी", "कुटकी"]
    results = {n: resolve(n, CLAIMS, accepted, synonym_of, COLLISIONS)
               for n in names}
    for name in names:
        print_result(results[name])

    print("\n" + "=" * 70)
    print(f"{'name':<14} {'verdict':<18} candidates")
    for name in names:
        r = results[name]
        print(f"{name:<14} {r['verdict']:<18} "
              f"{len(r['candidates'])}")
    print("=" * 70)
    print("Not one of these is an identification. Six names, six states of "
          "evidence.")

    brahmi = results["ब्राह्मी"]
    ashwa = results["अश्वगन्धा"]

    checks = {
        "well-attested name is still only AMBIGUOUS":
            brahmi["verdict"] == "AMBIGUOUS",
        "botanical synonym folded into the accepted name":
            len(brahmi["candidates"]) == 2,
        "specimen voucher outranks the colonial survey":
            brahmi["candidates"][0]["taxon"] == "Bacopa monnieri (L.) Pennell"
            and brahmi["candidates"][0]["best_evidence"] == "specimen-voucher",
        "the synonym collision is reported even so":
            any("collision" in n for n in brahmi["notes"]),
        "an explicit rejection makes it CONTESTED":
            results["मण्डूकपर्णी"]["verdict"] == "CONTESTED",
        "two agreeing sources give SINGLE CANDIDATE":
            results["वचा"]["verdict"] == "SINGLE CANDIDATE",
        "an outdated binomial still resolves":
            ashwa["candidates"][0]["taxon"] == "Withania somnifera (L.) Dunal"
            and any("synonym of" in n for n in ashwa["notes"]),
        "proposals only give UNIDENTIFIED":
            results["सञ्जीवनी"]["verdict"] == "UNIDENTIFIED",
        "an unverifiable taxon is flagged":
            any("not in the taxon table" in n
                for n in results["सञ्जीवनी"]["notes"]),
        "an unknown name is NO DATA, not 'no referent'":
            results["कुटकी"]["verdict"] == "NO DATA"
            and "not evidence" in results["कुटकी"]["note"],
        "identification is null for every single name":
            all(r["identification"] is None for r in results.values()),
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Sanskrit plant name -> candidate taxa. Never an "
                    "identification.")
    p.add_argument("--claims", type=Path, help="JSONL of name->taxon claims")
    p.add_argument("--taxa", type=Path, help="JSON accepted-name table")
    p.add_argument("--name", help="the name to resolve")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.claims and args.taxa and args.name):
        p.error("give --claims, --taxa and --name, or --smoke")

    claims = [json.loads(line) for line
              in args.claims.read_text(encoding="utf-8").splitlines()
              if line.strip()]
    accepted, synonym_of = load_taxa(
        json.loads(args.taxa.read_text(encoding="utf-8")))
    print_result(resolve(args.name, claims, accepted, synonym_of))
    return 0


if __name__ == "__main__":
    sys.exit(main())
