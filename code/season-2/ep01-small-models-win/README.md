# Episode 1 — Why small, fine-tuned models win (and when they don't) 💰

**Business twist:** the CFO question. *"Why not just call a big API?"* This
episode gives you a calculator, **ten real-life business cases**, and a method
that answers the question with a client's own volume, language and prices. It
is honest when the API wins.

## What's here

| File | What it does |
|---|---|
| `cost_calculator.py` | one case: monthly API cost vs. self-hosted fine-tuned model, capacity (reading + writing), break-even volume, optional sweep CSV for a chart |
| `compare_scenarios.py` | all ten business cases in one table → `scenarios/SUMMARY.md` |
| `scenarios/` | ten business cases + `defaults.json` (shared example prices). Each case only lists what makes it different |
| `scenario.example.json` | a single self-contained scenario to copy for a new client |
| `fertility.py` | measures tokens per word per language for any tokenizer: the "token tax" |

**Every price is an example.** Replace prices with current quotes, and
replace tokens-per-word and throughput with numbers you measured.

## The ten business cases

| # | Business | Languages | Task | Built in |
|---|---|---|---|---|
| 1 | Health insurer | Hindi, Hinglish | policy and claims support, escalation | Episode 2 |
| 2 | Gulf bank / remittance house | Roman Urdu, Urdu | intent JSON, fraud first | Episode 3 |
| 3 | E-commerce | Tamil, Telugu, Kannada | ticket triage | Episode 4 |
| 4 | Call centre | Hinglish | score every call transcript overnight | worked example |
| 5 | Agri-input company | Hindi, Marathi | farmer advisory on WhatsApp | Episode 2 recipe |
| 6 | Government scheme helpline | Hindi + state languages | eligibility questions, hand-offs | Episodes 2 + 4 recipe |
| 7 | Ed-tech | Telugu, English | homework doubt solving | Episode 4 recipe |
| 8 | UK hospital | Urdu, Punjabi, Tamil | discharge instructions, nurse-reviewed | API wins on cost |
| 9 | Law firm | Hindi | court-order summaries | API wins on cost |
| 10 | Devotional app | Sanskrit, Hindi, English | Gita verse citations | API wins on cost |

With the example inputs, cases 1–7 favour a self-hosted small model and
cases 8–10 favour the API. That split is the lesson: **volume, input length and
privacy decide, not hype.**

## Run it

```bash
python compare_scenarios.py                         # the ten-case table
python compare_scenarios.py --details               # + each case's full breakdown
python cost_calculator.py --scenario scenarios/04-callcenter-qa-hinglish.json
python cost_calculator.py --sweep 1000,5000000      # writes sweep.csv for a cost-vs-volume chart
python fertility.py --tokenizers Qwen/Qwen3-8B sarvamai/sarvam-30b google/gemma-3-4b-it
```

## How the math works (all in `cost_calculator.py`)

- **API cost** = requests × tokens × price. Tokens = words × tokens-per-word (+ the system prompt).
- **Self-host cost** = hardware spread over `amortize_months` + electricity + ops hours
  + the one-off fine-tuning and data work, also spread out.
- **Capacity:** each request keeps a box busy for *reading time* (prompt tokens ÷
  read speed) + *writing time* (answer tokens ÷ write speed). Multiply by the
  busy-hour request rate. Above 100% of one box, you need another box.
- **Break-even:** the monthly volume where self-hosting becomes cheaper.

## The three arguments, in the order clients care

1. **Cost at their volume**, including the cases where the API wins. Say that out
   loud: admitting it makes the rest credible.
2. **The token tax.** You pay per token, and English-centric tokenizers split
   Indic words into many more tokens. Measure it with `fertility.py`.
3. **What money doesn't show:** data that never leaves the client's servers,
   predictable latency, no surprise price changes, and a model that follows
   *their* rules and formats every time.

The quality half of the argument uses Episodes 2–4: run `common/evaluate.py` with
a frontier API (`--backend openai`), a base small model, and the fine-tuned
small model, then `common/report.py`.
