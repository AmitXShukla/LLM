"""
evaluate.py — score any model on an episode's eval set
======================================================

Run the SAME eval file through every contender, then compare with report.py.

    # base open model, locally
    python common/evaluate.py --episode ep02-hindi-sanskrit --name base-qwen3-8b \
        --backend hf --model Qwen/Qwen3-8B

    # the same base + our adapter
    python common/evaluate.py --episode ep02-hindi-sanskrit --name tuned-qwen3-8b \
        --backend hf --model Qwen/Qwen3-8B --adapter ep02-hindi-sanskrit/adapters/qwen3-8b

    # any OpenAI-compatible server (vLLM / SGLang / Ollama / a hosted frontier API)
    python common/evaluate.py --episode ep02-hindi-sanskrit --name sarvam-30b-vllm \
        --backend openai --base-url http://localhost:8000/v1 --model sarvamai/sarvam-30b

Writes <episode>/results/<name>/answers.jsonl (every answer, for review on
camera) and summary.json (the numbers).
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.backends import make_backend          # noqa: E402
from common.data import load_jsonl, load_prompts, messages_for  # noqa: E402
from common.metrics import score, summarize        # noqa: E402


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--episode", required=True, help="episode folder, e.g. ep03-urdu")
    p.add_argument("--eval", default=None, help="eval JSONL (default: <episode>/build/eval.jsonl)")
    p.add_argument("--name", required=True, help="label for this contender, e.g. tuned-qwen3-8b")
    p.add_argument("--backend", choices=["hf", "openai"], default="hf")
    p.add_argument("--model", required=True)
    p.add_argument("--adapter", default=None)
    p.add_argument("--4bit", dest="fourbit", action="store_true")
    p.add_argument("--base-url", default=None)
    p.add_argument("--max-new-tokens", type=int, default=256)
    p.add_argument("--limit", type=int, default=None, help="only the first N items (quick checks)")
    p.add_argument("--smoke", action="store_true", help="use the tiny local model (offline test)")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    ep = Path(args.episode)
    prompts = load_prompts(ep / "prompts.json")
    items = load_jsonl(args.eval or ep / "build" / "eval.jsonl")[: args.limit]

    if args.smoke:
        from common.tiny_model import build_tiny_model
        args.model = build_tiny_model(ep / "build" / "_tiny_model", [ep / "build" / "train.jsonl"])
        args.backend, args.max_new_tokens = "hf", 24

    backend = make_backend(args)
    out_dir = ep / "results" / args.name
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, t0 = [], time.time()
    prompt_tok = completion_tok = 0
    with open(out_dir / "answers.jsonl", "w", encoding="utf-8") as f:
        for i, item in enumerate(items, 1):
            reply = backend.generate(messages_for(item, prompts[item["task"]]))
            scores = score(item, reply.text)
            prompt_tok += reply.prompt_tokens
            completion_tok += reply.completion_tokens
            row = {"id": item["id"], "lang": item["lang"], "task": item["task"],
                   "input": item["input"], "reference": item["output"],
                   "answer": reply.text, "scores": scores,
                   "tokens": [reply.prompt_tokens, reply.completion_tokens],
                   "seconds": round(reply.seconds, 3)}
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(items)}] {item['id']}: {scores}")

    summary = summarize(rows)
    summary.update({
        "name": args.name, "model": args.model, "adapter": args.adapter, "backend": args.backend,
        "prompt_tokens": prompt_tok, "completion_tokens": completion_tok,
        "avg_seconds": round((time.time() - t0) / max(1, len(rows)), 3),
    })
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\nOVERALL", json.dumps(summary["overall"], ensure_ascii=False))
    print(f"saved -> {out_dir}")


if __name__ == "__main__":
    main()
