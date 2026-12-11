"""
attestation.py
==============
"Attested from year X" - and why that is never "began in year X".

An inscription is the closest thing this project has to evidence from outside
the textual tradition. It is dated, located, and it was not copied by anyone.
So it is the natural place to look when a question turns referential: not *what
does the text say*, but *is there any independent trace of this*.

Which makes this the file where the discipline has to be strictest, because the
inference it supports is narrow and the one people want is wide.

What an attestation gives you
-----------------------------
A *terminus post quem*: the thing existed **by** this date. That is all. It is
genuinely valuable - "this practice is attested by 1150 CE" is a hard fact that
no amount of textual argument can produce - and it is not an origin.

Three reasons the earliest attestation is not the beginning:

1. **Survival bias by medium.** Stone survives; palm leaf does not. Nothing
   written on palm leaf in early north India has reached us at all. So the
   earliest *surviving* record of anything is a fact about materials and
   climate before it is a fact about the thing.

2. **Survival bias by content.** Most surviving inscriptions are land grants
   and temple endowments, because those were the things worth carving in
   copper and stone. Epigraphy therefore over-represents royal patronage and
   property transfer, and under-represents everything that was not a
   transaction. A practice absent from the epigraphic record may simply never
   have been the kind of thing anyone recorded.

3. **A conjectural reading cannot carry a first-attestation claim.** Damaged
   inscriptions are routinely restored by editors, and a restoration marked
   `[...]` is a hypothesis. If your earliest attestation rests on one, your
   claim rests on it too.

So `terminus()` returns `{"existed_by": ..., "began": None}`, and `began` has no
code path that sets it. Same design as `identification` in
[Step 25](../step-25-materia-medica/): the field exists so that its emptiness is
visible.

Run it
------
    python3 attestation.py --smoke
    python3 attestation.py --records attestations.jsonl --term "<term>"
"""

import argparse
import json
import sys
from pathlib import Path

# What each writing surface can tell you, and what it cannot.
MEDIA = {
    "stone": ("centuries to millennia",
              "but only where stone construction happened, and weathering "
              "destroys the earliest layers first"),
    "copper-plate": ("centuries",
                     "almost always land grants, so the content is "
                     "pre-selected for property transactions"),
    "coin": ("indefinite",
             "very short legends: names and titles, almost never practices"),
    "palm-leaf": ("about 300 years in a humid climate",
                  "nothing survives from early north India at all, so its "
                  "silence is meaningless"),
    "birch-bark": ("centuries in a dry climate",
                   "effectively restricted to the north-west"),
    "terracotta": ("centuries", "usually seals and short labels"),
}

CERTAIN = "certain"
CONJECTURAL = "conjectural"      # editor's restoration - a hypothesis
DAMAGED = "damaged"              # partly legible


def timeline(term, records):
    relevant = [r for r in records if r.get("term") == term]
    return sorted(relevant, key=lambda r: (r.get("date_low", 10 ** 6),
                                           r.get("date_high", 10 ** 6)))


def earliest(records, require_certain=True):
    for record in records:
        if require_certain and record.get("reading") != CERTAIN:
            continue
        return record
    return None


def survival_notes(records):
    notes = []
    media = {r.get("medium") for r in records if r.get("medium")}
    for medium in sorted(m for m in media if m in MEDIA):
        lifetime, caveat = MEDIA[medium]
        notes.append(f"{medium}: survives {lifetime} - {caveat}")

    places = {r.get("place") for r in records if r.get("place")}
    regions = {r.get("region") for r in records if r.get("region")}
    if len(regions) == 1:
        region = next(iter(regions))
        notes.append(
            f"every attestation is from {region}. That is as likely to be a "
            f"fact about what survives and what was excavated there as about "
            f"where the practice existed")
    # Independent of the region note: one region and one site are two
    # different narrownesses, and a single record has both.
    if len(places) == 1:
        notes.append(f"every attestation is from one site ({next(iter(places))}): "
                     f"a single find-spot is a single accident of preservation")
    return notes


def terminus(term, records):
    series = timeline(term, records)
    if not series:
        return {
            "term": term, "status": "NOT ATTESTED",
            "existed_by": None, "existed_by_range": None, "began": None,
            "attestations": 0,
            "earliest_secure": None, "earliest_any": None,
            "notes": ["No inscription in your records attests this term. "
                      "Epigraphic silence is weak evidence of absence: most "
                      "of what was written has not survived, and most of what "
                      "survived was a land grant."],
        }

    secure = earliest(series, require_certain=True)
    any_reading = earliest(series, require_certain=False)
    notes = list(survival_notes(series))

    if secure is None:
        status = "NO SECURE READING"
        notes.insert(0, "every attestation rests on a damaged or restored "
                        "reading, so none can carry a first-attestation claim")
    elif secure is not any_reading:
        status = "ATTESTED"
        notes.insert(0, (
            f"the earliest reading of any kind is "
            f"{any_reading['inscription']} ({any_reading['date_low']}-"
            f"{any_reading['date_high']} CE), but its reading is "
            f"'{any_reading.get('reading')}'. The earliest *secure* "
            f"attestation is {secure['date_low']}-{secure['date_high']} CE, "
            f"{secure['date_high'] - any_reading['date_high']} years later"))
    else:
        status = "ATTESTED"

    return {
        "term": term,
        "status": status,
        "existed_by": secure["date_high"] if secure else None,
        "existed_by_range": ([secure["date_low"], secure["date_high"]]
                             if secure else None),
        "began": None,                   # no code path sets this
        "attestations": len(series),
        "earliest_secure": secure["inscription"] if secure else None,
        "earliest_any": any_reading["inscription"] if any_reading else None,
        "notes": notes,
    }


