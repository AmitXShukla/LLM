---
title: "Step 24 — Variant readings and the critical apparatus"
short_title: "24. Variants"
---

# Step 24 — Variant readings and the critical apparatus

**Goal:** recover variant readings as structured data, so that "how did this
claim change as the text was transmitted?" stops being an essay question and
becomes something you can query.

---

## Why this step matters

Here is the question this whole part of the book exists to make answerable:
*does the account of Hanuman crossing the ocean say the same thing in every
manuscript?* Or, in the general form: **how does a claim change as a text is
copied?**

Everything in Steps 20 to 23 gives you *text*. None of it gives you
*differences*. And the differences are the evidence. A corpus of ten editions of
the Ramayana, each scraped as a flat file, lets you compare ten editors'
conclusions. It does not let you see what the manuscripts behind them said —
which is the only thing that bears on how the claim grew.

That record exists, and it is extraordinary. It is called the **critical
apparatus**, and it is sitting in 6-point type at the foot of every page of
every critical edition, where generations of editors spent their careers putting
it. A critical edition has two halves:

- The large type at the top: one editor's reconstructed text.
- The dense band at the bottom: **what the manuscripts actually read.**

Almost every digitisation project captures the first half and throws the second
away. For the questions in this book that is exactly backwards. The reconstructed
text is one scholar's considered opinion. The apparatus is data.

### One line, eight facts

```
1.1c समवेता ] समुपेता B1 B2 Dn ; समवेताः K ; om. S
```

Read it as: at verse 1.1, line c, where this edition prints समवेता, the
manuscripts B1, B2 and Dn read समुपेता instead; K reads समवेताः; and S does not
have the word at all.

Four readings. Eight witness-level facts. One line.

Multiply by the forty thousand entries in a full critical edition and you have
the transmission history of a text in machine-readable form — if you can parse
it. That "if" is this chapter.

:::{note} Where this sits in the three kinds of question
This chapter is squarely **textual**: which witness says what, and how a reading
varies. Those questions are answerable from this data, and answerable precisely.

It also feeds the **stylometric** questions, because "is this single-authored"
needs to know which passages are secondary before it counts anything.

It says nothing whatever about the **referential** question — whether any of it
happened. Keeping those apart is the discipline this chapter is built to
support, and §9 is about the specific way this data invites you to break it.
:::

---

## What you do

:::{tip} 🧑‍💻 The code for this step
[`code/step-24-apparatus/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-24-apparatus)
— two tools. Every `--smoke` run uses **only the Python standard library**: no
numpy, no network, no GPU. **Every output shown in this chapter is the real
output of these runs**, not an illustration.

```bash
cd code/step-24-apparatus
python3 parse_apparatus.py --smoke
python3 collate.py --smoke
```

The apparatus and sigla in both runs are **invented** — shaped like the real
thing, belonging to no edition. Nothing about any actual text follows from them.
:::

### 1. Check for TEI before you write a parser

Do this first, because it can save you months. The Text Encoding Initiative has
a critical-apparatus module, and an edition encoded in it needs no parsing at
all:

```xml
<app loc="1.1c">
  <lem>समवेता</lem>
  <rdg wit="#B1 #B2 #Dn">समुपेता</rdg>
  <rdg wit="#K">समवेताः</rdg>
  <rdg wit="#S" type="omission"/>
</app>
```

`<app>` is one apparatus entry, `<lem>` the lemma, each `<rdg>` a reading, and
`@wit` points into a declared witness list. It is the same structure this
chapter builds by hand, already done, with the sigla table attached.

**SARIT** holds Sanskrit texts marked up this way, and it is the single most
underused resource in this field. Before OCRing a printed apparatus, search for
a TEI edition of the same text. Parse footnotes only when nobody has encoded it.

### 2. Expect OCR to fail here, and plan for it

[Step 21](21-vision.md) will read a printed edition's running text tolerably
well. It will make a mess of the apparatus, and this is not a model-quality
problem you can solve with a better VLM:

- The type is **half the size** of the main text — below the 30 px-per-line
  threshold from Step 21 §3 on most scans, so the pixels for a confident read
  are simply not there.
- The `]` carries the **entire grammar** of the entry and is one thin glyph.
  Lose it and lemma and variants merge into one string.
- **Sigla** are single letters with superscripts, subscripts and diacritics —
  `B¹`, `Ś`, `M₂`. Exactly the characters OCR drops first.
- Entries **wrap** across lines without any marker, so a line break can land
  mid-variant.

Even a *perfect* OCR leaves you with a flat string, which cannot answer "which
witnesses omit this verse". Structure is the deliverable, not characters.

The practical answer is that apparatus is the one part of this book where
**typing it by hand is often the right call**. A few hundred entries around the
passages you care about, transcribed carefully, beat forty thousand entries
OCRed badly. Transcribe the passages your question needs.

### 3. The sigla table is the parser's dictionary

This is the design decision everything else follows from.

There is no way to tell where a reading ends and its witnesses begin without
knowing the witness symbols. `समुपेता B1 B2 Dn` splits after `समुपेता` only
because you know that B1, B2 and Dn are sigla and `समुपेता` is not. So
`parse_apparatus.py` *requires* a sigla table, and peels witnesses off the end
of a reading right to left:

```python
if base in sigla:
    witnesses.append({"siglum": base, ...})
    tokens.pop()
    continue
