# Step 21 — Vision: read a manuscript 📜

Four tools for the second corpus-gathering job: **getting text off page images**
— printed editions, palm-leaf folios, Devanagari and Nastaliq — on your own
machine, with provenance beside every line and a leash on the model.

Everything here runs **locally**. Every `--smoke` run uses **only the Python
standard library**: no numpy, no torch, no Pillow, no OpenCV, no download, no
GPU. The PNG codec is in `pngio.py`, written from `zlib` and `struct`, for
exactly that reason.

| Script | What it does |
|---|---|
| `page_audit.py` | Is this scan worth OCR-ing? Measures **pixels per line** (not DPI), focus, tilt and ink. Verdict: RESCAN / PREPROCESS / READY. |
| `segment_lines.py` | Page → line images, by projection profile. Measures how much ink your crops **throw away** — the matra trap. |
| `ocr_page.py` | Line images → text, through a local backend, with three guards against a model that invents text. |
| `ocr_eval.py` | Scores OCR **per akshara, not per code point**, reports median + catastrophic rate rather than the mean, and classifies every error by Devanagari category. |
| `pngio.py`, `pageops.py` | The two shared modules: PNG in and out, and the page arithmetic (Otsu, projection profile, tilt, line bands). |

## Run it

```bash
python3 page_audit.py    --smoke    # 4 pages: READY, PREPROCESS, RESCAN, RESCAN
python3 segment_lines.py --smoke    # 6 lines found; shows ink lost at grow=0
python3 ocr_page.py      --smoke    # all three guards fire on a misbehaving model
python3 ocr_eval.py      --smoke    # 7 pages, one per failure mode
```

- **Hardware:** any CPU. **Time:** 1–4 seconds each.

Rights live in the **shared corpus ledger** in
[`../step-20-speech/rights_ledger.py`](../step-20-speech/) — one ledger for
audio and images both. Manuscript images use the `faithful-reproduction-pd`
basis, which checks the original work, the photograph and the holder's terms.

## Then with real pages

```bash
# 0. Decide the rights first. A public-domain text does not make the photo free.
python3 ../step-20-speech/rights_ledger.py --ledger my_ledger.jsonl --strict

# 1. Audit before you spend GPU hours. This is the highest-return step here.
python3 page_audit.py --pages ./scans --json audit.json

# 2. Cut the READY pages into lines.
python3 segment_lines.py --page scans/folio_012.png --out lines/

# 3. Read them. Three local backends, in rising order of effort and quality.
sudo apt install tesseract-ocr tesseract-ocr-san        # the baseline to beat
python3 ocr_page.py --page scans/folio_012.png --backend tesseract --lang san

pip install torch transformers accelerate pillow        # a general VLM
python3 ocr_page.py --page scans/folio_012.png --backend qwen-vl --lang sa

pip install kraken                                      # train on your own hand
python3 ocr_page.py --page scans/folio_012.png --backend kraken --model mine.mlmodel

# 4. Score it against pages you transcribed by hand. Always.
python3 ocr_eval.py --pairs pairs.jsonl --json report.json
```

Hardware for the real runs: Tesseract is CPU-only and instant. Qwen3-VL-8B needs
about 24 GB of GPU memory in bf16 (use the 4B variant on 12 GB). Kraken trains a
line model on a CPU overnight or a GPU in an hour.

## Which tool 🧭

A 2026 benchmark ran ten OCR systems on Devanagari and the ranking is not the
one English leaderboards would predict. On **real** printed scans the open
**Qwen3-VL-8B** reached chrF++ 75.2 and beat GPT-5.5 (58.5), while
**olmOCR-7B** — the model behind olmOCR-Bench — collapsed to 40.5, and two
specialised OCR-VLMs fell to 10–25 with runaway repetition. On *clean rendered*
text all ten scored between 91 and 98, which is why synthetic benchmarks are
worthless here.

| You have | Start with | Why |
|---|---|---|
| Clean printed Devanagari | Tesseract `san`/`hin` | free, instant, and its errors are numerals and punctuation — a normalisation rule, not a model problem |
| Degraded print, mixed layout | Qwen3-VL-8B, prompted to transcribe verbatim | best open result measured on real Devanagari scans; runs on one 24 GB GPU |
| Actual manuscripts, one hand | Kraken, trained on 50–100 pages you transcribe yourself | there is no good off-the-shelf Sanskrit manuscript model; this is the honest path |
| Marginalia, two columns, interlinear notes | a layout model first (the Indiscapes / Palmira line of work), then the above per region | a projection profile assumes one column and will fail silently |

## The two warnings ⚠️

**Generative OCR does not misread, it invents.** The same benchmark measured one
model producing **71× the reference length** on some images while having the best
median error rate of any system tested. Both were true at once. `ocr_page.py`
bounds output by a character budget taken from the ink in the image, sets
`no_repeat_ngram_size` at generation time, and flags any page that drifts script
or loops. A flagged page is written, never silently kept.

**Code-point CER hides the errors that matter.** One akshara is several code
points, so a dropped vowel sign scores as a fraction of one letter. In
`ocr_eval.py --smoke`, a line with every matra removed scores **16.7% CER by
code point and 41.7% by akshara**. Report the akshara number.

See [Step 21 of the book](../../book/21-vision.md) for the explanation.
