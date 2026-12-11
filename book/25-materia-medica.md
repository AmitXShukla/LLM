---
title: "Step 25 — Lexicons and materia medica"
short_title: "25. Materia medica"
---

# Step 25 — Lexicons and materia medica

**Goal:** gather plant knowledge from dictionaries, nighantus and
identification literature as structured, sourced data — and build the one guard
that stops a name lookup from turning into a medical claim.

---

## Why this step matters

A text says a herb restores the dying. You want to know what the herb was.

That question is the reason many people come to a project like this, and it is
the question most likely to produce confident nonsense. Not because the sources
are poor — the Sanskrit lexical tradition is extraordinarily rich — but because
the chain from *name in a text* to *plant in the world* has four separate joints
and every one of them leaks.

This chapter is about gathering the material at each joint, keeping the joints
visible, and refusing to weld them shut.

:::{warning} This is corpus work, not medicine
Nothing in this chapter or its code is a medical statement, a dosage, a
preparation method, or a basis for using any plant for any purpose. A name
correspondence is not a claim that a plant does anything.

If you are building something that touches patient decisions, the
[medical appendix](24-medical.md) warning applies in full and so does its
conclusion: this qualifies you to build a research prototype and to talk
sensibly with the people who can do the rest.
:::

### Where this sits in the three kinds of question

This is the chapter where the three-way split stops being a methodological
nicety and becomes the whole point:

| Question | Kind | Answerable from text? |
|---|---|---|
| Which texts name this plant, and in what senses? | **Textual** | Yes — and precisely |
| Which synonyms does which nighantu group together? | **Textual** | Yes |
| Which modern taxon does the name denote? | **Referential** | **No.** Needs botany, ethnobotany, specimens |
| Does the preparation do what the text says? | **Referential** | **No.** Needs clinical evidence |

The first two are this chapter's deliverable. The second two are not, and the
code is built so that you cannot get them out of it by accident.

---

## What you do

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

Note what the nighantu does *not* contain: a description you could identify a
plant from. It gives you a name set and a property profile. That is a
pharmacological classification, not a botanical description, and no amount of
careful reading turns one into the other.

### 2. The citations are the half everyone throws away

Look at what `parse_lexicon.py` pulls out of that dictionary entry:

```
  ब्राह्मी brāhmī  [f.]  (< fr. brahman)
      the wife of Brahmā                           ŚBr.
      the Sarasvatī river                          MBh.
      a medicinal plant                            Suśr.

  7 sense(s), 6 with a citation.
```

Three senses, three different attesting texts. The plant sense is attested in
Suśruta; the river sense in the Mahābhārata. Those abbreviations are
**witnesses**, in exactly the sense of [Step 24](24-apparatus.md) — they tell you
which text supports which meaning, which gives each sense an attestation chain
and a rough date.

A sense attested in the Śatapatha Brāhmaṇa and a sense attested only in a
16th-century lexicon are different kinds of fact. Strip the abbreviation — as
almost every digitisation of a dictionary does — and they become
indistinguishable. You are left with a gloss and no way to date it.

This is a one-line bug away at all times, and it bit while writing this
chapter. The parser stripped the trailing full stop from each sense before
looking for citations, and the period is *part of the abbreviation* — so every
citation that ended a sense silently vanished. The output looked perfectly
reasonable:

```python
# Find citations BEFORE stripping the trailing full stop: the period is
# part of the abbreviation, and removing it first silently deletes
# every citation that ends the sense.
```

Six of seven citations were being discarded, and nothing complained. A smoke
test that asserted the *content* rather than the shape is what caught it.

### 3. A plant name is not a name

Here is the structural fact this chapter turns on.

**A Sanskrit plant name is a member of a synonym set.** A nighantu lists ten to
thirty synonyms for one plant. Different nighantus disagree about the membership
of those sets. And — this is the part that bites — **the same synonym appears
under more than one plant.**

`parse_lexicon.py` does not assert that any name is ambiguous. It *derives* the
ambiguity, by indexing which headwords claim which synonyms:

```
Synonym collisions - one name, more than one plant
--------------------------------------------------------------------------
  ब्राह्मी         claimed by ब्राह्मी, मण्डूकपर्णी   [BPN, RVN]
  मण्डूकपर्णी      claimed by ब्राह्मी, मण्डूकपर्णी   [BPN]
```

