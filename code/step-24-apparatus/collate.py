"""
collate.py
==========
Turn a parsed apparatus into a witness-by-locus matrix, and see which
manuscripts agree with which.

`parse_apparatus.py` gives you facts about individual readings. This file asks
the question those facts were collected for: **do the witnesses fall into
groups?** If B1 and B2 agree with each other far more than either agrees with
M1, that is a textual result - it says the tradition has structure - and it is
measurable without anyone's opinion entering into it.

Three things this does
----------------------
1. **The matrix.** For every locus and every witness, what did it read? This is
   where the apparatus's negativity has to be handled: silence means agreement
   *only* for witnesses the editor collated. A witness that was never collated
   for a passage is a blank, not an agreement, and conflating the two inflates
   every number downstream.

2. **Pairwise agreement**, computed only over loci where both witnesses are
   actually attested. Then a grouping by average linkage.

3. **The omission profile.** Which witnesses lack which passages. For the
   questions in this book this is the single most valuable view, because a
   passage absent from an entire family is the strongest textual signal of
   interpolation there is.

Three things this deliberately does not do
------------------------------------------
**It does not build a stemma.** A family tree of manuscripts requires deciding
which readings are secondary, and that is editorial judgement, not arithmetic.
What you get here is agreement, which is evidence *for* a stemma, not one.

**It does not rank readings by age.** Nothing in a witness matrix says which
reading came first. Two witnesses agreeing can mean shared ancestry, or shared
correction, or coincidence - and manuscripts copied from more than one exemplar
("contamination") break the tree model outright.

**It does not tell you what happened.** That a passage is missing from the
southern witnesses is a fact about manuscripts. Whether it was added in the
north, lost in the south, or never collated is three different histories
fitting the same matrix. The matrix cannot choose between them, and neither
can you from the matrix alone.

Run it
------
    python3 collate.py --smoke
    python3 collate.py --variants variants.jsonl --sigla sigla.json \\
                       --collated B1,B2,Dn,K,S,M1,M2 --trace 2.4a
"""

import argparse
import json
import sys
from pathlib import Path

NOT_COLLATED = None          # blank: we know nothing
OMITTED = "—om—"   # a reading of "nothing", which is still a reading


# ---------------------------------------------------------------------------
# The matrix
# ---------------------------------------------------------------------------

def build_matrix(entries, witnesses, collated=None):
    """locus -> {siglum: reading}.

    `collated` is the set of witnesses the edition says it collated throughout.
    Anything outside it gets NOT_COLLATED rather than the lemma, however loud
    the apparatus's silence is."""
    collated = set(collated or witnesses)
    matrix, loci = {}, []

    for entry in entries:
        if not entry.get("ok") or not entry.get("locus"):
            continue                      # unparsed lines are not evidence
        locus = entry["locus"]
        loci.append(locus)
        row = {}

        explicit = set()
        for variant in entry["variants"]:
            reading = variant["reading"]
            if variant["type"] == "omission":
                reading = OMITTED
            elif variant["type"] == "addition":
                # An addition is the lemma *plus* text, not a replacement for
                # it. Recording it as a substitution would claim the witness
                # does not have the lemma at all - the opposite of the truth.
                reading = f"{entry['lemma']}+{variant['reading']}"
            if variant["type"] in ("illegible", "lacuna", "desinit", "incipit"):
                reading = NOT_COLLATED    # present-but-unreadable is not a
                                          # reading, and is NOT an omission
            for witness in variant["witnesses"]:
                siglum = witness["siglum"]
                if witness.get("hand") == "ac":
                    continue              # the first hand is a separate story;
                                          # the corrected text is the witness
                row[siglum] = reading
                explicit.add(siglum)

        for witness in entry.get("lemma_witnesses", []):
            row[witness["siglum"]] = entry["lemma"]
            explicit.add(witness["siglum"])

        # The negative-apparatus rule, applied explicitly and only here.
        for siglum in witnesses:
            if siglum not in explicit:
                row[siglum] = (entry["lemma"] if siglum in collated
                               else NOT_COLLATED)
        matrix[locus] = row

    return matrix, loci


# ---------------------------------------------------------------------------
# Agreement
# ---------------------------------------------------------------------------

def agreement(matrix, a, b):
    """Over loci where both are attested. Returns (score, n_compared)."""
    same = total = 0
    for row in matrix.values():
        ra, rb = row.get(a), row.get(b)
        if ra is NOT_COLLATED or rb is NOT_COLLATED:
            continue
        total += 1
        same += (ra == rb)
    return (same / total if total else 0.0), total


