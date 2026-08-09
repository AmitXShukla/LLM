# Step 8 — Modern architecture 🏗️

Your Step 1 model rebuilt with RMSNorm, RoPE, SwiGLU, grouped-query attention
and no bias terms — with every change behind a flag, so you can turn them on one
at a time and measure what each one bought you.

## Run it
```bash
pip install torch regex
python modern_gpt.py --smoke                    # ~30s wiring check
python modern_gpt.py --ablate --smoke           # the table, one row per change
python modern_gpt.py --corpus corpus.txt        # the real (still small) run

# or A/B a single change against the Step 1 default
python modern_gpt.py --norm layer --pos learned --ffn gelu --bias
```
- **Hardware:** CPU works for `--smoke`; use a GPU for anything real.
- **Time:** seconds for smoke, minutes to hours otherwise.

The `--ablate` table prints parameter counts next to every loss, so you can tell
whether a change moved quality or just moved capacity. On a toy corpus the
deltas are noise — that is the point of the chapter, not a bug in the file.
