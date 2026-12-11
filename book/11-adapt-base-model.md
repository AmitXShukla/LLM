---
title: "Step 11 — Adapt a large open model"
short_title: "11. Adapt a base model"
---

# Step 11 — Adapt a large open model

**Goal:** get a genuinely useful model, in Sanskrit or in any Indian language,
by starting from someone else's trained model.

::::{tip} 🎥 Watch along — Season 2
This chapter is the backbone of
[**Season 2**](https://www.youtube.com/playlist?list=PLLD6UcH5FLEs) on YouTube.
[Build vs. buy](https://www.youtube.com/watch?v=g3RuXoGBA7I&list=PLLD6UcH5FLEs) and
[small model vs. GPT API](https://www.youtube.com/watch?v=Er5a9taRE14&list=PLLD6UcH5FLEs) ask
*whether* to adapt a small model at all; the next three apply this chapter's
recipe to [Hindi insurance support](https://www.youtube.com/watch?v=_TPl60C-t4g&list=PLLD6UcH5FLEs),
[Roman Urdu banking](https://www.youtube.com/watch?v=oaXz2XAp1Oo&list=PLLD6UcH5FLEs) and
[Tamil, Telugu and Kannada triage](https://www.youtube.com/watch?v=oOaGbzcWxDE&list=PLLD6UcH5FLEs).
Code: [`code/season-2/`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2).

:::{iframe} https://www.youtube.com/embed/_TPl60C-t4g
:width: 100%
The recipe below, start to finish, on a Hindi health-insurance support bot.
:::
::::

---

## Why this step matters

In [Step 6](06-collect-data.md) you learned there is not enough Sanskrit text
to train a strong model from zero. This step is the answer to that problem.

Think of it like this. Training from scratch is raising a child from birth: it
needs years of input before it can hold a conversation. Adapting a trained
model is teaching a new language to an educated adult. They already know how
the world works, how to reason, and how to answer a question. You only have to
teach them Sanskrit.

:::{important} This is not cheating
It is how essentially every credible low-resource language model has actually
been built. The successful examples — for Sanskrit, for Kazakh, for Latin, for
Ancient Greek — almost all use continued pretraining and vocabulary extension
on a strong base model, not random initialization.

If you only do one thing from this book, do this step.
:::

### Two ways to adapt, and which one you need

People say "fine-tuning" for two different jobs. Mixing them up is the most
common planning mistake in this whole area.

| | **Teach knowledge** | **Teach behaviour** |
|---|---|---|
| What changes | what the model *knows*: a language, a vocabulary, a body of texts | how the model *acts*: format, tone, rules, when to say "I don't know" |
| Data | lots of raw text (millions of words) | a few hundred to a few thousand question → answer pairs |
| Method | continued pretraining, often with tokenizer surgery | supervised fine-tuning (SFT), almost always LoRA |
| Example | make a model genuinely better at classical Sanskrit | make a model answer insurance questions only from the policy, in Hinglish, and escalate complaints |
| Where in this chapter | sections 1–7 below | the code walkthrough and the Season 2 section at the end |

**Most business work is the second kind.** A strong modern base model already
knows Hindi, Urdu or Tamil well enough. What it lacks is *your client's rules*.
That is why every Season 2 episode uses LoRA on a few dozen to a few thousand
examples, not continued pretraining.

**Classical Sanskrit is often the first kind.** Base models know far less of
it, so sections 1–7 matter. Many real projects do both: knowledge first, then
behaviour on top.

---

## What you do

### 1. Choose a base model

In this order of importance:

**Licence first.** Apache 2.0 and MIT are the most permissive. Some licences
restrict commercial use, or add user-count limits, or restrict using outputs to
train other models. Read the actual text, not the summary.

**Existing coverage of your language second.** Some model families already
handle Indic scripts far better than others. Test before you commit: run your
[Step 3](03-tokenizers.md) fertility script on the candidates, and try a few
Sanskrit prompts.

**Size third.** For *knowledge*, pick the largest you can comfortably fine-tune
with your hardware. On a 128 GB unified-memory machine, a 7B to 14B model with
QLoRA is very comfortable. For *behaviour* on a narrow business task, start
small: a 4B model is often enough, and it is cheaper and faster to serve
forever after. Move up only if your evaluation says so.

Candidates worth testing when this was written (late 2026):

| Model family | Sizes to try | Why |
|---|---|---|
| Qwen3 | 4B, 8B | strong multilingual base, easy to LoRA, Apache 2.0 |
| Gemma 3 | 4B, 12B | good Indic coverage; check the Gemma licence terms |
| Sarvam (`sarvamai/sarvam-30b`) | 30B mixture-of-experts | built for Indian languages, Apache 2.0; a strong *baseline* and *teacher* even if you fine-tune something smaller |

:::{warning} Do not trust any list of "best models"
The specific best model changes every few months, including any list in this
book. Check current leaderboards, then test the candidates yourself on Sanskrit.
:::

### 2. Measure the base model first

Run your [Step 10](10-evaluation.md) tests on it **before** you change
anything.

This is your baseline. Without it you will never know whether you helped.
People skip this constantly and then cannot answer the only question that
matters.

For business work, measure **three** contenders on the same test set: a
frontier API, the base small model, and (later) your fine-tuned small model.
`code/season-2/common/evaluate.py` scores all three the same way, and
`report.py` puts them in one table. If the base model is already good enough,
stop: there is no project, and telling the client so is worth more than an
invoice.

### 3. Do tokenizer surgery

The base model's tokenizer probably shreds Sanskrit. Fix it:

1. Add your [Step 4](04-sanskrit-tokenizer.md) Sanskrit tokens to its
   vocabulary.
2. Make the embedding table and the output layer bigger to fit them.
3. **Initialize the new embeddings properly.**

That third point deserves emphasis. Do not use random values. Set each new
token's embedding to the **average of the embeddings of the old pieces that
used to make up that token**.

Example: if your new token is `तस्मात्` and the old tokenizer broke it into four
pieces, average those four embeddings and use the result.

This one detail makes a very large difference to how quickly training
stabilises, and it is skipped constantly.

### 4. Run continued pretraining

Train on your clean Sanskrit corpus with the ordinary next-token objective.

Use a **much lower learning rate** than [Step 9](09-training-run.md). You are
adjusting a trained model, not building one. A good starting point is near the
minimum learning rate the base model finished its own pretraining at, then
cosine decay from there.

On a 128 GB machine, QLoRA on a 7B model makes this run in hours rather than
days. Tools like Unsloth roughly double the speed and halve the memory compared
to a plain setup.

### 5. Mix in replay data

Include some general text from the original distribution — perhaps 5 to 30
percent of your batches.

This is what stops the next problem.

### 6. Measure catastrophic forgetting

**Catastrophic forgetting** is when the model gets better at Sanskrit while
getting worse at everything else.

It is easy to cause and easy to miss, because you are only looking at your
Sanskrit numbers.

Re-run general benchmarks after training. If reasoning and maths fell off a
cliff, raise your replay percentage and try again.

### 7. Decide: full fine-tune, LoRA, or QLoRA

- **Full** — updates every weight. Best quality, most memory.
- **LoRA** — freezes the model and trains small add-on matrices. Like adding a
  thin removable layer instead of repainting the house.
- **QLoRA** — LoRA on top of a compressed model. Cheapest.

For continued pretraining, where you *are* teaching genuinely new knowledge,
full fine-tuning is better if you can afford it. LoRA with a high rank is a
reasonable compromise. This is the opposite of the advice in
[Step 12](12-instruction-tuning.md), and the reason is worth understanding: new
knowledge needs more capacity than new behaviour.

:::{note} What the LoRA target names mean
When you configure LoRA you choose which matrices to adapt:

- `q_proj`, `k_proj`, `v_proj` — the query, key, and value projections inside
  attention. You built these by hand in [Step 1](01-build-transformer.md).
- `o_proj` — the output projection after attention.
- `gate_proj`, `up_proj`, `down_proj` — the three matrices of the SwiGLU
  feed-forward block from [Step 8](08-modern-architecture.md).

This is why Steps 1 and 8 were worth doing. These are not opaque strings. You
know exactly what each one does.
:::

---

## Where people usually get stuck

**Randomly initializing the new embeddings**, then wondering why the model
produces garbage for the first several thousand steps and never fully recovers.

---

## You are ready to move on when

Your adapted model beats the base model on your Sanskrit tests, without losing
much of its general ability.

---

:::{seealso} Related
- [Step 6](06-collect-data.md) — why you are here
- [Step 4](04-sanskrit-tokenizer.md) — the tokenizer you are grafting on
- [Should you build from scratch at all?](appendix/scratch-or-finetune.md)
:::

---

## 🧑‍💻 The complete fine-tuning script, explained

Full files: [`code/step-11-adapt-base-model/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-11-adapt-base-model) (`01_make_dataset.py`, `02_finetune_lora.py`, `03_chat.py`). Start with the safe dry run: `python 02_finetune_lora.py --dry-run` builds everything and downloads nothing.

:::{note} 🎓 The one-sentence difference from Part 1
[Steps 1–9](01-build-transformer.md) were **pretraining** — learning the language
from scratch. This is **fine-tuning** — taking a model that *already* knows
language and teaching it a *behaviour*. You're no longer teaching Sanskrit; you're
teaching "when asked to translate, translate." The heavy lifting was already paid
for by whoever pretrained the base.
:::

### 🧩 The big idea: LoRA (why this fits on one machine)

Fine-tuning *all* of a billion weights needs a cluster (weights + gradients +
optimizer state ≈ 4× the model). **LoRA** freezes every original weight `W` and,
beside it, trains two skinny matrices `A` and `B` whose low-rank product is added
to `W`. You train **well under 1%** of the parameters.

```{mermaid}
flowchart LR
    X([input x]) --> W["W · x — ❄️ FROZEN"]
    X --> A["A · x — down-project rank r 🔥"]
    A --> B["B · A·x — up-project 🔥"]
    W --> P((＋))
    B --> P
    P --> Y([output = W + B·A])
```

Why does something so small work? Because *adapting behaviour* doesn't require
rewriting what the model knows — it only needs to steer it in a few directions,
and that steer is low-rank.

```python
from peft import LoraConfig
lora = LoraConfig(
    r=16,                          # adapter capacity (8–32 typical)
    lora_alpha=32,                 # effective strength ≈ alpha / r
    lora_dropout=0.05,
    bias="none", task_type="CAUSAL_LM",
    target_modules="all-linear",   # robust across Qwen / Gemma / Llama / Sarvam
)
```

### 🗜️ QLoRA: load the frozen base in 4-bit

The base is never updated, so why store it at full precision? QLoRA quantizes it
to 4-bit (`nf4`), cutting its memory ~4×, while the adapters stay in bf16.

```python
import torch
from transformers import BitsAndBytesConfig
qlora = BitsAndBytesConfig(
    load_in_4bit=True, bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,   # bf16 compute — never fp16 on Blackwell
)
```

### 🎯 The training config — and the loss that matters

The SFT loss is the **exact same next-token cross-entropy** you used in
[Step 9](09-training-run.md) — with one addition: `completion_only_loss=True`
*masks the prompt tokens*, so the model is graded only on producing the answer,
not on re-typing the question.

```python
from trl import SFTConfig, SFTTrainer
cfg = SFTConfig(
    output_dir="./adapter", num_train_epochs=3,
    per_device_train_batch_size=2, gradient_accumulation_steps=8,  # effective batch = 16
    learning_rate=2e-4,            # LoRA tolerates a higher LR than full fine-tuning
    lr_scheduler_type="cosine",
    warmup_steps=0.03,             # a float < 1 = fraction of all steps
                                   # (Transformers 5 removed warmup_ratio)
    max_length=1024,
    completion_only_loss=True,     # ← score the answer, not the parroted question
    gradient_checkpointing=True,   # trade a little compute for a lot of memory
    bf16=True, report_to="none",
)
```

### 🚂 Load base + train (the whole thing)

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
model = AutoModelForCausalLM.from_pretrained(
    "Qwen/Qwen2.5-1.5B-Instruct", quantization_config=qlora,
    dtype=torch.bfloat16, device_map="auto")

trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds,
                     peft_config=lora, processing_class=tok)
trainer.model.print_trainable_parameters()   # sanity: should read WELL under 1%
trainer.train()
trainer.save_model("./adapter")               # saves ONLY the tiny adapter (~tens of MB)
```

:::{important} ✅ Prove the LoRA actually attached
`print_trainable_parameters()` should show a fraction of a percent. If it says
~100%, the adapter didn't attach (you forgot `peft_config`, or targeted the wrong
modules). Always eyeball this line.
:::

:::{caution} 🧪 Honest expectation on a tiny dataset
On 15 examples, `03_chat.py --compare` may show the base and tuned models looking
almost identical. That's not a bug — it's the same lesson as Part 1: **the model
isn't the bottleneck, the data is.** The real work is scaling your instruction set
to a few hundred hand-checked pairs.
:::

:::{seealso} 📚 Follow-along resources
- 🚀 Teaching notes (base vs instruct, LoRA, SFT, DPO): [`docs/notes/weekend2-finetuning-teaching.md`](https://github.com/AmitXShukla/LLM/tree/main/docs/notes/weekend2-finetuning-teaching.md)
- 🗺️ Architecture diagrams: [`docs/notes/finetuning-architecture-diagram.md`](https://github.com/AmitXShukla/LLM/tree/main/docs/notes/finetuning-architecture-diagram.md)
- 📘 Deep dive (58-page PDF): [`docs/reports/fine-tuning-foundation-models.pdf`](https://github.com/AmitXShukla/LLM/tree/main/docs/reports/fine-tuning-foundation-models.pdf)
:::

---

## 💼 Season 2: the same recipe, for a paying client

The code above teaches the mechanics on 15 Sanskrit examples. Season 2 wraps
the same three ideas (frozen base, small LoRA adapter, loss on the answer only)
into one loop you can run for any client, in any language:

```{mermaid}
flowchart LR
    A[client data<br/>FAQ, tickets, CSV] --> B[seed JSONL<br/>reviewed by a native speaker]
    B --> C[make_dataset.py<br/>validate + leakage guard]
    C --> D[evaluate.py<br/>BASELINE]
    C --> E[train_lora.py<br/>LoRA / QLoRA]
    E --> F[evaluate.py<br/>TUNED]
    D --> G[report.py<br/>before vs after table]
    F --> G
```

One command runs all of it on the DGX Spark:

```bash
cd code/season-2
bash ep03-urdu/run.sh                      # Qwen3-4B by default
STUDENT=Qwen/Qwen3-8B QLORA=1 bash ep03-urdu/run.sh
SARVAM_URL=http://localhost:8000/v1 bash ep03-urdu/run.sh   # also score Sarvam-30B
```

What is different from the 15-example script, and why:

| Change | Why it matters for a business |
|---|---|
| A **system prompt that carries the rules** (`prompts.json`) | "answer only from the policy", "fraud first", "reply in the customer's script". The adapter learns to *obey* them, and the client can read them |
| One **seed format** with `meta.checks` | you decide *how to grade* before you train ([Step 10](10-evaluation.md)) |
| A **leakage guard** in `make_dataset.py` | an eval question that also appears in training inflates every score |
| A **token-length warning** in `train_lora.py` | Indic text can need 2–4× more tokens; examples longer than `--max-length` lose the end of their answer, and the model learns to stop mid-sentence |
| `--dry-run` and `--smoke` | check the whole pipeline on a laptop, offline, before spending GPU time |

The three worked examples, each built around a real kind of buyer:

| Episode | Client (fictional) | Language | What the adapter learns |
|---|---|---|---|
| 2 | InsurancePlus Health | Hindi, Hinglish, Sanskrit | answer from the policy, add `[ESCALATE]`; cite Gita verses, say `[NOT_FOUND]` for unknown ones |
| 3 | HamRah Bank | Roman Urdu, Urdu | return `{"intent", "reply"}` JSON; transliterate Roman Urdu to Urdu script |
| 4 | BazaarKart | Tamil, Telugu, Kannada | return language, intent, priority and a reply in the customer's script |

[Step 12](12-instruction-tuning.md) explains how to design data like this, and
[Step 10](10-evaluation.md) how to grade it.
