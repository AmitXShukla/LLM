"""
train.py
========
The real training run. Same four lines at the centre as Step 1 — everything
else in this file exists to stop those four lines from wasting a week of GPU
time.

Run it:

    pip install torch regex
    python train.py --smoke                      # ~1 min, checks the WHOLE pipeline
    python train.py --corpus corpus.txt --steps 20000
    python train.py --resume ckpt/latest.pt      # pick up from a crash

Six things this file adds to Step 1's loop, in the order they will matter to you:

  1. bf16 autocast          - half the memory, most of the speed
  2. gradient accumulation  - a big effective batch on a small card
  3. gradient checkpointing - trades ~30% time for a lot of memory
  4. a real LR schedule     - cosine or WSD, with warmup
  5. grad-norm logging      - your earliest warning that a run is going bad
  6. checkpoint + resume    - so a bad run costs you an hour, not a week

The single most important line in this file is the smoke test. A short run at
1/100th scale that exercises data loading, training, evaluation, checkpointing,
resume and sampling is the difference between finding a bug in ninety seconds
and finding it nine hours into a paid run.
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "step-08-modern-architecture"))
from modern_gpt import (Config, ModernGPT, GraphemeTokenizer,   # noqa: E402
                        get_batch, estimate_loss, SAMPLE)


# ---------------------------------------------------------------------------
# 1. Precision. bf16, never fp16.
# ---------------------------------------------------------------------------
def pick_dtype(device):
    """Both are 16-bit. The difference is what they spend the bits on.

    fp16 has more precision and a narrow range; bf16 has the same range as
    fp32 and less precision. Language model training cares far more about
    range than precision — gradients span many orders of magnitude — so fp16
    overflows and needs a loss scaler, and bf16 just works.

    If your card predates Ampere it has no bf16 and you fall back to fp32.
    That is fine; it is slower, not wrong.
    """
    if device == "cuda" and torch.cuda.is_bf16_supported():
        return torch.bfloat16
    return torch.float32


# ---------------------------------------------------------------------------
# 2. The learning rate schedule.
# ---------------------------------------------------------------------------
def lr_at(step, cfg):
    """Warmup, then decay. Two schedules, one function.

    cosine: warm up, then decay smoothly to lr_min. The standard choice, and
            the right default. Its one drawback: the shape depends on the TOTAL
            step count, so you must decide how long the run is before it starts.

    wsd:    warm up, hold flat for most of the run, decay only at the end.
            Because the middle is flat, you can branch a new experiment off any
            point in it without redoing warmup — and you can decide to train
            longer halfway through. Very useful while you are still exploring.
    """
    warm, total = cfg["warmup"], cfg["steps"]
    lr, lr_min = cfg["lr"], cfg["lr"] * 0.1

    if step < warm:                                   # linear warmup, both schedules
        return lr * (step + 1) / warm

    if cfg["schedule"] == "wsd":
        decay_from = int(total * 0.8)                 # last 20% decays
        if step < decay_from:
            return lr                                 # the long flat "stable" phase
        frac = (step - decay_from) / max(total - decay_from, 1)
        return lr_min + (lr - lr_min) * (1 - frac)    # linear decay to lr_min

    frac = (step - warm) / max(total - warm, 1)       # cosine
    return lr_min + 0.5 * (lr - lr_min) * (1 + math.cos(math.pi * frac))


# ---------------------------------------------------------------------------
# 3. Checkpoints. Save often; a bad run should cost an hour, not a week.
# ---------------------------------------------------------------------------
def save_ckpt(path, model, opt, step, cfg, tok, best_val):
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": model.state_dict(), "optim": opt.state_dict(),
                "step": step, "cfg": cfg, "vocab": tok.units,
                "best_val": best_val}, path)


def load_ckpt(path, model, opt, device):
    ck = torch.load(path, map_location=device, weights_only=False)
    model.load_state_dict(ck["model"])
    opt.load_state_dict(ck["optim"])
    return ck["step"], ck.get("best_val", float("inf"))


# ---------------------------------------------------------------------------
# 4. The loop.
# ---------------------------------------------------------------------------
def train(model, opt, splits, cfg, tok, device, out_dir):
    dtype = pick_dtype(device)
    use_amp = dtype != torch.float32
    log_path = out_dir / "log.jsonl"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"device={device} dtype={dtype} params={sum(p.numel() for p in model.parameters())/1e6:.2f}M")
    print(f"schedule={cfg['schedule']} steps={cfg['steps']} "
          f"micro_batch={cfg['micro_batch']} accum={cfg['accum']} "
          f"-> effective batch {cfg['micro_batch'] * cfg['accum']}")
    print(f"{'step':>7} {'lr':>9} {'train':>8} {'val':>8} {'|grad|':>8} {'tok/s':>9}")
    print("-" * 56)

    start, best_val = cfg["start_step"], cfg["best_val"]
    t0, tokens_seen = time.time(), 0

    for step in range(start, cfg["steps"]):
        lr = lr_at(step, cfg)
        for g in opt.param_groups:
            g["lr"] = lr

        # --- gradient accumulation ---------------------------------------
        # Run several small batches, add up their gradients, update once. Four
        # micro-batches of 8 behaves almost exactly like one batch of 32, but
        # only ever holds 8 sequences of activations in memory at a time.
        opt.zero_grad(set_to_none=True)
        for micro in range(cfg["accum"]):
            xb, yb = get_batch(splits["train"], model.cfg, device)
            with torch.autocast(device_type=device, dtype=dtype, enabled=use_amp):
                _, loss = model(xb, yb)
            # Divide by accum so the summed gradient equals the average, not
            # the total. Forget this and your effective learning rate is
            # multiplied by accum, and you will blame the optimizer.
            (loss / cfg["accum"]).backward()
            tokens_seen += xb.numel()

        # --- the early warning signal ------------------------------------
        # clip_grad_norm_ returns the norm BEFORE clipping, which is the number
        # you actually want to watch. It usually starts climbing a few hundred
        # steps before the loss does anything visible on the chart.
        gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), cfg["clip"])
        opt.step()

        if step % cfg["log_every"] == 0 or step == cfg["steps"] - 1:
            losses = estimate_loss(model, splits, model.cfg, device)
            tps = tokens_seen / max(time.time() - t0, 1e-6)
            print(f"{step:>7} {lr:>9.2e} {losses['train']:>8.4f} {losses['val']:>8.4f} "
                  f"{float(gnorm):>8.3f} {tps:>9,.0f}")
            with log_path.open("a") as f:
                f.write(json.dumps({"step": step, "lr": lr, "grad_norm": float(gnorm),
                                    **losses}) + "\n")

            if losses["val"] < best_val:
                best_val = losses["val"]
                save_ckpt(out_dir / "best.pt", model, opt, step, cfg, tok, best_val)
            save_ckpt(out_dir / "latest.pt", model, opt, step, cfg, tok, best_val)

            # --- the two failures you already know, from Step 2 ------------
            if not math.isfinite(losses["train"]):
                print("\n  NaN loss. Learning rate too high, or fp16 overflow.")
                print("  Roll back to best.pt, halve the LR, continue. This is routine.")
                break
            if losses["val"] > best_val * 1.15 and step > cfg["warmup"] * 3:
                print(f"  ^ val loss {losses['val']/best_val:.0%} of best "
                      f"— overfitting (Step 2, experiment 5)")

    return best_val


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=None)
    ap.add_argument("--out", default="run")
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--schedule", default="cosine", choices=["cosine", "wsd"])
    ap.add_argument("--micro-batch", type=int, default=16)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--clip", type=float, default=1.0)
    ap.add_argument("--checkpointing", action="store_true", help="recompute activations to save memory")
    ap.add_argument("--resume", default=None)
    ap.add_argument("--smoke", action="store_true", help="1/100th scale run of the WHOLE pipeline")
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    text = Path(args.corpus).read_text("utf-8") if args.corpus else SAMPLE
    tok = GraphemeTokenizer(text)
    data = torch.tensor(tok.encode(text), dtype=torch.long)
    n = int(0.9 * len(data))
    splits = {"train": data[:n], "val": data[n:]}

    mcfg = Config()
    mcfg.batch_size = args.micro_batch
    mcfg.eval_iters = 20
    steps = args.steps
    if args.smoke:
        mcfg.block_size, mcfg.n_embd, mcfg.n_head, mcfg.n_kv_head, mcfg.n_layer = 32, 64, 4, 2, 2
        mcfg.batch_size, mcfg.eval_iters = 8, 5
        steps = 60

    model = ModernGPT(mcfg, tok.vocab_size).to(device)

    if args.checkpointing:
        # Do not store activations for the backward pass; recompute them.
        # ~30% slower, and it can be the difference between a run that fits and
        # a run that does not.
        for blk in model.blocks:
            blk.forward = _checkpointed(blk.forward)

    opt = torch.optim.AdamW(model.parameters(), lr=args.lr,
                            betas=(0.9, 0.95), weight_decay=0.1)

    cfg = {"steps": steps, "lr": args.lr, "warmup": max(int(steps * 0.02), 5),
           "schedule": args.schedule, "micro_batch": mcfg.batch_size,
           "accum": 1 if args.smoke else args.accum, "clip": args.clip,
           "log_every": max(steps // 10, 1), "start_step": 0,
           "best_val": float("inf")}

    if args.resume:
        cfg["start_step"], cfg["best_val"] = load_ckpt(Path(args.resume), model, opt, device)
        print(f"resumed from {args.resume} at step {cfg['start_step']}")

    out_dir = Path(args.out)
    best = train(model, opt, splits, cfg, tok, device, out_dir)
    print(f"\nbest val loss {best:.4f}  ->  {out_dir}/best.pt")

    start = torch.tensor([tok.encode("विद्या")], dtype=torch.long, device=device)
    print("\n----- sample -----")
    print(tok.decode(model.generate(start, 100)[0].tolist()))


def _checkpointed(fn):
    from torch.utils.checkpoint import checkpoint

    def wrapper(*a, **kw):
        return checkpoint(fn, *a, use_reentrant=False, **kw)
    return wrapper


if __name__ == "__main__":
    main()
