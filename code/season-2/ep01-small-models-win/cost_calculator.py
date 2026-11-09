"""
cost_calculator.py — "frontier API or our own small model?" in numbers
======================================================================

The business twist of Episode 1. Every client conversation eventually reaches
this question, usually from the CFO: "Why not just call a big API?"

This script answers it for THEIR volume, THEIR language and THEIR prices:

  * API cost       = requests x tokens x price per token
  * Self-host cost = hardware (amortized) + electricity + ops time + one-off
                     fine-tuning and data work (amortized)
  * Capacity       = can one box keep up in the busy hour? If not, how many?
                     (counts reading the prompt AND writing the answer)
  * Break-even     = the monthly volume where self-hosting becomes cheaper

The Indic twist: English-centric tokenizers split Hindi, Tamil or Urdu words
into many more tokens than English words. You PAY PER TOKEN, so the same
conversation can cost several times more in Tamil than in English on an API.
Measure it for your languages with fertility.py and put the numbers in the
scenario file.

    python cost_calculator.py --scenario scenario.example.json
    python cost_calculator.py --scenario scenario.example.json --sweep 1000,1000000

Every price in scenario.example.json is an EXAMPLE. Replace them with current
quotes before showing a client: API prices and hardware prices change often.
"""

import argparse
import csv
import json
import math
from pathlib import Path

HOURS_PER_MONTH = 730          # 24 x 365 / 12
SECONDS_PER_MONTH = HOURS_PER_MONTH * 3600


def deep_merge(base, override):
    out = dict(base)
    for k, v in override.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_scenario(path):
    """Read a scenario file. If it has "base": "defaults.json", start from that
    file and override only what this scenario changes. That keeps each business
    case short: you see at a glance what makes it different."""
    path = Path(path)
    s = json.loads(path.read_text(encoding="utf-8"))
    if "base" in s:
        s = deep_merge(load_scenario(path.parent / s.pop("base")), s)
    return s


def tokens_per_request(s, fertility):
    """Words -> tokens using a measured tokens-per-word ratio for the language."""
    t_in = s["avg_input_words"] * fertility + s.get("system_prompt_tokens", 0)
    t_out = s["avg_output_words"] * fertility
    return t_in, t_out


def api_cost(s, requests):
    api = s["api"]
    t_in, t_out = tokens_per_request(s, api["tokens_per_word"])
    per_request = (t_in * api["price_per_million_input"] + t_out * api["price_per_million_output"]) / 1e6
    return per_request * requests, per_request


def box_seconds_per_request(s):
    """How long one request keeps one box busy.

    A model does two kinds of work per request:
      * READING the prompt ("prefill") — fast, many tokens per second
      * WRITING the answer ("decode")  — slow, one token at a time
    Short chat messages are mostly writing. Long call transcripts or court
    orders are mostly reading. Counting only one of them gets capacity wrong.
    Both speeds are measured at the concurrency you expect (Episode 6).
    """
    h = s["self_host"]
    if h.get("measured_requests_per_sec"):
        # Measured with Episode 6's load_test.py on this workload: use the real number.
        return 1.0 / h["measured_requests_per_sec"]
    t_in, t_out = tokens_per_request(s, h["tokens_per_word"])
    read_tps = h.get("throughput_input_tokens_per_sec", 10 * h["throughput_output_tokens_per_sec"])
    return t_in / read_tps + t_out / h["throughput_output_tokens_per_sec"]


def boxes_needed(s, requests):
    """Busy-hour load in 'boxes'. 'peak_factor' turns the monthly average into
    the busy-hour load. Returns (boxes, load) where load 0.3 = 30% of one box."""
    peak_rps = requests / SECONDS_PER_MONTH * s["self_host"]["peak_factor"]
    load = peak_rps * box_seconds_per_request(s)
    return max(1, math.ceil(load)), load