# A capitalised short token that is not in the table is a suspect
# siglum, not part of a Devanagari reading. Flag it; do not consume it.
```

And when it meets a symbol that looks like a siglum but is not declared, it
stops and complains rather than guessing:

```
5.1      लङ्काम्
           लङ्कापुरीम् Dn Z1              -
           (omission)                     K  <- omission
           ! siglum not in the table: Z1 - your sigla table is incomplete; reading 'लङ्कापुरीम् Dn Z1' has no witness: a variant nobody attests is not a variant
```

Notice the cost: one undeclared siglum ruined the whole entry. `Dn` was not
collected either, because the parser stopped rather than guess where the reading
ended. That is deliberate, and it is the right incentive — an incomplete sigla
table should be loud and expensive, not a slow leak of wrong witnesses into your
matrix.

:::{important} Sigla are edition-specific
`B1` in one edition is not `B1` in another. Merge two editions' apparatus
without namespacing and you have produced confident nonsense. Every record
carries its `edition`, and `collate.py` refuses to run on a file containing more
than one.
:::

### 4. The Latin vocabulary, and the distinctions that carry weight

The apparatus is written in abbreviations, and they are not decoration — each
asserts something different:

| Marker | Means | Why it matters here |
|---|---|---|
| `om.` | the witness omits the lemma | **The most valuable marker in the book.** A passage absent from a family of witnesses is the strongest textual evidence of interpolation that exists |
| `add.` | the witness has extra text | A claim growing, caught in the act |
| `tr.` | words in another order | Usually stylistic, occasionally meaning-changing |
| `illeg.` | present but unreadable | **Not an omission** |
| `lac.` | a physical gap in the manuscript | **Not an omission** |
| `ac` / `pc` | before / after correction | One manuscript, two readings |
| `des.` / `inc.` | the witness breaks off / begins here | Why a witness is absent from a range |

The two "not an omission" rows are the ones to get right. `illeg.` means the
scribe wrote something and time destroyed it. `lac.` means the leaf is damaged.
Treating either as "this witness lacks the passage" manufactures interpolation
evidence out of physical damage — and it will do so systematically, because old
manuscripts are damaged in their outer leaves, which is also where texts tend to
have been extended.

The smoke run checks exactly this:

```
  ok    illegible did not become an omission
```

### 5. Silence is not agreement

Most apparatus are **negative**: they record only deviations. If a witness is
not mentioned at an entry, it agrees with the lemma.

Except when it was never collated there — in which case its silence means
*nothing at all*. And the apparatus does not distinguish the two cases. That
information lives in the edition's front matter, in a sentence like "for books
3–5, only the southern witnesses were collated in full".

So `build_matrix` takes a `collated` set and applies the rule in exactly one
place:

```python
for siglum in witnesses:
    if siglum not in explicit:
        row[siglum] = (entry["lemma"] if siglum in collated
                       else NOT_COLLATED)
