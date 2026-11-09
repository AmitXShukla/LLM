"""
report.py — the slide your client actually reads
================================================

Merges every results/<name>/summary.json in an episode into one Markdown table:
one row per contender, one column per check, plus tokens and speed.

    python common/report.py --episode ep04-dravidian
    python common/report.py --episode ep04-dravidian --by-lang     # one table per language

Output is printed and saved to <episode>/results/REPORT.md, ready to paste into
the video description, a LinkedIn post or a proposal.
"""

import argparse
import json
from pathlib import Path


def table(summaries, section, lang=None):
    cols = sorted({k for s in summaries for k in (s["by_lang"].get(lang, {}) if lang else s[section])})
    head = ["model", "n"] + cols + ["avg sec/answer", "tokens/answer"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for s in summaries:
        vals = s["by_lang"].get(lang, {}) if lang else s[section]
        per = (s["prompt_tokens"] + s["completion_tokens"]) / max(1, s["n"])
        n = s.get("n_by_lang", {}).get(lang, "?") if lang else s["n"]
        cells = [s["name"], str(n)] + [f"{vals[c]:.1f}" if c in vals else "–" for c in cols]
        cells += [f"{s['avg_seconds']:.2f}", f"{per:.0f}"]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--by-lang", action="store_true")
    args = p.parse_args(argv)

    files = sorted(Path(args.episode, "results").glob("*/summary.json"))
    if not files:
        raise SystemExit(f"no results in {args.episode}/results — run evaluate.py first")
    summaries = [json.loads(f.read_text()) for f in files]

    parts = [f"# Results — {args.episode}", "",
             "All scores 0–100 (pass rates for checks, chrF for text similarity). Higher is better.",
             "n = number of test items. Small n means a pilot, not a proof.", "",
             "## Overall", "", table(summaries, "overall")]
    if args.by_lang:
        langs = sorted({lang for s in summaries for lang in s["by_lang"]})
        for lang in langs:
            parts += ["", f"## {lang}", "", table(summaries, "by_lang", lang)]
    report = "\n".join(parts) + "\n"
    out = Path(args.episode, "results", "REPORT.md")
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"saved -> {out}")


if __name__ == "__main__":
    main()
