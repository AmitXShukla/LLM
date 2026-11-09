"""
quant_table.py — size vs. speed vs. quality, one row per quantization level
===========================================================================

After compare_quants.sh has evaluated every quantized model with the SAME
episode test set, this script puts them side by side, with the change in each
score compared to the first (reference) run, per language.

    python quant_table.py --episode ../ep03-urdu \
        --run bf16=out/hamrah-4b/hamrah-4b-bf16.gguf \
        --run Q8_0=out/hamrah-4b/hamrah-4b-Q8_0.gguf \
        --run Q4_K_M=out/hamrah-4b/hamrah-4b-Q4_K_M.gguf

Each --run is <results name>=<gguf file>; the results name is the --name you
gave evaluate.py. The first --run is the reference.

What to look for: the smallest file whose scores stay within a point or two of
the reference IN EVERY LANGUAGE. An average can hide a language that broke.
"""

import argparse
import json
from pathlib import Path


def load(episode, name):
    path = Path(episode, "results", name, "summary.json")
    if not path.exists():
        raise SystemExit(f"missing {path}: run evaluate.py with --name {name} first")
    return json.loads(path.read_text(encoding="utf-8"))


def delta(v, ref):
    if ref is None:
        return f"{v:.1f}"
    d = v - ref
    return f"{v:.1f} ({'+' if d >= 0 else ''}{d:.1f})"


def section(runs, key, title):
    ref = runs[0]["scores"](key)
    cols = sorted(ref)
    head = ["quant", "file GB", "sec/answer"] + cols
    lines = [f"### {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for i, r in enumerate(runs):
        vals = r["scores"](key)
        cells = [r["name"], f"{r['gb']:.2f}" if r["gb"] else "–", f"{r['summary']['avg_seconds']:.2f}"]
        cells += [delta(vals[c], None if i == 0 else ref.get(c)) if c in vals else "–" for c in cols]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--episode", required=True)
    p.add_argument("--run", action="append", required=True, help="name=path/to/file.gguf (path optional)")
    args = p.parse_args(argv)

    runs = []
    for spec in args.run:
        name, _, gguf = spec.partition("=")
        s = load(args.episode, name)
        gb = Path(gguf).stat().st_size / 1e9 if gguf and Path(gguf).exists() else None
        runs.append({"name": name, "gb": gb, "summary": s,
                     "scores": (lambda s: lambda key: s["overall"] if key is None else s["by_lang"].get(key, {}))(s)})

    parts = [f"## Quantization comparison — {Path(args.episode).name}", "",
             f"Reference: **{runs[0]['name']}**. Brackets show the change from the reference.", "",
             section(runs, None, "Overall")]
    for lang in sorted(runs[0]["summary"]["by_lang"]):
        parts += ["", section(runs, lang, lang)]
    text = "\n".join(parts) + "\n"
    out = Path(args.episode, "results", "QUANT_REPORT.md")
    out.write_text(text, encoding="utf-8")
    print(text)
    print(f"saved -> {out}")


if __name__ == "__main__":
    main()
