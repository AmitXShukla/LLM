---
title: "Step 10 — Test it honestly"
short_title: "10. Evaluation"
---

# Step 10 — Test it honestly 🔬

**Goal:** find out whether your model is actually any good — with a test suite
you built, that a stranger could re-run, that does not flatter you.

---

## Why this step matters

A falling loss curve does not mean a good model.

This step separates a real project from a demo. It is also, for Sanskrit and
Urdu, mostly unexplored ground — which means the work you do here may be more
valuable to other people than your model.

The characteristic failure of a small model on a rich language is **fluent
nonsense**: output that has the right shapes, the right rhythm, and no meaning.
Your loss curve cannot see it. Perplexity cannot see it. A human sees it in
about four minutes, and a rule-based checker sees it instantly.

:::{tip} 🖥️ Read this chapter with the code open
Two files in
[`code/step-10-evaluation/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-10-evaluation):
```bash
pip install torch regex

python perplexity.py                     # the tokenizer trap, demonstrated
python perplexity.py --ckpt ../step-09-training/run/best.pt --text held_out.txt

python sanskrit_evals.py                 # scan the built-in verses
python sanskrit_evals.py --grade predictions.jsonl
```
:::

---

## The shape of this chapter 🗺️

```{mermaid}
flowchart TD
    A["📉 loss curve"] --> B["1️⃣ perplexity<br/>(sanity check only)"]
    B --> C["2️⃣ bits per char<br/>(comparable) 🔑"]
    C --> D["3️⃣ rule-based tasks<br/>metre, sandhi ✅"]
    D --> E["4️⃣ LLM judge<br/>(fast, biased)"]
    E --> F["5️⃣ human review<br/>(slow, decisive) 👤"]
```

Cheap and weak at the top; expensive and decisive at the bottom. Use all five.
Trust the bottom two.

---

## 1 · Perplexity, and the trap 📐

Perplexity roughly means "how surprised is the model by this text". It is
`exp(average cross-entropy)`, so it is your training loss wearing a different
hat. Lower is better. It is easy to compute and a genuinely useful sanity check.

It is also, used carelessly, worse than useless:

:::{important} 🔑 Perplexity is per **token**, not per language
A model with a bigger vocabulary shows lower perplexity while being no better,
because each of its tokens carries more text. **Comparing perplexity across
tokenizers is not comparing models — it is comparing tokenizers, badly.**
:::

The fix is to normalize by something the tokenizer cannot change:

```python
def perplexity(loss_per_token):
    return math.exp(loss_per_token)


def bits_per_char(loss_per_token, n_tokens, n_chars):
    """Cross-entropy comes out in nats, so divide by ln 2 for bits. Then
    rescale from 'per token' to 'per character' by the compression ratio.
    Nothing here depends on the vocabulary, which is the point."""
    return (loss_per_token / math.log(2)) * (n_tokens / n_chars)
```

`perplexity.py` demonstrates the trap by training two *identical* models — same
seed, same architecture, same steps — on the same text with two different
tokenizers:

```text
tokenizer      vocab   tokens     loss   perplexity   bits/char
--------------------------------------------------------------
codepoint         39     4128   2.6454        14.09      3.8166
grapheme          79     2220   2.7891        16.27      2.1640

lowest perplexity: codepoint
lowest bits/char:  grapheme

The two metrics disagree, and bits/char is the one telling the truth.
```

The code-point model "wins" on perplexity because it only ever chooses between
39 options — an easier question, asked more times. On the measure that counts,
it is worse by nearly a factor of two.

If you report only perplexity, you will pick the wrong model and never know.

---

## 2 · Accept that the benchmarks you need do not exist 🕳️

Most multilingual benchmarks for these languages are machine translations of
English benchmarks. They test translation quality as much as language ability.
For classical Sanskrit specifically, there is very little that tests what you
actually care about.

That is not a reason to skip evaluation. It is the reason this chapter is
mostly about building your own.

---

## 3 · Build tests around the parts of your language that have rules ✅

This is the highest-value idea in the chapter, and it is the
[Panini advantage](intro.md) cashed out as a test set instead of a model.

**Metre is fully rule-based**, which means it is fully checkable — no human in
the loop, no LLM judge, no argument about what counts as correct. A line either
scans or it does not.

### The weight rules

```text
A syllable is GURU (heavy) if
   - its vowel is long (आ ई ऊ ॠ ए ऐ ओ औ and their matras), OR
   - it is followed by anusvara (ं) or visarga (ः), OR
   - two or more consonants follow before the next vowel
Otherwise it is LAGHU (light).
```

### The one implementation detail that matters

```python
for n, s in enumerate(syls):
    stop = syls[n + 1]["after"] if n + 1 < len(syls) else len(text)
    between = text[s["after"]:stop]
    s["nasal"] = any(c in (ANUSVARA, VISARGA, CANDRABINDU) for c in between)
    # Two or more consonants before the next vowel = a conjunct = heavy.
    s["conjunct"] = sum(1 for c in between if c in CONSONANTS) >= 2
```

Note that we count consonants **between two vowels**, not within an orthographic
syllable. In `धर्म` the `र्` is written attached to `म`, but for metre it closes
the *previous* syllable — `dhar-ma`, heavy then light. Get this wrong and every
conjunct in your corpus scans incorrectly.

:::{note} 🔤 This is the opposite unit from Step 4
[Step 4](04-sanskrit-tokenizer.md) told you grapheme clusters were the right
unit, and they were — for tokenization. Here they are wrong, because metre cares
about what comes *after* a syllable, across the cluster boundary. So this
scanner walks code points.

The right unit depends on the question. That is worth more than either answer.
:::

### The anustubh check

An anustubh (shloka) has four padas of eight syllables. Within each pada:
syllable 5 is laghu, syllable 6 is guru, and syllable 7 is guru in odd padas and
laghu in even ones. That is the whole metre, and it covers most of the Ramayana,
most of the Mahabharata, and the Bhagavad Gita.

---

## What you should see ▶️

```bash
python sanskrit_evals.py
```

```text
Gita 1.1a-b:  धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः
   धG  र्मG  क्षेG  त्रेG  कुL  रुG  क्षेG  त्रेG  सL  मL  वेG  ताG  युL  युG  त्सL  वG
   pada 1  GGGGLGGG  OK
   pada 2  LLGGLGLG  OK
   valid anustubh: True

deliberately broken:  विद्या विद्या विद्या विद्या
   विG  द्याG  विG  द्याG  विG  द्याG  विG  द्याG
   pada 1  GGGGGGGG  BAD syllable 5 should be laghu
   valid anustubh: False
```

Check one syllable by hand and you will trust the rest. `कु` in
`कुरुक्षेत्रे` is short *u* followed by a single `र` — laghu. The next syllable
`रु` is short *u* followed by `क्ष`, two consonants — guru. That is exactly what
the scanner printed, on the opening line of the Gita, with no model involved.

:::{important} ✅ An eval must state its own limits
```text
Subhashita:  विद्या ददाति विनयं विनयाद्याति पात्रताम्
   pada 1  GGLGLLLG  BAD syllable 6 should be guru; syllable 7 should be guru
                          note: odd pada — may be a licensed vipula variant (not checked)
```
A famous, perfectly good verse is flagged BAD — and the note explains why. What
the scanner checks is the **pathya** form. Odd padas are also allowed several
licensed variants (the *vipulas*) that it does not model, so a failure in an odd
pada means "not pathya", which is a weaker claim than "not valid Sanskrit".

Left unstated, that gap becomes a wrong number in someone else's paper. **An
evaluation that hides its limits is a trap for whoever uses it next.** Print the
caveat in the output, not just in the README.
:::

### Grading a model's answers

```bash
python sanskrit_evals.py --grade predictions.jsonl
```

```text
  MISS [metre] विद्या विद्या विद्या विद्या  truth=False said=True
  MISS [sandhi] विद्यार्थी  want='विद्या अर्थी' got='विद्य अर्थी'
  MISS [completion] विद्या ददाति विनयं  exact=False scans=False

task              n   accuracy
------------------------------
completion        2       50%
metre             3       67%
sandhi            3       67%
```

Every miss is printed with its detail, because an aggregate you cannot drill into
is a number you cannot act on. Note the third one: the completion was both wrong
*and* unmetrical, which tells you something an exact-match score alone would not.

---

## 4 · More tasks worth building 🛠️

Good Sanskrit tasks, all mechanically checkable:

- **Sandhi splitting.** Give a joined form, ask for the parts.
- **Compound splitting.** Break a samasa into its members.
- **Grammatical agreement.** Which form is correct in this sentence?
- **Metre.** Implemented above.
- **Verse completion.** Complete a verse from a known text, check against the
  real one — and check that it scans.
- **Faithful translation.** Into English or Hindi, scored by someone who knows
  both. Not mechanical, and worth it anyway.

Good Urdu tasks:

- Correct reading of a word with unwritten short vowels, given context
- Roman Urdu to Urdu script conversion
- Formal versus informal register
- Poetry metre, which Urdu also has strict rules for

:::{tip} 🎯 These tests are worth more than your model
Your model will be superseded within the year. A careful, native-checked
evaluation set for classical Sanskrit will still be useful in ten years. Release
it separately, release it early, and version it.
:::

---

## 5 · Use an LLM as a judge carefully ⚖️

Having a large model score your outputs is fast and useful. It also has known
biases:

- It prefers longer answers
- It prefers whichever answer it saw first
- It prefers text that sounds like its own writing

For Sanskrit there is a fourth, and it is worse: the judge is *also* bad at
Sanskrit. You are asking a model that produces grammatically wrong Sanskrit to
grade grammatically wrong Sanskrit. Never use it as your only measure, and
calibrate it against your rule-based tasks before you trust it on anything else.

---

## 6 · Do human evaluation 👤

Even 30 examples reviewed by one person who genuinely knows the language will
teach you more than 3,000 automatic scores.

For Sanskrit this usually means finding a scholar. It is worth the effort. In
philosophical and religious material, a **confident wrong answer is much more
costly than an uncertain one**, and only a human will catch the difference — a
rule checker will happily pass a metrically perfect statement that is
theologically absurd.

---

## 7 · Check you did not break the base model 🧠

If you came from [Step 11](11-adapt-base-model.md), also re-run general
benchmarks. A model that got much better at Sanskrit and much worse at
everything else has not been improved; it has been damaged in a direction you
were not measuring. See the note on catastrophic forgetting there.

And re-read your [Step 7](07-clean-data.md) contamination log before you believe
any number on this page. If your test verses were in the training data, every
score here is fiction.

---

## 8 · Evaluate for a business: before vs. after, same test set 💼

:::{tip} 🎥 Watch along — Season 2
Every Season 2 episode ends with the table this section builds —
[Tamil, Telugu and Kannada — LoRA for business](https://www.youtube.com/watch?v=oOaGbzcWxDE&list=PLLD6UcH5FLEs)
is the clearest example: three languages, one eval set, before and after.
:::

A client does not buy "it feels better". They buy a sentence like *"intent
accuracy went from 52% to 91% on 300 held-out tickets"*. Getting there takes
four habits.

**1. Decide how to grade before you train.** Each Season 2 test item lists its
own checks in `meta.checks`. The grading code is
[`code/season-2/common/metrics.py`](https://github.com/AmitXShukla/LLM/blob/main/code/season-2/common/metrics.py),
written without extra libraries so you can explain every line:

| Check | What it measures | Scale |
|---|---|---|
| `chrf` | how close the answer is to the approved answer, by character pieces; robust to sandhi, agglutination and spelling variants, where word-based scores break | 0–100 |
| `script:auto` → `right_script` | at least 70% of the reply's letters are in the expected script (Latin brand names like "UPI" are allowed) | pass / fail |
| `json:intent,priority` | the reply is valid JSON, and each listed field matches | pass / fail per field |
| `citation` | the chapter.verse in the approved answer appears in the reply (Devanagari digits allowed) | pass / fail |
| `escalate` / `not_found` | the tag appears **exactly** when it should; a missing hand-off and a needless one both fail | pass / fail |

**2. Score every contender on the same file.** The frontier API, the base
model and your fine-tuned model each go through `evaluate.py`, which saves
every answer (`answers.jsonl`) and the averages (`summary.json`). Read the
answers, not only the averages: that is where you find the bug.

**3. Report per language.** `report.py --by-lang` prints one table per language
code. The overall average hides the failure that matters, for example a model
that is fine in Tamil script and poor in romanized Kannada.

**4. Print n and stay honest.** Every table includes the number of test items.
Twelve tickets is a pilot, not a proof. Say so on camera and in the proposal,
and say which numbers did **not** improve.

```bash
python common/evaluate.py --episode ep04-dravidian --name base-qwen3-4b \
    --backend hf --model Qwen/Qwen3-4B-Instruct-2507
python common/evaluate.py --episode ep04-dravidian --name tuned-qwen3-4b \
    --backend hf --model Qwen/Qwen3-4B-Instruct-2507 --adapter ep04-dravidian/adapters/qwen3-4b
python common/report.py --episode ep04-dravidian --by-lang
```

---

## Where people usually get stuck

**Reporting only perplexity, because it is easy, and never finding out that the
model produces fluent nonsense.** Perplexity will not show it to you. A human
will, in about four minutes.

**Ranking models by perplexity across different tokenizers.** Demonstrated
above. Report bits per character.

**Building an eval and not stating its limits.** Your pathya-only checker will be
used by someone as a general metre validator unless you say otherwise, loudly, in
the output.

**Evaluating on data that was in training.** Step 7 exists for this. Check the
log, do not assume.

**Reporting accuracy without n.** 67% of three items is not 67%. Print n next to
every number, always.

**Waiting until the model is finished to build the eval.** Build it in
[Step 6](06-collect-data.md), before you have anything to grade. An eval built
after the fact tends to test what your model happens to do well.

---

## You are ready to move on when

You have a small evaluation suite you built yourself, honest numbers from it with
n reported next to each, bits per character rather than raw perplexity, and at
least one human review from someone who knows the language.

A good test: hand your eval set and grading script to a stranger. If they can run
it and get your numbers, you have an evaluation. If they cannot, you have a
demo.

---

:::{seealso} 📚 Go deeper
- [Step 4](04-sanskrit-tokenizer.md) — why the right unit depends on the question
- [Step 7](07-clean-data.md) — why contamination checking mattered
- [Step 9](09-training-run.md) — the loss curve this chapter refuses to trust
- [Step 15](15-panini-neurosymbolic.md) — rule-based checking taken all the way
- 📄 The files: [`perplexity.py`](https://github.com/AmitXShukla/LLM/blob/main/code/step-10-evaluation/perplexity.py) and [`sanskrit_evals.py`](https://github.com/AmitXShukla/LLM/blob/main/code/step-10-evaluation/sanskrit_evals.py)
:::