```

In the matrix, a blank prints as `.` and is never counted as an agreement:

```
locus    B1           B2           Dn           K            S            M1           M2
1.1c     समुपेता      समुपेता      समुपेता      समवेताः      om.          समवेता       समवेता
2.4a     महासागरम्    महासागरम्    सागरम्       अर्णवम्      सागरम्       सागरम्       सागरम्
3.7      आप्लुत्य     उत्प्लुत्य   उत्प्लुत्य   उत्पत्य      om.          om.          om.
3.8      व्योम्नि+गगन व्योम्नि+गगन व्योम्नि+गगन व्योम्नि     व्योम्नि     व्योम्नि     व्योम्नि
4.2      हनुमान्      हनुमान्      हनुमान्      हनूमान्      हनूमान्      हनुमान्      हनुमान्
4.9      तीर्त्वा     तीर्त्वा     तीर्त्वा     .            तीर्त्वा     तीर्त्वा     तीर्त्वा
         (. = not collated here: a blank, not an agreement)
```

Row 3.8 shows a modelling point that is easy to get wrong. An `add.` is the
lemma **plus** the extra text, so B1 reads `व्योम्नि+गगनमार्गेण` — not
`गगनमार्गेण`. Storing an addition as though it replaced the lemma would claim
the witness does not have the lemma at all, which is the opposite of what the
apparatus said.

Conflating the two inflates every number downstream, always in the direction of
making the tradition look more unified than the evidence supports. The smoke run
builds a second matrix in which one witness was never collated, and asserts that
the comparison count drops rather than the agreement rising.

### 6. The matrix, then agreement

With the matrix built, agreement between two witnesses is the fraction of loci
where they read the same — counted **only over loci where both are attested**.
Seven invented witnesses, nine apparatus lines:

```
     B1     B2     Dn     K      S      M1     M2
B1   -      0.83   0.67   0.00   0.17   0.33   0.33
B2   0.83   -      0.83   0.00   0.17   0.33   0.33
Dn   0.67   0.83   -      0.00   0.33   0.50   0.50
K    0.00   0.00   0.00   -      0.40   0.20   0.20
S    0.17   0.17   0.33   0.40   -      0.67   0.67
M1   0.33   0.33   0.50   0.20   0.67   -      1.00
M2   0.33   0.33   0.50   0.20   0.67   1.00   -
```

Then average-linkage grouping, stopping when the closest pair falls below a
threshold:

```
Groups at agreement >= 0.75 (stopped when the closest pair reached 0.67)
  B1, B2, Dn       Bengal, Deccan         1575-1690
  M1, M2           Malayalam              1655-1668
  K                Kashmir                1489-1489
  S                South                  1710-1710
```

Two things are worth noticing. The grouping recovered geography that was never
given to it — the algorithm saw only readings, and the places and dates come
from the sigla table afterwards. And K, the oldest witness, agrees with the
Bengal group on **nothing at all** (0.00) while sharing 0.40 with S. An outlier
like that is either the most interesting witness in the tradition or a
transcription error, and both are worth your afternoon.

### 7. The omission profile

For the questions this book asks, this is the most valuable single view:

```
Omission profile - the interpolation signal
  1.1c     absent from S                (South)
  3.7      absent from S, M1, M2        (Malayalam, South)
```

A word missing from one witness is a scribe's eye skipping a line. A passage
missing from *an entire group* is a different kind of fact. When the group that
lacks it is also the group that agrees with itself on everything else, you are
looking at the clearest textual signal of interpolation there is.

### 8. Tracing one claim

And here is the shape of the thing the book set out to do:

```
Trace of 2.4a
  सागरम्                   Dn,S,M1,M2       (Deccan, Malayalam, South)
  महासागरम्                B1,B2            (Bengal)
  अर्णवम्                  K                (Kashmir)
