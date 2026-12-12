---
title: "Step 25 — Lexicons and materia medica"
short_title: "25. Materia medica"
---

# Step 25 — Lexicons and materia medica

**Goal:** gather plant knowledge from dictionaries, nighantus and
identification literature as structured, sourced data — and build the one guard
that stops a name lookup from turning into a medical claim.

:::{note} Two ways to read this chapter
**Part 1 — The idea.** What we are making, and why. No code, no mathematics.
This is the chapter most people come to this subject for, and the one where
careful work and confident nonsense look most alike from the outside. Part 1 is
complete on its own.

**Part 2 — The build.** The same work in detail, with code to run.

[Step 20's Part 1](20-speech.md) explains the ideas that run through the whole
of Part 6. This Part 1 is about plants and names.
:::

---

## Why this step matters

### Part 1 — The idea

#### The question everybody asks

A text says a herb brings back the dying. You want to know what the herb was.

That question is why a great many people come to a project like this. It is also
the question most likely to produce confident nonsense.

Not because the sources are poor. The Sanskrit lexical tradition is
extraordinarily rich, far richer than most people realise. The problem is the
chain from *a name in a text* to *a plant growing in the world*. That chain has
four separate joints, and every single one of them leaks.

This chapter gathers the material at each joint, keeps the joints visible, and
refuses to weld them shut.

:::{warning} ⚠️ This is corpus work, and it is not medicine
Nothing in this chapter, and nothing in its code, is a medical statement. It is
not a dosage, not a method of preparation, and not a reason to use any plant for
any purpose whatever.

Matching up two names is not a claim that a plant does anything at all.

If you are building something that touches decisions about a patient, the
warning in the [medical appendix](24-medical.md) applies in full, and so does
its conclusion: this work qualifies you to build a research prototype, and to
talk sensibly with the people who can do the rest.
:::

#### Which questions can be answered, and which cannot

This is the chapter where Step 20's three boxes stop being a tidy idea and
become the entire point. Four questions that sound similar, and are not:

| Question | Kind | Answerable from text? |
|---|---|---|
| Which texts name this plant, and in what senses? | **Textual** | Yes, and precisely |
| Which synonyms does which nighantu group together? | **Textual** | Yes |
| Which plant, as botanists name plants, does this word mean? | **Referential** | **No.** Needs botany, fieldwork, specimens |
| Does the preparation do what the text says it does? | **Referential** | **No.** Needs clinical evidence |

The first two are what this chapter produces. The last two are not, and the code
is deliberately built so that you cannot get them out of it by accident.

#### A plant name is not a name

Here is the structural fact that everything in this chapter turns on, and it
surprises most people.

**A Sanskrit plant name is not a label for one plant. It is a member of a set of
names.**

A nighantu — one of the classical Ayurvedic lexicons — will list ten to thirty
synonyms for a single plant. Different nighantus disagree about which names
belong in which set. And here is the part that really bites: **the same name
appears in the sets of more than one plant.**

Take a real and long-running example. One nighantu lists मण्डूकपर्णी as a
synonym *of* ब्राह्मी. The same nighantu also gives मण्डूकपर्णी its own entry,
and in that entry ब्राह्मी appears as a synonym.

So the two names are partly interchangeable, inside a single source.

That is not a mistake in the lexicon. That is how the tradition works. The names
describe a plant by what it does and where it grows, not by a single fixed
identity.

Now think about the consequence. A text written centuries later uses one of
those names. Which plant did the author mean? **You cannot tell from the name.**
The information needed to settle it was never written down, because at the time
nobody needed to write it down. It was obvious to everyone involved.

Nearly every modern dispute about identifying these plants comes back to a
collision of exactly this kind. The overlap between ब्राह्मी and मण्डूकपर्णी,
and so between the plants botanists call *Bacopa monnieri* and *Centella
asiatica*, is a live example that scholars still argue about.

#### The abbreviations that everybody deletes

Open a Sanskrit dictionary entry and you see something like this:

> ब्राह्मी — the wife of Brahmā, **ŚBr.** ; the Sarasvatī river, **MBh.** ; a
> medicinal plant, **Suśr.**

Three meanings, each followed by a short abbreviation. Those abbreviations name
the text in which that meaning is attested: the Śatapatha Brāhmaṇa, the
Mahābhārata, Suśruta.

They are the most valuable thing on the page, and almost every project that
digitises a dictionary throws them away.

Here is why they matter. A meaning attested in the Śatapatha Brāhmaṇa and a
meaning attested only in a 16th-century lexicon are completely different kinds
of fact. One is ancient. One may be somebody's late guess. With the
abbreviations, you can tell them apart and roughly date each meaning. Without
them, every meaning looks equally old, and you have no way to recover the
difference.

They are, in effect, the witnesses of [Step 24](24-apparatus.md) appearing again
in a different kind of book.

#### Why we refuse to merge sources

Two nighantus give different synonym sets for the same plant. The natural
instinct is to combine them, and so build one richer, more complete set.

Do not do it. **A merged set is a new claim that no source ever made.** And once
you have merged them, you can no longer recover which source supported which
name.

This is the same discipline as the layer rule in Step 23 and the sigla rule in
Step 24, arriving now for the third time. Keep the sources separate and
labelled. Let the question do the combining, with the provenance still attached.

#### Why a Latin name is not a fact

Now the bridge to the physical world, and the heart of this chapter.

The obvious way to record plant identifications is a simple list: this Sanskrit
name means that Latin name. ब्राह्मी means *Bacopa monnieri*.

That shape is the problem. It has nowhere to put the three things that actually
matter: **who says so, when they said it, and on what basis.**

So in this chapter every such pairing is stored as a **claim**, and claims are
weighted by what the method behind them could really see. From strongest to
weakest:

- **A specimen in a herbarium.** Somebody collected a physical plant, pressed
  it, labelled it with the local name, and put it in a collection where you can
  go and look at it. This is the only hard link between a name and a plant that
  exists.
- **Fieldwork in a living tradition.** Somebody went to a place, asked the
  people who use the plant, and recorded where and when.
- **An official pharmacopoeia.** Authoritative, and often standardising an
  earlier guess for regulatory convenience. Useful; not the same thing as
  evidence.
- **A dictionary.** Which is frequently quoting another dictionary, and so adds
  no evidence at all, however many times it is repeated.
- **A colonial survey.** Early, wide-ranging, and often wrong.

Notice that this is not a ranking of scholarly respectability. It is a statement
about what each kind of source could possibly have known.

#### Six honest answers, and not one of them is an identification

When you ask the tool in Part 2 about a name, it will not tell you what the
plant is. It will tell you what state the evidence is in. There are six
possible answers, and the differences between them are the real output of this
chapter:

- **AMBIGUOUS.** Several plants, each genuinely supported by evidence. More
  evidence has not narrowed the question; it has sharpened the disagreement.
- **CONTESTED.** One source explicitly rejects another's identification. That is
  a stronger and more useful signal than silence, so it gets its own answer
  rather than being averaged away.
- **SINGLE CANDIDATE.** One plant proposed, and nothing contradicting it yet.
  Note the word *candidate*.
- **UNIDENTIFIED.** Claims exist, every one is marked as a proposal, and none
  agree. **Sanjivani sits here**, and that is the honest state of that question
  today.
- **NO DATA.** Nobody in *your* sources has made a claim at all.

That last one needs a sentence of its own, because the wrong reading of it is
badly wrong. "No data" means a gap in the sources you happen to have gathered.
It is **not** evidence that the name refers to nothing.

#### The four-step slide

This is the most important thing in the chapter. It is the way this entire line
of work goes wrong, and what makes it dangerous is that it feels like careful
research at every single step.

1. A table says ब्राह्मी = *Bacopa monnieri*.
2. A Latin name feels like a fact. It is in Latin, it has two parts, it looks
   scientific.
3. You search for research on *Bacopa monnieri*, and you find plenty of it.
4. You write a sentence in which a classical text recommended a plant whose
   effects are now scientifically documented.

**Step 4 is false.** And nothing in steps 1 to 3 was obviously wrong.

Look at what actually happened. The Latin name in step 1 was a *claim*, made by
somebody, at some date, by some method. The plant was one of two possibilities,
not one. And the text's claim about what the plant *does* was never tested at
any point in that chain. Not once.

A tool that gave you a single best identification would make that slide
completely smooth. A tool that gives you a set of candidates with their sources
attached forces you to look at the evidence before you can go further.

Which is exactly what being auditable is for. It is not a restriction on the
work. It is what makes the work worth anything.

So the central design decision of this chapter is this: **the field that holds
the identification is always empty.** There is no setting to fill it in. Not for
any name, not even for the ones that have a physical specimen behind them.

#### Asking before taking, for living knowledge

Three different things here, and they are genuinely different.

**The old texts are free.** A nighantu from the 16th century is out of copyright
everywhere. A 1998 critical edition of that nighantu is not.

**Modern reference works are firmly in copyright.** Pharmacopoeias, floras and
monographs are commercial scholarly publications. But a *table of claims* drawn
from one — "source X, in year Y, says this name means this plant" — is a set of
facts about what a source says. That stands on far firmer ground than copying
the book itself. Build the table of claims. Do not mirror the book.

**Knowledge held by a living community is a third category, and copyright is
the wrong idea for it altogether.** Knowledge recorded from a community is often
held collectively rather than by any individual. The right questions are not
about terms of protection. They are consent, benefit, and attribution. The
Nagoya Protocol and India's Biological Diversity Act both bear on gathering and
using such knowledge, and India's Traditional Knowledge Digital Library exists
partly to stop it being patented elsewhere.

:::{important} A recorded refusal is part of the corpus
Some knowledge is held by a family or a lineage, and it is not yours to publish
simply because somebody told it to you.

A ledger row saying you did not gather something, and why, is a complete and
valuable record. A corpus that writes down its own refusals is worth more than
one that pretends there was nothing there.
:::

#### Words you will meet

| Word | What it means here |
|---|---|
| **Materia medica** | The body of knowledge about which substances are used as medicine. |
| **Nighantu** | A classical Ayurvedic lexicon: a plant name, its synonyms, and its properties. |
| **Synonym set** | The group of names a nighantu treats as naming one plant. |
| **Taxon** | A plant as botanists classify it. |
| **Binomial** | A two-part scientific plant name, such as *Bacopa monnieri*. |
| **Herbarium voucher** | A real preserved plant specimen in a collection, with its label. |
| **Ethnobotany** | The study of how a living community actually uses plants. |
| **Attestation** | The record of which text a meaning appears in, and so roughly when. |
| **Claim** | A statement that somebody made, with their name, date and method attached. |

#### If you stop reading here

Take away two things.

The first is hopeful. The Sanskrit lexical tradition contains an enormous
amount of precise, dateable, structured knowledge about plants, and most of it
has never been gathered properly into a form anyone can question. That work is
genuinely valuable and it is genuinely available to be done.

The second is the discipline that makes the first one worth anything. We can
establish, exactly, which texts use a name and what the lexicons say about it.
We cannot establish from any text which plant grows in the world today, and we
certainly cannot establish what it does to a human body. Those need botanists,
and fieldwork, and clinical evidence.

Saying so plainly is not a weakness in the project. It is the only thing that
makes anybody able to trust the parts we *can* answer.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python. If a section stops making sense, the idea behind it is in
Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 Two kinds of work | A dictionary and a nighantu have different shapes |
| §2 Citations | *The abbreviations that everybody deletes* |
| §3 Collisions | *A plant name is not a name* |
| §4 Disagreement | *Why we refuse to merge sources* |
| §5 Claims | *Why a Latin name is not a fact* — weighted by method |
| §6 Verdicts | *Six honest answers* |
| §7 The null field | *The four-step slide* |
| §9 Rights | *Asking before taking, for living knowledge* |

:::{tip} 🧑‍💻 The code for this step
[`code/step-25-materia-medica/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-25-materia-medica)
— two tools. Every `--smoke` run uses **only the Python standard library**: no
numpy, no network, no GPU. **Every output shown in this chapter is the real
output of these runs**, not an illustration.

```bash
cd code/step-25-materia-medica
python3 parse_lexicon.py --smoke
python3 plant_names.py   --smoke
```

All data in both runs is **illustrative** — written in the shape of real
reference works, quoting no edition. The patterns it demonstrates are real; the
entries are not quotations.
:::

### 1. Two kinds of reference work, two shapes

A **dictionary** entry is a headword with senses, each sense carrying citations:

```
ब्राह्मी brāhmī f. (fr. brahman) the wife of Brahmā, ŚBr. ;
the Sarasvatī river, MBh. ; a medicinal plant, Suśr.
```

A **nighantu** entry — the Ayurvedic lexical tradition — has a different shape:
a headword, a list of synonyms, and declared properties:

```
ब्राह्मी - सोमवल्ली, सरस्वती, मण्डूकपर्णी | रस: तिक्त, कषाय | वीर्य: शीत
```

Notice what the nighantu does *not* contain: any description from which you
could identify a plant in a field. It gives you a set of names and a profile of
properties. That is a classification by what the plant does, not a description
of what it looks like. No amount of careful reading will turn one into the
other.

### 2. The citations are the half everyone throws away

Look at what `parse_lexicon.py` pulls out of that dictionary entry:

```
  ब्राह्मी brāhmī  [f.]  (< fr. brahman)
      the wife of Brahmā                           ŚBr.
      the Sarasvatī river                          MBh.
      a medicinal plant                            Suśr.

  7 sense(s), 6 with a citation.
```

Three meanings, each attested in a different text. The plant meaning is
attested in Suśruta, the river meaning in the Mahābhārata.

Those abbreviations are **witnesses**, in exactly the sense of
[Step 24](24-apparatus.md). They tell you which text supports which meaning,
which gives every meaning a chain of attestation and a rough date.

A meaning attested in the Śatapatha Brāhmaṇa and a meaning attested only in a
16th-century lexicon are different kinds of fact. Remove the abbreviation, as
almost every digitisation of a dictionary does, and the two become
indistinguishable. You are left with a gloss and no way at all to date it.

This is always one small bug away, and the bug bit while this chapter was being
written. The parser removed the full stop at the end of each sense before it
looked for citations. But the full stop is *part of the abbreviation*. So every
citation that came at the end of a sense disappeared without a word. The output
looked perfectly reasonable:

```python
# Find citations BEFORE stripping the trailing full stop: the period is
# part of the abbreviation, and removing it first silently deletes
# every citation that ends the sense.
```

Six citations out of seven were being thrown away, and nothing complained at
all. What caught it was a smoke test that checked the *content* of the output,
rather than only its shape.

### 3. A plant name is not a name

Here is the structural fact that this whole chapter turns on.

**A Sanskrit plant name is a member of a set of names.** A nighantu lists ten to
thirty synonyms for one plant. Different nighantus disagree about which names
belong in which set. And here is the part that really matters: **the same name
appears under more than one plant.**

`parse_lexicon.py` never simply declares a name ambiguous. It *works the
ambiguity out*, by indexing which headwords claim which synonyms:

```
Synonym collisions - one name, more than one plant
--------------------------------------------------------------------------
  ब्राह्मी         claimed by ब्राह्मी, मण्डूकपर्णी   [BPN, RVN]
  मण्डूकपर्णी      claimed by ब्राह्मी, मण्डूकपर्णी   [BPN]
```

Read that carefully. One nighantu lists मण्डूकपर्णी as a synonym *of*
ब्राह्मी. The same nighantu also gives मण्डूकपर्णी an entry of its own, and in
that entry ब्राह्मी appears as a synonym. So the two names are partly
interchangeable, within a single source.

This is not an error in the lexicon. It is how the tradition works.

And it has a hard consequence. When a text written centuries later uses either
name, you cannot settle which plant it means **from the name alone**. The
information needed to decide was never written down, because at the time it was
obvious to everybody.

Almost every modern dispute about identifying these plants goes back to a
collision of this kind. The overlap between ब्राह्मी and मण्डूकपर्णी, and
therefore between *Bacopa monnieri* and *Centella asiatica*, is a real example
that is still argued about.

### 4. Sources disagree, and merging them invents a claim

```
Sources disagreeing about the same headword
--------------------------------------------------------------------------
  ब्राह्मी - only in BPN: मण्डूकपर्णी
  ब्राह्मी - only in RVN: दिव्या
```

Two nighantus, one headword, and different sets of synonyms. The temptation is
to combine them into one richer set.

Do not. **A combined set is a new claim that no source ever made.** And once you
have combined them, you cannot recover which source supported which name.

This is the same discipline as the layer rule in [Step 23](23-agents.md) and the
sigla rule in [Step 24](24-apparatus.md), arriving now for the third time. Keep
the sources separate and labelled. Let the question do the combining, with the
provenance still attached.

### 5. Name → taxon is a table of *claims*, not a mapping

Now the bridge to the physical world. This is where `plant_names.py` lives.

The obvious version of this tool is a simple lookup table:
`ब्राह्मी → "Bacopa monnieri"`. That shape is itself the problem. It has nowhere
to put the three things that matter: who says so, when they said it, and on what
basis.

So every row is a **claim**, and claims are weighted by what the method behind
them could actually see:

```python
SOURCE_WEIGHT = {
    "specimen-voucher":  4,   # a named herbarium sheet: the only hard link
    "ethnobotanical":    3,   # a living tradition, recorded in place
    "pharmacopoeial":    2,   # official, but often standardising a guess
    "lexicographic":     1,   # a dictionary quoting a dictionary
    "colonial-survey":   1,   # early, wide, and frequently wrong
}
```

That is not a ranking of scholarly quality. It is a statement about evidence.

A herbarium voucher ties a name to a physical specimen that somebody can go and
look at. A pharmacopoeia often standardises an earlier guess, for regulatory
convenience: useful, and not the same thing. A dictionary citing another
dictionary adds no evidence at all, however many times the claim is repeated.

Botanical names have their own history too, so the resolver joins up names that
refer to one plant. *Herpestis monniera* and *Bacopa monnieri* are a single
plant under two names, and a claim table built up over a century will contain
both.

### 6. Six names, six states of evidence

```
name           verdict            candidates
ब्राह्मी       AMBIGUOUS          2
मण्डूकपर्णी    CONTESTED          2
वचा            SINGLE CANDIDATE   1
अश्वगन्धा      SINGLE CANDIDATE   1
सञ्जीवनी       UNIDENTIFIED       2
कुटकी          NO DATA            0
```

Each verdict says something different, and these distinctions are what this
chapter produces:

- **AMBIGUOUS.** Several plants, each genuinely supported. ब्राह्मी has a
  specimen voucher for one plant and fieldwork from 2015 for another. More
  evidence has not narrowed the question. It has sharpened the disagreement.
- **CONTESTED.** One source explicitly *rejects* another's identification. That
  is a stronger and more useful signal than silence, so it needs a verdict of
  its own and must not be averaged away.
- **SINGLE CANDIDATE.** One plant proposed, and nothing contradicting it yet.
  Note the word: candidate.
- **UNIDENTIFIED.** Claims exist, every one is marked as a proposal, and none of
  them agree. सञ्जीवनी sits here, and that is the honest state of that question.
- **NO DATA.** Nobody in *your sources* has made a claim at all. The tool says
  this out loud, because the other way of reading it is badly wrong:

```
  No source in your table makes a claim about this name. That is a gap in
  your sources, not evidence that the name has no referent.
```

### 7. The field that is always null

```
  identification: None  <- always null, by design
```

`plant_names.py` has no setting that makes it decide. There is no
`--best-guess`. There is no `--confidence-threshold` that collapses a set of
candidates into a single answer. Every name comes back with
`identification: null`, including the names that have a physical specimen behind
them.

This is the most important design decision in the chapter, so it is worth
explaining rather than simply stating.

The danger is not that somebody reads a set of candidates and misunderstands it.
The danger is a slide of four steps that feels like research the whole way
down:

1. A table says ब्राह्मी = *Bacopa monnieri*.
2. A Latin binomial feels like a fact, because Latin.
3. You search for pharmacology on *Bacopa monnieri* and find plenty.
4. You write a sentence in which a classical text recommended a plant whose
   effects are now documented.

Step 4 is false. And nothing in steps 1 to 3 was obviously wrong.

Look at what really happened. The Latin name was a claim, made by somebody, at
some date, by some method. The plant was one of two possibilities. And the
text's claim about what the plant *does* was never tested at any point in the
chain.

A tool that gave you one best identification would make that slide completely
smooth. A tool that gives you a set of candidates with their sources attached
forces you to look at the evidence before you can go past it. That is the whole
of what being auditable buys you.

### 8. What to gather, concretely

Here is the list of what to gather for this track, in rough order of value:

1. **Dictionaries with their citations intact.** The Cologne Digital Sanskrit
   Dictionaries are the standard digital source, and they keep the citation
   abbreviations. Get the structured form, not a gloss scraped off a web page.
2. **Nighantus, each one kept separate.** One file per source, with its date.
   The disagreements between them are data.
3. **Name-to-plant claims, stored as claims.** Pharmacopoeial monographs,
   ethnobotanical surveys and floras, with every row carrying its source, its
   year and its method.
4. **Botanical name authorities.** These resolve one plant's several Latin
   names, and tell you whether a Latin name is still in use at all.
5. **Specimen records.** Herbarium vouchers are the only hard link between a
   name in use and a physical plant. They are also the rarest thing on this
   list.
6. **Ethnobotanical fieldwork**, which is a living tradition recorded together
   with its place. This is also the material that carries the heaviest
   obligations, which is the subject of the next section.

### 9. Rights, consent, and traditional knowledge

Three things here, and they are genuinely different from each other.

**The old texts are out of copyright.** A nighantu from the 16th century is
free. A 1998 critical edition of that same nighantu is not. This is the same
rule as [Step 24](24-apparatus.md) §10.

**Modern reference works are firmly in copyright.** Pharmacopoeias, floras and
collections of monographs are commercial scholarly publications. But a *table of
claims* taken from one of them — "source X, in year Y, says name N means plant
T" — is a set of facts about what a source says. That is far easier to defend
than reproducing the book's own text. Build the claim table. Do not mirror the
book.

**Knowledge held by a living community is a third category, with obligations of
its own**, and copyright is the wrong idea for it altogether. Knowledge recorded
from a community is often held collectively rather than by one person. The right
questions are consent, benefit and attribution, not how long a protection
lasts. The Nagoya Protocol and India's Biological Diversity Act both bear on
gathering and using such knowledge. India's Traditional Knowledge Digital
Library exists partly to stop it being patented in other countries.

In ledger terms this is the `consent-recorded` basis added for
[Step 22](22-video.md) §9, and it is also where `not-collected` earns its keep:

:::{important} A recorded refusal is part of the corpus
Some knowledge is held by a family or a lineage, and it is not yours to publish
simply because somebody told it to you.

A ledger row with `rights_basis: "not-collected"`, naming what you did not
gather and why, is a complete and valuable record. A corpus that writes down its
own refusals is worth more than one that pretends there was nothing there.
:::

---

## Where people usually get stuck

**Throwing away the citations.** They are what makes a meaning dateable.
Remove them and every gloss looks equally old.

**Combining synonym sets from different nighantus.** The disagreements are the
data. A combined set is a claim that nobody made.

**Reading a Latin name as a fact.** Every such pairing is a claim with a date
and a method behind it. And botanical names themselves change over time.

**Weighting sources by how authoritative they sound, rather than by method.** A
colonial survey is not better evidence than recent fieldwork for what a name
means in actual use.

**Reading `SINGLE CANDIDATE` as "solved".** It means one plant has been
proposed, and nothing has contradicted it yet.

**Reading `NO DATA` as "this name means nothing".** It is a gap in your
sources.

**The four-step slide in §7.** This is how the whole of this track goes wrong.
It feels like research at every step, and the only reliable defence is a tool
that refuses to hand you a single answer.

**Collecting ethnobotanical material without consent.** Copyright is the wrong
idea here. Consent, benefit and attribution are the right ones.

---

## You are ready to move on when

- Every lexicon record carries its source, and every meaning carries its
  citations.
- Each nighantu is stored separately, and you can show a place where two of them
  disagree about one headword.
- You can name a collision in your own data, and say which modern identification
  dispute it produces.
- Every name-to-plant row is a claim, with a source, a year and a method.
- Your resolver has no setting that produces a single identification, and you
  can explain to somebody else why not.
- For one name that matters to you, you can say exactly which of the four
  questions in the table above you have answered, and which you have not.
- Something in your ledger is marked `not-collected`, with a reason.

---

:::{seealso} Related
- [Step 15](15-panini-neurosymbolic.md) — rules and lexica as checkable tools
- [Step 20](20-speech.md) — the shared rights ledger
- [Step 22](22-video.md) — `consent-recorded` and `not-collected`
- [Step 24](24-apparatus.md) — citations as witnesses, and the same
  keep-sources-separate discipline
- [Step 26](26-epigraphy.md) — the other half of the referential question
- [Medical appendix](24-medical.md) — what a clinical claim actually requires
- [Glossary](appendix/glossary.md) — nighantu, materia medica, synonym set,
  taxon, herbarium voucher, ethnobotany, binomial
:::
