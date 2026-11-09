"""
fertility.py — measure the "token tax" for each language
========================================================

Fertility = tokens per word. English on most tokenizers is about 1.3.
Hindi, Tamil, Telugu, Kannada and Urdu on English-centric tokenizers can be
several times higher. Higher fertility means:

  * a bigger API bill (you pay per token),
  * slower answers (more tokens to generate),
  * less text fitting into the context window.

Indic-aware tokenizers (Sarvam's, for example) bring it down. This script
measures it on real text from our episodes, so the cost calculator uses
numbers, not guesses.

    python fertility.py --tokenizers Qwen/Qwen3-8B sarvamai/sarvam-30b google/gemma-3-4b-it
    python fertility.py --tokenizers ../ep02-hindi-sanskrit/build/_tiny_model   # offline check

Text comes from every episode's data/*.jsonl, grouped by language code.
Add your client's text with --extra file.txt:lang (one line per sentence).
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def collect_texts(extra):
    texts = defaultdict(list)
    for f in sorted(ROOT.glob("ep0*/data/*_seed.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                lang = r["lang"]
                texts[lang].append(r["input"])
                if not r.get("meta", {}).get("checks", [""])[0].startswith("json"):
                    texts[lang].append(r["output"])
    for spec in extra or []:
        path, lang = spec.rsplit(":", 1)
        texts[lang] += [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
    return texts


def fertility(tok, sentences):
    words = sum(len(s.split()) for s in sentences)
    tokens = sum(len(tok.encode(s, add_special_tokens=False)) for s in sentences)
    return tokens / max(1, words)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--tokenizers", nargs="+", required=True)
    p.add_argument("--extra", nargs="*", help="file.txt:lang")
    args = p.parse_args(argv)

    from transformers import AutoTokenizer
    texts = collect_texts(args.extra)
    langs = sorted(texts)
    print("tokens per word (lower is cheaper and faster)\n")
    print(f"{'tokenizer':<40}" + "".join(f"{lang:>9}" for lang in langs))
    for name in args.tokenizers:
        try:
            tok = AutoTokenizer.from_pretrained(name)
        except Exception as e:  # gated or missing models should not kill the whole table
            print(f"{name:<40} could not load: {e.__class__.__name__}", file=sys.stderr)
            continue
        row = "".join(f"{fertility(tok, texts[lang]):>9.2f}" for lang in langs)
        print(f"{Path(name).name if Path(name).exists() else name:<40}{row}")


if __name__ == "__main__":
    main()
