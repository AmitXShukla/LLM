"""
load_test.py — how many customers can one box really serve?
===========================================================

Episode 1's calculator needed one number we could not guess: how fast the
server really is under load. This script measures it, using an episode's own
test messages so the lengths are realistic.

For each "concurrency" level (how many customers are waiting at the same time)
it sends a batch of streaming requests and records:

  TTFT           time to first token: how long until the reply starts appearing
  latency        time until the reply is complete
  p50 / p95      the typical case, and the bad-but-common case (1 in 20 is slower)
  req/s          completed requests per second, across all customers
  output tok/s   answer tokens per second, across all customers

    python load_test.py --base-url http://localhost:8000/v1 --model hamrah \
        --episode ../ep03-urdu --concurrency 1 4 16 32

    # write the measured capacity into an Episode 1 scenario (at your target concurrency)
    python load_test.py ... --write-scenario ../ep01-small-models-win/scenarios/02-bank-roman-urdu-chat.json --at 16

Pick the target concurrency from your latency promise: the highest level whose
p95 latency is still acceptable to a customer.
"""

import argparse
import json
import statistics
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data import load_jsonl, load_prompts, messages_for  # noqa: E402


def stream_one(base_url, model, messages, max_tokens, timeout=300):
    """Send one streaming request; return timings and token counts."""
    body = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens,
                       "stream": True, "stream_options": {"include_usage": True}}).encode("utf-8")
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer local"})
    t0 = time.perf_counter()
    ttft, chunks, usage = None, 0, {}
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            msg = json.loads(data)
            if msg.get("usage"):
                usage = msg["usage"]
            for choice in msg.get("choices", []):
                if choice.get("delta", {}).get("content"):
                    chunks += 1
                    if ttft is None:
                        ttft = time.perf_counter() - t0
    total = time.perf_counter() - t0
    return {"ttft": ttft if ttft is not None else total, "latency": total,
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", chunks)}


def pct(values, p):
    if not values:
        return 0.0
    values = sorted(values)
    k = min(len(values) - 1, max(0, round(p / 100 * (len(values) - 1))))
    return values[k]


def run_level(base_url, model, prompts, concurrency, n_requests, max_tokens):
    results, errors = [], []
    lock = threading.Lock()

    def job(i):
        try:
            r = stream_one(base_url, model, prompts[i % len(prompts)], max_tokens)
            with lock:
                results.append(r)
        except Exception as e:              # a load test must count failures, not crash on them
            with lock:
                errors.append(repr(e))

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        list(pool.map(job, range(n_requests)))
    wall = time.perf_counter() - t0
    out_tok = sum(r["completion_tokens"] for r in results)
    in_tok = sum(r["prompt_tokens"] for r in results)
    lat = [r["latency"] for r in results]
    ttft = [r["ttft"] for r in results]
    decode = [r["completion_tokens"] / max(1e-6, r["latency"] - r["ttft"]) for r in results if r["completion_tokens"] > 1]
    return {
        "concurrency": concurrency, "requests": n_requests, "ok": len(results), "errors": len(errors),
        "wall_seconds": round(wall, 2),
        "requests_per_sec": round(len(results) / wall, 3),
        "output_tokens_per_sec": round(out_tok / wall, 1),
        "input_tokens_per_sec": round(in_tok / wall, 1),
        "avg_input_tokens": round(in_tok / max(1, len(results)), 1),
        "avg_output_tokens": round(out_tok / max(1, len(results)), 1),
        "ttft_p50": round(pct(ttft, 50), 3), "ttft_p95": round(pct(ttft, 95), 3),
        "latency_p50": round(pct(lat, 50), 3), "latency_p95": round(pct(lat, 95), 3),
        "per_user_tokens_per_sec": round(statistics.median(decode), 1) if decode else 0.0,
        "first_error": errors[0] if errors else None,
    }


def table(levels):
    head = ["users", "ok/err", "req/s", "out tok/s", "TTFT p50", "TTFT p95", "latency p50", "latency p95", "tok/s per user"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in levels:
        lines.append("| " + " | ".join([
            str(r["concurrency"]), f"{r['ok']}/{r['errors']}", f"{r['requests_per_sec']:.2f}",
            f"{r['output_tokens_per_sec']:.0f}", f"{r['ttft_p50']:.2f}s", f"{r['ttft_p95']:.2f}s",
            f"{r['latency_p50']:.2f}s", f"{r['latency_p95']:.2f}s", f"{r['per_user_tokens_per_sec']:.0f}"]) + " |")
    return "\n".join(lines)


def write_scenario(path, level, label):
    """Put the measured capacity into an Episode 1 scenario file.

    We store requests/sec measured on THIS workload. cost_calculator.py uses it
    directly (1 / req/s = box-seconds per request) instead of the two
    estimated reading and writing speeds."""
    path = Path(path)
    s = json.loads(path.read_text(encoding="utf-8"))
    s.setdefault("self_host", {})
    s["self_host"]["measured_requests_per_sec"] = level["requests_per_sec"]
    s["self_host"]["measured_note"] = (
        f"{label}: {level['concurrency']} concurrent users, p95 latency {level['latency_p95']}s, "
        f"avg {level['avg_input_tokens']} in / {level['avg_output_tokens']} out tokens. "
        "Only valid if the scenario's message lengths are similar.")
    path.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", required=True, help="model or adapter name on the server")
    p.add_argument("--episode", required=True, help="episode folder whose test messages we replay")
    p.add_argument("--concurrency", type=int, nargs="+", default=[1, 4, 16])
    p.add_argument("--requests", type=int, default=None, help="requests per level (default: 4 x concurrency, min 8)")
    p.add_argument("--max-tokens", type=int, default=256)
    p.add_argument("--out", default=None, help="JSON results file (default: <episode>/results/load_test_<model>.json)")
    p.add_argument("--write-scenario", default=None, help="Episode 1 scenario JSON to update")
    p.add_argument("--at", type=int, default=None, help="which concurrency level to write into the scenario")
    args = p.parse_args(argv)

    ep = Path(args.episode)
    sys_prompts = load_prompts(ep / "prompts.json")
    items = load_jsonl(ep / "data" / "eval_seed.jsonl")
    prompts = [messages_for(r, sys_prompts[r["task"]]) for r in items]

    levels = []
    for c in args.concurrency:
        n = args.requests or max(8, 4 * c)
        print(f"[{c} users] sending {n} requests ...", flush=True)
        levels.append(run_level(args.base_url, args.model, prompts, c, n, args.max_tokens))
    print("\n" + table(levels))

    out = Path(args.out or ep / "results" / f"load_test_{args.model}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model": args.model, "base_url": args.base_url, "levels": levels}, indent=2))
    print(f"\nsaved -> {out}")

    if args.write_scenario:
        chosen = next((lv for lv in levels if lv["concurrency"] == args.at), levels[-1])
        write_scenario(args.write_scenario, chosen, args.model)
        print(f"scenario updated -> {args.write_scenario} "
              f"(measured {chosen['requests_per_sec']} req/s at {chosen['concurrency']} users)")


if __name__ == "__main__":
    main()