def agreement_matrix(matrix, witnesses):
    scores = {}
    for i, a in enumerate(witnesses):
        for b in witnesses[i + 1:]:
            scores[(a, b)] = agreement(matrix, a, b)
    return scores


def group(witnesses, scores, threshold=0.75, min_compared=3):
    """Average linkage, bottom up. Stops when the closest pair of groups
    agrees less than `threshold`."""
    groups = [[w] for w in witnesses]

    def between(ga, gb):
        values = []
        for a in ga:
            for b in gb:
                score, n = scores.get((a, b)) or scores.get((b, a)) or (0.0, 0)
                if n >= min_compared:
                    values.append(score)
        return sum(values) / len(values) if values else 0.0

    while len(groups) > 1:
        best, pair = -1.0, None
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                score = between(groups[i], groups[j])
                if score > best:
                    best, pair = score, (i, j)
        if best < threshold:
            break
        i, j = pair
        groups[i] = groups[i] + groups[j]
        groups.pop(j)
    return groups, best


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

def print_matrix(matrix, loci, witnesses, width=13):
    print("The matrix: what each witness reads")
    print("-" * (9 + (width + 1) * len(witnesses)))
    print(f"{'locus':<9}" + "".join(f"{w:<{width}}" for w in witnesses))
    for locus in loci:
        row = matrix[locus]
        cells = []
        for witness in witnesses:
            reading = row.get(witness)
            if reading is NOT_COLLATED:
                cells.append(".")
            elif reading == OMITTED:
                cells.append("om.")
            else:
                cells.append(reading[:width - 1] if reading else "?")
        print(f"{locus:<9}" + "".join(f"{c:<{width}}" for c in cells))
    print(f"{'':<9}(. = not collated here: a blank, not an agreement)")


def print_agreement(scores, witnesses, width=7):
    print("\nPairwise agreement (over loci where both are attested)")
    print("-" * (5 + width * len(witnesses)))
    print(f"{'':<5}" + "".join(f"{w:<{width}}" for w in witnesses))
    for a in witnesses:
        cells = []
        for b in witnesses:
            if a == b:
                cells.append("-")
            else:
                score, n = scores.get((a, b)) or scores.get((b, a)) or (0, 0)
                cells.append(f"{score:.2f}" if n else "n/a")
        print(f"{a:<5}" + "".join(f"{c:<{width}}" for c in cells))


def print_omissions(matrix, loci, witnesses, sigla):
    print("\nOmission profile - the interpolation signal")
    print("-" * 70)
    found = False
    for locus in loci:
        missing = [w for w in witnesses if matrix[locus].get(w) == OMITTED]
        if not missing:
            continue
        found = True
        places = sorted({(sigla.get(w, {}) or {}).get("place", "?")
                         for w in missing})
        print(f"  {locus:<8} absent from {', '.join(missing):<16} "
              f"({', '.join(places)})")
    if not found:
        print("  no omissions recorded")
    else:
        print("\n  A passage absent from a whole group is the strongest textual")
        print("  signal of interpolation there is. It is still not proof of it:")
        print("  added there, lost here, or never collated all fit this data.")


def trace(matrix, locus, witnesses, sigla):
    print(f"\nTrace of {locus}")
    print("-" * 70)
    row = matrix.get(locus)
    if not row:
        print("  no such locus")
        return
    readings = {}
    for witness in witnesses:
        reading = row.get(witness)
        key = ("(not collated)" if reading is NOT_COLLATED
               else "(omits)" if reading == OMITTED else reading)
        readings.setdefault(key, []).append(witness)
    for reading, group_ in sorted(readings.items(),
                                  key=lambda kv: -len(kv[1])):
        places = sorted({(sigla.get(w, {}) or {}).get("place", "?")
                         for w in group_})
        print(f"  {reading:<24} {','.join(group_):<16} ({', '.join(places)})")
    print("\n  Readings and who carries them. Which is older is not in here.")


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------
# Uses the invented apparatus from parse_apparatus.py. Invented, shaped like
# the real thing, and no conclusion about any actual text follows from it.

