---
title: "Step 26 — Inscriptions and material evidence"
short_title: "26. Epigraphy"
---

# Step 26 — Inscriptions and material evidence

**Goal:** gather evidence from outside the textual tradition — inscriptions,
copper plates, coin legends — date it honestly as a range, and learn exactly how
little it licenses you to say.

---

## Why this step matters

Every chapter before this one works inside the texts. Step 24 can tell you that
a passage is absent from an entire family of manuscripts. Step 25 can tell you
that a plant name has two candidate identifications and no agreement. Neither
can tell you whether anything described actually happened, or whether anyone
outside the manuscript tradition knew about it.

That is the **referential** question, and this book has said from the start that
it is not answerable from text alone. This chapter is where the book stops
saying that and does something about it.

An inscription is the closest thing available. Unlike a manuscript, it is
usually three things at once:

- **Dated** — it says when it was made, in a named era.
- **Located** — it was found somewhere, often still in place.
- **Physically fixed** — nobody copied it. There is no transmission history
  between the carver and you.

Compare a manuscript. A palm-leaf copy made in 1750 may transmit a text from
400 CE, and nothing about the object tells you which. Every manuscript is a
copy of a copy; the thing you hold and the thing you want to date are separated
by an unknown number of hands. A copper plate that dates itself to Śaka 1150 and
names the village whose revenue it assigns is a point you can actually build on.

### Being clear about what this does not do

This chapter does not make the referential question easy. It makes a narrow
slice of it answerable and leaves the rest exactly where it was.

"This practice is attested by 1150 CE" is a hard fact, and no amount of textual
argument could have produced it. "This practice began in 1150 CE" is not
supported by the same evidence, and the distance between those two sentences is
most of the content of this chapter.

---

## What you do

