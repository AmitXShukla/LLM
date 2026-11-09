# Episode 5 — Quantize your fine-tuned model and run it on a laptop 💻

**Business twist:** the offline demo. You walk into a bank, a hospital or a
government office with a laptop, unplug the network cable, and show *their*
assistant answering *their* customers' questions in Urdu, Hindi or Tamil. No
data leaves the room. For privacy-sensitive clients that demo is often what
gets the project approved.

## The path

```
LoRA adapter ─▶ merge_adapter.py ─▶ merged model ─▶ export_gguf.sh ─▶ GGUF files ─▶ make_modelfile.py ─▶ Ollama
 (Ep 2–4)        (bake it in,        (~8 GB for 4B   (bf16 → Q8_0,      (2–5 GB)       (+ client's rules)   on any laptop
                  then CHECK)          in bf16)        Q5_K_M, Q4_K_M)
                                                            │
                                                  compare_quants.sh + quant_table.py
                                                  (same test set, every language)
```

## What's here

| File | What it does |
|---|---|
| `quantize_by_hand.py` | quantizes one weight matrix by hand: bits, scales, groups, outliers. Runs anywhere in seconds |
| `merge_adapter.py` | merges a LoRA adapter into its base model, then **checks** the merged model gives the same answers. `--smoke` runs offline |
| `make_calibration.py` | calibration text from the episode's own training data, so quantization protects *your* languages |
| `export_gguf.sh` | llama.cpp: convert to GGUF, optional importance matrix, quantize to several levels |
| `make_modelfile.py` | an Ollama Modelfile with the GGUF file, the client's system prompt and temperature 0 |
| `compare_quants.sh` | creates an Ollama model per GGUF file and scores each one with `common/evaluate.py` |
| `quant_table.py` | size, speed and every score per quantization level, with the change from the reference, per language |

## Run it

```bash
cd code/season-2/ep05-run-on-laptop

python quantize_by_hand.py                         # the idea, on one matrix
python merge_adapter.py --smoke                    # the mechanics, offline

# the real thing, after Episode 3 trained an adapter on the DGX Spark
python merge_adapter.py --base Qwen/Qwen3-4B-Instruct-2507 \
    --adapter ../ep03-urdu/adapters/qwen3-4b-instruct-2507 --out merged/hamrah-4b
bash export_gguf.sh merged/hamrah-4b out/hamrah-4b ../ep03-urdu
bash compare_quants.sh out/hamrah-4b ../ep03-urdu support

# then, on the laptop: copy the chosen .gguf and its Modelfile
ollama create hamrah-support -f Modelfile.local-q4-k-m
ollama run hamrah-support "mera card gum ho gaya hai"
```

## What the quantization levels mean (llama.cpp names)

| Level | Roughly | Size for a 4B model | Use it when |
|---|---|---|---|
| `bf16` | 16 bits per weight | ~8 GB | reference only |
| `Q8_0` | ~8.5 bits | ~4.3 GB | quality must not move; plenty of memory |
| `Q5_K_M` | ~5.7 bits | ~2.9 GB | a good middle ground |
| `Q4_K_M` | ~4.8 bits | ~2.5 GB | the usual laptop and phone choice; **test it per language** |

Sizes are approximate: the embedding table and a few other tensors are kept at
higher precision.

## Rules that save you from shipping a broken model

1. **Check the merge** (`merge_adapter.py` does it for you).
2. **Calibrate on your languages**: pass the episode folder to `export_gguf.sh`.
3. **Re-test every quantization level on the same test set, per language.**
   Low-resource languages and scripts usually lose more than English.
4. **Pick the smallest file whose scores stay within a point or two of the
   reference in every language**, not just on average.

## Tested here

The full chain was run offline: hand quantization, merge + check on a tiny
model, `export_gguf.sh` with a real llama.cpp build (convert, importance
matrix, `Q8_0` and `Q4_K_M`), and `compare_quants.sh` against the mock server.
Real model quality numbers come from your run on the DGX Spark.
