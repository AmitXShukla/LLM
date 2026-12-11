"""
rights_ledger.py
================
One row per source - audio or image - and nothing enters the corpus without one.

Gathering audio is the easy half. The half that decides whether your work can
ever be published is: *may you use this recording, and may you pass it on?*

**One ledger for the whole corpus.** Step 20 fills it with recordings and Step
21 with manuscript images. The layers stay separate, but the rights question is
the same question, and splitting the ledger per medium is how a source ends up
counted twice, or not at all. The stack differs by medium, so this file checks
each on its own terms.

AUDIO: a recitation you found online is not one thing, it is three, and each has
its own clock:

  1. THE RECORDING - the sound-recording copyright, owned by whoever recorded
     and published it. In India this runs 60 years from publication; in the US
     commonly 95 years; in the EU 70. This is the clock people remember.
  2. THE PERFORMANCE - the performer's right, owned by the reciter. In India
     this runs 50 years from the performance. Separate from the recording, and
     the clock people forget.
  3. THE UNDERLYING WORK - the words. For the Rigveda this expired millennia
     ago. For a *critical edition*, a translation, or a commentary it did not:
     those are modern authored works, life plus 60 years in India, and
     "the text is ancient" is no defence at all.

All three must clear before you may redistribute. A single "yes" is not enough,
and this script will not let you record one.

IMAGES: a photograph of a manuscript stacks differently - three questions
rather than three clocks:

  1. THE ORIGINAL WORK. A 400-year-old palm-leaf manuscript is long out of
     copyright. A 1935 printed edition is not.
  2. THE PHOTOGRAPH. Does photographing a flat page create a new copyright? In
     the United States, Bridgeman v. Corel (1999) says no: a faithful
     reproduction of a two-dimensional public-domain work has no originality to
     protect. In the EU, Article 14 of the 2019 Copyright Directive says the
     same for works of visual art whose term has expired. Elsewhere the answer
     varies - and "faithful" is doing real work in that sentence, because a
     photograph with its own lighting and staging is a different case.
  3. THE HOLDER'S TERMS. This is the one that actually bites. Article 14 gives
     you no right of *access*, and a library's terms of use are a contract,
     which binds you whether or not anyone holds a copyright. Some national
     rules go further: Italy charges for reproductions of cultural goods even
     when the underlying work is public domain.

So for images this script asks for the original work's status, which law you are
relying on, and a link to the holder's own rights statement. "I found it on the
internet" is not a rights basis.

VIDEO OF PEOPLE: rights are necessary and not sufficient. Two further questions
decide it, and both outrank copyright:

  1. CONSENT. A recording of a rite is a recording of the people performing it.
     Owning the copyright settles nothing. Ask, get it in writing, record who
     may see it, and honour an expiry if one was agreed.
  2. WHETHER IT SHOULD BE GATHERED AT ALL. Some rites are not meant to be
     recorded, or not by an outsider, or not shown outside the people who
     perform them. A text can be public domain while the performance is closed,
     and "it was technically filmable" is not a reason.

For the second case there is a basis of its own: `not-collected`. A row that
records what you deliberately did not gather, and why, is a finding. A corpus
that writes down its own refusals is more trustworthy than one that pretends
there was nothing there.

It also keeps two decisions apart, because they are not the same decision:

    may_redistribute - may you publish this audio to others?
    may_train        - may you train a model on it and publish the model?

Training on material you cannot redistribute is a live and jurisdiction-specific
legal question, not a settled one. This tool's default is the conservative
answer, and it makes you write down the basis either way.

**This is a working checklist, not legal advice.** Terms, exceptions and
research carve-outs differ by country. For anything you intend to publish, ask a
lawyer in your jurisdiction. What this script guarantees is only that you will
not be *unaware* of the question.

The cheapest clean corpus
-------------------------
Record it yourself. A temple that gives you permission, a reciter who agrees, a
family elder - one afternoon of your own recording has rights you fully control,
and it is worth more than a hundred hours of unclear downloads. Second best:
explicitly CC-licensed or CC0 collections, and institutional archives that state
their terms. Everything else, you cite and link instead of copying.

Run it
------
    python3 rights_ledger.py --smoke
    python3 rights_ledger.py --ledger example_ledger.jsonl
    python3 rights_ledger.py --ledger my_ledger.jsonl --strict   # CI gate
"""