```

The ocean is "the ocean" in four witnesses, "the **great** ocean" in two, and a
different word for ocean entirely in the oldest one. That is a claim growing,
measured, with every witness named — and you can hand the output to someone who
disagrees with you and they can check it.

This is what "auditable" means in practice. Not that the result is neutral — the
choice of edition, witnesses and passages is yours and is a bias. But every step
of it is declared and inspectable, and anyone can rerun it from the same
apparatus and get the same table.

### 9. The three things this must refuse to do

`collate.py` could easily be made to do all three of these, and that is why it
says so in its own docstring.

**It does not build a stemma.** A family tree of manuscripts requires deciding
which readings are secondary, and that is editorial judgement rather than
arithmetic. What you have is agreement, which is evidence *for* a stemma, not
one. Also: manuscripts copied from more than one exemplar — **contamination** —
break the tree model outright, and it is common.

**It does not say which reading is older.** Nothing in a witness matrix carries
time. Two witnesses agreeing can mean shared ancestry, shared later correction,
or coincidence. The oldest *manuscript* is not the oldest *reading*; a 15th
century copy can preserve an older text than a 12th century one.

**It does not say what happened.** This is the one that matters most, because
the data invites the slip so strongly. That a passage is missing from the
southern witnesses fits three different histories:

- it was added in the north,
- it was lost in the south,
- it was never collated there.

All three produce the identical matrix. The tool prints this under every
omission profile, because the temptation to skip it is strongest exactly when
the pattern is cleanest:

```
  A passage absent from a whole group is the strongest textual
  signal of interpolation there is. It is still not proof of it:
  added there, lost here, or never collated all fit this data.
```

"The corpus says X" and "X happened" are different sentences. An apparatus is
very good evidence for the first and no evidence at all for the second.

### 10. Rights, which are easier here than anywhere else

A short section, because for once the news is good.

The **text** of a pre-modern work is out of copyright everywhere. What a
critical edition adds — the editor's reconstruction, the choice of witnesses,
the apparatus as a compiled whole — is an editorial work with its own term, and
in India that runs for the editor's life plus 60 years. So a 1930s edition whose
editor died in 1960 is clear; a 1990s edition is not.

Two practical consequences:

- **Individual readings are facts, not expression.** That manuscript B1 reads
  समुपेता at 1.1c is a fact about a manuscript. A table of such facts is far
  easier to defend than a reproduction of the apparatus as printed.
- **Record the edition anyway.** Not for copyright — for meaning. A reading
  without its edition is unusable, because the sigla do not resolve. Every row
  `parse_apparatus.py` emits carries its `edition` for that reason first.

Put each edition through the ledger from [Step 20](20-speech.md) with
`layer: "apparatus"`, and keep it separate from `primary-text`. The
[Step 23](23-agents.md) deduplicator is counting on that label: two witnesses of
one verse are 85% identical, and `layer` plus `recension` are what stop it
merging them.

---

## Where people usually get stuck

**Digitising the top half of the page.** The reconstructed text is one scholar's
conclusion; the apparatus is the evidence. If you only have time for one, and
your question is about transmission, take the apparatus.

**Treating silence as agreement.** It is agreement only for collated witnesses.
The front matter tells you which; nothing in the apparatus does.

**Reading `illeg.` and `lac.` as omissions.** Damage is not absence, and the
confusion runs in the direction that fabricates interpolations.

**Merging two editions' sigla.** `B1` means different manuscripts in different
editions. Namespace by edition or do not combine them.

**OCRing the apparatus and trusting it.** Half-size type, a load-bearing `]`,
subscripted sigla, unmarked line wraps. Hand-transcribe the passages your
question needs.

**Collating before labelling layers.** An apparatus entry is not primary text
and not commentary. Give it its own layer at acquisition time or the
deduplicator will treat near-identical witnesses as redundant copies.

**Going straight from a clean omission pattern to a historical claim.** The
cleaner the pattern, the stronger the pull. Three histories fit every omission.

---

## You are ready to move on when

- You have searched for a TEI edition of your text before writing any parser.
- Your variant records carry: locus, lemma, reading, witnesses, hand, marker
  type, and the edition the sigla belong to.
- Your sigla table is complete enough that a parse run reports no undeclared
  symbols.
- You can state, for your edition, which witnesses were collated throughout and
  which only in part — and your matrix distinguishes a blank from an agreement.
- You can produce an agreement matrix and say out loud why it is not a stemma.
- You can trace one claim that matters to you across every witness, and name
  the three histories that fit the pattern you found.
- Nothing you have written down says "X happened".

---

:::{seealso} Related
- [Step 7](07-clean-data.md) — normalisation, which here would destroy the data
- [Step 21](21-vision.md) — OCR, and why it stops at the apparatus
- [Step 23](23-agents.md) — the deduplicator whose guard depends on these labels
- [Step 25](25-materia-medica.md) — the same structured-source discipline, for
  plants and dictionaries
- [Glossary](appendix/glossary.md) — critical apparatus, lemma, siglum,
  recension, witness, collation, stemma, contamination, TEI
:::
