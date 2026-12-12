---
title: "Step 24 — Variant readings and the critical apparatus"
short_title: "24. Variants"
---

# Step 24 — Variant readings and the critical apparatus

**Goal:** recover variant readings as structured data, so that "how did this
claim change as the text was transmitted?" stops being an essay question and
becomes something you can query.

:::{note} Two ways to read this chapter
**Part 1 — The idea.** What we are making, and why. No code, no mathematics.
Of the seven chapters in Part 6, this is the one where the question the whole
book was built to ask finally gets answered. If you read only one Part 1, read
this one. It is complete on its own.

**Part 2 — The build.** The same work in detail, with code to run.

[Step 20's Part 1](20-speech.md) explains the ideas that run through the whole
of Part 6. This Part 1 is about differences between copies.
:::

---

## Why this step matters

### Part 1 — The idea

#### The question this part of the book exists for

Did the account of Hanuman crossing the ocean say the same thing in every
manuscript?

Or, in its general form: **how does a claim change as a text is copied by hand,
century after century?**

Steps 20 to 23 all give you *text*. None of them gives you *differences*. And
the differences are the evidence.

Think carefully about what a collection of ten editions of the Ramayana
actually lets you do. You can compare ten editors' conclusions. That is all.
You still cannot see what the manuscripts behind those editors said, and the
manuscripts are the only thing that bears on how the claim grew.

#### The half of the page everybody throws away

Here is the good news, and it is better than it sounds.

The record already exists. Generations of scholars spent their entire working
lives making it. It is called the **critical apparatus**, and it is printed in
tiny type along the bottom of every page of every critical edition.

A critical edition has two halves:

- **The large type at the top.** One editor's best reconstruction of the text.
- **The dense band at the bottom.** What the manuscripts actually read.

Almost every digitisation project in the world photographs the top half,
transcribes it, publishes it, and throws the bottom half away.

For the questions in this book, that is exactly backwards.

The reconstructed text at the top is one scholar's considered opinion. A good
opinion, formed over decades, by someone who read more manuscripts than you ever
will. It is still an opinion.

The band at the bottom is **data**.

#### One line, eight facts

Let me show you one line of an apparatus and read it out slowly, because once
you can read one line you understand this chapter.

```
1.1c समवेता ] समुपेता B1 B2 Dn ; समवेताः K ; om. S
```

In plain words: at verse 1.1, line c, where this edition prints समवेता — the
manuscripts called B1, B2 and Dn read समुपेता instead; the manuscript called K
reads समवेताः; and the manuscript called S does not have the word at all.

Four different readings. Eight separate facts about named manuscripts. One line
of small print.

A full critical edition contains forty thousand lines like that one.

So if you can read those lines by machine, you hold the transmission history of
a text in a form you can question. The whole of this chapter is the word "if".

:::{note} Which kind of question this chapter answers
Step 20's Part 1 sorted questions into three boxes. This chapter sits squarely
in **box A, what the texts say**: which witness reads what, and how a reading
varies. Those questions are answerable from this data, and answerable exactly.

It also feeds **box B, who wrote it**. Asking whether one hand wrote a whole
work means knowing first which passages were added later, and that is what this
chapter finds.

It says nothing at all about **box C, whether any of it happened**. Keeping that
line clear is the discipline this chapter exists to support, and the last
section of Part 1 is about the particular way this data tempts you to cross it.
:::

#### What a witness is

One word needs explaining, because everything else rests on it.

A **witness** is one surviving handwritten copy of a text. The name is well
chosen. Each copy is a witness in the legal sense: something that was present
at a moment in the chain of transmission and can testify about it.

Witnesses disagree, exactly as human witnesses do. One was copied carelessly.
One was copied from two different originals at once. One was copied by a scribe
who silently corrected what he thought was a mistake. One has lost its outer
leaves to insects.

Each witness is given a short label, called a **siglum**: B1, K, S, M2. And
here is a trap worth knowing: **the labels belong to the edition, not to the
manuscripts.** B1 in one edition is a completely different manuscript from B1 in
another. Combine two editions without keeping them apart and you produce
confident nonsense.

#### The most valuable word in the apparatus

The apparatus uses a handful of Latin abbreviations. One of them matters more
than all the rest: **om.**, short for *omittit*, meaning this witness does not
have the passage at all.

Why does absence matter so much? Because a passage missing from a whole family
of witnesses is the strongest evidence that exists, in textual terms, that the
passage was **added later**.

Think about how copying works. A text is copied, and the copy is copied, and so
on down the centuries, spreading into branches as manuscripts travel. If a verse
was in the text from the beginning, it should appear in every branch. If it
appears in the northern branch and is absent from the southern one, then the
simplest explanation is that somebody in the north added it after the two
branches had already separated.

That is how you catch a claim growing.

#### The mistake that manufactures discoveries

Now the trap, and it is a beautiful example of why this work needs care rather
than cleverness.

There are two other abbreviations that look similar and mean something entirely
different:

- **illeg.** — the passage is there, but it cannot be read. The scribe wrote
  something and time has destroyed it.
- **lac.** — there is a physical gap. The leaf is damaged or missing.

Neither of these is an omission. In both cases the text may well have been
there. We simply cannot see it.

Now suppose a program treats those two as if they meant "this witness lacks the
passage". What happens?

It manufactures evidence of later additions out of nothing but insect damage.

And it does so **systematically**, which is what makes it serious. Old
manuscripts are damaged at their outer leaves, at the beginning and the end.
Those are also exactly the places where texts tend to have been extended over
time. So the error and the thing you are looking for live in the same place, and
the error will confirm your hypothesis beautifully.

This is why Part 2 contains a test whose only job is to check that an illegible
passage did not quietly become an omission.

#### Silence does not mean agreement

One more trap of the same family.

Most apparatus are economical: they record only where witnesses *differ*. So if
a manuscript is not mentioned at a particular point, it agrees with the printed
text.

Unless nobody ever checked that manuscript at that point. In which case its
silence means **nothing whatsoever**.

And the apparatus does not tell you which of the two you are looking at. That
information is in the front matter of the edition, in a sentence like "for books
3 to 5, only the southern witnesses were collated in full."

So a blank must stay a blank. If you count it as agreement, every number you
produce afterwards will make the tradition look more unified than the evidence
allows — and it will do so quietly, in the direction you were hoping for.

#### What it looks like when it works

Here is the output of the worked example in Part 2, tracing one phrase across
seven witnesses:

```
Trace of 2.4a
  सागरम्                   Dn,S,M1,M2       (Deccan, Malayalam, South)
  महासागरम्                B1,B2            (Bengal)
  अर्णवम्                  K                (Kashmir)
```

Read that slowly. In four witnesses it is "the ocean". In two Bengal witnesses
it is "the **great** ocean". And in K, the oldest of the seven, it is a
different word for ocean altogether.

That is a claim growing, measured, with every witness named.

And here is what makes it different from an essay about the same subject: you
can hand that table to somebody who thinks you are wrong, and they can check
every line of it against the same printed edition.

That is what **auditable** means in practice. Not that the result is neutral —
we chose the edition, the witnesses and the passage, and all three are choices.
But every choice is written down, and anyone can run it again from the same
apparatus and get the same table.

#### Three histories fit every pattern

Now the hardest discipline in the chapter, and the reason it is the last thing
in Part 1.

Suppose you find a clean, striking pattern: a passage present in every northern
witness and absent from every southern one. The temptation to announce a
conclusion is enormous, and it is strongest exactly when the pattern is
cleanest.

Resist it. **Three completely different histories produce that identical
pattern:**

1. The passage was **added** in the north, after the branches separated.
2. The passage was **lost** in the south.
3. The southern witnesses were **never checked** at that point.

Nothing in the data distinguishes them. All three give you the same table.

There are two more things this work cannot do, and they are worth naming because
the data invites both:

**It cannot tell you which reading is older.** Nothing in a table of agreements
contains time. And the oldest *manuscript* is not the same thing as the oldest
*reading*: a copy made in 1450 can faithfully preserve a text older than one
made in 1150.

**It cannot draw the family tree.** Deciding which readings are secondary is
editorial judgement, not arithmetic. And many manuscripts were copied from more
than one original at once, which breaks the idea of a tree altogether.

So the rule from Step 20 returns, in its sharpest form:

:::{important} The two sentences, one last time
"The corpus says X" and "X happened" are different sentences.

An apparatus is extremely good evidence for the first, and no evidence at all
for the second.
:::

#### Some rare good news about rights

For once this is easy.

The **text** of a pre-modern work is out of copyright everywhere, and has been
for centuries.

What a critical edition *adds* — the editor's reconstruction, the choice of
witnesses, the apparatus assembled as a whole — is a modern work, with its own
clock. In India that runs for the editor's lifetime plus 60 years. So a 1930s
edition whose editor died in 1960 is clear. A 1990s edition is not.

But there is a useful distinction underneath that. **That manuscript B1 reads
समुपेता at 1.1c is a fact about a manuscript.** Facts are not somebody's
writing. A table of such facts stands on much firmer ground than a photograph
of the printed apparatus would.

Record the edition anyway, always — not for the rights, but for meaning. A
reading without its edition is useless, because the sigla no longer resolve to
anything.

#### Words you will meet

| Word | What it means here |
|---|---|
| **Critical edition** | A modern scholar's reconstruction of a text, with the manuscript evidence printed below it. |
| **Critical apparatus** | That band of small print: what each manuscript actually reads. |
| **Witness** | One surviving handwritten copy, treated as evidence. |
| **Siglum** | The short label an edition gives one witness: B1, K, S. Edition-specific. |
| **Lemma** | The reading the editor chose to print. |
| **Locus** | The exact place in the text: verse, line. |
| **Collation** | Comparing witnesses word by word and recording where they differ. |
| **om.** | This witness does not have the passage. |
| **illeg. / lac.** | Unreadable, or physically missing. **Not** the same as om. |
| **Interpolation** | A passage added to a text later than the rest of it. |
| **Recension** | One branch of how a text came down to us. |
| **Stemma** | The family tree of manuscripts. This work does not produce one. |

#### If you stop reading here

You now know the most useful thing in this book that almost nobody does.

The evidence for how these texts changed over time already exists. It has
existed for a century. It is printed in six-point type at the bottom of pages
that thousands of people have photographed and thrown away, and it was put
there by scholars who gave their careers to it.

Getting it into a form where anyone can question it needs no new science. It
needs somebody to read the small print carefully, with a complete list of
witnesses beside them, who knows that damage is not absence and that silence is
not agreement, and who can look at a beautifully clean pattern and still say out
loud: three different histories fit this.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python. If a section stops making sense, the idea behind it is in
Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 TEI | Somebody may already have done the typing |
| §2 OCR fails | *One line, eight facts* — and why small print defeats machines |
| §3 Sigla table | *What a witness is* — the labels belong to the edition |
| §4 Latin markers | *The most valuable word*, and *the mistake that manufactures discoveries* |
| §5 Silence | *Silence does not mean agreement* |
| §6–7 Matrix | Which witnesses agree, and which group lacks a passage |
| §8 Trace | *What it looks like when it works* — the ocean and the great ocean |
| §9 Refusals | *Three histories fit every pattern* |
| §10 Rights | *Some rare good news about rights* |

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

Do this first, because it can save you months of work. The Text Encoding
Initiative has a module for critical apparatus. An edition already marked up
that way needs no parsing at all:

```xml
<app loc="1.1c">
  <lem>समवेता</lem>
  <rdg wit="#B1 #B2 #Dn">समुपेता</rdg>
  <rdg wit="#K">समवेताः</rdg>
  <rdg wit="#S" type="omission"/>
</app>
```

`<app>` is one apparatus entry. `<lem>` is the lemma. Each `<rdg>` is one
reading, and `@wit` points into a list of witnesses declared elsewhere in the
file. This is the same structure the rest of this chapter builds by hand,
already finished, with the sigla table attached to it.

**SARIT** holds Sanskrit texts marked up this way, and it is the most underused
resource in this field. Before you run OCR over a printed apparatus, search for
a TEI edition of the same text. Only parse footnotes when nobody has encoded
it.

### 2. Expect OCR to fail here, and plan for it

The methods in [Step 21](21-vision.md) will read a printed edition's main text
reasonably well. They will make a mess of the apparatus. And this is not a
problem you can solve by waiting for a better model:

- The type is **half the size** of the main text. On most scans that puts it
  below the 30-pixels-per-line level from Step 21 §3, so the detail needed for a
  confident reading is not in the file at all.
- The `]` bracket carries the **entire grammar** of the entry, and it is one
  thin mark. Lose it and the lemma and the variants merge into a single
  meaningless string.
- **Sigla** are single letters carrying marks above, below and beside them:
  `B¹`, `Ś`, `M₂`. These are exactly the characters OCR loses first.
- Entries **run on across lines** with nothing to mark it, so a line break can
  fall in the middle of a variant.

And even *perfect* OCR would leave you with a flat line of text. A flat line
cannot answer "which witnesses omit this verse". What you need out of this step
is structure, not characters.

So here is the practical answer. The apparatus is the one part of this whole
book where **typing it out by hand is often the right decision**. A few hundred
entries around the passages you care about, transcribed carefully, are worth far
more than forty thousand entries read badly by a machine. Transcribe the
passages your question needs, and leave the rest.

### 3. The sigla table is the parser's dictionary

Everything else in the chapter follows from this one design decision.

Without knowing the witness symbols, there is no way to tell where a reading
ends and its witnesses begin. Look at `समुपेता B1 B2 Dn`. You know to split it
after `समुपेता` only because you already know that B1, B2 and Dn are sigla and
that `समुपेता` is not.

So `parse_apparatus.py` *demands* a sigla table. It then takes the witnesses off
the end of each reading, working from right to left:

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

Notice what that cost. One undeclared siglum ruined the whole entry. `Dn` was
not recorded either, because the parser stopped instead of guessing where the
reading ended.

That is on purpose, and it creates the right pressure. An incomplete sigla table
should be loud and expensive. The alternative is a slow leak of wrong witnesses
into your results, which nobody would ever notice.

:::{important} Sigla are edition-specific
`B1` in one edition is not the same manuscript as `B1` in another. Merge the
apparatus of two editions without keeping their labels apart, and you have
produced confident nonsense. So every record carries its own `edition`, and
`collate.py` refuses to run on a file that contains more than one.
:::

### 4. The Latin vocabulary, and the distinctions that carry weight

The apparatus is written in abbreviations. They are not decoration. Each one
claims something different:

| Marker | Means | Why it matters here |
|---|---|---|
| `om.` | the witness omits the lemma | **The most valuable marker in the book.** A passage absent from a family of witnesses is the strongest textual evidence of interpolation that exists |
| `add.` | the witness has extra text | A claim growing, caught in the act |
| `tr.` | words in another order | Usually stylistic, occasionally meaning-changing |
| `illeg.` | present but unreadable | **Not an omission** |
| `lac.` | a physical gap in the manuscript | **Not an omission** |
| `ac` / `pc` | before / after correction | One manuscript, two readings |
| `des.` / `inc.` | the witness breaks off / begins here | Why a witness is absent from a range |

The two rows marked "not an omission" are the ones to get right. `illeg.` means
the scribe wrote something and time has destroyed it. `lac.` means the leaf
itself is damaged.

Treat either of them as "this witness lacks the passage" and you manufacture
evidence of later additions out of nothing but physical damage. Worse, you do it
**systematically**. Old manuscripts are damaged at their outer leaves, and the
outer leaves are also where texts tend to have been extended. So the error and
the thing you are hunting live in the same place.

The smoke run checks for exactly this:

```
  ok    illegible did not become an omission
```

### 5. Silence is not agreement

Most apparatus are **negative**, which means they record only the places where
witnesses differ. So if a witness is not mentioned at an entry, it agrees with
the lemma.

Except when nobody ever checked that witness at that point. Then its silence
means *nothing at all*.

And the apparatus does not tell you which of those two you have. That
information sits in the front matter of the edition, in a sentence like "for
books 3 to 5, only the southern witnesses were collated in full".

So `build_matrix` takes a set of witnesses marked `collated`, and applies the
rule in exactly one place:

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

Row 3.8 shows something that is easy to get wrong. An `add.` means the lemma
**plus** the extra text. So B1 reads `व्योम्नि+गगनमार्गेण`, and not
`गगनमार्गेण` on its own.

Store an addition as though it *replaced* the lemma, and you have claimed that
the witness does not contain the lemma at all. That is the opposite of what the
apparatus said.

Confusing these two inflates every number that follows, and always in the same
direction: it makes the tradition look more unified than the evidence allows.
The smoke run builds a second matrix in which one witness was never collated,
and then checks that the number of comparisons falls, rather than the agreement
rising.

### 6. The matrix, then agreement

Once the matrix is built, the agreement between two witnesses is simply the
share of places where they read the same thing. It is counted **only over the
places where both of them are actually attested**. Here are seven invented
witnesses across nine apparatus lines:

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

Then the witnesses are grouped together, starting with the closest pair and
stopping once the closest remaining pair falls below a chosen level:

```
Groups at agreement >= 0.75 (stopped when the closest pair reached 0.67)
  B1, B2, Dn       Bengal, Deccan         1575-1690
  M1, M2           Malayalam              1655-1668
  K                Kashmir                1489-1489
  S                South                  1710-1710
```

Two things here are worth noticing.

First, the grouping recovered **geography that nobody gave it**. The algorithm
saw nothing but readings. The place names and dates were added afterwards, from
the sigla table. The witnesses from one region fell together on the strength of
their readings alone.

Second, look at K, the oldest witness. It agrees with the Bengal group on
**nothing at all**: 0.00. Yet it shares 0.40 with S. A witness that stands apart
like that is either the most interesting one in the tradition or a transcription
error of your own. Both are worth an afternoon of your time.

### 7. The omission profile

For the questions this book asks, this is the most valuable single view:

```
Omission profile - the interpolation signal
  1.1c     absent from S                (South)
  3.7      absent from S, M1, M2        (Malayalam, South)
```

A word missing from one witness is usually a scribe's eye skipping a line. That
happens constantly and means little.

A passage missing from *an entire group* is a different kind of fact. And when
the group that lacks it is also the group that agrees with itself on everything
else, you are looking at the clearest signal of a later addition that textual
evidence can give you.

### 8. Tracing one claim

And here is the shape of the thing the book set out to do:

```
Trace of 2.4a
  सागरम्                   Dn,S,M1,M2       (Deccan, Malayalam, South)
  महासागरम्                B1,B2            (Bengal)
  अर्णवम्                  K                (Kashmir)
```

The ocean is "the ocean" in four witnesses. It is "the **great** ocean" in two.
And in the oldest witness of all it is a different word for ocean entirely.

That is a claim growing, measured, with every witness named. And you can hand
this output to somebody who disagrees with you, and they can check every line of
it.

This is what "auditable" means in practice. It does not mean the result is
neutral. The choice of edition, of witnesses and of passages was yours, and each
choice is a bias. It means that every one of those choices is written down where
anyone can see it, and that anyone can run the same thing on the same apparatus
and get the same table.

### 9. The three things this must refuse to do

`collate.py` could easily be made to do all three of these things. That is
exactly why it states in its own documentation that it will not.

**It does not build a stemma.** Drawing a family tree of manuscripts means
deciding which readings came later, and that is editorial judgement, not
arithmetic. What you have is agreement. Agreement is evidence *towards* a
stemma; it is not a stemma. And there is a further problem: many manuscripts
were copied from more than one original at once. This is called
**contamination**, it is common, and it breaks the idea of a tree completely.

**It does not say which reading is older.** Nothing in a table of agreements
contains any information about time. Two witnesses agreeing may mean shared
ancestry, or a correction both received later, or simple coincidence. And the
oldest *manuscript* is not the oldest *reading*: a copy made in the 15th century
can preserve an older text than one made in the 12th.

**It does not say what happened.** This is the one that matters most, because
the data tempts you so strongly. A passage missing from the southern witnesses
fits three different histories:

- it was added in the north,
- it was lost in the south,
- it was never collated there.

All three produce exactly the same matrix. The tool prints the warning below
every omission profile it produces, because the wish to skip past it is
strongest precisely when the pattern looks cleanest:

```
  A passage absent from a whole group is the strongest textual
  signal of interpolation there is. It is still not proof of it:
  added there, lost here, or never collated all fit this data.
```

"The corpus says X" and "X happened" are different sentences. An apparatus is
extremely good evidence for the first, and no evidence at all for the
second.

### 10. Rights, which are easier here than anywhere else

A short section, because for once the news is good.

The **text** of a pre-modern work is out of copyright everywhere.

What a critical edition *adds* is a different matter: the editor's
reconstruction, the choice of witnesses, and the apparatus put together as a
whole. That is a modern work with its own clock, and in India the clock runs for
the editor's lifetime plus 60 years. So a 1930s edition whose editor died in
1960 is clear. A 1990s edition is not.

Two practical results follow:

- **Single readings are facts, not writing.** That manuscript B1 reads समुपेता
  at 1.1c is a fact about a manuscript. A table of such facts stands on far
  firmer ground than a copy of the apparatus as it was printed.
- **Record the edition anyway.** Not because of copyright, but because of
  meaning. A reading without its edition is useless, because the sigla no longer
  point at anything. That is the first reason every row `parse_apparatus.py`
  produces carries its `edition`.

Put each edition through the ledger from [Step 20](20-speech.md) with
`layer: "apparatus"`, and keep it separate from `primary-text`. The
deduplicator in [Step 23](23-agents.md) depends on that label. Two witnesses of
one verse are 85% identical, and `layer` together with `recension` is what stops
the deduplicator merging them.

---

## Where people usually get stuck

**Digitising the top half of the page.** The reconstructed text is one
scholar's conclusion. The apparatus is the evidence. If you have time for only
one of them, and your question is about transmission, take the apparatus.

**Treating silence as agreement.** Silence means agreement only for witnesses
that were collated. The front matter tells you which ones. Nothing in the
apparatus itself does.

**Reading `illeg.` and `lac.` as omissions.** Damage is not absence. And this
confusion runs in the one direction that invents later additions out of nothing.

**Merging the sigla of two editions.** `B1` means a different manuscript in
every edition. Keep the labels separate by edition, or do not combine them at
all.

**Running OCR over the apparatus and trusting the result.** Half-size type, a
`]` carrying all the grammar, sigla with marks above and below, entries running
on across lines with no warning. Transcribe by hand the passages your question
needs.

**Collating before you label the layers.** An apparatus entry is not primary
text, and it is not commentary. Give it its own layer when you acquire it, or
the deduplicator will treat near-identical witnesses as wasteful copies.

**Going straight from a clean omission pattern to a claim about history.** The
cleaner the pattern, the stronger the pull. Three histories fit every
omission.

---

## You are ready to move on when

- You have searched for a TEI edition of your text before writing any parser.
- Your variant records each carry: the locus, the lemma, the reading, the
  witnesses, the hand, the marker type, and the edition the sigla belong to.
- Your sigla table is complete enough that a parse run reports no undeclared
  symbols.
- You can say, for your edition, which witnesses were collated all the way
  through and which only in part. And your matrix keeps a blank separate from an
  agreement.
- You can produce an agreement matrix and say out loud why it is not a stemma.
- You can trace one claim that matters to you across every witness, and name the
  three histories that fit the pattern you found.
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