Read that carefully. One nighantu lists मण्डूकपर्णी as a synonym *of* ब्राह्मी,
and also gives मण्डूकपर्णी its own entry — in which ब्राह्मी appears as a
synonym. The two names are partly interchangeable, inside a single source.

This is not an error in the lexicon. It is how the tradition works. And it means
that a text centuries later using either name cannot be resolved to one plant
**from the name alone** — the information needed to disambiguate was never
written down, because at the time it was obvious.

Essentially every modern identification dispute in this literature traces back
to a collision of this kind. The overlap between ब्राह्मी and मण्डूकपर्णी, and
hence between *Bacopa monnieri* and *Centella asiatica*, is a real and
long-running example.

### 4. Sources disagree, and merging them invents a claim

```
Sources disagreeing about the same headword
--------------------------------------------------------------------------
  ब्राह्मी - only in BPN: मण्डूकपर्णी
  ब्राह्मी - only in RVN: दिव्या
```

Two nighantus, one headword, different synonym sets. The temptation is to union
them into a richer set. Do not: **a merged synonym set is a new claim that no
source actually made**, and once merged you cannot recover which source
supported which member.

This is the same discipline as the layer rule in [Step 23](23-agents.md) and the
sigla rule in [Step 24](24-apparatus.md), appearing for the third time. Keep
sources separate and labelled; let the query do the combining, with the
provenance still attached.

### 5. Name → taxon is a table of *claims*, not a mapping

Now the bridge to the physical world, which is where `plant_names.py` lives.

The naive version of this tool is a dictionary: `ब्राह्मी → "Bacopa monnieri"`.
That shape is the problem, because it has nowhere to put the three things that
matter — who says so, when, and on what basis.

So every row is a **claim**, and claims are weighted by what the method can
actually see:

```python
SOURCE_WEIGHT = {
    "specimen-voucher":  4,   # a named herbarium sheet: the only hard link
    "ethnobotanical":    3,   # a living tradition, recorded in place
    "pharmacopoeial":    2,   # official, but often standardising a guess
    "lexicographic":     1,   # a dictionary quoting a dictionary
    "colonial-survey":   1,   # early, wide, and frequently wrong
}
```

That is not a ranking of scholarly quality. It is a statement about evidence. A
herbarium voucher ties a name to a physical specimen somebody can go and look
at. A pharmacopoeia often standardises an earlier guess for regulatory
convenience — useful, and not the same thing. A dictionary citing a dictionary
adds no evidence at all, however many times it is repeated.

Botanical names have their own history too, so the resolver folds synonymy:
*Herpestis monniera* and *Bacopa monnieri* are one plant under two names, and a
claim table built up over a century will contain both.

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

Each verdict says something different, and the distinctions are the deliverable:

- **AMBIGUOUS** — several taxa, each genuinely supported. ब्राह्मी has a
  specimen voucher for one taxon and 2015 fieldwork for another. More evidence
  has not narrowed it; it has sharpened the disagreement.
- **CONTESTED** — a source explicitly *rejects* another's identification. That
  is a stronger and more useful signal than silence, and it needs its own
  verdict so it does not get averaged away.
- **SINGLE CANDIDATE** — one taxon proposed, nothing contradicting it yet. Note
  the word: candidate.
- **UNIDENTIFIED** — claims exist, but every one is marked a proposal and none
  agree. सञ्जीवनी sits here, which is the honest state of that question.
- **NO DATA** — nobody in *your sources* has made a claim. The tool says so
  explicitly, because the alternative reading is badly wrong:

```
  No source in your table makes a claim about this name. That is a gap in
  your sources, not evidence that the name has no referent.
```

### 7. The field that is always null

```
  identification: None  <- always null, by design
```

`plant_names.py` has no flag to make it decide. There is no `--best-guess`, no
`--confidence-threshold` that collapses a candidate set into an answer. The
output carries `identification: null` for every name, including the ones with a
specimen voucher.

This is the most important design decision in the chapter, and it is worth
saying why rather than just asserting it.

The danger is not that someone reads a candidate set and misunderstands it. The
danger is the four-step slide that feels like research the whole way down:

