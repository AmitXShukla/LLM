---
title: "Step 6 — Collect your data"
short_title: "6. Collect data"
---

# Step 6 — Collect your data 📚

**Goal:** build the biggest, cleanest Sanskrit corpus you can, count it with
your own tokenizer, and find out honestly how big that actually is.

---

## Why this step matters

This is not a preparation step. For a low-resource language, **this is the
project**. Everything else in this book is easier than this.

It is also the step where you discover the single most important fact about your
project — a number that decides your architecture, your training plan, and
whether [Step 9](09-training-run.md) or [Step 11](11-adapt-base-model.md) is
your real destination. Do not skip it, and do not guess the answer.

Most people guess. They assume more Sanskrit exists and that they simply have
not found it yet, and they spend three weeks building a training pipeline for a
corpus that will never arrive.

:::{tip} 🖥️ Read this chapter with the code open
Two files in
[`code/step-06-data-audit/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-06-data-audit):
```bash
pip install regex pypdf

# turn PDFs and text into one corpus, and report what failed
python prepare_data.py

# count what you have, against what you need
python token_budget.py --data ./data --tokenizer ../step-04-sanskrit-tokenizer/sanskrit_bpe.json
```
:::

---

## The shape of this chapter 🗺️

```{mermaid}
flowchart TD
    A["1️⃣ gather from<br/>every source"] --> B["2️⃣ record provenance<br/>as you go"]
    B --> C["3️⃣ count with YOUR<br/>tokenizer"]
    C --> D["4️⃣ compare against<br/>what you need"]
    D --> E{"5️⃣ face<br/>the number"}
    E -->|"enough"| F["Step 9<br/>train from scratch"]
    E -->|"not enough<br/>(this is you)"| G["Step 11<br/>adapt a base model"]
```

Steps 1 through 4 take a week. Step 5 takes ten seconds and decides the rest of
the book.

---

## 1 · Gather from every source you can find 🔍

- Sanskrit Wikipedia and Wikisource dumps
- Digital Sanskrit archives — GRETIL, SARIT, the Digital Corpus of Sanskrit
- Public-domain printed books
- The language splits of large web crawls
- Scanned books put through OCR, with all the noise that brings
- **Your own collection**, if you have one — this is your moat

See the [corpora appendix](appendix/corpora.md) for a working list.

:::{warning} 🧹 Half your PDFs will not be text
This is where real projects get stuck — not at the neural network. Half of real
Sanskrit PDFs are **scanned images** (which extract to almost nothing) or
**legacy non-Unicode fonts** (which extract to Latin-looking garbage like
`Ÿ‚Ÿàd`). Both need OCR. `prepare_data.py` measures the Devanagari ratio of every
file precisely so it can tell you which ones lied to you:

```text
Scanning 3 file(s) in ./data …
  sample_corpus.txt   devanagari=100.0%  chars_kept=845   [OK]
  gita_clean.txt      devanagari= 98.7%  chars_kept=41210 [OK]
  old_manuscript.pdf  devanagari=  2.3%  chars_kept=11    [⚠ LOW]
```
:::

---

## 2 · Record where every single file came from 🧾

Source, date, licence, and how you got it. Do this **while** you collect, not at
release time.

```text
data/
├── gretil/
│   ├── SOURCE.md          # url, date pulled, licence, how
│   └── *.txt
├── wikisource/
│   ├── SOURCE.md
│   └── *.txt
└── my-scans/
    ├── SOURCE.md
    └── *.txt
```

Reconstructing this later is miserable, and without it you cannot legally
release anything. The folder structure above also does a second job for free:
`token_budget.py` and the [Step 7](07-clean-data.md) splitter both group by the
parent folder, so "one folder per source" is what makes source-level splitting
work later.

---

## 3 · Count your tokens — with *your* tokenizer 🔢

Use your [Step 4](04-sanskrit-tokenizer.md) tokenizer, not a general-purpose
one. The numbers differ by two to three times, and yours is the one that governs
your training run.

```python
def load_tokenizer(path):
    """Your Step 4 BPE if you have it; the grapheme fallback if you don't."""
    if path:
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(path)
        return ("step-4 BPE", lambda t: len(tok.encode(t).ids))
    return ("grapheme fallback", lambda t: len(regex.findall(r"\X", t)))
```

And count **deduplicated** tokens, not raw ones:

```python
h = hashlib.sha256(text.encode()).hexdigest()
if h not in seen:
    seen.add(h)
    uniq_toks += n                # only unique documents count
```

:::{important} 🔑 Raw token counts are a lie you tell yourself
The same verse appears across a dozen Sanskrit sources. The Bhagavad Gita is on
GRETIL, on Wikisource, on half a dozen devotional sites, and in three of the PDFs
you scanned — often byte-identical. Counting it six times inflates your headline
number and changes nothing about what your model can learn.

The exact-duplicate pass above is the cheap version.
[Step 7](07-clean-data.md) does near-duplicate removal, which for Sanskrit
usually removes considerably more than exact matching does. Expect your honest
number to fall again after Step 7.
:::

---

## 4 · Compare against what you need 📊

A rough rule of thumb: a useful model wants somewhere between **5 and 20 tokens
of training data for every parameter it has**. The low end is "you can get away
with it"; the high end is roughly where results stop improving.

| Model size | Tokens wanted |
|---|---|
| 100 million parameters | 0.5 to 2 billion |
| 500 million parameters | 2.5 to 10 billion |
| 1 billion parameters | 5 to 20 billion |
| 7 billion parameters | 35 to 140 billion |

```python
BUDGET_LOW, BUDGET_HIGH = 5, 20

for label, params in SIZES:
    lo, hi = params * BUDGET_LOW, params * BUDGET_HIGH
    shortfall = lo / uniq_toks
    ...
```

---

## What you should see ▶️

```bash
python token_budget.py --data ./data --tokenizer ../step-04-sanskrit-tokenizer/sanskrit_bpe.json
```

Here is the tool run on a small sample, so you can see the shape of the output:

```text
tokenizer: grapheme fallback
documents: 3  (2 unique after exact dedup)
characters: 9,720
tokens (raw):        5,165
tokens (deduped):    3,405   <- the honest number

what different model sizes want:
   model        tokens wanted     you have    shortfall
--------------------------------------------------------
    100M        500.0M - 2.0B         3.4K     146,843x
    500M         2.5B - 10.0B         3.4K     734,214x
      1B         5.0B - 20.0B         3.4K   1,468,429x
      7B       35.0B - 140.0B         3.4K  10,279,001x
```

Note the first two lines already doing useful work: three documents went in, two
came out, because the Gita was collected twice from two different sites. That is
a third of the corpus gone before any real cleaning, on a corpus of three files.

Now run it on everything you have gathered. The `shortfall` column will still be
a number with commas in it. That is the whole point of this chapter.

---

## 5 · Face the number 😮

You will almost certainly find that all the clean Sanskrit text in the world adds
up to far less than the smallest row in that table. Perhaps a few hundred million
tokens, and much of that repeated across sources.

:::{important} 🧠 This is the most important discovery in the book
It is not a failure of your search. It is the actual state of the world.

Every ancient and low-resource language has this problem. Even well-digitised
ones — Latin, Ancient Greek, Sanskrit — have corpora in the millions to low
billions of tokens at best. That is plenty for *specialisation* and nowhere near
enough for from-scratch pretraining of a capable model.

This changes what you should build. It is why [Step 11](11-adapt-base-model.md)
exists, and it is why the successful low-resource models you can find were almost
all built by adapting a strong base model rather than starting from random
weights.
:::

```{mermaid}
flowchart LR
    A["your honest<br/>token count"] --> B{"vs. 5x params"}
    B -->|"≥"| C["pretrain from scratch<br/>Step 9"]
    B -->|"< by 10x"| D["continued pretraining<br/>on a base model"]
    B -->|"< by 100x+<br/>(Sanskrit)"| E["adapt + fine-tune<br/>Step 11 ✅"]
```

Sanskrit lands firmly in the right-hand branch, and knowing that on day seven
instead of day seventy is worth more than any other single thing in Part 2.

---

## 6 · Do the same for Urdu ☪️

You will find much more text, and much of it much dirtier. A different problem
needing different solutions.

Run the same two scripts. Expect the raw number to look encouraging and the
deduplicated number to fall hard — Urdu web text is heavily syndicated, with the
same news articles republished across dozens of sites. Then expect
[Step 7](07-clean-data.md) to take another large bite for quality.

The useful comparison is not "which language has more text" but **which language
has more text per unit of cleaning effort.** Write both numbers down.

---

## 7 · Write down your answer to one question ✍️

**What do you actually want this model to do?**

Not "understand Sanskrit". Something you could test:

- Translate classical texts into English faithfully?
- Split sandhi and parse grammar?
- Answer questions about a specific body of texts?
- Generate text in a particular classical style?
- Check and correct metre?

Your answer changes your data mix, your evaluation, and your architecture. A
vague answer here produces a vague model later.

:::{tip} 🎯 Do this *after* the count, not before
The count constrains the answer. "Translate all of classical Sanskrit" is not
available to you at a few hundred million tokens; "split sandhi reliably in one
genre" very much is. Ambition survives contact with the number better when the
number comes first.
:::

---

## Where people usually get stuck

**Assuming more data exists and that they just have not found it yet.** Do the
count. Trust the count. The count is the plan.

**Counting raw tokens.** Your corpus is smaller than it looks, and the gap
between the raw and deduplicated numbers is the single best early predictor of
how much [Step 7](07-clean-data.md) work is ahead of you.

**Counting with a general-purpose tokenizer.** Off by two to three times, in the
direction that flatters you.

**Collecting for a month before counting once.** Count on day two, with whatever
you have. The number will already tell you which branch of the diagram you are
on, and everything after that is refinement.

**Leaving provenance for later.** There is no later. There is only a folder of
files you cannot legally publish.

---

## You are ready to move on when

You have a deduplicated token count for both languages, produced with your own
tokenizer, you believe it, and you have written one clear sentence saying what
your model is for.

You should also be able to say which branch of the decision diagram you are on,
and why.

---

:::{seealso} 📚 Go deeper
- [Corpora appendix](appendix/corpora.md) — where to find text
- [Step 4](04-sanskrit-tokenizer.md) — the tokenizer you must count with
- [Step 7](07-clean-data.md) — turning the pile into a corpus you trust
- [Step 11](11-adapt-base-model.md) — what to do about the number you just found
- [Should you build from scratch at all?](appendix/scratch-or-finetune.md)
- 📄 The files: [`prepare_data.py`](https://github.com/AmitXShukla/LLM/blob/main/code/step-06-data-audit/prepare_data.py) and [`token_budget.py`](https://github.com/AmitXShukla/LLM/blob/main/code/step-06-data-audit/token_budget.py)
:::
