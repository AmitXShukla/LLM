---
title: "Step 21 — Images and manuscript OCR"
short_title: "21. Images and OCR"
---

# Step 21 — Images and manuscript OCR

**Goal:** turn page images — printed editions, palm-leaf folios, Devanagari and
Nastaliq — into text you can search and cite, using models that run on your own
machine, with the image kept beside the transcription and an error rate you can
defend.

---

## Why this step matters

Step 20 gathered the spoken layer. This step gathers the written one, and it is
the bigger pile by far: **millions of pages** of Sanskrit, Hindi, Urdu, Tamil
and Telugu that are either unscanned, or scanned so badly that the text in them
is not reachable.

This is also the step that feeds every other step. [Step 6](06-collect-data.md)
asked where the data comes from. For classical languages the honest answer is
*it is on paper, and somebody has to get it off*. And there is a flywheel in
it: better OCR gives you more text, more text gives you a better model, and a
better model gives you better OCR. That loop is the single highest-leverage
thing in this book.

Two things make it worth your weekend rather than someone else's.

**The published numbers are misleading, and almost everyone is misled.** A 2026
benchmark ran ten OCR systems on Devanagari. On clean, computer-rendered text
all ten scored between chrF++ 91 and 98 — indistinguishable. On *real printed
scans* the same ten spread across a **76-point range**, and nine of them
collapsed. Any claim about Indic OCR that was measured on rendered text tells
you nothing.

**The thing that is missing is exactly what this season produces.** That
benchmark's own limitations section says it plainly: an openly available,
real-scanned corpus with reliable transcriptions "remains scarce, and obtaining
one is the most valuable next step." And a digitisation team at Penn Libraries,
looking for a Sanskrit handwriting model to import into their transcription
platform, reported that there are many Sanskrit projects but no good model they
could find. The gap is not an idea. It is labelled pages, and labelled pages
are made by hand, carefully, by someone who cares.

One difference from Step 20 to hold on to. For recitation audio you often do not
have the text, so you recognise it. For a manuscript the **image is itself the
primary source** — a scribe's choices, a correction in the margin, a damaged
syllable. So the image is not an input you throw away after OCR. It is a layer
of the corpus, kept beside its transcription, forever.

---

## What you do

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
For audio, three *clocks* had to expire ([Step 20](20-speech.md)). For a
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
3. **The holder's terms — and this is the one that actually bites.** Article 14
   gives you no right of **access**: it stops a library claiming copyright, it
   does not oblige the library to let you in or to publish anything. A library's
   terms of use are a **contract**, and a contract binds you whether or not
   anybody holds a copyright. Some national rules go further still — Italy
   charges for reproductions of cultural goods even when the underlying work is
   public domain.

So the useful habit is the opposite of the intuitive one. Do not ask "is this
old enough?" Ask "**what do the people who hold it say I may do, and where is
that in writing?**"

