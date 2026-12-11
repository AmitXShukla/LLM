"""
dates.py
========
Convert a dated inscription to a Gregorian year *range*, and never to a year.

An inscription is the most valuable kind of evidence in this whole project,
because unlike a manuscript it is usually three things at once: **dated**,
**located**, and **physically fixed**. A palm-leaf manuscript copied in 1750
might transmit a text from 400 CE, and nothing about the object tells you so. A
copper plate that dates itself to Śaka 1150 and names the village it was found
in is a point you can build on.

That is also why it is worth being careful with, because the arithmetic has
four traps in it and three of them silently produce an answer that is wrong by
exactly one year - the most unfalsifiable kind of error there is.

Trap 1: expired vs current
--------------------------
Indian eras are normally cited as *expired* years (gata, atīta): "Śaka 1150"
means 1150 years have elapsed. But some inscriptions use the *current* year
(vartamāna), and most do not say which. One year of difference, invisible.

Trap 2: the year does not start in January
------------------------------------------
Different regions start the year in different months - Caitrādi (around March),
Kārttikādi (around October), Āṣāḍhādi (around June). So a single era year
overlaps **two** Gregorian years, and without the month you cannot say which.
This is why every function here returns a range.

Trap 3: some epochs are disputed
--------------------------------
The Gupta era epoch has been argued over for a century. Pick one silently and
you have hidden a scholarly disagreement inside your data.

Trap 4: lunar eras drift
------------------------
The Hijri year is lunar - about 354 days - so it gains on the solar calendar by
roughly a year every 33. A fixed offset is wrong by a growing amount, and for
medieval inscriptions that error is decades.

And one era that cannot be converted at all
-------------------------------------------
The Laukika or Saptarṣi era, used in Kashmir, counts in a **hundred-year
cycle** and normally records only the last two digits. "Laukika 50" could be any
of several centuries. The century has to come from somewhere else - the script,
the king named, the archaeology - and if it cannot, the inscription is undated.
This file says so rather than guessing.

Run it
------
    python3 dates.py --smoke
    python3 dates.py --era saka --year 1150
    python3 dates.py --era vikrama --year 1420 --current
    python3 dates.py --era regnal --year 12 --accession 1076 1077 \\
                     --accession-source "EI xx.123"
"""

import argparse
import sys

# era -> (low offset, high offset, note). Offsets are added to an *expired*
# era year to give the Gregorian year it falls in. Two offsets, because the
# year straddles two Gregorian years.
ERAS = {
    "vikrama": (-57, -56, "Caitradi in the north, Karttikadi in the west; "
                          "the regional new year decides which"),
    "saka":    (78, 79, "the standard era of most of peninsular India"),
    "gupta":   (318, 320, "epoch disputed: 318-320 CE have all been argued; "
                          "this range carries that disagreement rather than "
                          "hiding it"),
    "kalachuri": (247, 249, "also called Chedi; epoch not firmly settled"),
    "kali":    (-3102, -3101, "Kaliyuga; used in horoscope-style dates"),
    "kollam":  (824, 825, "Malabar coast"),
    "bengali": (593, 594, "Bengali San"),
    "nepala":  (879, 880, "Nepala Samvat"),
    "harsha":  (605, 606, "Harsha era, northern, short-lived"),
}

# Lunar eras need a ratio, not an offset.
LUNAR = {
    "hijri": (622, 0.970224, "lunar: about 354 days, so it gains roughly one "
                             "year on the solar calendar every 33"),
}

CYCLIC = {
    "laukika": (100, "Laukika / Saptarsi: a 100-year cycle, normally recorded "
                     "as the last two digits only. The century must come from "
                     "outside the date itself"),
}

# Nothing in this corpus is plausibly outside this window. A date that lands
# outside it means the era was misidentified, which is common.
PLAUSIBLE = (-400, 2100)


class Undatable(Exception):
    """Raised rather than returning a number that is not knowable."""


def convert(era, year, expired=None, month_known=False):
    """Return (low, high, notes). Always a range."""
    era = era.lower()
    notes = []

    if era in CYCLIC:
        cycle, note = CYCLIC[era]
        raise Undatable(
            f"{note}. Laukika {year} could be {year}, {year + cycle}, "
            f"{year + 2 * cycle}, ... Supply the century from the script, the "
            f"ruler named, or the archaeology - or record the inscription as "
            f"undated.")

    if era in LUNAR:
        epoch, ratio, note = LUNAR[era]
        notes.append(note)
        low = int(epoch + (year - 1) * ratio)
        high = low + 1
    elif era in ERAS:
        low_offset, high_offset, note = ERAS[era]
        notes.append(note)
        low, high = year + low_offset, year + high_offset
    else:
        raise Undatable(f"unknown era {era!r}. Known: "
                        f"{', '.join(sorted(set(ERAS) | set(LUNAR) | set(CYCLIC)))}")

    if expired is None:
        # Not stated. Widen rather than assume: the commonest convention is
        # expired, but 'commonest' is not 'this one'.
        low -= 1
        notes.append("the inscription does not say whether the year is expired "
                     "or current, so the range is widened by one year")
    elif expired is False:
        low, high = low - 1, high - 1
        notes.append("current (vartamana) year, as stated")
    else:
        notes.append("expired (gata) year, as stated")

    if month_known:
        notes.append("month is known: a specialist can narrow this to one "
                     "Gregorian year")
    else:
        notes.append("no month given, so the era year straddles two Gregorian "
                     "years")

    if not (PLAUSIBLE[0] <= low <= PLAUSIBLE[1]):
        notes.append(f"! {low} is outside {PLAUSIBLE}: the era is probably "
                     f"misidentified")
    return low, high, notes


