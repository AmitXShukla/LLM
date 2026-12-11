# Step 23 — The acquisition pipeline 🗂️

The three chapters before this one each turn one kind of raw material into text:
[speech](../step-20-speech/), [manuscript pages](../step-21-vision/),
[ritual video](../step-22-video/). This folder is what makes them a *system*:
how you find out what exists, how you avoid storing the same text five times,
and how you fetch thousands of things over weeks without losing track of where
any of it came from or whether you were allowed to have it.

Every `--smoke` run uses **only the Python standard library** — no requests, no
numpy, no network, no GPU. Each one ends in `SMOKE PASS` or `SMOKE FAIL`.

```bash
python3 harvest.py  --smoke
python3 dedupe.py   --smoke
python3 pipeline.py --smoke
```

## What each file is

| File | What it does | The point |
|---|---|---|
| `harvest.py` | Reads IIIF manifests (v2 and v3) and OAI-PMH catalogue records; normalises them into candidate rights-ledger rows | **Metadata before content.** You cannot ask permission for something you cannot name. Flags every record with no rights statement, and clears nothing by itself |
| `dedupe.py` | Shingling → MinHash → banding → union-find, with provenance-ranked keeper selection | **Refuses to merge recensions.** Two witnesses of one verse are 85% identical; that 15% is the evidence. The guard is what lets the duplicate threshold be aggressive |
| `pipeline.py` | A resumable state machine: `DISCOVERED → RIGHTS_CHECKED → FETCHED → VERIFIED → RECORDED`, with `REFUSED` and `QUARANTINED` as dead ends | **A gate no model can argue past.** An uncleared source is never fetched. Journal-first, so a week-long run survives a reboot |

The rights vocabulary (`public-domain`, `cc-by`, `faithful-reproduction-pd`,
`consent-recorded`, `cite-and-link-only`, `not-collected`, …) is the one defined
in [`../step-20-speech/rights_ledger.py`](../step-20-speech/rights_ledger.py).
One vocabulary across audio, images, video and text, or the gate means nothing.

## Running them for real

```bash
# 1. Find out what exists, and what the holder says about it.
python3 harvest.py --oai https://repo.example.org/oai --set sanskrit-mss \
                   --out sources.jsonl
python3 harvest.py --iiif https://example-library.org/iiif/ms-1234/manifest.json

# 2. Decide each row by hand. There is no automating this step.
#    Then check the ledger is complete:
python3 ../step-20-speech/rights_ledger.py --ledger ledger.jsonl --strict

# 3. Fetch only what cleared. Resumable: run it again after any interruption.
python3 pipeline.py --sources sources.jsonl --ledger ledger.jsonl \
                    --state out/ --limit 50

# 4. Collapse redundant copies — and keep every variant.
python3 dedupe.py --in out/corpus/all.jsonl --out clusters.json
```

Step 2 is not a formality. `harvest.py` suggests a `rights_basis` and writes
`unknown` into the row regardless, because a suggestion is not a clearance and
the ledger's `cleared_by` field wants a person's name in it.

## Hardware and time

Nothing here needs a GPU. `dedupe.py` is the only one that gets slow: MinHash
over 10,000 documents is a minute or two of pure Python, and banding is what
keeps it from being 50 million comparisons. `pipeline.py` is dominated by its
own politeness — one request per second per host means 50,000 files is about
14 hours, which is the right speed. A harvester that hammers a university
library gets the whole institution blocked.

## Where people get stuck

- **Fetching first and asking later.** The commonest mistake, and it cannot be
  undone: once it is on your disk, "I didn't know" stops being available.
- **Deduplicating too early or too hard.** Run it *after* layers and recensions
  are labelled, never before. Without those labels `dedupe.py` cannot protect
  anything and will quietly eat your variant readings.
- **Trusting HTTP 200.** Login walls, rate-limit notices and "temporarily
  unavailable" pages all arrive as a cheerful 200 with an HTML body.
  `tool_verify` exists because of this.
- **A pipeline that cannot resume.** If a crash means starting over, the harvest
  never finishes. The journal is written before the next step runs, not after.
