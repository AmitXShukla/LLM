"""
compare_scenarios.py — ten real business cases, one table
=========================================================

Runs the cost calculator on every business case in scenarios/ and prints one
comparison table: monthly API cost, monthly self-hosted cost, cost per 1,000
requests, break-even volume, privacy need, and a plain-English verdict.

    python compare_scenarios.py                 # print the table
    python compare_scenarios.py --details       # also print each case's full breakdown

Writes scenarios/SUMMARY.md, ready for a slide, a blog post or a proposal.

The point of the table is NOT "small models always win". Look at the bottom
rows: at low volume with long documents, the API is cheaper, and you should say
so. A consultant who admits that is believed about the rest.
"""

import argparse
from pathlib import Path

from cost_calculator import api_cost, break_even, load_scenario, report, self_host_cost

HERE = Path(__file__).resolve().parent
SCENARIOS = HERE / "scenarios"


def money(x, cur="$"):
    return f"{cur}{x:,.0f}"


def verdict(api, own, ctx):
    if own < api:
        return f"self-host saves {money(api - own)}/mo"
    gap = money(own - api)
    if ctx.get("privacy", "").startswith(("high", "very high")):
        return f"API cheaper by {gap}/mo; self-host only if data must stay in-house"
    return f"API cheaper by {gap}/mo"


def rows():
    out = []
    for path in sorted(SCENARIOS.glob("[0-9]*.json")):
        s = load_scenario(path)
        req = s["requests_per_month"]
        api, _ = api_cost(s, req)
        own, parts = self_host_cost(s, req)
        ctx = s.get("context", {})
        out.append({
            "file": path.name, "scenario": s, "name": s["name"], "requests": req,
            "api": api, "own": own, "boxes": parts["boxes"],
            "api_per_1k": api / req * 1000, "own_per_1k": own / req * 1000,
            "break_even": break_even(s), "ctx": ctx, "verdict": verdict(api, own, ctx),
        })
    return out


def table(data):
    head = ["Business case", "Requests/mo", "API/mo", "Self-host/mo", "API per 1k",
            "Self-host per 1k", "Boxes", "Break-even", "Privacy", "Verdict"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in data:
        be = f"{r['break_even']:,}" if r["break_even"] else "never"
        lines.append("| " + " | ".join([
            r["name"].split(":")[0], f"{r['requests']:,}", money(r["api"]), money(r["own"]),
            f"${r['api_per_1k']:.2f}", f"${r['own_per_1k']:.2f}", str(r["boxes"]), be,
            r["ctx"].get("privacy", "–"), r["verdict"]]) + " |")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--details", action="store_true")
    args = p.parse_args(argv)

    data = rows()
    md = ["# Ten business cases: frontier API vs. a fine-tuned small model", "",
          "EXAMPLE prices (see scenarios/defaults.json). Replace them with current quotes "
          "and measured token counts before showing a client.", "", table(data), "",
          "## What each case is", ""]
    for r in data:
        c = r["ctx"]
        md += [f"### {r['name']}", "",
               f"- **Industry:** {c.get('industry', '–')} · **Languages:** {c.get('languages', '–')} "
               f"· **Built in:** {c.get('episode', '–')}",
               f"- **Task:** {c.get('task', '–')}",
               f"- **Latency need:** {c.get('latency', '–')} · **Privacy:** {c.get('privacy', '–')}",
               f"- **What the client measures:** {c.get('kpi', '–')}",
               f"- **Why a small model (or not):** {c.get('why_small_wins', '–')}", ""]
    text = "\n".join(md)
    (SCENARIOS / "SUMMARY.md").write_text(text + "\n", encoding="utf-8")
    print(table(data))
    if args.details:
        for r in data:
            print("\n" + "-" * 70 + "\n" + report(r["scenario"]))
    print(f"\nsaved -> {SCENARIOS / 'SUMMARY.md'}")


if __name__ == "__main__":
    main()
