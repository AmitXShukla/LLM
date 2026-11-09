"""
bench_device.py — measure the real speed and memory on a small device
=====================================================================

fit_calculator.py estimates. This measures. Run it ON the device (Raspberry
Pi, Jetson, laptop, Mac) with Ollama running there. It replays an episode's
test messages one at a time, the way one shop assistant or field officer
would use it, and reads Ollama's own timing counters:

  reading speed   prompt tokens per second (prefill)
  writing speed   answer tokens per second (decode) — what the user feels
  reply time      seconds from question to complete answer
  memory          how much the loaded model occupies

    python bench_device.py --device raspberry-pi-5-8gb --model hamrah-q4 --episode ../ep03-urdu
    python bench_device.py --device laptop-16gb --model hamrah-q4 --episode ../ep03-urdu --limit 5

Every run appends one row to results/devices.csv, so after testing three
devices you have the comparison table a client asks for.
"""

import argparse
import csv
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from common.data import load_jsonl, load_prompts  # noqa: E402


def post(url, payload, timeout=600):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def get(url, timeout=30):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--device", required=True, help="a label for this device, e.g. raspberry-pi-5-8gb")
    p.add_argument("--model", required=True, help="Ollama model name")
    p.add_argument("--episode", required=True)
    p.add_argument("--ollama", default="http://localhost:11434")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--max-tokens", type=int, default=200)
    p.add_argument("--results", default=str(HERE / "results"))
    args = p.parse_args(argv)

    ep = Path(args.episode)
    prompts = load_prompts(ep / "prompts.json")
    items = load_jsonl(ep / "data" / "eval_seed.jsonl")[: args.limit]

    # warm-up: the first call loads the model from disk; don't count it
    post(f"{args.ollama}/api/generate", {"model": args.model, "prompt": "hello", "stream": False,
                                         "options": {"num_predict": 1}})
    read_tps, write_tps, reply_s = [], [], []
    for i, r in enumerate(items, 1):
        out = post(f"{args.ollama}/api/generate", {
            "model": args.model, "system": prompts[r["task"]], "prompt": r["input"], "stream": False,
            "options": {"temperature": 0, "num_predict": args.max_tokens}})
        ns = 1e9
        if out.get("prompt_eval_duration"):
            read_tps.append(out["prompt_eval_count"] / (out["prompt_eval_duration"] / ns))
        if out.get("eval_duration"):
            write_tps.append(out["eval_count"] / (out["eval_duration"] / ns))
        reply_s.append(out["total_duration"] / ns)
        print(f"[{i}/{len(items)}] {r['id']}: {out['eval_count']} tokens in {out['total_duration'] / ns:.1f}s")

    loaded = next((m for m in get(f"{args.ollama}/api/ps").get("models", []) if m["name"].startswith(args.model)), {})
    row = {
        "date": time.strftime("%Y-%m-%d"), "device": args.device, "model": args.model,
        "episode": ep.name, "n": len(items),
        "read_tokens_per_sec": round(statistics.median(read_tps), 1) if read_tps else "",
        "write_tokens_per_sec": round(statistics.median(write_tps), 1) if write_tps else "",
        "reply_seconds_p50": round(statistics.median(reply_s), 2),
        "reply_seconds_max": round(max(reply_s), 2),
        "memory_gb": round(loaded.get("size", 0) / 1e9, 2),
        "on_gpu_gb": round(loaded.get("size_vram", 0) / 1e9, 2),
    }
    print("\n" + "\n".join(f"  {k:<22}{v}" for k, v in row.items()))

    out = Path(args.results) / "devices.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"\nappended -> {out}")


if __name__ == "__main__":
    main()