def report(term, records):
    series = timeline(term, records)
    print(f"\n{term}")
    print("=" * 76)
    if not series:
        print("  no attestations in these records")
    else:
        print(f"  {'inscription':<16} {'date CE':<14} {'place':<16} "
              f"{'medium':<13} reading")
        print("  " + "-" * 74)
        for record in series:
            dates = f"{record['date_low']}-{record['date_high']}"
            print(f"  {record['inscription']:<16} {dates:<14} "
                  f"{record.get('place', '?'):<16} "
                  f"{record.get('medium', '?'):<13} {record.get('reading', '?')}")

    result = terminus(term, records)
    print(f"\n  status:      {result['status']}")
    if result["existed_by_range"]:
        low, high = result["existed_by_range"]
        print(f"  existed by:  {high} CE  (earliest secure attestation "
              f"{low}-{high})")
    else:
        print(f"  existed by:  unknown")
    print(f"  began:       {result['began']}  <- always None, by design")
    for note in result["notes"]:
        print(f"  ! {note}")
    return result


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------
# ILLUSTRATIVE DATA. Inscription ids, places and dates are invented. The
# *patterns* are the real content: a conjectural earliest reading, a
# single-region record, and a term with no attestation at all.

RECORDS = [
    # A term whose apparent earliest attestation is an editor's restoration.
    {"term": "practice-A", "inscription": "INS-001",
     "date_low": 878, "date_high": 880, "place": "Site-X", "region": "Deccan",
     "medium": "stone", "reading": CONJECTURAL,
     "note": "the key word is restored as [...]"},
    {"term": "practice-A", "inscription": "INS-014",
     "date_low": 1020, "date_high": 1022, "place": "Site-Y", "region": "Deccan",
     "medium": "stone", "reading": DAMAGED},
    {"term": "practice-A", "inscription": "INS-031",
     "date_low": 1148, "date_high": 1150, "place": "Site-Z", "region": "Deccan",
     "medium": "copper-plate", "reading": CERTAIN},
    {"term": "practice-A", "inscription": "INS-077",
     "date_low": 1290, "date_high": 1292, "place": "Site-Z", "region": "Deccan",
     "medium": "stone", "reading": CERTAIN},

    # A term attested once, securely, in one place.
    {"term": "practice-B", "inscription": "INS-102",
     "date_low": 1312, "date_high": 1314, "place": "Site-W", "region": "Bengal",
     "medium": "copper-plate", "reading": CERTAIN},

    # A term where nothing is securely read.
    {"term": "practice-C", "inscription": "INS-200",
     "date_low": 700, "date_high": 705, "place": "Site-V", "region": "Kashmir",
     "medium": "birch-bark", "reading": CONJECTURAL},
    {"term": "practice-C", "inscription": "INS-201",
     "date_low": 905, "date_high": 910, "place": "Site-V", "region": "Kashmir",
     "medium": "birch-bark", "reading": DAMAGED},
]


def smoke():
    a = report("practice-A", RECORDS)
    b = report("practice-B", RECORDS)
    c = report("practice-C", RECORDS)
    d = report("practice-D", RECORDS)

    print("\n" + "=" * 76)
    print(f"{'term':<12} {'status':<20} {'existed by':<12} began")
    for result in (a, b, c, d):
        print(f"{result['term']:<12} {result['status']:<20} "
              f"{str(result['existed_by'] or '-'):<12} {result['began']}")
    print("=" * 76)
    print("The 'began' column has no code path that fills it.")

    checks = {
        "a conjectural earliest reading does not set the terminus":
            a["earliest_any"] == "INS-001"
            and a["earliest_secure"] == "INS-031",
        "the gap between the two is stated in years":
            any("270 years later" in n for n in a["notes"]),
        "the terminus uses the secure attestation":
            a["existed_by"] == 1150,
        "the date range is carried, not collapsed":
            a["existed_by_range"] == [1148, 1150],
        "copper-plate content bias is surfaced":
            any("land grants" in n for n in a["notes"]),
        "a single-region record is flagged as such":
            any("fact about what survives" in n for n in a["notes"]),
        "a single find-spot is flagged":
            any("single accident of preservation" in n for n in b["notes"]),
        "no secure reading gets its own status":
            c["status"] == "NO SECURE READING" and c["existed_by"] is None,
        "palm-leaf-style medium caveat applies to birch-bark too":
            any("north-west" in n for n in c["notes"]),
        "an unattested term says silence is weak evidence":
            d["status"] == "NOT ATTESTED"
            and any("weak evidence of absence" in n for n in d["notes"]),
        "began is None for every term, attested or not":
            all(r["began"] is None for r in (a, b, c, d)),
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Earliest secure attestation, with its caveats.")
    p.add_argument("--records", type=Path)
    p.add_argument("--term")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.records and args.term):
        p.error("give --records and --term, or --smoke")

    records = [json.loads(line) for line
               in args.records.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    report(args.term, records)
    return 0


if __name__ == "__main__":
    sys.exit(main())
