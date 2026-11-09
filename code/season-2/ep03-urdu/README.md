# Episode 3 — Fine-tune for Urdu (Gulf and UK customers) 💬

**Business twist:** banks and remittance houses in the Gulf (UAE, Saudi Arabia,
Qatar) serve millions of South Asian workers, and most of them type **Roman Urdu**:
Latin letters, their own spellings ("bohat / bohot / bht"), mixed with English.
Those who type Urdu script often use the phone's Arabic keyboard. The same holds
for UK banks and public services with large Urdu-speaking communities. They need
a bot that understands all of it and replies the same way.

1. **HamRah Bank chat assistant** (fictional). Returns JSON
   `{"intent": ..., "reply": ...}` so the bank's systems can route the case.
   Seven intents: `card_block, failed_transfer, atm_dispute, balance,
   loan_info, fraud, other`. Fraud cases always get "block the card now and call".
2. **Roman Urdu → Urdu script converter**, for searchable CRM logs, analytics
   and compliance archives. Transliterate, don't translate: "card" → "کارڈ".

## What's here

| File | What it does |
|---|---|
| `data/train_seed.jsonl` | 34 rows: 20 support (14 Roman, 6 Urdu script) + 14 transliteration |
| `data/eval_seed.jsonl` | 16 rows: 10 support + 6 transliteration |
| `normalize.py` | fixes Arabic look-alike letters (ي→ی, ك→ک, ه→ہ), strips diacritics, collapses Roman spelling variants |
| `prompts.json` | bank facts and rules as the system prompt |

Run `normalize.py` on training data, eval data **and** live traffic, the same way every time.

## What we measure

`field:intent` (routing accuracy), `json_valid` (can the bank's code parse
it?), `right_script` (Roman in → Roman out, Urdu in → Urdu out), and `chrf`
on the reply and on transliterations.

## Run it

```bash
bash run.sh
```

**Native-speaker review required** before publishing: the Urdu in this seed
set was written carefully but not yet checked by a native speaker.