def smoke():
    import parse_apparatus as ap

    sigla = ap.parse_sigla(ap.SIGLA)
    witnesses = list(sigla)
    entries = ap.parse_apparatus(ap.APPARATUS, sigla, "INVENTED-DEMO")

    matrix, loci = build_matrix(entries, witnesses, collated=witnesses)
    print_matrix(matrix, loci, witnesses)

    scores = agreement_matrix(matrix, witnesses)
    print_agreement(scores, witnesses)

    groups, stopped_at = group(witnesses, scores, threshold=0.75)
    print(f"\nGroups at agreement >= 0.75 (stopped when the closest pair "
          f"reached {stopped_at:.2f})")
    print("-" * 70)
    for members in sorted(groups, key=len, reverse=True):
        places = sorted({(sigla.get(m, {}) or {}).get("place", "?")
                         for m in members})
        dates = sorted((sigla.get(m, {}) or {}).get("date", "?")
                       for m in members)
        print(f"  {', '.join(members):<16} {', '.join(places):<22} "
              f"{dates[0]}-{dates[-1]}")
    print("\n  These are groups by agreement, not a family tree. Building a")
    print("  stemma needs decisions about which readings are secondary, and")
    print("  that is editorial judgement rather than arithmetic.")

    print_omissions(matrix, loci, witnesses, sigla)
    trace(matrix, "2.4a", witnesses, sigla)

    # --- what the numbers must show -------------------------------------
    b1b2 = agreement(matrix, "B1", "B2")[0]
    m1m2 = agreement(matrix, "M1", "M2")[0]
    b1m1 = agreement(matrix, "B1", "M1")[0]
    south = {frozenset(g) for g in groups}

    # A second matrix in which K was never collated, to prove the blanks
    # behave differently from agreements.
    partial, _ = build_matrix(entries, witnesses,
                              collated=[w for w in witnesses if w != "K"])
    k_blank = sum(1 for row in partial.values()
                  if row.get("K") is NOT_COLLATED)
    k_full = sum(1 for row in matrix.values()
                 if row.get("K") is NOT_COLLATED)

    checks = {
        "same-region witnesses agree more than cross-region":
            b1b2 > b1m1 and m1m2 > b1m1,
        "the two Malayalam witnesses group together":
            frozenset({"M1", "M2"}) in south
            or any({"M1", "M2"} <= set(g) for g in groups),
        "the Bengal pair groups together":
            any({"B1", "B2"} <= set(g) for g in groups),
        "grouping is not one big blob":
            len(groups) > 1,
        "omission across the southern witnesses surfaced":
            sorted(w for w in witnesses
                   if matrix["3.7"].get(w) == OMITTED) == ["M1", "M2", "S"],
        "illegible did not become an omission":
            matrix["4.9"].get("K") is NOT_COLLATED
            and matrix["4.9"].get("K") != OMITTED,
        "corrected hand is the witness, not the first hand":
            matrix["4.9"].get("B1") == "तीर्त्वा",
        "an addition keeps the lemma it was added to":
            matrix["3.8"].get("B1") == "व्योम्नि+गगनमार्गेण"
            and matrix["3.8"].get("K") == "व्योम्नि",
        "uncollated witness is blank, not agreeing":
            k_blank > k_full and k_full == 1,
        "agreement ignores the blanks":
            agreement(partial, "B1", "K")[1] < agreement(matrix, "B1", "K")[1],
        "a trace separates readings by witness":
            len({tuple(sorted(v)) for v in
                 [[w for w in witnesses if matrix["2.4a"].get(w) == r]
                  for r in set(matrix["2.4a"].values())]}) >= 3,
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Collate a parsed apparatus.")
    p.add_argument("--variants", type=Path, help="JSONL from parse_apparatus")
    p.add_argument("--sigla", type=Path)
    p.add_argument("--collated", help="comma-separated sigla collated "
                                      "throughout; default: all of them")
    p.add_argument("--threshold", type=float, default=0.75)
    p.add_argument("--trace", help="one locus to show in detail")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.variants and args.sigla):
        p.error("give --variants and --sigla, or --smoke")

    sigla = json.loads(args.sigla.read_text(encoding="utf-8"))
    if isinstance(sigla, list):
        sigla = {e["siglum"]: e for e in sigla}
    witnesses = list(sigla)
    entries = [json.loads(line) for line
               in args.variants.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    collated = args.collated.split(",") if args.collated else witnesses

    editions = {e.get("edition") for e in entries}
    if len(editions) > 1:
        print(f"! {len(editions)} editions in one file: {editions}")
        print("! sigla are only meaningful within one edition. Stopping.")
        return 1

    matrix, loci = build_matrix(entries, witnesses, collated)
    print_matrix(matrix, loci, witnesses)
    scores = agreement_matrix(matrix, witnesses)
    print_agreement(scores, witnesses)
    groups, stopped = group(witnesses, scores, args.threshold)
    print(f"\nGroups at >= {args.threshold} (stopped at {stopped:.2f})")
    for members in sorted(groups, key=len, reverse=True):
        print(f"  {', '.join(members)}")
    print_omissions(matrix, loci, witnesses, sigla)
    if args.trace:
        trace(matrix, args.trace, witnesses, sigla)
    return 0


if __name__ == "__main__":
    sys.exit(main())