def self_host_cost(s, requests):
    h = s["self_host"]
    boxes, load = boxes_needed(s, requests)
    hardware = boxes * h["hardware_cost"] / h["amortize_months"]
    power = boxes * h["avg_power_watts"] / 1000 * HOURS_PER_MONTH * h["electricity_per_kwh"]
    ops = h["ops_hours_per_month"] * h["ops_hourly_rate"]
    one_off = (h["fine_tune_one_off"] + h["data_work_one_off"]) / h["amortize_months"]
    total = hardware + power + ops + one_off
    return total, {"boxes": boxes, "peak_load": round(load, 2), "hardware": hardware,
                   "power": power, "ops": ops, "fine_tune_and_data": one_off}


def break_even(s, lo=100, hi=50_000_000):
    """Smallest monthly volume where self-hosting is cheaper, by bisection on a
    function that is monotone between box-count jumps (good enough for planning)."""
    if self_host_cost(s, hi)[0] >= api_cost(s, hi)[0]:
        return None
    if self_host_cost(s, lo)[0] < api_cost(s, lo)[0]:
        return lo
    while hi - lo > max(1, lo // 100):
        mid = (lo + hi) // 2
        if self_host_cost(s, mid)[0] < api_cost(s, mid)[0]:
            hi = mid
        else:
            lo = mid
    return hi


def fmt(x, cur):
    if abs(x) >= 100:
        return f"{cur}{x:,.0f}"
    if abs(x) >= 1:
        return f"{cur}{x:,.2f}"
    return f"{cur}{x:,.5f}"   # per-request costs are fractions of a cent


def report(s):
    cur = s.get("currency_symbol", "$")
    req = s["requests_per_month"]
    a_total, a_per = api_cost(s, req)
    h_total, parts = self_host_cost(s, req)
    be = break_even(s)
    lines = [
        f"Scenario: {s['name']}",
        f"Volume:   {req:,} requests / month",
        "",
        f"API ({s['api']['label']})",
        f"  per request        {fmt(a_per, cur)}",
        f"  per month          {fmt(a_total, cur)}",
        "",
        f"Self-hosted small model ({s['self_host']['label']})",
        f"  boxes needed       {parts['boxes']}  (busy hour uses {parts['peak_load']:.0%} of one box)",
        f"  hardware/month     {fmt(parts['hardware'], cur)}",
        f"  electricity/month  {fmt(parts['power'], cur)}",
        f"  ops time/month     {fmt(parts['ops'], cur)}",
        f"  fine-tune + data   {fmt(parts['fine_tune_and_data'], cur)}  (one-off, amortized)",
        f"  per month          {fmt(h_total, cur)}",
        f"  per request        {fmt(h_total / req, cur)}",
        "",
        f"Monthly difference   {fmt(a_total - h_total, cur)}  "
        f"({'self-hosting is cheaper' if h_total < a_total else 'the API is cheaper'})",
        f"Break-even volume    {f'{be:,} requests / month' if be else 'self-hosting never wins in this range'}",
        "",
        f"Token tax: the API tokenizer uses {s['api']['tokens_per_word']} tokens per word, "
        f"our model's uses {s['self_host']['tokens_per_word']}.",
    ]
    return "\n".join(lines)


def sweep(s, lo, hi, path, steps=25):
    ratio = (hi / lo) ** (1 / (steps - 1))
    rows = []
    for i in range(steps):
        v = int(lo * ratio ** i)
        rows.append({"requests_per_month": v,
                     "api_cost": round(api_cost(s, v)[0], 2),
                     "self_host_cost": round(self_host_cost(s, v)[0], 2),
                     "boxes": boxes_needed(s, v)[0]})
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scenario", default=str(Path(__file__).with_name("scenario.example.json")))
    p.add_argument("--sweep", default=None, help="lo,hi volumes -> sweep.csv for a chart")
    args = p.parse_args(argv)
    s = load_scenario(args.scenario)
    print(report(s))
    if args.sweep:
        lo, hi = (int(x) for x in args.sweep.split(","))
        out = Path(args.scenario).with_name("sweep.csv")
        sweep(s, lo, hi, out)
        print(f"\nsweep -> {out}")


if __name__ == "__main__":
    main()
