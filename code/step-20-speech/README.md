# Step 20 — Speech: turn recitation into a corpus 🎙️

Four small tools for the first job of Season 3: **getting spoken Sanskrit,
Hindi, Tamil, Telugu and Urdu out of audio and into text you can cite** — with
the provenance and the rights written down beside it.

Everything here runs **on your own machine**. No API key, no quota, no account.
Every `--smoke` run uses **only the Python standard library**: no numpy, no
torch, no download, no GPU. Install the heavy things only when you point the
tools at real audio.

| Script | What it does |
|---|---|
| `transcribe.py` | Audio → text. Splits long recordings at the pauses, runs a local ASR model, writes text **plus a provenance block**. |
| `align.py` | Audio + the text you already have → a timestamp for every verse. CTC forced alignment, implemented from scratch. |
| `audit_asr.py` | Scores a model on *your* audio and catches the three failures that make WER lie: script drift, repetition loops, format mismatch. |
| `rights_ledger.py` | One row per source, for the **whole corpus** (Steps 21 and 22 use it too). Checks the **three separate clocks** — recording, performance, underlying work — plus image reproduction and consent, and quarantines anything unclear. |

## Run it

```bash
python3 transcribe.py   --smoke      # synthetic recitation → 3 segments found
python3 align.py        --smoke      # recovers a planted alignment, 98.5% of frames
python3 audit_asr.py    --smoke      # 4 cases: OK, drift, loop, format
python3 rights_ledger.py --smoke     # 9 sources, 5 decisions, 3 quarantined
```

- **Hardware:** any CPU for the smoke runs. **Time:** 1–3 seconds each.

## Then with real audio

```bash
# 0. Get it into the shape every ASR model wants.
ffmpeg -i recitation.m4a -ac 1 -ar 16000 -sample_fmt s16 audio/recitation.wav

# 1. Decide the rights BEFORE you spend a GPU hour on it.
python3 rights_ledger.py --ledger my_ledger.jsonl --strict

# 2. Transcribe. Whisper is the easy path; IndicConformer is the accurate one.
pip install faster-whisper
python3 transcribe.py --audio ./audio --backend faster-whisper --lang hi

pip install torch torchaudio transformers     # then `huggingface-cli login`
python3 transcribe.py --audio ./audio --backend indicconformer --lang sa

# 3. Check it against 20 lines you transcribed by hand. Always.
python3 audit_asr.py --pairs pairs.jsonl --lang sa

# 4. Where you already have the printed text, align instead of recognising.
pip install torch torchaudio soundfile
python3 align.py --audio audio/recitation.wav --text verses.txt --out aligned.json
```

Hardware for the real runs: faster-whisper `large-v3` works on CPU (slowly) and
comfortably on any 8 GB GPU. IndicConformer 600M needs about 2 GB. The MMS
aligner downloads roughly 1 GB once.

## Which model 🧭

For Indian languages the ranking is not the one you would guess from English
benchmarks. An independent 2026 benchmark over AI4Bharat's IndicVoices put
**AI4Bharat IndicConformer 600M first** (22.0% WER pooled over 22 languages;
**19.6% WER / 5.1% CER on Sanskrit**), with **SraVaani 1.0** half a point
behind — and measured **Whisper large-v3-turbo above 130% WER**, because it
writes Indic speech in the wrong script rather than mishearing it.

So: Whisper for modern spoken Hindi/Urdu lecture audio and for the convenience
of one `pip install`; IndicConformer when the script must be right, which for
this corpus is always. And whichever you choose, run `audit_asr.py` on your own
audio first — the published number was not measured on temple acoustics.

## Rights, in one paragraph ⚠️

A recording of an ancient text is **not** public domain because the text is
ancient. Three rights stack: the **sound recording**, the **performer's
right**, and the **underlying work** — and a critical edition, translation or
commentary is a modern authored work with its own term. `rights_ledger.py`
checks all three and refuses to let a row through on one. The cheapest clean
corpus is the one you **record yourself** with consent. This is a checklist,
not legal advice.

See [Step 20 of the book](../../book/20-speech.md) for the explanation.
