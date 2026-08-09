"""
perplexity.py
=============
Perplexity, and the one mistake almost everybody makes with it.

Run it:

    pip install torch regex
    python perplexity.py                          # trains two tiny models, shows the trap
    python perplexity.py --ckpt ../step-09-training/run/best.pt --text held_out.txt

Perplexity roughly means "how surprised is the model by this text". It is
exp(average cross-entropy loss), so it is the same number as your training
loss, wearing a different hat. Lower is better. It is easy to compute and
genuinely useful as a sanity check.

The trap: **perplexity is per TOKEN.** A model with a bigger vocabulary shows
lower perplexity while being no better, because each of its tokens carries more
text. Comparing perplexity across tokenizers is not comparing models — it is
comparing tokenizers, and doing it badly.

The fix is to normalize by something the tokenizer cannot change:

    bits per character = (loss_per_token / ln 2) * (tokens / characters)

That number is comparable across any two models of the same text, whatever
they chopped it into. This file computes both so you can watch the ranking
flip.
"""

import argparse
import math
import sys
from pathlib import Path

import regex
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "step-08-modern-architecture"))
from modern_gpt import Config, ModernGPT, get_batch, estimate_loss, SAMPLE  # noqa: E402


class Codepoint:
    name = "codepoint"

    def __init__(self, text):
        self.units = sorted(set(text))
        self.stoi = {u: i for i, u in enumerate(self.units)}
        self.itos = {i: u for u, i in self.stoi.items()}

    @property
    def vocab_size(self): return len(self.units)
    def encode(self, s): return [self.stoi[c] for c in s if c in self.stoi]
    def decode(self, ids): return "".join(self.itos[int(i)] for i in ids)


class Grapheme(Codepoint):
    name = "grapheme"

    def __init__(self, text):
        self.units = sorted(set(regex.findall(r"\X", text)))
        self.stoi = {u: i for i, u in enumerate(self.units)}
        self.itos = {i: u for u, i in self.stoi.items()}

    def encode(self, s): return [self.stoi[g] for g in regex.findall(r"\X", s) if g in self.stoi]


# ---------------------------------------------------------------------------
def perplexity(loss_per_token: float) -> float:
    """exp of the mean cross-entropy. This is the number people quote."""
    return math.exp(loss_per_token)


def bits_per_char(loss_per_token: float, n_tokens: int, n_chars: int) -> float:
    """The number people should quote when tokenizers differ.

    Cross-entropy comes out in nats, so divide by ln 2 for bits. Then rescale
    from 'per token' to 'per character' by the compression ratio. Nothing here
    depends on the vocabulary, which is exactly the point.
    """
    return (loss_per_token / math.log(2)) * (n_tokens / n_chars)


def train_small(tok, text, device, steps=300, seed=1337):
    torch.manual_seed(seed)                            # same seed for both, or it's not an A/B
    cfg = Config()
    cfg.block_size, cfg.n_embd, cfg.n_head, cfg.n_kv_head, cfg.n_layer = 32, 64, 4, 2, 2
    cfg.batch_size, cfg.eval_iters = 16, 20

    data = torch.tensor(tok.encode(text), dtype=torch.long)
    n = int(0.9 * len(data))
    splits = {"train": data[:n], "val": data[n:]}

    model = ModernGPT(cfg, tok.vocab_size).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4)
    for _ in range(steps):
        xb, yb = get_batch(splits["train"], cfg, device)
        _, loss = model(xb, yb)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    return model, cfg, splits, estimate_loss(model, splits, cfg, device)["val"]


@torch.no_grad()
def eval_checkpoint(ckpt_path: Path, text: str, device: str):
    ck = torch.load(ckpt_path, map_location=device, weights_only=False)
    tok = Grapheme("")
    tok.units = ck["vocab"]
    tok.stoi = {u: i for i, u in enumerate(tok.units)}
    tok.itos = {i: u for u, i in tok.stoi.items()}

    cfg = Config()
    model = ModernGPT(cfg, tok.vocab_size).to(device)
    model.load_state_dict(ck["model"])
    model.eval()

    ids = torch.tensor(tok.encode(text), dtype=torch.long, device=device)
    total, count = 0.0, 0
    for i in range(0, len(ids) - cfg.block_size - 1, cfg.block_size):
        x = ids[i:i + cfg.block_size].unsqueeze(0)
        y = ids[i + 1:i + cfg.block_size + 1].unsqueeze(0)
        _, loss = model(x, y)
        total += loss.item() * x.numel()
        count += x.numel()
    return total / count, count, len(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=None, help="a checkpoint from Step 9")
    ap.add_argument("--text", default=None, help="held-out text file")
    ap.add_argument("--steps", type=int, default=80)
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    text = Path(args.text).read_text("utf-8") if args.text else SAMPLE

    if args.ckpt:
        loss, n_tok, n_chr = eval_checkpoint(Path(args.ckpt), text, device)
        print(f"loss/token     {loss:.4f}")
        print(f"perplexity     {perplexity(loss):.2f}   (per token — do not compare across tokenizers)")
        print(f"bits/char      {bits_per_char(loss, n_tok, n_chr):.4f}   (comparable)")
        return

    # --- the demonstration: same text, same model, two tokenizers -----------
    print(f"device={device}  training two identical models on two tokenizers…\n")
    rows = []
    for Tok in (Codepoint, Grapheme):
        tok = Tok(text)
        _, _, _, val = train_small(tok, text, device, steps=args.steps)
        n_tok = len(tok.encode(text))
        rows.append((tok.name, tok.vocab_size, n_tok, val,
                     perplexity(val), bits_per_char(val, n_tok, len(text))))

    print(f"{'tokenizer':<12} {'vocab':>7} {'tokens':>8} {'loss':>8} "
          f"{'perplexity':>12} {'bits/char':>11}")
    print("-" * 62)
    for r in rows:
        print(f"{r[0]:<12} {r[1]:>7} {r[2]:>8} {r[3]:>8.4f} {r[4]:>12.2f} {r[5]:>11.4f}")

    best_ppl = min(rows, key=lambda r: r[4])[0]
    best_bpc = min(rows, key=lambda r: r[5])[0]
    print(f"\nlowest perplexity: {best_ppl}")
    print(f"lowest bits/char:  {best_bpc}")
    if best_ppl != best_bpc:
        print("\nThe two metrics disagree, and bits/char is the one telling the truth.")
        print("Report perplexity if you like, but never rank models with it unless")
        print("they share a tokenizer.")
    else:
        print("\nThey agree here. They will not always, and the failure is silent —")
        print("so report bits/char anyway.")


if __name__ == "__main__":
    main()