1. A table says ब्राह्मी = *Bacopa monnieri*.
2. A Latin binomial feels like a fact, because Latin.
3. You search for pharmacology on *Bacopa monnieri* and find plenty.
4. You write a sentence in which a classical text recommended a plant whose
   effects are now documented.

Step 4 is false, and nothing in steps 1–3 was obviously wrong. The binomial was
a claim. The plant was one of two. And the text's claim about what the plant
*does* was never tested at any point in the chain.

A tool that emitted a single best identification would make that slide
frictionless. One that emits a candidate set with sources attached makes you
look at the evidence to get past it — which is the whole of what "auditable"
buys you.

### 8. What to gather, concretely

The acquisition list for this track, in rough order of value:

1. **Dictionaries with citations intact.** The Cologne Digital Sanskrit
   Dictionaries are the standard digital source and keep the citation
   abbreviations. Get the structured form, not a scraped gloss.
2. **Nighantus, each kept separate.** One file per source, with its date. The
   disagreements between them are data.
3. **Name-to-taxon claims, as claims.** Pharmacopoeial monographs, ethnobotanical
   surveys and floras — each row with source, year and method.
4. **Taxonomic name authorities.** For resolving botanical synonymy and
   checking that a binomial is current at all.
5. **Specimen records.** Herbarium vouchers are the only hard link between a
   name in use and a physical plant, and they are the rarest thing on this list.
6. **Ethnobotanical fieldwork** — a living tradition, recorded with its place.
   Also the material with the heaviest obligations attached, which is the next
   section.

### 9. Rights, consent, and traditional knowledge

Three things, and they are not the same thing.

**The old texts are out of copyright.** A nighantu from the 16th century is
free; a 1998 critical edition of it is not. Same rule as
[Step 24](24-apparatus.md) §10.

**Modern reference works are firmly in copyright.** Pharmacopoeias, floras and
monograph collections are commercial scholarly publications. A *table of claims*
extracted from one — "source X, year Y, says name N denotes taxon T" — is facts
about what a source says, which is far easier to defend than reproducing its
text. Build the claim table; do not mirror the book.

**Ethnobotanical knowledge is a third category with its own obligations**, and
copyright is the wrong frame for it entirely. Knowledge recorded from a
community is often held collectively, and the questions are consent, benefit
and attribution rather than term of protection. The Nagoya Protocol and India's
Biological Diversity Act both bear on gathering and using it, and India's
Traditional Knowledge Digital Library exists in part to stop such knowledge
being patented elsewhere.

In ledger terms this is the `consent-recorded` basis added for
[Step 22](22-video.md) §9, and it is also where `not-collected` earns its keep:

:::{important} A recorded refusal is part of the corpus
Some knowledge is held by a family or a lineage and is not yours to publish
because you were told it. A ledger row with `rights_basis: "not-collected"`,
naming what you did not gather and why, is a complete and valuable record. A
corpus that writes down its own refusals is more trustworthy than one that
pretends there was nothing there.
:::

---

## Where people usually get stuck

**Throwing away citations.** They are what makes a sense datable. Strip them and
every gloss looks equally old.

**Merging synonym sets across nighantus.** The disagreements are the data. A
merged set is a claim nobody made.

**Reading a Latin binomial as a fact.** Every correspondence is a claim with a
date and a method, and botanical names themselves change.

**Weighting sources by authority rather than method.** A colonial survey is not
better evidence than recent fieldwork for what a name means in use.

**Letting `SINGLE CANDIDATE` read as "solved".** It means one taxon has been
proposed and nothing has contradicted it yet.

**Treating `NO DATA` as "no referent".** It is a gap in your sources.

**The four-step slide in §7.** It is the failure mode of this entire track, it
feels like research at every step, and the only reliable defence is a tool that
will not hand you a single answer.

**Collecting ethnobotanical material without consent.** Copyright is the wrong
frame; consent, benefit and attribution are the right ones.

---

## You are ready to move on when

- Every lexicon record carries its source, and every sense its citations.
- Each nighantu is stored separately, and you can show where two of them
  disagree about one headword.
- You can name a synonym collision in your own data and say which modern
  identification dispute it produces.
- Every name-to-taxon row is a claim with a source, a year and a method.
- Your resolver has no flag that produces a single identification, and you can
  explain to someone else why not.
- You can state, for one name that matters to you, exactly which of the four
  questions in the table above you have answered and which you have not.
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
