"""
csv_to_seed.py — the first thing you run on a client engagement
================================================================

Clients send spreadsheets: an FAQ export, a dump of past tickets with the
agent's reply, a list of questions their team answers every day. Ask them to
save it as CSV with these columns (extra columns are kept in meta):

    input      what the customer wrote                        (required)
    output     the answer the client approves of              (required)
    lang       language code, e.g. hi, hi-latn, ur, ta-latn   (required)
    script     devanagari / arabic / tamil / telugu / kannada / latin (optional)
    context    policy or product text the answer must rely on (optional)
    split      train or eval (optional; otherwise we split 80/20 per language)

    python common/csv_to_seed.py --csv client_faq.csv --episode my-client \
        --task support --checks chrf,script:auto,escalate
    python common/csv_to_seed.py --csv tickets.csv --episode my-client \
        --task triage --checks json:language,intent,priority,chrf:reply,script:auto

Writes <episode>/data/train_seed.jsonl and eval_seed.jsonl. Then copy a
prompts.json from the closest episode, edit the business rules, and run
make_dataset.py as usual.
"""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data import split, write_jsonl  # noqa: E402

KNOWN = {"input", "output", "lang", "script", "context", "split"}
STANDALONE = {"chrf", "citation", "escalate", "not_found"}   # checks with no ":" part


def parse_checks(text):
    """'json:language,intent,priority,chrf:reply,script:auto' ->
    ['json:language,intent,priority', 'chrf:reply', 'script:auto'].
    The json: check itself contains commas, so a plain split(',') would break it."""
    out = []
    for part in (p.strip() for p in text.split(",") if p.strip()):
        if ":" not in part and part not in STANDALONE and out and out[-1].startswith("json:"):
            out[-1] += "," + part
        else:
            out.append(part)
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--episode", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--checks", default="chrf,script:auto")
    p.add_argument("--context-label", default="POLICY", help="prefix for the context column")
    args = p.parse_args(argv)

    with open(args.csv, encoding="utf-8-sig", newline="") as f:   # utf-8-sig: Excel adds a BOM
        rows = list(csv.DictReader(f))
    records, fixed = [], {"train": [], "eval": []}
    for i, row in enumerate(rows, 1):
        if not row.get("input", "").strip() or not row.get("output", "").strip():
            print(f"skipping row {i}: empty input or output")
            continue
        text = row["input"].strip()
        if row.get("context", "").strip():
            text = f"{args.context_label}: {row['context'].strip()}\nCUSTOMER: {text}"
        meta = {"checks": parse_checks(args.checks), **{k: v for k, v in row.items() if k not in KNOWN and v}}
        if row.get("script"):
            meta["script"] = row["script"].strip()
        # JSON answers: check the script of the human-facing field, not the JSON keys
        reply_field = next((c.split(":", 1)[1] for c in meta["checks"] if c.startswith("chrf:")), None)
        if reply_field:
            meta["script_field"] = reply_field
        rec = {"id": f"{args.task}-{i:04d}", "task": args.task, "lang": row["lang"].strip(),
               "input": text, "output": row["output"].strip(), "meta": meta}
        target = row.get("split", "").strip().lower()
        (fixed[target] if target in fixed else records).append(rec)

    train, held = split(records)
    train, held = train + fixed["train"], held + fixed["eval"]
    out = Path(args.episode) / "data"
    write_jsonl(train, out / "train_seed.jsonl")
    write_jsonl(held, out / "eval_seed.jsonl")
    print(f"{len(train)} train, {len(held)} eval -> {out}/")


if __name__ == "__main__":
    main()
