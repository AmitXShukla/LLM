"""
fit_calculator.py — will this model fit on that device, and how fast will it be?
================================================================================

Two simple rules answer most "can it run on a Raspberry Pi / Jetson / phone?"
questions before you buy anything:

  MEMORY = weights + KV cache + a little working space
      weights   = parameters x bits-per-weight / 8
      KV cache  = 2 (keys and values) x layers x KV heads x head size
                  x context length x users x bytes per value

  SPEED (writing) ~ memory bandwidth / size of the weights
      To write ONE token, a small device must read EVERY weight from memory
      once. So a 2.5 GB model on a device that moves 17 GB/s can write at most
      about 17 / 2.5 ≈ 7 tokens a second; in practice about half that.

    python fit_calculator.py --device raspberry-pi-5-8gb
    python fit_calculator.py --model qwen3-1.7b --quant Q4_K_M         # every device
    python fit_calculator.py --device phone-8gb --context 2048
    python fit_calculator.py --config path/to/config.json --params 3.2 --device jetson-orin-nano-8gb

All device numbers are ROUGH public figures and all speeds are ESTIMATES.
Measure on the real device with bench_device.py before promising anything.
"""

import argparse
import json
from pathlib import Path

# name: (parameters in billions, layers, KV heads, head size). Check a model's
# config.json for exact values; --config reads them for you.
MODELS = {
    "qwen3-0.6b": (0.6, 28, 8, 128),
    "qwen3-1.7b": (1.7, 28, 8, 128),
    "qwen3-4b": (4.0, 36, 8, 128),
    "qwen3-8b": (8.2, 36, 8, 128),
    "gemma-3-1b": (1.0, 26, 1, 256),
    "gemma-3-4b": (3.9, 34, 4, 256),
}
# Note: most Gemma 3 layers only remember a short "sliding window" of recent
# tokens, so its real KV cache is smaller than this simple formula says.

# llama.cpp quantization names -> approximate bits per weight, including scales
QUANTS = {"F16": 16.0, "Q8_0": 8.5, "Q6_K": 6.6, "Q5_K_M": 5.7, "Q4_K_M": 4.85, "Q4_0": 4.55, "Q3_K_M": 3.9}

# name: (total RAM GB, usable for the model GB, memory bandwidth GB/s, note)
DEVICES = {
    "raspberry-pi-5-8gb": (8, 5.5, 17, "CPU only"),
    "jetson-orin-nano-8gb": (8, 6.0, 102, "'Super' variant; CPU and GPU share memory"),
    "phone-8gb": (8, 3.5, 60, "Android/iOS keep most memory for themselves"),
    "phone-12gb": (12, 5.5, 77, "recent flagship"),
    "laptop-16gb": (16, 10.0, 80, "CPU, dual-channel DDR5"),
    "mac-16gb": (16, 11.0, 100, "Apple silicon, unified memory"),
    "dgx-spark": (128, 110.0, 273, "unified memory"),
}

KV_BYTES = {"f16": 2.0, "q8_0": 1.0625}
WORKSPACE_GB = 0.5      # compute buffers, tokenizer, the app itself
EFFICIENCY = 0.5        # share of theoretical bandwidth real software achieves


def weights_gb(params_b, quant):
    return params_b * 1e9 * QUANTS[quant] / 8 / 1e9


def kv_cache_gb(layers, kv_heads, head_dim, context, users=1, kv_type="f16"):
    return 2 * layers * kv_heads * head_dim * context * users * KV_BYTES[kv_type] / 1e9


def estimate(model, quant, device, context=4096, users=1, kv_type="f16"):
    params_b, layers, kv_heads, head_dim = model
    _, usable, bandwidth, _ = device
    w = weights_gb(params_b, quant)
    kv = kv_cache_gb(layers, kv_heads, head_dim, context, users, kv_type)
    total = w + kv + WORKSPACE_GB
    headroom = (usable - total) / usable
    verdict = "fits" if headroom >= 0.15 else ("tight" if headroom >= 0 else "no")
    tok_s = EFFICIENCY * bandwidth / w
    return {"weights_gb": w, "kv_gb": kv, "total_gb": total, "verdict": verdict, "tok_s": tok_s}


def row(cells):
    return "| " + " | ".join(cells) + " |"


def by_device(name, context, users, kv_type, models):
    dev = DEVICES[name]
    print(f"\n{name}: {dev[0]} GB RAM, ~{dev[1]} GB usable, ~{dev[2]} GB/s ({dev[3]}); "
          f"context {context}, {users} user(s)\n")
    head = ["model", "quant", "weights", "KV cache", "total", "fits?", "~tokens/s"]
    print(row(head))
    print("|" + "---|" * len(head))
    for mname, m in models.items():
        for q in ("Q8_0", "Q5_K_M", "Q4_K_M"):
            e = estimate(m, q, dev, context, users, kv_type)
            print(row([mname, q, f"{e['weights_gb']:.1f} GB", f"{e['kv_gb']:.2f} GB", f"{e['total_gb']:.1f} GB",
                       e["verdict"], f"{e['tok_s']:.0f}" if e["verdict"] != "no" else "–"]))


def by_model(mname, m, quant, context, users, kv_type):
    print(f"\n{mname} at {quant}, context {context}, {users} user(s)\n")
    head = ["device", "usable", "needs", "fits?", "~tokens/s", "note"]
    print(row(head))
    print("|" + "---|" * len(head))
    for dname, dev in DEVICES.items():
        e = estimate(m, quant, dev, context, users, kv_type)
        print(row([dname, f"{dev[1]} GB", f"{e['total_gb']:.1f} GB", e["verdict"],
                   f"{e['tok_s']:.0f}" if e["verdict"] != "no" else "–", dev[3]]))


def model_from_config(path, params_b):
    c = json.loads(Path(path).read_text())
    c = c.get("text_config", c)                       # multimodal configs nest the text model
    head_dim = c.get("head_dim") or c["hidden_size"] // c["num_attention_heads"]
    return (params_b, c["num_hidden_layers"], c.get("num_key_value_heads", c["num_attention_heads"]), head_dim)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--device", choices=sorted(DEVICES))
    p.add_argument("--model", choices=sorted(MODELS))
    p.add_argument("--quant", choices=sorted(QUANTS), default="Q4_K_M")
    p.add_argument("--context", type=int, default=4096, help="tokens of conversation the model can hold")
    p.add_argument("--users", type=int, default=1, help="conversations at the same time")
    p.add_argument("--kv", choices=sorted(KV_BYTES), default="f16", help="KV cache precision")
    p.add_argument("--config", help="a model's config.json (needs --params)")
    p.add_argument("--params", type=float, help="parameters in billions, with --config")
    args = p.parse_args(argv)

    models = dict(MODELS)
    if args.config:
        if not args.params:
            raise SystemExit("--config needs --params (billions)")
        models = {Path(args.config).parent.name or "custom": model_from_config(args.config, args.params)}
        args.model = args.model or next(iter(models))
    if args.device:
        by_device(args.device, args.context, args.users, args.kv, models)
    if args.model:
        by_model(args.model, models[args.model], args.quant, args.context, args.users, args.kv)
    if not args.device and not args.model:
        p.error("give --device and/or --model")
    print("\nEstimates only: 'tight' means under 15% memory to spare. Measure with bench_device.py.")


if __name__ == "__main__":
    main()
