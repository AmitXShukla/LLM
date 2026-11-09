# Episode 8 — Cross-lingual vector search and RAG across scripts 🔎

**Business twist:** a customer asks in Tamil, the policy is written in English,
and the verse is in Sanskrit. Search by **meaning**, not by letters, and answer
only from the client's own documents, with the paragraph cited. When the
policy changes, update the documents; no re-training.

Two collections, one index:

| Collection | Passages | Written in |
|---|---|---|
| Bhagavad Gita (from Episode 2) | 18 verses with Hindi meanings | Devanagari |
| InsurancePlus, HamRah, BazaarKart knowledge base (Episodes 2–4) | 18 policy facts | English |

And 39 test questions in English, Hindi, Hinglish, Urdu, Roman Urdu, Tamil,
Tanglish, Telugu, Tenglish and Kannada; 35 have an answer in the collection,
4 deliberately don't.

## What's here

| File | What it does |
|---|---|
| `data/corpus.jsonl` | the 36 passages |
| `data/queries.jsonl` | 39 questions with the right passage id(s); empty list = no answer exists |
| `embedders.py` | `hash` (letters only, offline baseline), `hf:<model>` (a multilingual embedding model), `openai:<model>@<url>` (any `/v1/embeddings` server) |
| `vector_index.py` | the index (a matrix + the passages), cosine search, reciprocal rank fusion for hybrid search |
| `build_index.py` | embed every passage once, save to `index/<name>/` |
| `search.py` | ask a question, see the top passages; `--hybrid` fuses two indexes |
| `eval_retrieval.py` | recall@1, recall@5 and MRR, overall, per language, same-script vs. cross-script |
| `rag.py` | retrieve → paste passages with ids → answer with citations or `[NOT_FOUND]`; `--eval` grades every question |

## Run it

```bash
cd code/season-2/ep08-crosslingual-search

python build_index.py --embedder hash                                # offline baseline
python build_index.py --embedder hf:intfloat/multilingual-e5-small   # small and fast
python build_index.py --embedder hf:BAAI/bge-m3                      # stronger, bigger

python search.py --index hf_BAAI_bge-m3 "பலனை எதிர்பார்க்காமல் கடமையைச் செய்"
python eval_retrieval.py --index hash --index hf_intfloat_multilingual-e5-small \
    --index hf_BAAI_bge-m3 --hybrid hf_BAAI_bge-m3+hash

# answers with citations, using the model served in Episode 6
python rag.py --index hf_BAAI_bge-m3 --hybrid hash --base-url http://localhost:8000/v1 \
    --model Qwen/Qwen3-4B-Instruct-2507 --eval
```

## What to expect, and what it teaches

The letter-based `hash` index, measured here on this data:

| | recall@5, same script | recall@5, cross-script |
|---|---|---|
| `hash` (letters only) | 92% | 9% |

Letters only match letters: a Tamil question shares no characters with a
Devanagari verse or an English policy. A multilingual embedding model is
trained so that the same meaning in different languages lands in the same
place; run `eval_retrieval.py` with one on the DGX Spark and the cross-script
column is the one to watch. Hybrid search keeps the best of both: meaning for
paraphrases and other languages, letters for exact codes like `56767` or `BAL 8080`.

## Grading the answers (`rag.py --eval`)

| Check | Why it matters |
|---|---|
| `retrieved` | if the right passage never reached the model, no model can answer correctly |
| `cited_right` | the answer points to the paragraph that really contains it |
| `cites_valid` | every cited id was actually in the prompt: no invented sources |
| `not_found` | refuses exactly when the documents don't answer, and only then |

## Connecting it to the rest of the season

- **Episode 2's Gita explainer** knew 18 verses by heart. With RAG it can serve
  all 700: put every verse in the corpus and rebuild the index.
- **Episode 6's gateway** attaches the *whole* policy to every question. With
  retrieval it attaches only the relevant paragraphs: shorter prompts, lower
  cost, and an answer you can trace.

## Scale and accuracy notes

A numpy matrix is fine to about a million passages; beyond that use FAISS,
pgvector or Qdrant. The queries in other languages were written carefully but
need native-speaker review before you publish results.
