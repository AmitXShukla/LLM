---
title: "Step 21 — Images and manuscript OCR"
short_title: "21. Images and OCR"
---

# Step 21 — Images and manuscript OCR

**Goal:** turn page images — printed editions, palm-leaf folios, Devanagari and
Nastaliq — into text you can search and cite, using models that run on your own
machine, with the image kept beside the transcription and an error rate you can
defend.

:::{note} Two ways to read this chapter
**Part 1 — The idea.** What we are making, and why. No code, no mathematics.
If you care about these manuscripts but do not write software, Part 1 is the
chapter for you. It is complete on its own, and you may stop at the end of it.

**Part 2 — The build.** The same work in detail, with code to run.

[Step 20's Part 1](20-speech.md) explains the ideas that run through the whole
of Part 6: why the word is *auditable* and never *unbiased*, the three kinds of
question, and why the layers must stay apart. This Part 1 does not repeat them.
It is about images.
:::

---

## Why this step matters

### Part 1 — The idea

#### What we are making

Step 20 gathered the spoken layer. This step gathers the written one.

It is the bigger pile by a long way. There are **millions of pages** of
Sanskrit, Hindi, Urdu, Tamil and Telugu sitting in libraries, temples, mutts
and family trunks. Some have never been photographed. Many have been
photographed badly. In almost none of them can you search for a word.

So this step takes a photograph of a page and produces text from it. The work
of reading letters out of a picture is called **OCR**, which stands for optical
character recognition. When the page is handwritten rather than printed, people
often call it **HTR** instead, for handwritten text recognition. It is the same
idea.

But there is one rule here that is different from Step 20, and it changes
everything.

#### The picture is not a step on the way. It is the source

With recitation audio, you usually do not have the words. So you ask a machine
to work them out, and then the text is what you keep.

A manuscript is not like that. **The image itself is the primary source.**

Think about what is actually on that page. A scribe's own handwriting. A
correction he made in the margin, perhaps a hundred years later, perhaps by
somebody else. A syllable eaten by an insect. A word someone rubbed out. A note
squeezed between two lines by a reader who disagreed.

None of that survives into a transcription. A transcription is one person's
**reading** of the page. It is useful, and it is not the page.

So in this project the image is never thrown away after the text is made. The
image is a layer of the corpus, kept beside its transcription, permanently. Any
reader may go back and look at the pixels and judge for themselves whether we
read them correctly.

#### Why this step helps every other step

There is a wheel here that turns on its own once you start it.

Better reading of pages gives you more text. More text gives you a better
model. A better model reads pages better. Each turn makes the next one easier.

This is the single most useful thing in this book, and it is also the thing the
field is most short of. Not short of ideas. Short of **pages that somebody has
read carefully by hand**. A 2026 study of Devanagari OCR said so plainly: an
openly available set of real scanned pages with reliable transcriptions is
scarce, and getting one is the most valuable next step. A digitisation team at
Penn Libraries went looking for a Sanskrit handwriting model and reported that
there are many Sanskrit projects and no usable model.

That gap is filled by hand, slowly, by somebody who cares. Which is the
opportunity.

#### What a page reader is, without any mathematics

Picture a person who has never seen Devanagari, but who has been shown ten
thousand examples of each letter and told what it was called.

Now you give them a photograph of a page. They do not read it the way you do.
They look at a shape, compare it with every shape they were shown, and say
which one it most resembles. Then the next shape, and the next.

That is a page reader. It is matching, not understanding. It works
astonishingly well, and it fails in ways a human reader never would.

Two kinds of model do this job, and the difference matters:

- **Models that can only label what they see.** They look at a narrow slice of
  the line and name the letter in it. They are fast and small. The important
  thing about them is what they cannot do: **they cannot invent words.** They
  have no ability to write a sentence of their own.
- **Models that write.** These read the page and then compose the text, the way
  a language model composes a sentence. They are better at difficult pages. But
  because they write, they can also **make things up**. Given a page they
  cannot read, one of these will sometimes produce beautiful, fluent Sanskrit
  that is not on the page at all. One model tested in 2026 did this on 89 pages
  out of every 100.

That second habit is the most dangerous thing in this chapter. A model that
reads badly is a nuisance. A model that invents confidently is a poison,
because nothing in the output looks wrong.

#### Why the published scores cannot be trusted

This is worth knowing even if you never run any of this yourself, because it
explains why so many projects fail.

In 2026 somebody tested ten page-reading systems twice. First on clean text
printed by a computer. All ten scored between 91 and 98 out of 100. They looked
equally good.

Then the same ten systems were given **real scans of real printed pages**. The
scores spread across a range of 76 points. Nine of the ten collapsed.

The lesson is simple and it is not about any one model. **Any claim about
reading Indian scripts that was measured on computer-printed text tells you
nothing about real pages.** And most published claims were measured that way.

Worse, the ordering changes. The systems built specially for reading documents,
the ones that top the English and Chinese league tables, came **last** on
Devanagari. Being good at English pages does not predict being good at ours.

#### The trap that quietly deletes every vowel

Here is a mistake that is specific to our scripts, and it is a good example of
why this work needs people who read the language.

Devanagari hangs from a line along the top. That line is the **shirorekha**, the
headline that joins the letters of a word. Look at देवनागरी and you can see it
running across the top.

Now, most page readers work on one line of text at a time. So the page has to be
cut into strips first. A simple way to decide where to cut is to find the rows
of the page with the most ink in them, and cut between them.

For English this works. English letters sit on a line at the **bottom**, and
only a few letters poke above or below.

For Devanagari it is a disaster. The row with the most ink is the shirorekha
itself. So the cut lands exactly on it, and every vowel mark that sits
**above** the headline, and every one that hangs **below** the letters, falls
outside the strip and is thrown away.

The result still looks like text. It still reads smoothly. Every vowel is gone.
And no error message appears, because nothing went wrong as far as the program
is concerned.

A tool written for English will quietly destroy Devanagari. This is why the
code in Part 2 **measures how much ink its cuts threw away**, instead of
promising that the cuts are fine.

#### Counting mistakes the way a reader counts them

One more idea, and it is the part of this chapter that does something genuinely
new.

Ask how many letters are in क्षे. A reader says one. It is one letter, written
once, read in one moment. Inside the computer it is four separate pieces: the
consonant क, a joining mark, the consonant ष, and the vowel sign े.

Now suppose a model reads that letter and drops the vowel sign. A reader looking
at the result says: that letter is wrong. The computer says: three of my four
pieces are correct, so I am 75% right.

So if you count mistakes in pieces, a transcription that has lost **all** its
vowels can still score well. You would publish it, with a respectable number
attached, and only discover years later that the vowels are missing.

The fix is to **count the way a reader reads**: one letter-as-written at a
time. In Sanskrit that unit is called an **akshara**. Part 2 measures both ways
and shows the gap, which on a page with its vowels stripped out is the
difference between "a small problem" and "four wrong letters in every ten".

#### Asking before taking, for pictures

For audio, three clocks had to run out. For a photograph of a manuscript there
are three **questions** instead, and only the first is about the text:

1. **The old work itself.** A 400-year-old palm-leaf folio is far out of
   copyright. A 1935 printed edition is not, and photographing it changes
   nothing.
2. **The photograph.** Does taking a flat, faithful photograph of a flat page
   create a new copyright of its own? In some countries, no. In others the
   answer is unsettled.
3. **What the holder says you may do.** This is the question that actually
   decides it, and people are always surprised by it.

That third one deserves a plain explanation. A library's terms of use are an
**agreement**. When you accept them to get the images, you have made a promise.
A promise binds you even when no copyright does. So a page can be ancient, and
the photograph can carry no copyright, and you still may not republish it,
because you agreed not to.

So the useful habit is the opposite of the natural one. Do not ask "is this old
enough?" Ask: **what do the people who hold it say I may do, and where is that
in writing?**

And the easiest clean path is the same as in Step 20. Photograph it yourself,
with permission, and all three questions disappear at once.

#### Words you will meet

| Word | What it means here |
|---|---|
| **OCR** | Reading printed letters out of a picture of a page. |
| **HTR** | The same thing for handwriting, which is much harder. |
| **Folio** | One leaf of a manuscript. |
| **Shirorekha** | The horizontal headline along the top of Devanagari words. |
| **Akshara** | One letter as a reader sees it written, however many pieces the computer stores it in. |
| **Matra** | A vowel mark added to a consonant, often sitting above or below it. |
| **Conjunct** | Two or more consonants joined into one written shape. |
| **Nastaliq** | The sloping, overlapping style in which Urdu is written. Very hard for machines. |
| **Shelfmark** | The code a library uses to identify one manuscript on its shelves. |
| **IIIF** | A shared standard for publishing images of pages so that others can cite an exact region. |
| **CER** | Character error rate: what share of the letters came out wrong. |

#### If you stop reading here

You now know what this step produces, why the photograph is kept forever, why
published scores mislead, and the two mistakes that make Indian-script OCR
different from English OCR.

One last thought to carry with you. The thing standing between these millions of
pages and everybody who wants to read them is not a clever algorithm. It is
fifty or a hundred pages that somebody transcribed carefully, by hand, so that a
machine had something honest to learn from. That work needs no programming. It
needs somebody who knows the script and is willing to be patient.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python. If a section stops making sense, the idea behind it is in
Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 Rights | *Asking before taking, for pictures* — three questions, and the holder's terms |
| §2 Audit scans | *Why the published scores cannot be trusted* — measure your own pages |
| §3 Cut into lines | *The trap that quietly deletes every vowel* |
| §4–5 Models | *What a page reader is* — and which family can invent |
| §6 The leash | *A model that invents confidently is a poison* |
| §7 Scoring | *Counting mistakes the way a reader counts them* — the akshara |
| §9 Keep the image | *The picture is not a step on the way. It is the source* |

:::{tip} 🧑‍💻 The code for this step
[`code/step-21-vision/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-21-vision)
— four tools and two small shared modules. Every `--smoke` run uses **only the
Python standard library**: no numpy, no torch, no Pillow, no OpenCV, no
download, no GPU. Even the PNG codec is written from `zlib` and `struct`, so
that nothing stands between you and running it. **Every output shown in this
chapter is the real output of these runs**, not an illustration.

```bash
cd code/step-21-vision
python3 page_audit.py    --smoke   # 4 pages: READY, PREPROCESS, RESCAN, RESCAN
python3 segment_lines.py --smoke   # 6 lines found; shows the ink a crop loses
python3 ocr_page.py      --smoke   # all three guards fire on a bad model
python3 ocr_eval.py      --smoke   # 7 pages, one per failure mode
```
:::

### 1. Rights, again — and they work differently for images

:::{warning} ⚠️ A public-domain text does not make the photograph of it free
For audio, three *clocks* had to run out ([Step 20](20-speech.md)). For a
manuscript image there are three *questions*, and only the first one is about
the text:

1. **The original work.** A 400-year-old palm-leaf folio is long out of
   copyright. A 1935 printed edition, a critical edition or a translation is
   not — and photographing it does not change that.
2. **The photograph.** Does taking a straight photograph of a flat page create
   a new copyright? In the United States, *Bridgeman v. Corel* (1999) says no:
   a faithful reproduction of a two-dimensional public-domain work has no
   originality to protect. In the European Union, **Article 14** of the 2019
   Copyright Directive says the same for works of visual art whose term has
   expired. Elsewhere the answer varies — and *faithful* is doing real work in
   that sentence. A photograph with its own lighting, staging and composition
   is a different case from a flat-bed scan.
3. **The holder's terms. This is the question that actually decides it.**
   Article 14 gives you no right of **access**. It stops a library from
   claiming copyright. It does not require the library to let you in, or to
   publish anything. A library's terms of use are a **contract**, which is a
   promise you make in order to get the images. A promise binds you whether or
   not anybody holds a copyright. Some countries go further still: Italy
   charges a fee for reproducing cultural goods even when the work itself is
   public domain.

So the useful habit is the opposite of the natural one. Do not ask "is this old
enough?" Ask: "**what do the people who hold it say I may do, and where is that
in writing?**"

Prefer, in this order: collections published with an explicit
[rightsstatements.org](https://rightsstatements.org/) statement or a Creative
Commons mark; **IIIF** manifests, which carry a rights field as structured data
you can store; institutions whose terms are published and plain. Then — exactly
as in Step 20 — **photograph it yourself**, with permission, and the question
disappears.

A working checklist, not legal advice. Every country has written these rules
into its own law differently, and the exceptions for research differ too.
Before you publish anything, ask a lawyer in your own country.
:::

**One ledger for the whole corpus.** Audio and images go in the same file, in
[`code/step-20-speech/rights_ledger.py`](https://github.com/AmitXShukla/LLM/tree/main/code/step-20-speech),
because splitting a ledger by medium is how a source ends up counted twice or
not at all. Manuscript images use the `faithful-reproduction-pd` basis, which
asks all three questions above:

```text
ms-library-folios      sa    faithful-reproduction-pd      48 pg  REDISTRIBUTE
                                                                    . original work: public domain
                                                                    . photograph: no new copyright under
                                                                      DSM Directive Art. 14
                                                                    . holder's terms: public-domain-mark
ms-museum-photos       sa    faithful-reproduction-pd      12 pg  QUARANTINE
                                                                    . original work: public domain
                                                                    . photograph: no new copyright under
                                                                      DSM Directive Art. 14
                                                                    . holder's terms: fee-for-reproduction
                                                                      - a contract binds you even where no
                                                                      copyright does
                                                                    ! the reproduction claim does not hold up
```

Read the second row carefully. The text is public domain. The photograph
carries no copyright. **And the row is still held back**, because the museum's
own terms charge a fee for reproduction. That one row holds the whole lesson of
this section.

### 2. Audit the scans before you spend anything on them

This hour gives you more than any other hour in the step. It is also the one
people skip.

[Step 6](06-collect-data.md) taught that a project does not get stuck on the
neural network. It gets stuck on getting clean text out of a PDF. For
manuscripts the same is true one step earlier. **Most OCR disasters are really
scanning problems**, and you can see them in seconds.

```bash
python3 page_audit.py --pages ./scans --json audit.json
```

```text
page                          size lines px/line    tilt   focus    ink  verdict
--------------------------------------------------------------------------------------
good.png                 720x376       6      32  +0.00°    4512 14.6%  READY
tilted.png               720x376       6      32  +2.00°    4727 14.6%  PREPROCESS
                                                                         . tilted +2.00° - straighten
                                                                           before segmenting
blurred.png              720x376       6      36  +0.00°      35 17.7%  RESCAN
                                                                         ! out of focus (sharpness 35 < 120)
tiny.png                 720x246       6      12  +0.00°    9633 10.9%  RESCAN
                                                                         ! lines are only 12 px tall
                                                                           (need 20+, want 30+)
--------------------------------------------------------------------------------------
PREPROCESS: 1  READY: 1  RESCAN: 2

2 page(s) need re-shooting. OCR cannot add detail that the camera did not capture.
```

Four measurements. The first one is the one nobody asks for.

**Pixels per line, not DPI.** Everybody asks about DPI, and DPI is the wrong
question. A palm leaf the size of a postcard at 300 DPI, and a large folio at
300 DPI, are completely different jobs. What any reader needs, human or
machine, is enough pixels for each line of text. **Below about 20 pixels a
line, Devanagari conjuncts and matras are simply not in the file.** No model
can bring back detail that was never recorded. Thirty pixels and above is
comfortable. `page_audit.py` measures this from the page itself: it finds the
lines and takes the middle value of their heights.

**Focus**, measured as the variance of the Laplacian. This number is large
where ink meets paper sharply, and near zero on a soft scan. **Tilt**, because
two degrees is enough to make neighbouring lines run into each other, and that
breaks the line-cutting before OCR ever starts. **Ink coverage**, where too
little ink means a faded or blank page, and too much means ink showing through
from the other side, a stain, or a photograph taken with too much light.

A `RESCAN` verdict is not a suggestion. No amount of later processing adds
detail the camera did not capture. An hour spent going back to the shelf is
cheaper than a week spent trying to defeat a blurred photograph with a bigger
model.

### 3. Cut the page into lines, without cutting the vowels off

Almost every OCR and handwriting model works on **one line at a time**. So the
page has to be cut into strips first, and the way you cut sets the limit on
everything after it. A model cannot read a vowel sign that your crop threw
away.

On a page with a single column, the old method is hard to beat. Straighten the
page, count how much ink is in each row of pixels, and cut where the count is
lowest. That row-by-row count is called the **horizontal projection profile**.
Seen this way, a page of text is a striped picture: rows of ink and rows of
paper, one after the other.

Devanagari makes those stripes unusually clear, because of the **shirorekha**,
the horizontal headline that joins the letters of a word. It gives one strong,
sharp peak for every line.

:::{danger} 🪤 The trap that silently deletes every vowel
The shirorekha is the row with the *most* ink in it. So a simple cut lands
exactly on it. The matras that sit **above** the headline, and those that hang
**below** the letters, then fall outside the strip. At a glance the text still
looks reasonable. Every vowel is gone.

Latin script hangs from a line at the bottom, and only a few letters reach
above or below it. Devanagari hangs from a line at the top, and marks on both
sides of it are the rule, not the exception. A line-cutting routine written for
Latin will quietly destroy Devanagari, and it will not report an error.
:::

The fix is one setting: make each strip taller than the cut suggests, by a
fraction of its own height. The point of `segment_lines.py` is that it
**measures** the damage rather than claiming there is none:

```text
synthetic page 720x376, 6 lines, tilted 1.5°

detected tilt: +1.50° (profile 19.8x sharper after straightening)
lines found:   6

ink thrown away by the crops:
  grow=0.00 (cut at the trough):  4.27%   <- these are the matras
  grow=0.30 (bands widened):      1.53%
```

`ink_outside_bands` is the number to watch on your own pages. If more than
about 2% of the ink falls outside your strips, something is wrong. It is usually
either this problem, or the next one.

**Where this method stops working.** A projection profile assumes the page has
one column of text. It fails on exactly the pages you want most: notes written
in the margin beside the main text, commentary squeezed between the lines, two
columns, or a second scribe's additions made a century later. For those you
need a **layout model**, which finds the regions of the page first. The
Indiscapes and Palmira work on Indic manuscripts is built for this. You then
run the projection profile inside each region separately. Start simple,
measure, and only move to something larger when the measurement tells you to.

### 4. Know the three families of reader

```{mermaid}
flowchart LR
    A[📜 line image] --> B[vision encoder<br/>CNN / ViT]
    B --> C[frame or patch<br/>embeddings]
    C --> D{decoder}
    D -->|CTC head| E[characters]
    D -->|text decoder| F[a written sentence]
```

**Family one: pipeline engines with a CTC head.** Tesseract and Kraken take a
picture of one line, pass it through an encoder, and then put a label on each
narrow vertical slice of that line: either a character, or a blank. If that
sounds familiar, it should. It is **exactly the CTC from
[Step 20](20-speech.md)**, the same algorithm, with the time axis replaced by
the left-to-right axis of the page. Audio and a line of writing turn out to be
the same shape of problem.

- Fast, small, trainable on a laptop, and **unable to invent a sentence**.
- They understand nothing about page layout, and nothing about language beyond
  single characters.
- Their mistakes are *surface* mistakes: Devanagari numerals written as Latin
  digits, or a danda read as a full stop.

**Family two: line-level encoder-decoder.** A vision encoder joined to a text
decoder, trained on pairs of (picture of a line → its transcription). This is
the shape TrOCR uses. It understands context better than a CTC head. But it
writes its output, so it can also invent.

**Family three: general vision-language models.** A whole page in, a sentence
out. The architecture is simpler than people expect and has three parts:

1. A **vision encoder** turns the image into a sequence of vectors.
2. A small **projector** — usually a two-layer network — maps those vectors into
   your language model's embedding space.
3. Your **language model** reads them exactly as if they were text tokens.

That is the whole design. The projector is the only new piece, and it is
trained in two stages. First you hold both large models fixed and train only
the projector, so that the two sides learn a common language. This stage is
cheap. Then you release them and instruction-tune the whole thing together.

Choose on one question: **can it invent?** Family one cannot. Families two and
three can, and so they must be held on a leash (§6).

### 5. Choose a model you can actually run

Here is the same 2026 Devanagari study, run on 300 **real** printed scans. Four
of its findings can each save you a month.

| Model | Family | mean CER | median CER | runaway pages | chrF++ |
|---|---|---|---|---|---|
| Gemini 2.5 Flash | closed API | 4.4 | 0.0 | 0.7% | 86.3 |
| Claude Opus 4.7 | closed API | 5.1 | 0.0 | 0.7% | 82.2 |
| Mistral OCR | closed API | 90.7 | 0.0 | 8.0% | 77.6 |
| **Qwen3-VL-8B** | **open VLM** | **9.3** | **0.0** | **3.3%** | **75.2** |
| GPT-5.5 | closed API | 18.4 | 12.5 | 7.7% | 58.5 |
| EasyOCR | classical | 34.3 | 16.7 | 26.3% | 58.3 |
| Qwen2.5-VL-3B | open VLM | 26.4 | 20.3 | 14.7% | 45.4 |
| olmOCR-7B | open VLM | 59.1 | 20.0 | 12.0% | 40.5 |
| Unlimited-OCR | OCR-VLM | 359.8 | 50.0 | 46.7% | 24.7 |
| DeepSeek-OCR | OCR-VLM | 112.0 | 100.0 | 89.0% | 10.4 |

**(1) Scores from clean text are worthless here.** On computer-printed text
these ten models sat between chrF++ 91 and 98. In the table above they are
spread over 76 points. If a number was measured on computer-printed Devanagari,
throw it away.

**(2) The models built specially for OCR are the least safe choice.**
DeepSeek-OCR and Unlimited-OCR were made for reading documents, and they come
last by a wide margin. On 46% and 89% of pages they produced runaway output.
Worse still, the order in which they rank on English and Chinese documents
**reverses** on Devanagari.

**(3) Being good at English OCR does not predict being good at ours.**
olmOCR-7B, the model behind the olmOCR league table, falls to 40.5. GPT-5.5 is
excellent on English documents, and here it drops to 58.5, level with a
classical engine from 2020.

**(4) The best thing you can run yourself is genuinely competitive.** The open
**Qwen3-VL-8B**, told to transcribe exactly what it sees, reaches chrF++ 75.2
with a median CER of 0.0. It beats GPT-5.5 and fits on **one 24 GB GPU**. It is
not the best overall. But you cannot send a corpus you lack the rights to an
outside service, so in this project the closed models are a point of
comparison, not a choice.

:::{note} The honest caveat on that table
Those 300 real images are small crops: single words and short phrases cut out
of historical Sanskrit printed scans. That puts models designed to read a whole
page at a disadvantage, and the authors say so themselves. It does not explain
the gap between Gemini and GPT-5.5, or the gap between Qwen3-VL and olmOCR,
because each of those pairs was treated the same way. So read the table as a
ranking of how well each model holds up under difficulty. Do not read it as
your own number. **Your** number comes from §7, measured on your own pages.
:::

So, practically:

| You have | Start with | Why |
|---|---|---|
| Clean printed Devanagari | Tesseract `san` / `hin` | free, instant, and its errors are the cheap kind to fix |
| Degraded print, mixed layout | Qwen3-VL-8B, prompted to transcribe verbatim | best open result on real Devanagari; one 24 GB GPU, bf16 |
| Actual manuscripts, one hand | Kraken, trained on pages you transcribe yourself | there is no good off-the-shelf model; see §8 |
| Urdu Nastaliq | expect to fine-tune, and budget for it | overlapping, cascading ligatures; off-the-shelf tools are weak |
| Marginalia, columns, interlinear notes | a layout model first, then the above per region | §3 |

### 6. Put a leash on the model

Page readers that write their output have a failure that the older kind does
not have. **They do not misread. They invent.** Given a page they cannot make
sense of, they will print the same phrase two hundred times, or produce fluent
Sanskrit that is not on the page at all.

Look again at the `DeepSeek-OCR` row above: runaway output on 89% of pages, and
a mean CER of 112%. Now here is the part that makes this genuinely dangerous.
On *damaged* images, the very same model had the **best median CER of any
system tested**, at 1.5%. Its mean over the whole corpus was 73.7%. Both are
true. Two per cent of the pages went into a loop, and one of them produced
**71 times** as much text as the page actually held. So the model is at once the
most accurate and the least usable. An average over results like that does not
summarise anything. It is an accident of arithmetic.

You cannot repair this by scoring afterwards. The output has to be limited while
it is being written, and marked when it is saved. `ocr_page.py` does three
things:

1. **A character limit for each line, taken from the image itself.** The page
   already tells you roughly how much text is on it. Measure how far the ink
   runs across the line, divide that by a little over half the line's height,
   and you have an upper limit. The model may not go beyond it by more than
   three times.
2. **No-repeat at generation time** (`no_repeat_ngram_size=8`, `do_sample=False`,
   `num_beams=1`), plus an after-the-fact check for a phrase repeating back to
   back.
3. **A script check.** Output that is not in the script you asked for is
   recorded as *drift*, and not as an ordinary error. This is the same
   distinction as in [Step 20 §7](20-speech.md).

The smoke run uses a pretend model that behaves badly on purpose, so that you
can watch all three checks fire:

```text
line  budget  text
   0      29  मॉक पंक्ति 1 – 720x35 – ~29 अक्षर
   1      30  क्षेत्रे धर्मस्य क्षेत्रे धर्मस्य क्षेत्रे धर्मस्य क
   2      32  kshetre dharmasya sankhya
   3      26  मॉक पंक्ति 4 – 720x32 – ~26 अक्षर

flags raised: 3
  ! line 1: over-long: 1019 chars for a line that holds about 30 - truncated
  ! line 1: repetition loop: "क्षेत्रे धर्मस्य" x5
  ! line 2: script drift: 0% of letters are devanagari
```

A page that raises a flag is **saved, not deleted**, with its `flags` field
filled in. So it cannot slip into the corpus unnoticed, and you can go and look
at it yourself. The provenance block is the same one as in Step 20: the image
hash, the model id, the tilt that was corrected, `machine_generated: true`,
`human_checked: false`, and `rights_id`.

### 7. Score per akshara, not per code point

This is the part of the chapter that does something new.

One Devanagari letter as it is written is called an **akshara**. Inside the
computer it is usually several separate pieces, called code points: a consonant,
perhaps a nukta, perhaps a virama joining it to a second consonant, and a matra
for the vowel. `क्षे` is one akshara and four code points.

So an error rate counted in code points **hides exactly the mistakes that
matter on a manuscript**. A dropped vowel sign costs one code point out of
four, which scores as 25% wrong, on a letter that any reader would simply call
wrong.

You met this same distinction in [Step 4](04-sanskrit-tokenizer.md), where
counting code points instead of whole letters broke the tokenizer. It is the
same mistake, and it has the same answer: **count the way a reader reads.** The
study above lists reader-aware scoring as something it could not do and left for
later. `ocr_eval.py` is that scoring.

```text
id                CER cp  CER ak     WER   len×   dev  verdict
----------------------------------------------------------------------------------
clean                0.0%    0.0%    0.0%    1.0  100%  OK
matras-gone         16.7%   41.7%   60.0%    0.8  100%  STRUCTURAL ERRORS
                                                        -> 0 conjunct, 4 matra, 0 nukta - the model
                                                           is guessing at the script
conjunct-split       3.3%   16.7%   20.0%    1.0  100%  STRUCTURAL ERRORS
                                                        -> 1 conjunct, 0 matra, 0 nukta
numerals             6.7%   16.7%   20.0%    1.0  100%  SURFACE ERRORS
                                                        -> 2 numeral, 0 punctuation - fix with a
                                                           normalisation rule, not a bigger model
look-alikes         30.0%   42.9%  100.0%    1.0  100%  LOOK-ALIKE CONFUSION
                                                        -> 3 letter(s) swapped for a visually similar
                                                           one (ba/va, gha/dha, ma/bha, da/dha, ta/Ta)
loop              1126.7%  958.3%  920.0%   12.0  100%  CATASTROPHIC
                                                        -> output is 12.0x the reference length - a
                                                           repetition loop, not a reading
romanised          106.7%  266.7%  100.0%    1.1    0%  SCRIPT DRIFT
----------------------------------------------------------------------------------
pages 7   mean CER 191.8%   MEDIAN CER 41.7%   catastrophic 14%   worst length 12x
  ! the mean is more than twice the median: a few runaway pages are setting it.
    Quote the median and the catastrophic rate.

errors by category: matra 4  look-alike 3  numeral 2  conjunct 1  anusvara 1  other 1
```

Three things to take from that output.

**Look at the `matras-gone` row.** Every vowel sign has been dropped. Counted
in code points, the CER is **16.7%**, which looks like a small problem. Counted
in aksharas it is **41.7%**: four wrong letters in every ten, which is what a
reader actually sees. Report the first number and you will publish a corpus
with no vowels in it, carrying a respectable-looking score.

**Report the median and the catastrophic rate, not the mean.** The `loop` row on
its own pulls the corpus mean up to 191.8%, while the median stays at 41.7%. The
tool says this out loud, instead of letting you quote the average.

**The error categories tell you what to fix. A single number never does.** The
categories divide mistakes into three kinds. *Structural* mistakes (conjunct,
matra, nukta) mean the model does not understand how the script is put
together. *Surface* mistakes (numerals, punctuation) need a normalisation rule,
not a bigger model. *Look-alike* mistakes (`ba`/`va`, `gha`/`dha`, `ma`/`bha`,
`da`/`dha`, `ta`/`Ta`) are confusions between letters that look alike and sound
alike at the same time, and they appear in every system ever measured.

The published work found a clean division: **classical engines fail on the
surface, and vision-language models fail on the structure.** Which kind you
have decides what to do next:

| Dominant category | What it means | What to do |
|---|---|---|
| numeral, punctuation | a format difference, not a reading error | write the normalisation rule |
| look-alike | the letters are too few pixels apart | more pixels per line (§2), then a model that has seen this hand |
| conjunct, matra, nukta | the model is guessing at how the script composes | a different model, or fine-tune (§8) |
| catastrophic | the model is inventing | tighten the leash (§6) |

### 8. Train on your own hand — the realistic path

There is no good ready-made model for Sanskrit manuscripts. Accept that early,
and the path becomes short and obvious:

1. **Transcribe 50 to 100 pages by hand**, in eScriptorium or any tool that
   keeps each line's box together with its text. This is the week that cannot be
   skipped, and it is the real asset you are building.
2. **Train a line model on those pages** with Kraken. One scribe's handwriting
   is a much narrower problem than "Devanagari". This is why a small model
   trained on a little of your own data beats a large model trained on somebody
   else's.
3. **Use it to draft the next thousand pages**, then correct the drafts. Every
   round of corrections is new training data.
4. **Keep ALTO or PAGE XML** rather than plain text, so that the line boxes stay
   attached to the words. The transcription can then always be checked against
   the pixels.

One more method, and it has a sharp edge. **OCR post-correction** means
training a small model to turn messy OCR output into clean text. It works. But
it works **only** on the engine it was trained on.

The study fine-tuned ByT5-small, a model that works byte by byte and so suits
character-level noise, on 6,000 real pairs of (OCR output, clean text). On its
own engine it improved chrF++ by 1.2 to 1.5 in every condition. Applied to a
different engine's output, it was **either useless or harmful**. The reason is
simple: each engine makes a different pattern of mistakes. So post-correction
has to be matched to one engine. (It also had to be fed in pieces of at most 90
characters, or it went into a loop. That is the same failure as §6, one level
further down.)

### 9. Keep the image beside the transcription

The transcription is one reading of the page. It does not replace the page. So:

- Store the **page image, the line boxes and the text together**, under the
  same id. IIIF is built for exactly this, and it lets anyone cite an exact
  region of an exact image.
- Record **which manuscript this is** as carefully as you record the text: the
  holding institution, the shelfmark, the folio number, the script, the
  estimated date, the hand, and the rights row from §1.
- Keep the layers apart, as [Step 20 §10](20-speech.md) insisted. On a single
  folio, the main text, a gloss written in the margin and a commentary squeezed
  between the lines are **three layers**, not one page of text. A scribe's
  correction is evidence about how the text was passed down. Merging it into the
  main text destroys that evidence for good.
- Your transcription is **your own work**. You may license it as you wish.
  Releasing it openly is how the next person avoids repeating your week, and it
  is the contribution this field is genuinely short of.

### 10. Realistic scope

Joining a small language model to a ready-made vision encoder, to build a small
vision-language model, is a realistic weekend project.
[`code/appendix-medical-xray/`](https://github.com/AmitXShukla/LLM/tree/main/code/appendix-medical-xray)
shows the same encoder-and-head pattern, runnable, in one file.

Building a working OCR system for damaged palm-leaf manuscripts is **not** a
weekend project, and nobody has one yet. So choose your target accordingly. A
narrow model trained on one scribe's hand, measured honestly, is a real
contribution. A general reader for all Indic manuscripts is a research
programme, not a project.

:::{tip} ♻️ Reuse the runnable vision code
The transfer-learning and class-weighting pattern for 2D images is shown with a
tested file in the [medical appendix (🦴 X-ray)](24-medical.md):
[`code/appendix-medical-xray/`](https://github.com/AmitXShukla/LLM/tree/main/code/appendix-medical-xray).
It transfers directly to page and layout classification; only the head and the
training data change.
:::

---

## Where people usually get stuck

**They read a published comparison, choose the winner, and get a disaster.**
The models built specially for OCR sit at the top of the document-reading league
tables, and they came *last* on real Devanagari. One of them produced runaway
output on 89% of pages. Being good at English OCR does not predict being good at
ours, and clean computer-printed text does not predict real scans. Measure on
twenty of your own pages before you choose. It takes an afternoon, and it is the
difference between a corpus and a mess.

Four more, in the order you will meet them:

- **Asking about DPI instead of pixels per line.** A page can be 600 DPI and
  still have lines only 14 pixels tall (§2).
- **Cutting lines at the row with the most ink**, which is the shirorekha. This
  deletes every matra, and raises no error (§3).
- **Averaging CER across a corpus that contains runaway pages.** The worst 2%
  set the mean. Report the median and the catastrophic rate (§7).
- **Reporting CER in code points on Devanagari.** It makes a transcript that
  has lost its vowels look far better than it is (§7).

---

## You are ready to move on when

You can take one folio that you have a recorded right to use, show that it is
sharp enough to read, cut it into lines without losing ink, transcribe it with a
model running on your own machine, and state a **median akshara CER** measured
against twenty pages you transcribed by hand.

And when you can say which kind of mistake is the most common in your output:
surface, structural, or look-alike. That one sentence tells you what to do
next.

---

:::{seealso} Related
- [Step 4](04-sanskrit-tokenizer.md) — graphemes vs. code points, the same
  mistake one layer down
- [Step 6](06-collect-data.md) — OCR is how you get more data
- [Step 7](07-clean-data.md) — cleaning up what OCR gives you
- [Step 20](20-speech.md) — CTC, the leash, and the shared rights ledger
- [Medical appendix](24-medical.md) — the same encoder-and-head pattern, runnable
- [Glossary](appendix/glossary.md) — akshara, shirorekha, HTR, projection
  profile, Otsu, IIIF
:::