import argparse
import datetime
import json
import sys
from pathlib import Path

THIS_YEAR = datetime.date.today().year

REQUIRED = [
    "id",            # your stable id for this recording
    "title",         # what it is: "Rigveda 1.1, Shakala recension, recited"
    "layer",         # corpus layer: oral-tradition, commentary, lecture, ...
    "language",
    "source",        # URL, archive shelfmark, or "self-recorded, <place>, <date>"
    "rights_basis",  # see BASES below
]

BASES = {
    # basis                 -> (redistribute by default, what it needs)
    "self-recorded":        (True,  ["performer_consent"]),
    "cc0":                  (True,  ["licence"]),
    "cc-by":                (True,  ["licence", "attribution"]),
    "cc-by-sa":             (True,  ["licence", "attribution"]),
    "permission-granted":   (True,  ["permission_ref"]),
    "public-domain-expired": (True, ["recording_published_year",
                                     "performance_year",
                                     "underlying_work_status",
                                     "jurisdiction"]),
    "cite-and-link-only":   (False, []),
    "unknown":              (False, []),

    # --- image bases ------------------------------------------------------
    # A straight photograph of a flat, out-of-copyright page.
    "faithful-reproduction-pd": (True, ["original_work_status",
                                        "jurisdiction",
                                        "rights_statement_url"]),
    # The holder publishes terms that permit what you want to do.
    "institution-licence":  (True,  ["licence", "rights_statement_url"]),

    # --- recordings of people --------------------------------------------
    # Consent given, in writing, with a named audience.
    "consent-recorded":     (False, ["consent_ref", "who_may_view"]),
    # Deliberately NOT gathered. A complete row, not a gap.
    "not-collected":        (False, ["reason_not_collected"]),
}

# Who the people in the recording agreed could see it. Only the first of these
# permits redistribution, and the default is the most restrictive reading.
AUDIENCES = ("public", "research-team", "community-only")

# Sound-recording term, in years from publication, by jurisdiction.
RECORDING_TERM = {"IN": 60, "US": 95, "EU": 70, "GB": 70}
PERFORMER_TERM = {"IN": 50, "US": 95, "EU": 50, "GB": 50}


def clocks(row):
    """Check the three clocks for a 'public-domain-expired' claim."""
    j = row.get("jurisdiction", "IN")
    notes, clear = [], True

    pub = row.get("recording_published_year")
    term = RECORDING_TERM.get(j, 70)
    if pub is None:
        clear, _ = False, notes.append("recording: publication year missing")
    elif THIS_YEAR - pub <= term:
        clear = False
        notes.append(f"recording: published {pub}, {term}-year term in {j} "
                     f"runs to {pub + term}")
    else:
        notes.append(f"recording: expired {pub + term}")

    perf = row.get("performance_year", pub)
    pterm = PERFORMER_TERM.get(j, 50)
    if perf is None:
        clear = False
        notes.append("performance: year missing, performer's right unknown")
    elif THIS_YEAR - perf <= pterm:
        clear = False
        notes.append(f"performance: {perf}, performer's right in {j} runs to "
                     f"{perf + pterm}")
    else:
        notes.append(f"performance: expired {perf + pterm}")

    work = row.get("underlying_work_status")
    if work == "public-domain":
        notes.append("underlying work: public domain")
    elif work in ("critical-edition", "translation", "commentary", "in-copyright"):
        clear = False
        notes.append(f"underlying work: {work} is a modern authored work - "
                     "ancient subject matter does not clear it")
    else:
        clear = False
        notes.append("underlying work: status not recorded")

    return clear, notes


