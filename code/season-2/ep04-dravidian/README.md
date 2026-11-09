# Episode 4 — Fine-tune for Tamil, Telugu and Kannada 🌴

**Business twist:** support-ticket **triage** for BazaarKart, a fictional
South Indian e-commerce company. Every ticket comes back as JSON:

```json
{"language": "te", "intent": "payment_failed", "priority": "high",
 "reply": "Chinthinchakandi, order kaani dabbu 48 gantallo automatic ga tirigi vastundi."}
```

That's three jobs in one call: detect the language, route the ticket with the right
priority, and draft a reply in the customer's **language and script** (Tamil
script or "Tanglish", Telugu or "Tenglish", Kannada or "Kanglish").
Buyers: e-commerce, fintech, telecom, utilities, agri-input companies.

## Data

| File | Rows | Contents |
|---|---|---|
| `data/train_seed.jsonl` | 21 | 7 per language: 4 native script + 3 romanized, all six intents |
| `data/eval_seed.jsonl` | 12 | 4 per language: 2 native + 2 romanized |

Priority follows a fixed rule (payment and login problems are `high`), so it is
measurable, and so a client can change the rule in `prompts.json`.

## What we measure

`field:language`, `field:intent`, `field:priority`, `json_valid`,
`right_script` and `chrf:reply`, overall and per language
(`report.py --by-lang`). The per-language table is the interesting one: base
models are usually much weaker on romanized Kannada than on Tamil script.

## Token tax, live

Dravidian scripts are expensive for English-centric tokenizers. Run
`../ep01-small-models-win/fertility.py` on your candidate models before
choosing one; `train_lora.py` also warns if examples exceed `--max-length`.

## Run it

```bash
bash run.sh
```

**Native-speaker review required** for all three languages before publishing.
