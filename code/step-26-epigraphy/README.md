# Step 26 — Inscriptions and material evidence 🪨

An inscription is the most valuable kind of source in this project, because
unlike a manuscript it is usually three things at once: **dated**, **located**,
and **physically fixed**. A palm-leaf manuscript copied in 1750 may transmit a
text from 400 CE, and nothing about the object tells you so. A copper plate that
dates itself and names its village is a point you can build on.

This is also the only part of the book that touches the *referential* question —
did any of this happen, does this thing exist — and so it is where the
discipline has to be strictest.

Every `--smoke` run uses **only the Python standard library** — no numpy, no
network, no GPU.

```bash
python3 dates.py       --smoke
python3 attestation.py --smoke
```

## What each file is

| File | What it does | The point |
|---|---|---|
| `dates.py` | Era year → Gregorian **range**, for nine solar eras, lunar Hijri, regnal years, and one era it refuses | **Never a single year.** Expired-vs-current, regional new-year, disputed epochs and lunar drift each cost a year or more |
| `attestation.py` | Attestation records → earliest *secure* attestation, with survival-bias caveats | **`began` is always `None`.** An attestation is a *terminus post quem*: the thing existed by then, never that it started then |

## The four traps in dating an inscription

Three of them silently produce an answer wrong by exactly one year — the most
unfalsifiable kind of error there is.

1. **Expired vs current.** "Śaka 1150" normally means 1150 years *elapsed*
   (gata), but some inscriptions use the current year (vartamāna), and most do
   not say which.
2. **The year does not start in January.** Caitrādi, Kārttikādi and Āṣāḍhādi
   new years mean one era year overlaps two Gregorian years.
3. **Disputed epochs.** The Gupta era epoch has been argued over for a century;
   `dates.py` returns the range rather than picking one silently.
4. **Lunar drift.** The Hijri year is ~354 days, so a fixed offset is wrong by a
   growing amount:

```
  Hijri 100   -> 718 CE    a fixed +622 would give 722 CE (out by 4)
  Hijri 500   -> 1106 CE   a fixed +622 would give 1122 CE (out by 16)
  Hijri 900   -> 1494 CE   a fixed +622 would give 1522 CE (out by 28)
  Hijri 1300  -> 1882 CE   a fixed +622 would give 1922 CE (out by 40)
```

And one era that cannot be converted at all: the **Laukika / Saptarṣi** era of
Kashmir counts in a hundred-year cycle and usually records only the last two
digits. The century must come from the script, the ruler named, or the
archaeology. `dates.py` raises rather than guessing.

**Regnal years** convert only with an accession date *and its source*, because
the accession date was itself almost certainly established from inscriptions.
That circularity is not a reason to refuse — it is a reason to make the source
compulsory.

## Why the earliest attestation is not the beginning

```
term         status               existed by   began
practice-A   ATTESTED             1150         None
practice-B   ATTESTED             1314         None
practice-C   NO SECURE READING    -            None
practice-D   NOT ATTESTED         -            None
```

`practice-A` is the case worth studying. Its earliest reading of any kind is an
878–880 CE inscription — but the key word there is an editor's restoration. The
earliest *secure* attestation is 270 years later, and the tool says so rather
than quietly taking the earlier date.

Three reasons the first surviving record is not an origin:

- **Survival bias by medium.** Stone survives, palm leaf does not. Nothing on
  palm leaf from early north India has reached us, so its silence is
  meaningless.
- **Survival bias by content.** Most surviving inscriptions are land grants and
  temple endowments, because those were worth carving. Epigraphy
  over-represents royal patronage and property transfer and under-represents
  everything that was never a transaction.
- **A conjectural reading cannot carry a first-attestation claim.** A
  restoration marked `[...]` is a hypothesis, and anything resting on it rests
  on a hypothesis too.

## Photographing stone

There is no image tool here on purpose — use
[`../step-21-vision/page_audit.py`](../step-21-vision/), which measures pixels
per line, focus and tilt and applies to a squeeze or a photograph as well as to
a manuscript page.

What is different about stone is lighting, not resolution. Carved text has
almost no tonal contrast, so flat light makes it vanish; **raking light** across
the surface is what makes a shallow cut readable, and Reflectance Transformation
Imaging — many shots from one position with the light moved between them —
recovers worn text that no single photograph shows. Traditional **estampages**
(inked squeeze impressions) are still the standard record in Indian epigraphy,
and existing published estampages are often better evidence than a new
photograph of a stone that has weathered another century.

## Where people get stuck

- **Converting to a single year.** Every function here returns a range. An
  inscription dated "Śaka 1150" is 1228–1229 CE, and if the expired/current
  convention is unstated it is 1227–1229.
- **Taking the earliest reading rather than the earliest secure one.**
- **Reading epigraphic silence as absence.** Most of what was written has not
  survived, and most of what survived was a land grant.
- **Forgetting that the find-spot is not where it was made.** Copper plates
  were portable and stones were reused in later walls.
- **Treating a published corpus's date as data rather than as a reading.**
  Editions are editorial; record who dated it and how.
- **Letting an attestation become an origin in the write-up.** It is the same
  slide as `identification` in [Step 25](../step-25-materia-medica/), and the
  same defence: a field that is always empty.
