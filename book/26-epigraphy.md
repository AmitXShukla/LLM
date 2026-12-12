---
title: "Step 26 — Inscriptions and material evidence"
short_title: "26. Epigraphy"
---

# Step 26 — Inscriptions and material evidence

**Goal:** gather evidence from outside the textual tradition — inscriptions,
copper plates, coin legends — date it honestly as a range, and learn exactly how
little it licenses you to say.

:::{note} Two ways to read this chapter
**Part 1 — The idea.** What we are making, and why. No code, no mathematics.
This is the last chapter of Part 6, and the one that finally steps outside the
texts. Part 1 is complete on its own.

**Part 2 — The build.** The same work in detail, with code to run.

[Step 20's Part 1](20-speech.md) explains the ideas that run through the whole
of Part 6. This Part 1 is about evidence carved in stone.
:::

---

## Why this step matters

### Part 1 — The idea

#### Stepping outside the texts, at last

Every chapter before this one works inside the texts.

Step 24 can tell you that a passage is missing from an entire family of
manuscripts. Step 25 can tell you that a plant name has two possible
identifications and no agreement between them. Both are real results.

Neither can tell you whether anything described actually happened, or whether
anybody outside the manuscript tradition even knew about it.

That is the **referential** question — box C from Step 20's Part 1 — and this
book has said from the first page that it cannot be answered from texts alone.

This is the chapter where the book stops saying that and does something about
it.

#### Why a carved stone is different from a copied book

An inscription is the closest thing available to independent evidence, and the
reason is worth understanding properly.

Think about what a manuscript is. A palm-leaf copy made in 1750 might faithfully
transmit a text composed in 400 CE. Or it might transmit something written in
1600. Nothing about the physical object tells you which. Every manuscript is a
copy of a copy of a copy, and between the original author and the leaf in your
hand there is an unknown number of human hands, each of which could have
changed something.

Now think about a copper plate. It says it was made in Śaka 1150. It names the
village whose revenue it assigns. It was found in the ground near that village.

**Nobody copied it.** There is no transmission history at all between the person
who carved it and you. What you are reading is what was written, by the person
who wrote it, at the time they wrote it.

So an inscription is usually three things at once, and a manuscript is none of
them:

- **Dated.** It states when it was made, in a named era.
- **Located.** It was found somewhere, often still standing where it was placed.
- **Physically fixed.** The object is the original.

That is a point you can genuinely build on.

#### The two sentences that look identical

Before anything else, here is the distinction that is most of this chapter's
content. Two sentences:

> "This practice is attested by 1150 CE."

> "This practice began in 1150 CE."

The first is a hard fact, and no amount of textual argument could ever have
produced it. It is a real gain.

The second is not supported by the same evidence. Not weakly supported. **Not
supported.**

Why not? Because an inscription tells you the practice existed *by* the date it
was carved. It says nothing whatever about how long it had existed before
somebody happened to carve a record of it. The practice may be a thousand years
older. The carving is simply the earliest surviving mention.

Scholars have a phrase for this: *terminus post quem*, the point after which. It
means the thing existed by then, and that is the whole of what it means.

The distance between those two sentences is the subject of this chapter.

#### A date is a range, never a year

Here is something that surprises people, and it is where the arithmetic of this
chapter earns its place.

An inscription says Śaka 1150. You would think converting that to a year in our
calendar is simple subtraction. It is not. There are four separate reasons why
the honest answer is a *range* of years, and each one costs you at least a year.

**First: has the year finished or not?** Indian eras are normally cited as
*expired* years, meaning 1150 years have fully elapsed. But some inscriptions
count the *current* year instead, and most do not say which they are using. One
year, invisible.

**Second: the year does not begin in January.** Different regions start their
year in different months: around March in some places, around October in
others, around June elsewhere. So one era year overlaps **two** of our years,
and without knowing the month you cannot say which.

**Third: some starting points are themselves disputed.** Scholars have argued
for over a century about exactly when the Gupta era began. Choose one answer
silently and you have hidden a live scholarly disagreement inside your data,
where nobody will ever find it.

**Fourth: lunar calendars drift.** The Hijri year is lunar, about 354 days. So
it gains on the solar calendar by roughly one year every thirty-three. Subtract
a fixed number and your error grows steadily: by Hijri 1300 a fixed offset is
wrong by **forty years**. That is a large historical error arising from
something that looks like simple arithmetic.

So in Part 2 every date is a range, and every range says which of these four
reasons widened it.

#### Sometimes the honest answer is "I cannot"

Two cases deserve mention, because they are the clearest examples in the whole
book of a tool that refuses rather than guesses.

**The era with the missing century.** The Laukika era, used in Kashmir, counts
in a cycle of a hundred years, and normally records only the last two digits.
"Laukika 50" could be 50, or 150, or 250, or any of several centuries. The
century has to come from somewhere else entirely: the shapes of the letters, a
king named in the text, the archaeology around it.

A tool that returned a number here would be **inventing two digits**. So it
refuses, and says why.

**Dates counted from a king's accession.** "In the twelfth year of the reign of
X" needs to know when X came to the throne. And when X came to the throne was
itself, in all probability, worked out from inscriptions.

That is circular. The circularity is not a reason to give up — this is how the
field works, and the chronologies are good. It is a reason to make the chain
visible. So the tool will not convert a regnal year unless you tell it where the
accession date came from, and then it prints a line saying that this is a
derived date and not an independent one.

A derived date is still useful. It is simply not a second, independent
confirmation of the thing it was derived from. Treating it as one is exactly how
chronologies acquire false precision.

#### The brackets that carry a hypothesis

Now a mistake that is easy to make and very hard to notice.

Suppose you are looking for the earliest mention of some practice. You search
the inscriptions and find one from 880 CE. Excellent: you have pushed the
earliest attestation back by centuries.

But look at how the key word is printed in the published edition. It is in
square brackets: `[...]`.

Those brackets mean the stone is damaged at that point, and the word is an
**editor's reconstruction**. A careful, expert, probably correct
reconstruction — and a hypothesis all the same.

In the worked example in Part 2, the earliest reading of any kind is 880 CE. The
earliest reading that is actually *secure* is 270 years later.

Both numbers are real, and they support different claims. If you cite 880 CE as
your earliest attestation, you are citing an editor's conjecture as a date.

So check whether your earliest attestation is in brackets. It takes a moment and
it can save you from a published error.

#### Survival bias, which is the deepest problem here

The hardest problem in this chapter is not arithmetic at all. It is this:

**The earliest surviving record of anything is a fact about materials and
climate before it is a fact about the thing.**

That needs unpacking, and it runs in three directions.

**Bias by material.** Stone survives for thousands of years. Palm leaf lasts
about three hundred in a humid climate. Nothing written on palm leaf in early
north India has reached us at all — not some of it, none of it. So the silence
of palm leaf carries exactly no information. It is not weak evidence. It is not
evidence.

**Bias by content**, which is discussed far less and matters just as much. Why
did anybody carve an inscription? Because something needed a permanent record:
a land grant, a temple endowment, a transfer of revenue. Those were worth the
expense of stone and copper.

So the epigraphic record over-represents kings, patronage and property, and
under-represents everything that was never a transaction. A domestic ritual. A
medical preparation. A story told to children. Nobody ever commissioned a copper
plate about any of those.

Their absence from the inscriptions is close to meaningless. And it is very easy
to write a sentence that treats it as significant.

**Bias by excavation.** Where archaeologists have dug is not a random sample of
where things are. If every one of your attestations comes from one region, that
may be a fact about the practice. It is at least as likely to be a fact about
where somebody dug.

Which gives the rule to keep in front of you:

:::{danger} The asymmetry that matters most
An attestation is **strong** evidence of presence.

A *lack* of attestation is **very weak** evidence of absence.

These are not two sides of one coin. Most of what was written has not survived,
and most of what survived was a land grant.
:::

#### Where this honestly leaves the big question

So, at the end of Part 6, here is what this method can and cannot do:

- **Did a practice exist by a given date?** Often answerable, within a range,
  from a secure attestation.
- **Did it exist earlier than that?** Usually unanswerable. Absence is weak
  evidence and the materials are against you.
- **Did a described event actually happen?** Not answerable this way. An
  inscription showing that people in 1150 CE believed something, or performed a
  rite about it, is evidence about 1150 CE and about those people.
- **Does a substance named in a text exist, and do what is claimed?** Not here
  at all. That needs botany and clinical evidence, and mostly it is not a
  textual question in the first place.

That is a modest list. It is also more than the rest of the book can offer on
these questions.

And notice what the real gain is. It is not that epigraphy answers the hard
question. It is that epigraphy lets you say **precisely which part of the hard
question you have answered and which part you have not.**

For a project whose entire claim is auditability, that is the right place to
finish.

#### Words you will meet

| Word | What it means here |
|---|---|
| **Epigraphy** | The study of inscriptions: writing cut into stone, metal or clay. |
| **Inscription** | A text carved or engraved on a hard surface. |
| **Copper plate** | An engraved metal sheet, usually recording a grant of land. |
| **Estampage** | An inked impression taken directly off a stone. The standard Indian record. |
| **Terminus post quem** | "The point after which": the thing existed by this date. |
| **Attested** | Found recorded in a surviving source. |
| **Regnal year** | A year counted from a particular king's accession. |
| **Era** | A dating system counting from a fixed starting point, such as Śaka or Vikrama. |
| **Find-spot** | Where an object was found, which is not always where it was made. |
| **Survival bias** | The distortion caused by some things surviving and others not. |
| **Conjectural reading** | A word an editor has reconstructed where the surface is damaged. |

#### If you stop reading here

This chapter gives you one genuinely new power and one genuinely important
restraint, and you should hold both.

The power: inscriptions are independent evidence. They were not copied, they
date themselves, and they stay where they were put. They can establish that
something existed by a given century, and no amount of argument about
manuscripts could ever have done that.

The restraint: *attested by* is not *began in*, a date is a range and not a
year, an editor's bracket is a hypothesis, and the silence of the record is
mostly a fact about what rots and what nobody bothered to carve.

Hold both and you can say something true. Hold only the first and you will
write confident history out of accidents of preservation.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python. If a section stops making sense, the idea behind it is in
Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 What to gather | *Why a carved stone is different from a copied book* |
| §2 Photographing | Carved letters are the same colour as the stone |
| §3 Dating | *A date is a range, never a year* — the four traps |
| §4–5 Refusals | *Sometimes the honest answer is "I cannot"* |
| §7 Attestation | *The two sentences that look identical* |
| §8 Secure reading | *The brackets that carry a hypothesis* |
| §9 Survival bias | *Survival bias, which is the deepest problem here* |
| §10 Summary | *Where this honestly leaves the big question* |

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

Start with the published corpora. They are vast. Generations of epigraphists
transcribed, translated and dated inscriptions long before anybody thought of
building a corpus like this one. Treat each volume as a source in the
[Step 23](23-agents.md) ledger, with `layer: "epigraphy"`.

:::{important} A corpus's date is a reading, not a fact
When an edition says an inscription is from 1150 CE, that is an expert's
conclusion. They reached it from the name of the era, the regnal year, the
shapes of the letters and the ruler named. It is usually right, and it is still
a reading rather than a fact. So record who dated it and on what basis, exactly
as you record a manuscript's recension.
:::

### 2. Photographing stone: the problem is light, not pixels

There is no image tool in this chapter, and that is deliberate. Use
[`page_audit.py`](21-vision.md) from Step 21. Pixels per line, focus and tilt
apply to a photograph of a stone slab exactly as they do to a manuscript page.

What is genuinely different about stone is the **light**.

Carved text has almost no difference in colour or tone. The letters are the
same colour as the surface around them, because they *are* that surface. So
flat, even lighting, which is what you want for a manuscript, makes an
inscription vanish. What brings it out is **raking light**: light coming in low
and across the face of the stone, so that every cut throws a shadow.

The serious version of this is called **Reflectance Transformation Imaging**.
You take many photographs from one fixed camera position, moving the light
between each one, and then combine them so that the surface can be lit again
afterwards from any angle you like. It recovers worn text that no single
photograph can show. And it needs nothing but a camera, a tripod, a flash, and a
shiny sphere to work out which way the light was coming from.

Do not skip the old method either. **Estampages** are inked impressions taken
directly off the stone, and they are still the standard record in Indian
epigraphy. A published estampage from a century ago often preserves text that
another hundred years of weather has since removed from the stone itself.

### 3. Dating: four traps, three of them worth exactly one year

Now the arithmetic, which is where this chapter earns its place. `dates.py`
converts an era year into a **range** of Gregorian years, and never into a
single year. Here is why that is not fussiness.

**Trap 1: has the year finished, or not?** Indian eras are normally cited as
*expired* years. "Śaka 1150" means 1150 years have fully elapsed (*gata*,
*atīta*). But some inscriptions use the *current* year instead
(*vartamāna*), and most do not say which they mean. That is one year, lost
invisibly.

**Trap 2: the year does not begin in January.** Different regions start their
year in different months. Caitrādi reckoning starts around March, Kārttikādi
around October, Āṣāḍhādi around June. So one era year overlaps **two** Gregorian
years, and without the month you cannot say which of the two.

**Trap 3: some starting points are themselves disputed.** Scholars have argued
about the starting point of the Gupta era for a century. Choose one answer
quietly and you have buried a live scholarly disagreement inside your data. The
tool carries the disagreement instead:

```
Gupta 100          418-420 CE (3 year span)
                   - epoch disputed: 318-320 CE have all been argued; this
                     range carries that disagreement rather than hiding it
```

**Trap 4: lunar calendars drift.** The Hijri year is lunar, about 354 days
long. So it gains on the solar calendar by roughly one year in every 33.
Subtract a fixed number and your error keeps growing. The tool shows you this
rather than asserting it:

```
Why a fixed offset will not do for a lunar era
--------------------------------------------------------------------------
  Hijri 100   -> 718 CE    a fixed +622 would give 722 CE (out by 4)
  Hijri 500   -> 1106 CE    a fixed +622 would give 1122 CE (out by 16)
  Hijri 900   -> 1494 CE    a fixed +622 would give 1522 CE (out by 28)
  Hijri 1300  -> 1882 CE    a fixed +622 would give 1922 CE (out by 40)
```

Forty years of error, arising from something that looks like simple
arithmetic.

Put together, the tool's output states its own uncertainty out loud:

```
Saka 1150          1228-1229 CE (2 year span)
                   - the standard era of most of peninsular India
                   - expired (gata) year, as stated
                   - no month given, so the era year straddles two Gregorian years
```

And when the inscription does *not* say whether its year is expired or current,
the range grows wider. The tool does not quietly pick whichever convention is
commoner:

```
Saka 1150          1227-1229 CE (3 year span)
                   - the standard era of most of peninsular India
                   - the inscription does not say whether the year is expired
                     or current, so the range is widened by one year
                   - no month given, so the era year straddles two Gregorian years
```

### 4. The era that cannot be converted

The **Laukika** era, also called **Saptarṣi**, was used in Kashmir. It counts
in a cycle of a hundred years, and normally records only the last two digits. So
"Laukika 50" could belong to any of several centuries.

```
Laukika 50         UNDATABLE
                   Laukika / Saptarsi: a 100-year cycle, normally recorded as
                   the last two digits only. The century must come from outside
                   the date itself. Laukika 50 could be 50, 150, 250, ...
                   Supply the century from the script, the ruler named, or the
                   archaeology - or record the inscription as undated.
```

The century has to come from somewhere else entirely: the shapes of the
letters, a king named in the text, or the archaeology around the find.

This matters more than how often it comes up, because it is the clearest example
in the book of a tool that **refuses instead of answering**. A function that
handed back a number here would be inventing two digits.

### 5. Regnal years, and an honest circularity

"In the twelfth year of the reign of X" needs to know when X came to the
throne. And when X came to the throne was, in all probability, worked out from
inscriptions in the first place.

That is circular. The circularity is not a reason to refuse: this is how the
field works, and the chronologies are good. It is a reason to make the chain
visible. So `regnal()` demands the source of the accession date, and will not
run without one:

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

A derived date is still useful. It is simply not a second, independent
confirmation of the thing it was derived from. Treating it as one is exactly how
chronologies acquire false precision.

### 6. Era misidentification, which is commoner than it sounds

The same number can belong to several different eras, and inscriptions do not
always name which one they are using. The practical guard is a window of
plausible dates. Anything falling outside that window means the era was probably
misread:

```
Kali 1150          -1952--1951 CE (2 year span)
                   - Kaliyuga; used in horoscope-style dates
                   - expired (gata) year, as stated
                   - no month given, so the era year straddles two Gregorian years
                   - ! -1952 is outside (-400, 2100): the era is probably misidentified
```

A 1150 read as Śaka gives 1228 CE. The same 1150 read as Kali gives 1952 BCE.
The arithmetic is correct in both cases, and only one of them is a date.

### 7. Attestation: what an inscription licenses you to say

With the dates in hand, the question becomes: what does an attestation
actually prove?

It proves a **terminus post quem**. The thing existed **by** that date. That is
the whole of what it proves.

It is genuinely valuable, and it is not a date of origin. `attestation.py` is
built around that one distinction:

```
term         status               existed by   began
practice-A   ATTESTED             1150         None
practice-B   ATTESTED             1314         None
practice-C   NO SECURE READING    -            None
practice-D   NOT ATTESTED         -            None
=============================================================================
The 'began' column has no code path that fills it.
```

Four terms, four different states of evidence. And `began` is `None` in every
one of them. This is the same design as `identification` in
[Step 25](25-materia-medica.md): the field exists so that you can see it is
empty.

### 8. The earliest reading is not the earliest attestation

`practice-A` is the case worth studying, because this is the mistake that is
easiest to make and hardest to notice.

Its earliest reading of *any* kind is an inscription dated 878–880 CE. But the
key word in that inscription is an editor's restoration. It is printed as
`[...]`, which means the stone is damaged there and this is a plausible
reconstruction of what it said.

The earliest reading that is actually *secure* comes 270 years later:

```
  ! the earliest reading of any kind is INS-001 (878-880 CE), but its reading
    is 'conjectural'. The earliest *secure* attestation is 1148-1150 CE,
    270 years later
```

Both numbers are real, and they support different claims. A restoration is a
hypothesis. A claim about first attestation that rests on a restoration rests on
a hypothesis too. If you cite 880 CE, you are citing an editor's conjecture as a
date.

So the tool works out both numbers, uses the secure one for the terminus, and
prints the gap between them in years. That way you cannot miss how much is
riding on the restoration.

### 9. Survival bias, which runs in two directions

The deepest problem in this chapter is not arithmetic at all. It is this: **the
earliest surviving record of anything is a fact about materials and climate
before it is a fact about the thing itself.**

**Bias by material.** Stone survives for thousands of years. Palm leaf lasts
about three hundred years in a humid climate. Nothing written on palm leaf in
early north India has reached us at all. So its silence carries no information
whatsoever:

```
  ! palm-leaf: survives about 300 years in a humid climate - nothing survives
    from early north India at all, so its silence is meaningless
```

**Bias by content**, which is discussed far less and matters just as much.

Most surviving inscriptions are land grants and temple endowments. That is
because those were the things worth the expense of carving into copper and
stone. So epigraphy over-represents royal patronage and the transfer of
property, and under-represents everything that was never a transaction:

```
  ! copper-plate: survives centuries - almost always land grants, so the
    content is pre-selected for property transactions
```

A domestic ritual. A medical preparation. A story told to children. Nobody ever
commissioned a copper plate about any of these.

So their absence from the epigraphic record is close to meaningless. And it is
very easy to write a sentence that treats that absence as significant.

**Bias by excavation.** Where archaeologists have dug is not a random sample of
where things are. So the tool raises a flag when the record is concentrated in
one region, or at one find-spot:

```
  ! every attestation is from Deccan. That is as likely to be a fact about what
    survives and what was excavated there as about where the practice existed
  ! every attestation is from one site (Site-W): a single find-spot is a single
    accident of preservation
```

:::{danger} Epigraphic silence is weak evidence of absence
This is the sentence to keep in front of you. The tool prints it whenever a
term has no attestations at all:

> No inscription in your records attests this term. Epigraphic silence is weak
> evidence of absence: most of what was written has not survived, and most of
> what survived was a land grant.

The uneven balance is the point here. An attestation is **strong** evidence of
presence. A *lack* of attestation is **very weak** evidence of absence. The two
are not opposite sides of one coin.
:::

### 10. Where this leaves the referential question

Honestly, roughly here:

- **Did a practice exist by a given date?** Often answerable, within a range,
  from a secure attestation.
- **Did it exist earlier than that?** Usually unanswerable. Absence of
  attestation is weak evidence, and the materials are against you.
- **Did a described event actually happen?** Not answerable this way. An
  inscription showing that people in 1150 CE *believed* something, or performed
  a rite about it, is evidence about 1150 CE.
- **Does a substance named in a text exist, and do what is claimed?** Not here
  at all. That needs the botany and the clinical evidence of
  [Step 25](25-materia-medica.md), and mostly it is not a textual question in
  the first place.

That is a modest list. It is also more than the rest of the book can offer on
these questions.

And notice where the real gain is. It is not that epigraphy answers the hard
question. It is that epigraphy lets you say precisely which part of the hard
question you have answered, and which part you have not.

---

## Where people usually get stuck

**Converting a date to a single year.** Every function here returns a range,
for four separate reasons, and each one costs at least a year.

**Taking the earliest reading instead of the earliest secure one.** A
restoration is a hypothesis. Check whether your first attestation is printed in
brackets.

**Reading epigraphic silence as absence.** Most of what was written is gone, and
most of what survived was a land grant.

**Forgetting that where a thing was found is not where it was made.** Copper
plates could be carried, and inscribed stones were often reused in later walls.

**Treating a published corpus's date as raw data.** It is an editor's reading.
Record the editor.

**Taking a derived regnal date as independent confirmation.** If the accession
date came from inscriptions, then a regnal date built on it is not a second
witness.

**Letting "attested by" turn into "began in" when you write it up.** This is the
same slide as a plant candidate turning into an identification, and it has the
same defence: a field that is always left empty.

---

## You are ready to move on when

- Every date in your records is a range, and you can say which of the four traps
  each range accounts for.
- Something in your records is marked undatable, and you did not guess at it.
- Every regnal date carries the source of its accession date.
- For one term that matters to you, you can give both the earliest reading and
  the earliest *secure* attestation, and state the gap between them.
- You can say which material and which region your attestations come from, and
  what that means for the things you have not found.
- You have written down one thing that epigraphy cannot tell you about your
  question. And you wrote it down as a limit of the method, not as a limit of
  your own data.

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