def regnal(year, accession_low, accession_high, source=None):
    """Regnal years need the king's accession date, which almost always came
    from other inscriptions. That circularity is not a reason to refuse, but it
    is a reason to make the source compulsory."""
    if not source:
        raise Undatable(
            "a regnal year cannot be converted without an accession date, and "
            "an accession date is itself usually derived from inscriptions. "
            "Give --accession-source so the chain is visible, or record the "
            "inscription as relatively dated only.")
    low = accession_low + year - 1
    high = accession_high + year
    return low, high, [
        f"accession taken as {accession_low}-{accession_high} CE, from {source}",
        "that accession date was itself probably established from "
        "inscriptions: this is a derived date, not an independent one",
        "regnal year 1 is usually partial, which widens the range further",
    ]


def describe(era, year, **kwargs):
    label = f"{era.title()} {year}"
    try:
        if era == "regnal":
            low, high, notes = regnal(year, kwargs["accession_low"],
                                      kwargs["accession_high"],
                                      kwargs.get("source"))
        else:
            low, high, notes = convert(era, year, kwargs.get("expired"),
                                       kwargs.get("month_known", False))
    except Undatable as exc:
        print(f"{label:<18} UNDATABLE")
        print(f"{'':<18} {exc}")
        return None

    span = "" if low == high else f" ({high - low + 1} year span)"
    print(f"{label:<18} {low}-{high} CE{span}")
    for note in notes:
        print(f"{'':<18} - {note}")
    return low, high


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------

def smoke():
    print("Era conversions")
    print("-" * 74)
    saka = describe("saka", 1150, expired=True)
    print()
    vikrama = describe("vikrama", 1420, expired=True)
    print()
    unstated = describe("saka", 1150)
    print()
    current = describe("saka", 1150, expired=False)
    print()
    gupta = describe("gupta", 100, expired=True)
    print()
    hijri = describe("hijri", 800, expired=True)
    print()
    narrowed = describe("saka", 1150, expired=True, month_known=True)
    print()
    laukika = describe("laukika", 50, expired=True)
    print()
    print("Regnal years")
    print("-" * 74)
    no_source = describe("regnal", 12, accession_low=1076,
                         accession_high=1077)
    print()
    sourced = describe("regnal", 12, accession_low=1076, accession_high=1077,
                       source="a published corpus volume")
    print()
    print("A misidentified era, caught")
    print("-" * 74)
    wrong = describe("kali", 1150, expired=True)

    # Hijri drift, shown rather than asserted.
    print()
    print("Why a fixed offset will not do for a lunar era")
    print("-" * 74)
    for h in (100, 500, 900, 1300):
        low, _, _ = convert("hijri", h, expired=True)
        print(f"  Hijri {h:<5} -> {low} CE    "
              f"a fixed +622 would give {h + 622} CE "
              f"(out by {h + 622 - low})")

    checks = {
        "Saka 1150 expired lands in 1228-1229":
            saka == (1228, 1229),
        "Vikrama 1420 expired lands in 1363-1364":
            vikrama == (1363, 1364),
        "an unstated convention widens the range":
            unstated == (1227, 1229) and (unstated[1] - unstated[0]) == 2,
        "a stated current year shifts it down by one":
            current == (1227, 1228),
        "the disputed Gupta epoch produces a wider range":
            gupta is not None and (gupta[1] - gupta[0]) == 2,
        "a lunar era is not a fixed offset":
            hijri is not None and hijri[0] != 800 + 622,
        "lunar drift grows with the year":
            (1300 + 622 - convert("hijri", 1300, True)[0])
            > (100 + 622 - convert("hijri", 100, True)[0]),
        "knowing the month does not narrow it silently":
            narrowed == saka and any("specialist" in n for n
                                     in convert("saka", 1150, True, True)[2]),
        "a cyclic era refuses rather than guessing":
            laukika is None,
        "a regnal year without its accession source refuses":
            no_source is None,
        "a sourced regnal year converts and says it is derived":
            sourced == (1087, 1089),
        "a misidentified era is flagged as implausible":
            any("outside" in n for n in convert("kali", 1150, True)[2]),
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Date an inscription, as a range.")
    p.add_argument("--era")
    p.add_argument("--year", type=int)
    p.add_argument("--expired", action="store_true", default=None)
    p.add_argument("--current", dest="expired", action="store_false")
    p.add_argument("--month-known", action="store_true")
    p.add_argument("--accession", nargs=2, type=int, metavar=("LOW", "HIGH"))
    p.add_argument("--accession-source")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.era and args.year is not None):
        p.error("give --era and --year, or --smoke")

    kwargs = {"expired": args.expired, "month_known": args.month_known}
    if args.era == "regnal":
        if not args.accession:
            p.error("--era regnal needs --accession LOW HIGH")
        kwargs.update(accession_low=args.accession[0],
                      accession_high=args.accession[1],
                      source=args.accession_source)
    return 0 if describe(args.era, args.year, **kwargs) is not None else 1


if __name__ == "__main__":
    sys.exit(main())
