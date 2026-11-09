# Episode 2 — Fine-tune for Hindi + Sanskrit 🇮🇳

**Business twist:** two products from one recipe.

1. **InsurancePlus Health support bot** (fictional insurer). The customer writes
   in Hindi or Hinglish; the bot answers *only* from the policy text, in the
   customer's own script, and adds `[ESCALATE]` for complaints, legal threats,
   cancellations, emergencies and anything the policy doesn't cover.
   Buyers: insurers, banks, government-scheme helplines.
2. **Bhagavad Gita explainer with citations** for a devotional app or publisher.
   Given a verse (full or partial), it returns the exact reference
   (`भगवद्गीता 2.47`) and a plain meaning in Hindi or English. For verses that
   are *not* in its catalogue, including one invented on purpose, it must say
   `[NOT_FOUND]` instead of making up a source.

## Data

| File | Rows | Contents |
|---|---|---|
| `data/train_seed.jsonl` | 46 | 24 support (12 Hindi, 12 Hinglish, 6 of them escalations) + 22 Gita (18 verses, 4 not-in-catalogue) |
| `data/eval_seed.jsonl` | 25 | 10 support + 15 Gita: 10 verses asked in the *other* language, 2 half-verses, 3 not-in-catalogue (1 fabricated) |
| `prompts.json` | | the business rules, as system prompts |

The 18 Gita verses are public-domain Sanskrit; the meanings are plain-sense
renderings written for this repo. **Have a Sanskrit scholar and a Hindi native
speaker review them before publishing.**

## What we measure

| Check | Why the client cares |
|---|---|
| `escalate` | a bot that doesn't hand off angry or legal cases is a liability |
| `right_script` | a Hinglish customer must get a Hinglish reply |
| `citation` | the verse reference must be exactly right |
| `not_found` | refusing beats a confident fake source. This is the trust metric |
| `chrf` | closeness to the approved answer |

## Run it on the DGX Spark

```bash
bash run.sh                 # baseline -> LoRA -> tuned eval -> REPORT.md
```

Or step by step: see `run.sh`. Bring a client's FAQ with `common/csv_to_seed.py`.

**Time:** a few minutes of training on this seed set with a 4B model; evaluation
about a minute per contender. Scale with `expand_with_teacher.py` and real FAQs.
