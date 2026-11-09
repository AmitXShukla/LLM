"""
merge_adapter.py — bake the LoRA adapter into the base model
============================================================

Episodes 2–4 saved a small ADAPTER (tens of MB) that sits beside a frozen base
model. Most laptop and phone tools (llama.cpp, Ollama, LM Studio) want ONE
ordinary model file instead. Merging adds the adapter's small matrices into the
base weights for good:  W_merged = W + (alpha / r) * B @ A

    python merge_adapter.py --base Qwen/Qwen3-4B-Instruct-2507 \
        --adapter ../ep03-urdu/adapters/qwen3-4b-instruct-2507 --out merged/hamrah-4b

    python merge_adapter.py --smoke      # offline: tiny model + tiny adapter, then verify

After merging we CHECK that the merged model gives the same answers (logits)
as base + adapter. A merge you have not checked is a merge you cannot sell.

When NOT to merge: on a GPU server serving many clients (Episode 6), keep the
adapters separate, so one base model can serve every client's adapter.
"""

import argparse
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def build_smoke_inputs(out_root):
    """Tiny model + a tiny trained adapter, built offline with Episode 3's data."""
    from common.make_dataset import main as make_dataset
    from common.train_lora import main as train
    ep = HERE.parent / "ep03-urdu"
    make_dataset(["--episode", str(ep)])
    adapter = Path(out_root) / "smoke-adapter"
    if not (adapter / "adapter_config.json").exists():
        train(["--data", str(ep / "build" / "train.jsonl"), "--out", str(adapter), "--smoke"])
    return str(Path(out_root) / "_tiny_model"), str(adapter)   # train_lora --smoke builds it beside the adapter


def merge(base, adapter, out, dtype=torch.bfloat16):
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model = AutoModelForCausalLM.from_pretrained(base, dtype=dtype)
    model = PeftModel.from_pretrained(model, adapter)
    merged = model.merge_and_unload()          # adds B@A into W, removes the adapter layers
    merged.save_pretrained(out)
    AutoTokenizer.from_pretrained(adapter).save_pretrained(out)   # keeps the training chat template
    return out


@torch.no_grad()
def verify(base, adapter, merged_dir, prompt="mera card gum ho gaya hai"):
    """Compare next-token scores of (base + adapter) and the merged model."""
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(adapter)
    ids = tok(prompt, return_tensors="pt")
    with_adapter = PeftModel.from_pretrained(
        AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32), adapter).eval()
    merged = AutoModelForCausalLM.from_pretrained(merged_dir, dtype=torch.float32).eval()
    a = with_adapter(**ids).logits
    b = merged(**ids).logits
    diff = (a - b).abs().max().item()
    same_top = bool((a.argmax(-1) == b.argmax(-1)).all())
    return diff, same_top


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base")
    p.add_argument("--adapter")
    p.add_argument("--out", default="merged/model")
    p.add_argument("--fp32", action="store_true", help="save in float32 (bigger, exact check)")
    p.add_argument("--no-verify", action="store_true")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        args.base, args.adapter = build_smoke_inputs(HERE / "build")
        args.out = str(HERE / "build" / "merged-smoke")
        args.fp32 = True
    if not (args.base and args.adapter):
        raise SystemExit("--base and --adapter are required (or use --smoke)")

    merge(args.base, args.adapter, args.out, torch.float32 if args.fp32 else torch.bfloat16)
    print(f"merged model saved -> {args.out}")
    if not args.no_verify:
        diff, same = verify(args.base, args.adapter, args.out)
        print(f"check: largest score difference {diff:.2e}, same next-token choices: {same}")
        if not same:
            print("WARNING: merged model disagrees with base + adapter. Do not ship it.")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