Prefer, in this order: collections published with an explicit
[rightsstatements.org](https://rightsstatements.org/) statement or a Creative
Commons mark; **IIIF** manifests, which carry a rights field as structured data
you can store; institutions whose terms are published and plain. Then — exactly
as in Step 20 — **photograph it yourself**, with permission, and the question
disappears.

A working checklist, not legal advice. National implementations differ and
research exceptions differ. For anything you intend to publish, ask a lawyer in
your jurisdiction.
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

Read the second row carefully. The text is public domain. The photograph carries
no copyright. **And it is still quarantined**, because the museum's own terms
charge for reproduction. That is the whole lesson of this section in one row.

### 2. Audit the scans before you spend anything on them

This is the highest-return hour in the step, and the one people skip.

[Step 6](06-collect-data.md) taught that a project does not get stuck on the
neural network, it gets stuck on getting clean text out of a PDF. For
manuscripts the same thing is true one level earlier: **most OCR disasters are
scan problems**, and they are visible in seconds.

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

Four measurements, and the first one is the one nobody asks for.

**Pixels per line, not DPI.** Everybody asks about DPI, and DPI is the wrong
question: 300 DPI of a postcard-sized palm leaf and 300 DPI of a large folio are
completely different jobs. What a reader — human or model — needs is enough
pixels per line of text. **Below about 20 pixels a line, Devanagari conjuncts
and matras are physically not in the file**, and no model will recover them.
Thirty and above is comfortable. `page_audit.py` measures this from the page
itself, by finding the lines and taking the median height.

**Focus**, as the variance of the Laplacian — large where ink meets paper, near
zero on a soft scan. **Tilt**, because two degrees is enough to merge
neighbouring lines and break segmentation before OCR ever runs. **Ink
coverage**, where too little means a faded or blank page and too much means
bleed-through from the reverse, a stain, or an over-exposed shot.

A `RESCAN` verdict is not a suggestion. No amount of post-processing adds detail
the camera did not capture, and the hour you spend going back to the shelf is
cheaper than the week you spend trying to out-model a blurry photograph.

### 3. Cut the page into lines, without cutting the vowels off

Almost every OCR and handwriting model works on **one line at a time**, so the
page has to be cut up first — and how you cut sets your ceiling. A model cannot
read a vowel sign that your crop threw away.

The classical method is hard to beat on a single-column page: straighten it,
count ink per row, and cut in the troughs. That row-by-row count is the
**horizontal projection profile**, and a page of text is a striped picture — ink
rows and paper rows alternating.

Devanagari makes that wave unusually clean, because of the **shirorekha**: the
horizontal headline joining the letters of a word. One strong, sharp peak per
line.

:::{danger} 🪤 The trap that silently deletes every vowel
The shirorekha is the *densest* row of the line, so a naive cut lands on it —
and the matras that sit **above** the headline and **below** the baseline fall
outside the crop. The text still looks plausible at a glance. Every vowel is
gone.

Latin script hangs from a baseline, with ascenders and descenders as
exceptions. Devanagari hangs from a headline, with marks on both sides of it as
the rule. A line-cutting routine written for Latin will quietly destroy
Devanagari, and it will not error.
:::

The fix is one parameter — grow each band outwards by a fraction of its height —
and the point of `segment_lines.py` is that it **measures** the damage instead
of asserting it:

```text
synthetic page 720x376, 6 lines, tilted 1.5°

detected tilt: +1.50° (profile 19.8x sharper after straightening)
lines found:   6

ink thrown away by the crops:
  grow=0.00 (cut at the trough):  4.27%   <- these are the matras
  grow=0.30 (bands widened):      1.53%
```

`ink_outside_bands` is the number to watch on your own pages. If more than about
2% of the ink falls outside your crops, something is wrong — and it is usually
either this, or the next thing.

**Where the method stops working.** A projection profile assumes one column of
text. It fails on exactly the pages you most want: marginal notes beside the
main text, interlinear commentary between the lines, two columns, a second hand
added a century later. Those need a **layout model** that finds regions first —
this is what the Indiscapes and Palmira line of work on Indic manuscripts is
for — and then you run the projection profile inside each region. Start simple,
measure, and move up only when the measurement says you must.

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
line image, run it through a convolutional or recurrent encoder, and label each
horizontal slice with a character or a blank. If that sounds familiar it is
because it is **exactly the CTC from [Step 20](20-speech.md)** — the same
algorithm, with the time axis replaced by the horizontal axis. Audio and a line
of text are the same shape of problem.

- Fast, small, trainable on a laptop, and **cannot invent a sentence**.
- No layout understanding, and no language sense beyond the character level.
- Their errors are *surface* errors: Devanagari numerals written as Latin
  digits, a danda read as a full stop.

**Family two: line-level encoder-decoder.** A vision encoder plus a text decoder,
trained on (line image → transcription) pairs. The TrOCR shape. Better at
context than a CTC head; it can generate, so it can also hallucinate.

**Family three: general vision-language models.** A whole page in, a sentence
out. The architecture is simpler than people expect and has three parts:

1. A **vision encoder** turns the image into a sequence of vectors.
2. A small **projector** — usually a two-layer network — maps those vectors into
   your language model's embedding space.
3. Your **language model** reads them exactly as if they were text tokens.

That is the whole thing. The projector is the only new part, and it is trained
in two stages: freeze both large models and train only the projector, so the two
learn a common language (cheap); then unfreeze and instruction-tune together.

Choose on one axis: **can it invent?** Family one cannot. Families two and three
can, and must be leashed (§6).

### 5. Choose a model you can actually run

The same 2026 Devanagari benchmark, on 300 **real** printed scans. Four of its
findings will save you a month each.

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

**(1) Clean benchmarks are worthless here.** On rendered text these ten models
sat between chrF++ 91 and 98. On the table above they span 76 points. If a
number was measured on synthetic Devanagari, discard it.

**(2) The specialised OCR models are the least safe choice.** DeepSeek-OCR and
Unlimited-OCR are purpose-built for document OCR and they come last, by a long
way — with 46% and 89% of pages producing runaway output. Worse, their reported
ordering on English and Chinese documents **reverses** on Devanagari.

**(3) Strong English OCR does not predict Indic OCR.** olmOCR-7B — the model
behind the olmOCR leaderboard — falls to 40.5. GPT-5.5, excellent on English
documents, drops to 58.5 and ties a classical engine from 2020.

**(4) The best thing you can run yourself is genuinely competitive.** The open
**Qwen3-VL-8B**, prompted to transcribe verbatim, reaches chrF++ 75.2 with a
median CER of 0.0, beats GPT-5.5, and fits on **one 24 GB GPU**. Not best
overall — and you cannot send an unlicensed corpus to an API anyway, so for this
project the closed column is a reference point, not an option.

:::{note} The honest caveat on that table
Those 300 real images are word- and short-phrase-level crops of historical
Sanskrit typeset scans, which disadvantages page-oriented models. The authors
say so. It does not explain the gap between Gemini and GPT-5.5, or between
Qwen3-VL and olmOCR, since those pairs sit in the same regime — but treat the
table as a ranking of robustness, not as your number. **Your** number comes
from §7, measured on your own pages.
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

Generative OCR has a failure that classical OCR does not. **It does not
misread. It invents.** Given a page it cannot parse, it will emit the same
phrase two hundred times, or produce fluent Sanskrit that is not on the page.

Look again at the `DeepSeek-OCR` row above: 89% of pages runaway, mean CER 112%.
Now the part that makes this genuinely dangerous — on *degraded* images the same
model had the **best median CER of any system tested** (1.5%), with a corpus
mean of 73.7%, because 2% of pages looped, one of them producing **71 times** the
reference length. The model is simultaneously the most accurate and the least
usable. A mean over that is not a summary, it is an artefact.

You cannot fix this by scoring afterwards. It has to be bounded when the text is
generated and flagged when it is written. `ocr_page.py` does three things:

1. **A character budget per line, taken from the image itself.** The page knows
   roughly how much text is on it: measure the horizontal extent of the ink,
   divide by a little over half the line height, and you have a ceiling. The
   model may not exceed it by more than 3×.
2. **No-repeat at generation time** (`no_repeat_ngram_size=8`, `do_sample=False`,
   `num_beams=1`), plus an after-the-fact check for a phrase repeating back to
   back.
3. **A script check.** Output that is not in the script you asked for is
   recorded as *drift*, not as error — the same distinction as
   [Step 20 §7](20-speech.md).

The smoke run uses a mock model that misbehaves on purpose, so you can watch all
three fire:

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

A flagged page is **written, not deleted** — with `flags` set, so it cannot
enter the corpus silently and you can go and look at it. And the provenance
block is the same one as Step 20: image hash, model id, tilt corrected,
`machine_generated: true`, `human_checked: false`, `rights_id`.

### 7. Score per akshara, not per code point

This is the part of the chapter that does something new.

One Devanagari letter-as-written — an **akshara** — is usually several Unicode
code points: a consonant, perhaps a nukta, perhaps a virama joining it to
another consonant, and a matra for the vowel. `क्षे` is four code points and one
akshara. So a code-point error rate **understates exactly the errors that matter
on a manuscript**: a dropped vowel sign costs one code point out of four and
scores 25% on a letter that a reader would simply call wrong.

You met this distinction in [Step 4](04-sanskrit-tokenizer.md), where counting
code points instead of graphemes broke the tokenizer. It is the same mistake,
and it has the same answer: **count the way a reader reads.** The benchmark
above names grapheme-aware scoring as a known limitation and future work.
`ocr_eval.py` is that scoring.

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

**Look at the `matras-gone` row.** Every vowel sign has been dropped. Code-point
CER says **16.7%** — a small problem. Akshara CER says **41.7%** — four wrong
letters out of ten, which is what a reader sees. If you report the first number,
you will ship a corpus with no vowels in it and a respectable-looking score.

**Report the median and the catastrophic rate, not the mean.** The `loop` row
alone drags the corpus mean to 191.8% while the median stays at 41.7%. The tool
says so out loud rather than letting you quote the average.

**The error categories tell you what to fix, which a single number never
does.** The taxonomy splits errors into *structural* (conjunct, matra, nukta —
the model does not understand how the script composes), *surface* (numerals,
punctuation — a normalisation rule, not a bigger model), and *look-alike*
(`ba`/`va`, `gha`/`dha`, `ma`/`bha`, `da`/`dha`, `ta`/`Ta` — confusions that are
visual and phonetic at once and recur across every system ever measured). The
published taxonomy found a clean split: **classical engines fail on the surface,
VLMs fail on the structure.** Which you have decides your next move:

| Dominant category | What it means | What to do |
|---|---|---|
| numeral, punctuation | a format difference, not a reading error | write the normalisation rule |
| look-alike | the letters are too few pixels apart | more pixels per line (§2), then a model that has seen this hand |
| conjunct, matra, nukta | the model is guessing at how the script composes | a different model, or fine-tune (§8) |
| catastrophic | the model is inventing | tighten the leash (§6) |

### 8. Train on your own hand — the realistic path

There is no good off-the-shelf model for Sanskrit manuscripts. Accept that early
and the path becomes obvious, and short:

1. **Transcribe 50 to 100 pages by hand**, in eScriptorium or any tool that
   keeps the line boxes with the text. This is the week that cannot be skipped
   and it is the whole asset.
2. **Train a line model on them** with Kraken. One scribe's hand is a far
   narrower problem than "Devanagari", which is why a small model on a small
   amount of your own data beats a large model on somebody else's.
3. **Use it to draft the next thousand pages**, and correct the drafts. Each
   correction round is new training data.
4. **Keep ALTO or PAGE XML**, not plain text, so the line boxes stay attached to
   the words and the transcription can always be checked against the pixels.

One more trick, with a sharp edge on it. **OCR post-correction** — a small
sequence-to-sequence model that maps noisy OCR output to clean text — works, and
only on the engine it was trained on. The benchmark fine-tuned ByT5-small (a
byte-level model, which suits character-level noise) on 6,000 real
(OCR-output, clean) pairs. It improved its own engine's chrF++ by 1.2 to 1.5 in
every condition, and applied to a different engine's output it was **neutral or
harmful** — because the error distributions differ. Post-correction must be
matched to one engine's mistakes. (It also had to be fed in chunks of at most 90
characters, or it looped: the same failure as §6, one level down.)