# Where the "a faithful photo of a public-domain page carries no new copyright"
# argument is settled enough to lean on. Everywhere else, get the terms.
REPRODUCTION_PD_OK = {"US": "Bridgeman v. Corel (1999)",
                      "EU": "DSM Directive Art. 14 (works of visual art)",
                      "GB": "DSM Art. 14 not retained - check the terms",
                      "IN": "not settled - rely on the holder's terms"}


def reproduction_checks(row):
    """The image stack: the original work, the photograph, the holder's terms."""
    notes, clear = [], True

    work = row.get("original_work_status")
    if work == "public-domain":
        notes.append("original work: public domain")
    elif work:
        clear = False
        notes.append(f"original work: {work} - still in copyright, so a "
                     "photograph of it cannot be clear either")
    else:
        clear = False
        notes.append("original work: status not recorded")

    j = row.get("jurisdiction", "")
    basis = REPRODUCTION_PD_OK.get(j)
    if j in ("US", "EU"):
        notes.append(f"photograph: no new copyright under {basis}")
    elif basis:
        clear = False
        notes.append(f"photograph: {j} - {basis}")
    else:
        clear = False
        notes.append(f"photograph: jurisdiction {j!r} not recognised here - "
                     "record which law you are relying on")

    terms = row.get("institution_terms")
    if terms in ("permits-reuse", "public-domain-mark", "cc0", "none-stated"):
        notes.append(f"holder's terms: {terms}")
    elif terms:
        clear = False
        notes.append(f"holder's terms: {terms} - a contract binds you even "
                     "where no copyright does")
    else:
        clear = False
        notes.append("holder's terms: not recorded. Copyright is not the only "
                     "thing that can stop you")

    return clear, notes


def consent_checks(row):
    """Consent is a scope and a date, not a yes."""
    notes, redistribute = [], False

    audience = row.get("who_may_view")
    if audience == "public":
        redistribute = True
        notes.append("consent: the people recorded agreed to public release")
    elif audience in AUDIENCES:
        notes.append(f"consent: {audience} only - do not publish the frames; "
                     "keypoints or derived statistics may still be fine")
    else:
        notes.append(f"consent: who_may_view {audience!r} is not one of "
                     f"{', '.join(AUDIENCES)}")
        return False, notes, [f"who_may_view must be one of {AUDIENCES}"]

    problems = []
    expires = row.get("consent_expires")
    if expires:
        try:
            year = int(str(expires)[:4])
        except ValueError:
            problems.append(f"consent_expires {expires!r} is not a date")
        else:
            if year < THIS_YEAR:
                redistribute = False
                problems.append(f"consent expired in {year}: ask again before "
                                "using this")
            else:
                notes.append(f"consent: valid to {expires}")
    return redistribute, notes, problems


def assess(row):
    problems, notes = [], []

    for field in REQUIRED:
        if not row.get(field):
            problems.append(f"missing required field: {field}")

    basis = row.get("rights_basis", "unknown")
    if basis not in BASES:
        problems.append(f"unknown rights_basis: {basis!r} "
                        f"(use one of {', '.join(BASES)})")
        basis = "unknown"

    default_redistribute, needs = BASES[basis]
    for field in needs:
        if not row.get(field):
            problems.append(f"{basis} needs '{field}'")

    if basis == "unknown":
        # Not a decision, an absence of one. "I could not find the terms" means
        # the row is unfinished, so it is quarantined rather than quietly used.
        problems.append("rights_basis is 'unknown': find the terms, or set "
                        "'cite-and-link-only' as a deliberate decision")

    if basis == "public-domain-expired" and not problems:
        ok, clock_notes = clocks(row)
        notes += clock_notes
        if not ok:
            default_redistribute = False
            problems.append("not all three clocks have expired")

    if basis == "faithful-reproduction-pd" and not problems:
        ok, image_notes = reproduction_checks(row)
        notes += image_notes
        if not ok:
            default_redistribute = False
            problems.append("the reproduction claim does not hold up")

    if basis == "consent-recorded" and not problems:
        ok, consent_notes, consent_problems = consent_checks(row)
        notes += consent_notes
        problems += consent_problems
        default_redistribute = ok

    if basis == "not-collected" and not problems:
        notes.append(f"not collected: {row.get('reason_not_collected')}")

    may_redistribute = default_redistribute and not problems

    # Training is a second, separate decision. Say it out loud per row; if the
    # row says nothing, assume no.
    may_train = bool(row.get("may_train", may_redistribute)) and not problems

    if problems:
        decision = "QUARANTINE"
    elif basis == "not-collected":
        # Not a failure. A deliberate, complete record of a decision not to
        # gather something, which belongs in the ledger like any other row.
        decision = "NOT COLLECTED"
    elif may_redistribute:
        decision = "REDISTRIBUTE"
    elif may_train:
        decision = "TRAIN ONLY"
    else:
        decision = "CITE AND LINK"

    return {
        "id": row.get("id", "<no id>"),
        "title": row.get("title", ""),
        "language": row.get("language", ""),
        "layer": row.get("layer", ""),
        "rights_basis": basis,
        "duration_s": row.get("duration_s"),
        "pages": row.get("pages"),
        "decision": decision,
        "may_redistribute": may_redistribute,
        "may_train": may_train,
        "problems": problems,
        "notes": notes,
    }


