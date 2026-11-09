"""
quantize_by_hand.py — what "4-bit" actually does to a model, in 100 lines
==========================================================================

Before we use the real tools (llama.cpp, Ollama), we quantize ONE weight
matrix ourselves, so the words stop being magic:

  * "8-bit" / "4-bit": store each weight as a small whole number
  * "scale":           one ordinary number that turns those whole numbers back
                       into approximately the original weights
  * "group size":      how many weights share one scale

    python quantize_by_hand.py                         # a realistic random matrix
    python quantize_by_hand.py --model ../ep02-hindi-sanskrit/build/_tiny_model

Real LLM weights are mostly small, with a few large "outliers". Outliers are
the whole story: one big value forces a big scale, and every small value next
to it gets rounded to zero. Watch what per-tensor, per-row and group-wise
scales do about it. GGUF's Q4_K_M, GPTQ and AWQ are refinements of the
group-wise idea.
"""

import argparse

import torch


def fake_llm_weight(rows=1024, cols=1024, outliers=20, seed=0):
    """Mostly small Gaussian weights plus a few large outliers, like real LLMs."""
    g = torch.Generator().manual_seed(seed)
    w = torch.randn(rows, cols, generator=g) * 0.02
    idx = torch.randint(0, rows * cols, (outliers,), generator=g)
    w.view(-1)[idx] = torch.randn(outliers, generator=g).sign() * 0.6
    return w


def quantize(w, bits, group=None):
    """Symmetric 'absmax' quantization.

    group=None -> one scale for the whole matrix (per-tensor)
    group=-1   -> one scale per row
    group=k    -> one scale per k consecutive weights in a row
    Returns (dequantized weights, effective bits per weight including scales).
    """
    qmax = 2 ** (bits - 1) - 1                     # 127 for 8-bit, 7 for 4-bit
    rows, cols = w.shape
    if group is None:
        blocks = w.reshape(1, -1)
    elif group == -1:
        blocks = w
    else:
        blocks = w.reshape(rows, cols // group, group)
    scale = blocks.abs().amax(dim=-1, keepdim=True).clamp(min=1e-12) / qmax
    q = torch.round(blocks / scale).clamp(-qmax, qmax)     # the small whole numbers we store
    deq = (q * scale).reshape(rows, cols)                   # what the model computes with
    n_scales = scale.numel()
    bpw = bits + 16 * n_scales / w.numel()                  # each scale stored as 16-bit
    return deq, bpw


def report(w, label):
    x = torch.randn(64, w.shape[0], generator=torch.Generator().manual_seed(1))   # pretend activations
    y = x @ w
    cases = [("bf16 (original)", 16, "keep"), ("int8 per-tensor", 8, None), ("int8 per-row", 8, -1),
             ("int4 per-tensor", 4, None), ("int4 per-row", 4, -1),
             ("int4 groups of 128", 4, 128), ("int4 groups of 32", 4, 32)]
    print(f"\n{label}: {w.shape[0]} x {w.shape[1]} = {w.numel():,} weights\n")
    print(f"{'method':<22}{'bits/weight':>12}{'size':>10}{'zeroed':>9}{'output error':>14}")
    for name, bits, group in cases:
        if group == "keep":
            deq, bpw = w, 16.0
        else:
            deq, bpw = quantize(w, bits, group)
        zeroed = ((deq == 0) & (w != 0)).float().mean().item()     # small weights rounded away
        err = ((x @ deq - y).norm() / y.norm()).item()
        size_kb = w.numel() * bpw / 8 / 1024
        print(f"{name:<22}{bpw:>12.2f}{size_kb:>8.0f}KB{zeroed:>8.0%}{err:>13.1%}")
    print("\nRead it like this: 'output error' is how far this layer's answer moves.\n"
          "* One scale for the whole matrix + 4 bits = disaster: a few outliers set the\n"
          "  scale, and almost every small weight rounds to zero.\n"
          "* A scale per row, or per small group, cuts the damage sharply for a fraction\n"
          "  of a bit extra. 8-bit with per-row scales is nearly lossless.\n"
          "* 4-bit is never free. That is why we re-test quality after quantizing,\n"
          "  in every language, not just English.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", help="optional HF model folder: quantize one of its real weight matrices")
    p.add_argument("--layer", default="mlp.down_proj", help="which linear layer (substring match)")
    args = p.parse_args(argv)

    if args.model:
        from transformers import AutoModelForCausalLM
        m = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32)
        name, w = next((n, t.detach()) for n, t in m.named_parameters()
                       if args.layer in n and n.endswith("weight") and t.dim() == 2)
        cols = (w.shape[1] // 128) * 128 or w.shape[1]
        w = w[:, :cols]
        report(w, f"{args.model} :: {name}")
    else:
        report(fake_llm_weight(), "Realistic random weight matrix (with 20 outliers)")


if __name__ == "__main__":
    main()