### 9. Keep the image beside the transcription

The transcription is a reading of the page, not a replacement for it. So:

- Store the **page image, the line boxes and the text together**, with the same
  id. IIIF is built for exactly this and gives you a citable region of a
  citable image.
- Record the **manuscript's identity** as carefully as the text: holding
  institution, shelfmark, folio number, script, estimated date, hand, and the
  rights row from §1.
- Keep the layers apart, as [Step 20 §10](20-speech.md) insisted: the primary
  text, the marginal gloss and the interlinear commentary on one folio are
  **three layers**, not one page of text. A scribe's correction is evidence
  about transmission, and merging it into the main text destroys that evidence
  permanently.
- Your transcription is **your own work**. You can license it as you like, and
  releasing it openly is how the next person does not have to redo your week.
  That is the contribution the field is actually short of.

### 10. Realistic scope

Building a small vision-language model on a small language model plus an
off-the-shelf vision encoder is a realistic weekend project, and
[`code/appendix-medical-xray/`](https://github.com/AmitXShukla/LLM/tree/main/code/appendix-medical-xray)
is the same encoder-and-head pattern, runnable, in one file.

Building a production OCR system for damaged palm-leaf manuscripts is not a
weekend project, and nobody has one. Scope accordingly: a narrow model on one
scribe's hand, measured honestly, is a real contribution. A general Indic
manuscript reader is a research programme.

:::{tip} ♻️ Reuse the runnable vision code
The transfer-learning and class-weighting pattern for 2D images is shown with a
tested file in the [medical appendix (🦴 X-ray)](24-medical.md):
[`code/appendix-medical-xray/`](https://github.com/AmitXShukla/LLM/tree/main/code/appendix-medical-xray).
It transfers directly to page and layout classification; only the head and the
training data change.
:::

---

## Where people usually get stuck

**They read a benchmark, pick the winner, and get a disaster.** The specialised
OCR models at the top of the document-parsing leaderboards came *last* on real
Devanagari — one of them producing runaway output on 89% of pages. Strong
English OCR does not predict Indic OCR, and clean rendered text does not predict
real scans. Measure on twenty of your own pages before you choose. It is an
afternoon, and it is the difference between a corpus and a mess.

Four more, in the order they bite:

- **Asking about DPI instead of pixels per line.** A page can be 600 DPI and
  still have 14-pixel lines (§2).
- **Cutting lines at the densest row**, which is the shirorekha, which deletes
  every matra without raising an error (§3).
- **Averaging CER over a corpus with runaway pages.** The mean is set by the
  worst 2%; report the median and the catastrophic rate (§7).
- **Reporting code-point CER on Devanagari**, which flatters a transcript that
  has lost its vowels (§7).

---

## You are ready to move on when

You can take one folio you have a recorded right to use, show it is sharp enough
to read, cut it into lines without losing ink, transcribe it with a model that
runs on your own machine, and state a **median akshara CER** measured against
twenty pages you transcribed by hand.

And when you can name which error category dominates — surface, structural, or
look-alike — because that is the sentence that tells you what to do next.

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
