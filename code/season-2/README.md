# Season 2 — Small, fine-tuned models for real business tasks 💼

Season 1 built a transformer from scratch. Season 2 answers the question
clients actually ask: **can a small model, fine-tuned on our data, do this job
in our language, cheaper than a big API?** Every episode is built around a
business use case, and every episode ends with a measured result against a
baseline. No "it feels better."

| Ep | Folder | Business use case | Languages |
|---|---|---|---|
| 1 | [`ep01-small-models-win/`](ep01-small-models-win/) | API vs. self-hosted cost calculator + ten real business cases | all |
| 2 | [`ep02-hindi-sanskrit/`](ep02-hindi-sanskrit/) | Health-insurance support bot + Bhagavad Gita explainer with citations | Hindi, Hinglish, Sanskrit |
| 3 | [`ep03-urdu/`](ep03-urdu/) | Bank chat assistant + Roman-Urdu-to-Urdu converter | Urdu, Roman Urdu |
| 4 | [`ep04-dravidian/`](ep04-dravidian/) | E-commerce support-ticket triage (intent, priority, reply) | Tamil, Telugu, Kannada (native + romanized) |
| 5 | [`ep05-run-on-laptop/`](ep05-run-on-laptop/) | Offline demo: merge, quantize to GGUF, run in Ollama, re-test per language | all |
| 6 | [`ep06-serve-production/`](ep06-serve-production/) | One GPU, three clients: multi-LoRA serving, load test, production gateway | all |
| 7 | [`ep07-small-devices/`](ep07-small-devices/) | Raspberry Pi, Jetson, phone: fit calculator, benchmarks, offline kiosk | all |
| 8 | [`ep08-crosslingual-search/`](ep08-crosslingual-search/) | Ask in any language, find the right passage, answer with citations (RAG) | 10 languages and scripts |

All companies in the datasets (InsurancePlus Health, HamRah Bank, BazaarKart)
are **fictional**, and all phone numbers are placeholders.

## The workflow every episode follows

```
client data ─▶ seed JSONL ─▶ make_dataset ─▶ baseline eval ─▶ LoRA/QLoRA ─▶ tuned eval ─▶ REPORT.md
 (CSV, FAQ)    (reviewed)     (validate)      (before)         (DGX Spark)    (after)       (the proof)
```

1. **Baseline first.** Measure the base model (and a frontier API) before training.
   The gap is the project. If there is no gap, there is no project. Tell the client.
2. **Train small.** LoRA on a 4B–8B model. Minutes to hours on one DGX Spark.
3. **Measure the same way.** Same eval file, same checks, every contender.
4. **Report.** `common/report.py` produces the table you put in the video,
   the LinkedIn post and the proposal.

## Shared toolkit — [`common/`](common/)

| File | What it does |
|---|---|
| `data.py` | the seed format, validation, stratified split, chat conversion |
| `metrics.py` | chrF, script detection, JSON-field accuracy, citation, `[ESCALATE]` / `[NOT_FOUND]` checks |
| `backends.py` | one `generate()` for a local HF model (+ adapter) **or** any OpenAI-compatible server (vLLM, SGLang, Ollama, hosted APIs) |
| `make_dataset.py` | seed files → trainer files, with a leakage guard |
| `train_lora.py` | LoRA / QLoRA fine-tuning, `--dry-run`, `--smoke`, token-length warning |
| `evaluate.py` | score any backend on an eval set, save every answer |
| `report.py` | merge results into a Markdown comparison table |
| `expand_with_teacher.py` | grow a small seed set with a bigger model (labels stay human) |
| `csv_to_seed.py` | a client's spreadsheet → seed files. The first script of every engagement |
| `tiny_model.py` | a tiny offline model so everything can be tested without a GPU |
| `mock_server.py` | a fake OpenAI- and Ollama-compatible model server, so Episodes 5–8 run without a GPU |

## Quick start

```bash
cd code/season-2
pip install -r requirements.txt

python -m pytest tests -q                                      # 31 tests, no GPU (one needs LLAMA_CPP set)
python common/make_dataset.py --episode ep04-dravidian         # validate + build
python common/train_lora.py --data ep04-dravidian/build/train.jsonl --smoke   # plumbing test, CPU
```

Then follow the `run.sh` in each episode folder on your DGX Spark.

## Recommended models (check the exact names on Hugging Face before a run)

| Role | Model | Why |
|---|---|---|
| Student (default) | `Qwen/Qwen3-4B-Instruct-2507` | small, fast, multilingual, easy to LoRA |
| Student (bigger) | `Qwen/Qwen3-8B`, `google/gemma-3-4b-it` | more headroom on Indic text |
| Baseline / teacher | `sarvamai/sarvam-30b` | Indic-first, Apache-2.0, mixture-of-experts (~2.4B active). Serve with vLLM or SGLang |
| Frontier baseline | any hosted API via `--backend openai` | the "why not just call GPT/Claude/Gemini?" row |

## Before you publish a model or dataset

- **Native-speaker review.** The seed data here was written carefully but must be
  reviewed by native speakers of each language before you publish or sell anything
  built on it.
- **Licences.** Use only text you can redistribute. Classical texts are public
  domain; modern editions, translations and commentaries often are not.
- **Synthetic rows** from `expand_with_teacher.py` are marked `needs_review`.
  Never put them in an eval set.
