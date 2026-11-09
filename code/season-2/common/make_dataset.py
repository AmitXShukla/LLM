"""
make_dataset.py — seed files in, trainer files out
==================================================

Every episode keeps its human-reviewed data in <episode>/data/:

    train_seed.jsonl        hand-written / client-provided training examples
    train_synthetic.jsonl   (optional) teacher-expanded rows, after review
    eval_seed.jsonl         held-out test questions. Never trained on.

This script validates them and writes <episode>/build/:

    train.jsonl        chat prompt/completion format, for train_lora.py
    eval.jsonl         seed format (keeps meta.checks), for evaluate.py
    eval_chat.jsonl    chat format, for eval loss during training

    python common/make_dataset.py --episode ep03-urdu
    python common/make_dataset.py --episode ep03-urdu --with-synthetic
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data import load_jsonl, load_prompts, stats, to_chat, validate, write_jsonl  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--with-synthetic", action="store_true")
    args = p.parse_args(argv)

    ep = Path(args.episode)
    prompts = load_prompts(ep / "prompts.json")
    train = load_jsonl(ep / "data" / "train_seed.jsonl")
    syn = ep / "data" / "train_synthetic.jsonl"
    if args.with_synthetic and syn.exists():
        train += load_jsonl(syn)
    evals = load_jsonl(ep / "data" / "eval_seed.jsonl")

    problems = validate(train, prompts) + validate(evals, prompts)
    # Leakage guard: an eval input that also appears in training inflates every score.
    seen = {r["input"].strip() for r in train}
    problems += [f"{r['id']}: eval input also appears in training" for r in evals if r["input"].strip() in seen]
    if problems:
        print("Fix these before training:\n  " + "\n  ".join(problems))
        raise SystemExit(1)

    out = ep / "build"
    write_jsonl([to_chat(r, prompts[r["task"]]) for r in train], out / "train.jsonl")
    write_jsonl(evals, out / "eval.jsonl")
    write_jsonl([to_chat(r, prompts[r["task"]]) for r in evals], out / "eval_chat.jsonl")
    print("TRAIN", stats(train), sep="\n")
    print("EVAL", stats(evals), sep="\n")
    print(f"written -> {out}/")


if __name__ == "__main__":
    main()