def hours(rows):
    return sum((r.get("duration_s") or 0) for r in rows) / 3600


def pages(rows):
    return sum((r.get("pages") or 0) for r in rows)


def report(results):
    print(f"{'id':<22} {'lang':<5} {'basis':<26} {'size':>8}  decision")
    print("-" * 84)
    for r in results:
        if r.get("pages"):
            size = f"{r['pages']:3d} pg"
        else:
            size = f"{(r['duration_s'] or 0) / 3600:5.2f} hr"
        print(f"{r['id'][:22]:<22} {r['language'][:5]:<5} "
              f"{r['rights_basis'][:26]:<26} {size:>8}  {r['decision']}")
        for note in r["notes"]:
            print(f"{'':<22} {'':<5} {'':<26} {'':>8}    . {note}")
        for prob in r["problems"]:
            print(f"{'':<22} {'':<5} {'':<26} {'':>8}    ! {prob}")

    print("-" * 84)
    buckets = {}
    for r in results:
        buckets.setdefault(r["decision"], []).append(r)
    for name in ("REDISTRIBUTE", "TRAIN ONLY", "CITE AND LINK",
                 "NOT COLLECTED", "QUARANTINE"):
        group = buckets.get(name, [])
        if group:
            print(f"{name:<14} {len(group):>3} source(s)  "
                  f"{hours(group):6.2f} hours  {pages(group):4d} pages")
    bad = buckets.get("QUARANTINE", [])
    if bad:
        print(f"\n{len(bad)} row(s) quarantined. They stay out of the corpus "
              "until the row is fixed - not until you forget about it.")
    return len(bad)


