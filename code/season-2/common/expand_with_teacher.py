"""
expand_with_teacher.py — turn 40 hand-written examples into 400 (carefully)
===========================================================================

Clients never have enough labelled data. The standard trick: a bigger
"teacher" model rewrites each customer message in new ways (different words,
spellings, Roman vs. native script, more or less polite) while we KEEP the
gold answer we already trust. The labels stay human; only the phrasing grows.

    # teacher served locally with vLLM on the DGX Spark
    python common/expand_with_teacher.py --episode ep03-urdu --per-item 5 \
        --base-url http://localhost:8000/v1 --model sarvamai/sarvam-30b

Output: <episode>/data/train_synthetic.jsonl. Every row is marked
"synthetic": true and "needs_review": true. Have a native speaker skim them
before training. Never put synthetic rows in the EVAL set: you would be
grading the student on the teacher's homework.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.backends import OpenAIBackend               # noqa: E402
from common.data import load_jsonl, write_jsonl          # noqa: E402

TEACHER_PROMPT = """You rewrite customer messages for a training dataset.
Rewrite the message below {k} different ways. Keep the SAME meaning, the SAME
request and the SAME language. Vary wording, politeness, spelling and length the
way real customers do. {script_rule}
Return exactly {k} lines, one rewrite per line, no numbering, nothing else.

Message:
{text}"""


def script_rule(record):
    s = record.get("meta", {}).get("script")
    if s == "latin":
        return "Write in Latin letters (romanized), mixing in English words naturally."
    if s:
        return f"Write in the {s} script."
    return ""


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--source", default=None, help="default: <episode>/data/train_seed.jsonl")
    p.add_argument("--per-item", type=int, default=5)
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", required=True)
    args = p.parse_args(argv)

    ep = Path(args.episode)
    seeds = load_jsonl(args.source or ep / "data" / "train_seed.jsonl")
    teacher = OpenAIBackend(args.base_url, args.model, max_new_tokens=600)

    out = []
    for r in seeds:
        msg = TEACHER_PROMPT.format(k=args.per_item, text=r["input"], script_rule=script_rule(r))
        lines = [ln.strip() for ln in teacher.generate([{"role": "user", "content": msg}]).text.splitlines()]
        for j, line in enumerate([ln for ln in lines if ln][: args.per_item]):
            meta = dict(r.get("meta", {}), synthetic=True, needs_review=True, source_id=r["id"])
            out.append({**r, "id": f"{r['id']}-syn{j}", "input": line, "meta": meta})
        print(f"{r['id']}: +{min(len(lines), args.per_item)}")

    dest = ep / "data" / "train_synthetic.jsonl"
    write_jsonl(out, dest)
    print(f"\n{len(out)} synthetic rows -> {dest}  (review before training!)")


if __name__ == "__main__":
    main()
