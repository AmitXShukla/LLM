"""
make_calibration.py — calibration text in YOUR language, not English
====================================================================

Smart 4-bit quantization (llama.cpp's "importance matrix", GPTQ, AWQ) looks at
sample text to decide which weights matter most and protects those. Whatever
language that sample is in gets protected. Default samples are English, so a
Hindi or Tamil model quantized with them loses more quality in Hindi or Tamil.

This script writes a calibration file from an episode's own TRAINING data
(never the test data, or your quality numbers would be flattered).

    python make_calibration.py --episode ../ep04-dravidian --out build/calib-ep04.txt
    python make_calibration.py --episode ../ep02-hindi-sanskrit --episode ../ep03-urdu --out build/calib.txt

For a real client, add a few thousand lines of their own text: tickets,
FAQs, policy documents.
"""

import argparse
import json
from pathlib import Path


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--episode", action="append", required=True, help="episode folder(s); repeat for several")
    p.add_argument("--out", default="build/calibration.txt")
    p.add_argument("--extra", nargs="*", default=[], help="extra plain-text files, one passage per line")
    args = p.parse_args(argv)

    lines = []
    for ep in args.episode:
        for line in Path(ep, "data", "train_seed.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            lines.append(r["input"])
            out = r["output"]
            try:                              # JSON answers: keep the human-readable reply
                out = json.loads(out).get("reply", out)
            except (json.JSONDecodeError, AttributeError):
                pass
            lines.append(out)
    for extra in args.extra:
        lines += [ln for ln in Path(extra).read_text(encoding="utf-8").splitlines() if ln.strip()]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} passages, {sum(len(x) for x in lines):,} characters -> {out}")


if __name__ == "__main__":
    main()