EXAMPLE = [
    {"id": "rv-own-2026-01", "title": "Rigveda 1.1, recited by a teacher who "
     "agreed to be recorded", "layer": "oral-tradition", "language": "sa",
     "source": "self-recorded, Varanasi, 2026-03-02", "duration_s": 1840,
     "rights_basis": "self-recorded", "performer_consent": "signed, on file",
     "may_train": True},
    {"id": "gita-cc-by-01", "title": "Bhagavad Gita chapter 2, CC BY recording",
     "layer": "oral-tradition", "language": "sa", "duration_s": 2730,
     "source": "https://archive.org/details/example-gita-ch2",
     "rights_basis": "cc-by", "licence": "CC BY 4.0",
     "attribution": "Reciter name, archive.org, CC BY 4.0", "may_train": True},
    {"id": "aiir-1931-vedic", "title": "1931 gramophone Vedic recitation",
     "layer": "oral-tradition", "language": "sa", "duration_s": 190,
     "source": "https://example-archive.org/items/1931-vedic",
     "rights_basis": "public-domain-expired", "jurisdiction": "IN",
     "recording_published_year": 1931, "performance_year": 1931,
     "underlying_work_status": "public-domain", "may_train": True},
    {"id": "lecture-2019-yt", "title": "Modern discourse on the Ramcharitmanas",
     "layer": "commentary", "language": "hi", "duration_s": 5400,
     "source": "https://www.youtube.com/watch?v=EXAMPLE",
     "rights_basis": "unknown"},
    {"id": "ms-library-folios", "title": "Palm-leaf Ramayana folios, "
     "photographed by the holding library",
     "layer": "manuscript-images", "language": "sa", "pages": 48,
     "source": "https://example-library.org/iiif/ms-1234/manifest.json",
     "rights_basis": "faithful-reproduction-pd", "jurisdiction": "EU",
     "original_work_status": "public-domain",
     "institution_terms": "public-domain-mark",
     "rights_statement_url": "https://rightsstatements.org/vocab/NoC-US/1.0/",
     "may_train": True},
    {"id": "ms-museum-photos", "title": "Manuscript images from a museum that "
     "charges for reproduction",
     "layer": "manuscript-images", "language": "sa", "pages": 12,
     "source": "https://example-museum.org/collection/ms-9",
     "rights_basis": "faithful-reproduction-pd", "jurisdiction": "EU",
     "original_work_status": "public-domain",
     "institution_terms": "fee-for-reproduction",
     "rights_statement_url": "https://example-museum.org/terms"},
    {"id": "rite-2026-filmed", "title": "Household rite, filmed with the "
     "family's written permission",
     "layer": "oral-tradition", "language": "sa", "duration_s": 2400,
     "source": "self-recorded, 2026-10-18",
     "rights_basis": "consent-recorded", "consent_ref": "signed, on file",
     "who_may_view": "research-team", "consent_expires": "2031-10-18",
     "may_train": True},
    {"id": "initiation-rite", "title": "Initiation rite - deliberately not "
     "filmed",
     "layer": "oral-tradition", "language": "sa",
     "source": "declined after asking the officiant",
     "rights_basis": "not-collected",
     "reason_not_collected": "the officiant asked that it not be recorded"},
    {"id": "crit-ed-reading", "title": "Reading from the Poona critical edition",
     "layer": "oral-tradition", "language": "sa", "duration_s": 1200,
     "source": "https://example.org/reading", "jurisdiction": "IN",
     "rights_basis": "public-domain-expired",
     "recording_published_year": 1954, "performance_year": 1954,
     "underlying_work_status": "critical-edition"},
]


def main(argv=None):
    p = argparse.ArgumentParser(description="Audit the rights on your audio.")
    p.add_argument("--ledger", type=Path, help="JSONL, one source per line")
    p.add_argument("--json", type=Path, help="write the full assessment here")
    p.add_argument("--strict", action="store_true",
                   help="exit non-zero if anything is quarantined (use in CI)")
    p.add_argument("--write-example", type=Path,
                   help="write a starter ledger you can edit")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.write_example:
        args.write_example.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in EXAMPLE) + "\n",
            encoding="utf-8")
        print(f"wrote {args.write_example}")
        return 0

    if args.smoke:
        rows = EXAMPLE
    elif args.ledger:
        rows = [json.loads(line) for line in
                args.ledger.read_text(encoding="utf-8").splitlines()
                if line.strip()]
    else:
        p.error("give --ledger FILE.jsonl, or --smoke")

    results = [assess(r) for r in rows]
    quarantined = report(results)

    if args.json:
        args.json.write_text(json.dumps(results, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        print(f"\nfull assessment -> {args.json}")

    if args.smoke:
        want = ["REDISTRIBUTE", "REDISTRIBUTE", "REDISTRIBUTE",
                "QUARANTINE", "REDISTRIBUTE", "QUARANTINE",
                "TRAIN ONLY", "NOT COLLECTED", "QUARANTINE"]
        got = [r["decision"] for r in results]
        print("\nSMOKE PASS" if got == want else f"\nSMOKE FAIL: {got} != {want}")
        return 0 if got == want else 1
    return 1 if (args.strict and quarantined) else 0


if __name__ == "__main__":
    sys.exit(main())