:::{tip} 🧑‍💻 The code for this step
[`code/step-26-epigraphy/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-26-epigraphy)
— two tools. Every `--smoke` run uses **only the Python standard library**: no
numpy, no network, no GPU. **Every output shown in this chapter is the real
output of these runs**, not an illustration.

```bash
cd code/step-26-epigraphy
python3 dates.py       --smoke
python3 attestation.py --smoke
```

Inscription ids, places and dates in the smoke data are **invented**. The
patterns they demonstrate — a conjectural earliest reading, a single-region
record, an unattested term — are the real content.
:::

### 1. What to gather, and what each kind is good for

| Source | Typically gives you | Watch out for |
|---|---|---|
| **Stone inscriptions** | Temple endowments, land grants, royal genealogy | Weathering destroys the earliest layers first; stones get reused in later walls |
| **Copper-plate grants** | Precise dates, place names, boundaries, witness lists | Almost all land transfers — the content is pre-selected |
| **Coin legends** | Ruler names, titles, dynastic sequence, dates | Very short. Names and titles, almost never practices |
| **Published corpora** | Transcribed, translated, dated inscriptions in bulk | The date is an editor's *reading*, not raw data |
| **Estampages** | Inked squeeze impressions, the standard Indian record | A century-old estampage may be better than a photograph of the stone today |

The published corpora are where to start, and they are vast — generations of
epigraphists transcribed, translated and dated inscriptions long before anyone
thought of a corpus. Treat each volume as a source in the
[Step 23](23-agents.md) ledger, with `layer: "epigraphy"`.

:::{important} A corpus's date is a reading, not a fact
When an edition says an inscription is from 1150 CE, that is an expert's
conclusion from the era name, the regnal year, the script and the ruler. It is
usually right and it is still a reading. Record who dated it and on what basis,
exactly as you record a manuscript's recension.
:::

### 2. Photographing stone: the problem is light, not pixels

There is no image tool in this chapter on purpose. Use
[`page_audit.py`](21-vision.md) from Step 21 — pixels per line, focus and tilt
apply to a squeeze or a photograph of a slab just as they do to a manuscript
page.

What is genuinely different about stone is **lighting**. Carved text has almost
no tonal contrast: the letters are the same colour as the surface, because they
*are* the surface. Flat, even light — the thing you want for a manuscript —
makes an inscription disappear. What reveals it is **raking light**, low and
across the face, so each cut throws a shadow.

The serious version of this is **Reflectance Transformation Imaging**: many
photographs from one fixed camera position with the light moved between them,
combined so the surface can be relit afterwards from any angle. It recovers worn
text that no single photograph shows, and it needs nothing but a camera, a
tripod, a flash and a shiny sphere for computing the light direction.

And do not skip the old method. **Estampages** — inked impressions taken
directly off the stone — are still the standard record in Indian epigraphy, and
a published estampage from a century ago often preserves text that another
hundred years of weather has since taken off the stone.

### 3. Dating: four traps, three of them worth exactly one year

Now the arithmetic, which is where this chapter earns its keep. `dates.py`
converts an era year to a Gregorian **range**, never a year, and here is why
that is not pedantry.

**Trap 1: expired versus current.** Indian eras are normally cited as *expired*
years — "Śaka 1150" means 1150 years have elapsed (*gata*, *atīta*). But some
inscriptions use the *current* year (*vartamāna*), and most do not say which.
One year, invisible.

**Trap 2: the year does not start in January.** Different regions start the year
in different months: Caitrādi around March, Kārttikādi around October, Āṣāḍhādi
around June. So one era year overlaps **two** Gregorian years, and without the
month you cannot say which.

**Trap 3: some epochs are disputed.** The Gupta era epoch has been argued over
for a century. Choose one silently and you have hidden a live scholarly
disagreement inside your dataset. The tool carries it instead:

```
Gupta 100          418-420 CE (3 year span)
                   - epoch disputed: 318-320 CE have all been argued; this
                     range carries that disagreement rather than hiding it
```

**Trap 4: lunar eras drift.** The Hijri year is lunar — about 354 days — so it
gains on the solar calendar by roughly a year every 33. A fixed offset is wrong
by a growing amount, and the tool shows rather than asserts it:

```
Why a fixed offset will not do for a lunar era
--------------------------------------------------------------------------
  Hijri 100   -> 718 CE    a fixed +622 would give 722 CE (out by 4)
  Hijri 500   -> 1106 CE    a fixed +622 would give 1122 CE (out by 16)
  Hijri 900   -> 1494 CE    a fixed +622 would give 1522 CE (out by 28)
  Hijri 1300  -> 1882 CE    a fixed +622 would give 1922 CE (out by 40)
```

Forty years, from an error that looks like arithmetic.

Put together, the tool's output states its own uncertainty:

```
Saka 1150          1228-1229 CE (2 year span)
                   - the standard era of most of peninsular India
                   - expired (gata) year, as stated
                   - no month given, so the era year straddles two Gregorian years
```

And when the expired/current convention is *not* stated, the range widens rather
than the tool picking the commoner convention:

```
Saka 1150          1227-1229 CE (3 year span)
                   - the standard era of most of peninsular India
                   - the inscription does not say whether the year is expired
                     or current, so the range is widened by one year
                   - no month given, so the era year straddles two Gregorian years
```

### 4. The era that cannot be converted

The **Laukika** or **Saptarṣi** era, used in Kashmir, counts in a hundred-year
cycle and normally records only the last two digits. "Laukika 50" could be any
of several centuries.

```
Laukika 50         UNDATABLE
                   Laukika / Saptarsi: a 100-year cycle, normally recorded as
                   the last two digits only. The century must come from outside
                   the date itself. Laukika 50 could be 50, 150, 250, ...
                   Supply the century from the script, the ruler named, or the
                   archaeology - or record the inscription as undated.
```

The century has to come from somewhere else entirely — the script's letter
forms, a named king, the archaeological context. This matters out of proportion
to how often it comes up, because it is the clearest case in the book of a tool
that **raises instead of returning**. A function that handed back a number here
would be inventing two digits.

### 5. Regnal years, and an honest circularity

"In the twelfth year of the reign of X" needs X's accession date. And X's
accession date was, in all probability, established from inscriptions.

That is circular, and the circularity is not a reason to refuse — it is how the
field works, and the chronologies are good. It is a reason to make the chain
visible, so `regnal()` requires the source of the accession date and will not
run without it:

```
Regnal 12          UNDATABLE
                   a regnal year cannot be converted without an accession date,
                   and an accession date is itself usually derived from
                   inscriptions. Give --accession-source so the chain is
                   visible, or record the inscription as relatively dated only.
```

Supply the source and it converts, while saying what it is:

```
Regnal 12          1087-1089 CE (3 year span)
                   - accession taken as 1076-1077 CE, from a published corpus volume
                   - that accession date was itself probably established from
                     inscriptions: this is a derived date, not an independent one
                   - regnal year 1 is usually partial, which widens the range further
```

A derived date is still useful. It is just not a second, independent
confirmation of the thing it was derived from, and treating it as one is how
chronologies acquire false precision.

### 6. Era misidentification, which is commoner than it sounds

The same numeral can belong to several eras, and inscriptions do not always name
theirs. The practical guard is a plausibility window — anything landing outside
it means the era was probably misread:

```
Kali 1150          -1952--1951 CE (2 year span)
                   - Kaliyuga; used in horoscope-style dates
                   - expired (gata) year, as stated
                   - no month given, so the era year straddles two Gregorian years
                   - ! -1952 is outside (-400, 2100): the era is probably misidentified
```

A 1150 that is Śaka gives 1228 CE; read as Kali it gives 1952 BCE. The arithmetic
is correct in both cases and only one is a date.

### 7. Attestation: what an inscription licenses you to say

With dates in hand, the question becomes: what does an attestation prove?

A **terminus post quem**. The thing existed **by** that date. That is the whole
of it, and it is genuinely valuable — but it is not an origin, and
`attestation.py` is built around that distinction:

```
term         status               existed by   began
practice-A   ATTESTED             1150         None
practice-B   ATTESTED             1314         None
practice-C   NO SECURE READING    -            None
practice-D   NOT ATTESTED         -            None
=============================================================================
The 'began' column has no code path that fills it.
```

Four terms, four different states of evidence, and `began` is `None` in all of
them — the same design as `identification` in
[Step 25](25-materia-medica.md). The field exists so that its emptiness shows.

### 8. The earliest reading is not the earliest attestation

`practice-A` is the case worth studying, because it is the mistake that is
easiest to make and hardest to notice.

Its earliest reading of *any* kind is an inscription dated 878–880 CE. But the
key word in that inscription is an editor's restoration — printed as `[...]`,
meaning the stone is damaged and this is a plausible reconstruction. The
earliest reading that is actually *secure* is 270 years later:

```
  ! the earliest reading of any kind is INS-001 (878-880 CE), but its reading
    is 'conjectural'. The earliest *secure* attestation is 1148-1150 CE,
    270 years later
```

Both numbers are real and they support different claims. A restoration is a
hypothesis, and a first-attestation claim resting on one rests on a hypothesis
too. If you cite 880 CE you are citing an editor's conjecture as a date.

The tool therefore computes both, uses the secure one for the terminus, and
states the gap in years so you cannot miss how much rides on the restoration.

### 9. Survival bias, which runs in two directions

The deepest problem in this chapter is not arithmetic. It is that **the earliest
surviving record of anything is a fact about materials and climate before it is
a fact about the thing.**

**Bias by medium.** Stone survives for millennia; palm leaf lasts about three
centuries in a humid climate. Nothing written on palm leaf in early north India
has reached us at all. So its silence carries no information whatsoever:

```
  ! palm-leaf: survives about 300 years in a humid climate - nothing survives
    from early north India at all, so its silence is meaningless
```

**Bias by content**, which gets discussed much less and matters just as much.
Most surviving inscriptions are land grants and temple endowments — because those
were the things worth the expense of carving in copper and stone. Epigraphy
therefore over-represents royal patronage and property transfer, and
under-represents everything that was never a transaction:

```
  ! copper-plate: survives centuries - almost always land grants, so the
    content is pre-selected for property transactions
```

A domestic ritual, a medical preparation, a story told to children: none of
these is the kind of thing anyone commissioned a copper plate about. Their
absence from the epigraphic record is close to meaningless, and it is very easy
to write a sentence that treats it as significant.

**And bias by excavation.** Where archaeologists have dug is not a random sample
of where things are. So the tool flags a record concentrated in one region or
one find-spot:

```
  ! every attestation is from Deccan. That is as likely to be a fact about what
    survives and what was excavated there as about where the practice existed
  ! every attestation is from one site (Site-W): a single find-spot is a single
    accident of preservation
```

:::{danger} Epigraphic silence is weak evidence of absence
This is the sentence to keep in front of you, and the tool prints it whenever a
term has no attestations:

> No inscription in your records attests this term. Epigraphic silence is weak
> evidence of absence: most of what was written has not survived, and most of
> what survived was a land grant.

The asymmetry is the point. An attestation is strong evidence of presence. A
*lack* of attestation is very weak evidence of absence, and the two are not
opposite sides of one coin.
:::

### 10. Where this leaves the referential question

Honestly, roughly here:

- **Did a practice exist by a given date?** Often answerable, within a range,
  from a secure attestation.
- **Did it exist earlier?** Usually unanswerable. Absence of attestation is
  weak evidence, and the materials are against you.
- **Did a described event happen?** Not answerable this way. An inscription
  attesting that people in 1150 CE *believed* something, or performed a rite
  about it, is evidence about 1150 CE.
- **Does a substance named in a text exist and do what is claimed?** Not here
  at all. That needs the botany and clinical evidence of
  [Step 25](25-materia-medica.md), and mostly it is not a textual question.

That is a modest list, and it is more than the rest of the book can offer on
these questions. The gain is not that epigraphy answers the hard question. It is
that epigraphy lets you say precisely which part of the hard question you have
and have not answered.

---

## Where people usually get stuck

**Converting to a single year.** Every function here returns a range, for four
separate reasons that each cost at least a year.

**Taking the earliest reading rather than the earliest secure one.** A
restoration is a hypothesis. Check whether your first attestation is in brackets.

**Reading epigraphic silence as absence.** Most of what was written is gone, and
most of what survived was a land grant.

**Forgetting that the find-spot is not where it was made.** Copper plates were
portable and stones were reused in later walls.

**Treating a published corpus's date as raw data.** It is an editor's reading.
Record the editor.

**Taking a derived regnal date as independent confirmation.** If the accession
date came from inscriptions, a regnal date built on it is not a second witness.

**Letting "attested by" become "began in" in the write-up.** It is the same slide
as a plant candidate becoming an identification, and it has the same defence: a
field that is always empty.

---

## You are ready to move on when

- Every date in your records is a range, and you can name which of the four
  traps each range accounts for.
- Something in your records is marked undatable, and you did not guess it.
- Every regnal date carries the source of its accession date.
- You can produce, for one term that matters to you, both the earliest reading
  and the earliest *secure* attestation, and state the gap.
- You can say which medium and which region your attestations come from, and
  what that means for what you have not found.
- You have written down one thing that epigraphy cannot tell you about your
  question — and you did not write it as a limitation of your data, but as a
  limitation of the method.

---

:::{seealso} Related
- [Step 20](20-speech.md) — the shared rights ledger and provenance block
- [Step 21](21-vision.md) — `page_audit.py`, which also measures a squeeze
- [Step 23](23-agents.md) — the ledger layer for epigraphic corpora
- [Step 24](24-apparatus.md) — the textual side of the same questions
- [Step 25](25-materia-medica.md) — the other half of the referential question,
  and the same always-empty-field design
- [Glossary](appendix/glossary.md) — epigraphy, estampage, terminus post quem,
  Saka era, Vikrama era, regnal year, RTI, survival bias
:::
