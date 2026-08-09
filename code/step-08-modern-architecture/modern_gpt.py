"""
modern_gpt.py
=============
Your Step 1 model, rebuilt with the architecture people actually use today —
and every change put behind a flag, so you can turn them on one at a time and
measure what each one bought you.

Run it:

    pip install torch regex
    python modern_gpt.py --smoke                 # ~30s wiring check
    python modern_gpt.py --ablate                # the whole table, one row per change
    python modern_gpt.py --corpus corpus.txt     # the real (still small) run

The five changes, and the Step 1 line each one replaces:

    Step 1 (2017)                    modern                flag
    ------------------------------   -------------------   ---------------
    nn.LayerNorm                     RMSNorm               --norm
    nn.Embedding(block_size, n_embd) RoPE                  --pos
    Linear -> GeLU -> Linear         SwiGLU                --ffn
    every head has its own K,V       grouped-query (GQA)   --n-kv-head
    bias=True everywhere             bias=False            --bias
                                     QK-norm (optional)    --qk-norm

The discipline is the same as Step 2: change ONE thing, run, write down what
happened. A table of five measured deltas on your own Sanskrit is worth more
than any architecture blog post, because it is about your data.

Two honest notes before you read the numbers this prints:

  1. On a toy corpus these deltas are NOISE. Several of them will come out
     backwards. That is expected and it is why the file prints parameter counts
     next to every row — so you can see that the comparison was fair even when
     the result is not useful yet.

  2. Most of these changes were designed for models 100x bigger than the one
     you can train this weekend. GQA in particular buys you almost nothing at
     this size; it buys you serving memory in Step 18. Set it up now anyway,
     because retrofitting an attention change into trained weights is painful.
"""

import argparse
import math
import time
from pathlib import Path

import regex
import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# The knobs. Same shape as Step 1's Config, plus one flag per architecture change.
# ---------------------------------------------------------------------------
class Config:
    block_size = 128
    n_embd     = 256
    n_head     = 8
    n_kv_head  = 2        # < n_head enables grouped-query attention; == n_head is plain MHA
    n_layer    = 4
    dropout    = 0.1

    norm    = "rms"       # "rms" | "layer"
    pos     = "rope"      # "rope" | "learned"
    ffn     = "swiglu"    # "swiglu" | "gelu"
    bias    = False       # 2017 said True. It was not helping.
    qk_norm = False       # turn on only if training is unstable

    batch_size    = 32
    max_iters     = 2000
    eval_interval = 250
    eval_iters    = 40
    learning_rate = 3e-4


# ---------------------------------------------------------------------------
# 1. RMSNorm — LayerNorm with the mean subtraction taken out.
# ---------------------------------------------------------------------------
class RMSNorm(nn.Module):
    """LayerNorm centres the vector (subtract mean) and scales it (divide by
    std). RMSNorm skips the centring and just divides by the root-mean-square.

    It turns out the centring was not doing much work. Removing it means one
    less pass over the tensor and one less running statistic, which is why
    every current model uses this."""

    def __init__(self, dim, eps=1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))    # note: gain only, no bias

    def forward(self, x):
        rms = x.pow(2).mean(-1, keepdim=True).add(self.eps).rsqrt()
        return x * rms * self.weight


def make_norm(cfg, dim):
    return RMSNorm(dim) if cfg.norm == "rms" else nn.LayerNorm(dim, bias=cfg.bias)


# ---------------------------------------------------------------------------
# 2. RoPE — rotate the queries and keys instead of adding a position vector.
# ---------------------------------------------------------------------------
def build_rope_cache(head_dim, max_len, base=10000.0, device="cpu"):
    """Precompute cos and sin for every position. Cheap, done once."""
    # Each PAIR of dimensions gets its own rotation frequency. Low dimensions
    # rotate fast (they encode fine, local position); high dimensions rotate
    # slowly (they encode coarse, long-range position).
    inv_freq = 1.0 / (base ** (torch.arange(0, head_dim, 2, device=device).float() / head_dim))
    t = torch.arange(max_len, device=device).float()
    freqs = torch.outer(t, inv_freq)                  # (T, head_dim/2)
    return freqs.cos(), freqs.sin()


def apply_rope(x, cos, sin):
    """Rotate each (even, odd) pair of dimensions by the position's angle.

    The point of doing it this way: when a query at position 10 meets a key at
    position 3, the two rotations partially cancel and what survives depends on
    10 - 3 = 7. The model gets *relative* distance for free, without anyone
    adding a distance embedding. That is also what makes context extension
    possible in Step 19 — you can stretch the angles.
    """
    B, H, T, D = x.shape
    x1, x2 = x[..., 0::2], x[..., 1::2]               # even and odd dimensions
    c = cos[:T].view(1, 1, T, D // 2)
    s = sin[:T].view(1, 1, T, D // 2)
    out = torch.stack([x1 * c - x2 * s,               # standard 2D rotation
                       x1 * s + x2 * c], dim=-1)
    return out.flatten(-2)


# ---------------------------------------------------------------------------
# 3. Attention, with grouped-query support.
# ---------------------------------------------------------------------------
class Attention(nn.Module):
    """One module replacing Step 1's `Head` + `MultiHeadAttention`.

    The change worth understanding is `n_kv_head`. In Step 1 every query head
    had its own keys and values. Here several query heads SHARE one K/V pair.
    Quality barely moves. What drops is the size of the KV cache you carry
    during generation — which is the thing that actually limits how many users
    you can serve at once (Step 18).
    """

    def __init__(self, cfg):
        super().__init__()
        assert cfg.n_embd % cfg.n_head == 0
        assert cfg.n_head % cfg.n_kv_head == 0, "n_head must divide evenly by n_kv_head"
        self.n_head, self.n_kv_head = cfg.n_head, cfg.n_kv_head
        self.head_dim = cfg.n_embd // cfg.n_head
        self.rope = cfg.pos == "rope"

        # Note the asymmetry: q is full width, k and v are narrower. That IS GQA.
        self.q_proj = nn.Linear(cfg.n_embd, cfg.n_head * self.head_dim, bias=cfg.bias)
        self.k_proj = nn.Linear(cfg.n_embd, cfg.n_kv_head * self.head_dim, bias=cfg.bias)
        self.v_proj = nn.Linear(cfg.n_embd, cfg.n_kv_head * self.head_dim, bias=cfg.bias)
        self.o_proj = nn.Linear(cfg.n_embd, cfg.n_embd, bias=cfg.bias)

        self.qk_norm = cfg.qk_norm
        if cfg.qk_norm:
            self.q_norm = RMSNorm(self.head_dim)
            self.k_norm = RMSNorm(self.head_dim)

        self.dropout = cfg.dropout
        self.resid_drop = nn.Dropout(cfg.dropout)

    def forward(self, x, cos=None, sin=None):
        B, T, C = x.shape
        q = self.q_proj(x).view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.n_kv_head, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.n_kv_head, self.head_dim).transpose(1, 2)

        if self.qk_norm:
            q, k = self.q_norm(q), self.k_norm(k)     # keeps the dot products small

        if self.rope:
            q, k = apply_rope(q, cos, sin), apply_rope(k, cos, sin)

        # Repeat each shared K/V head to line up with its group of query heads.
        if self.n_kv_head != self.n_head:
            rep = self.n_head // self.n_kv_head
            k = k.repeat_interleave(rep, dim=1)
            v = v.repeat_interleave(rep, dim=1)

        # This one call is Step 1's five lines (scale, mask, softmax, dropout,
        # weighted sum) — and on a GPU it dispatches to FlashAttention, which
        # computes exactly the same thing without ever writing the T x T matrix
        # to memory. Same maths, far less memory. See Step 9.
        y = F.scaled_dot_product_attention(
            q, k, v, is_causal=True,
            dropout_p=self.dropout if self.training else 0.0,
        )
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.resid_drop(self.o_proj(y))


# ---------------------------------------------------------------------------
# 4. The feed-forward network: SwiGLU or the old GeLU.
# ---------------------------------------------------------------------------
class SwiGLU(nn.Module):
    """Two paths in, one out: one path is the content, the other is a GATE that
    decides how much of the content gets through.

    It uses THREE weight matrices where the old design used two, so the hidden
    size is shrunk to about 2/3 to keep the parameter count matched. If you
    skip that adjustment you are comparing a bigger model to a smaller one and
    calling the difference 'SwiGLU'.
    """

    def __init__(self, cfg):
        super().__init__()
        hidden = int(4 * cfg.n_embd * 2 / 3)
        hidden = 64 * ((hidden + 63) // 64)            # round up, keeps kernels happy
        self.gate = nn.Linear(cfg.n_embd, hidden, bias=cfg.bias)
        self.up   = nn.Linear(cfg.n_embd, hidden, bias=cfg.bias)
        self.down = nn.Linear(hidden, cfg.n_embd, bias=cfg.bias)
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x):
        return self.drop(self.down(F.silu(self.gate(x)) * self.up(x)))


class GeluMLP(nn.Module):
    """Step 1's version, kept so the ablation is real."""

    def __init__(self, cfg):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(cfg.n_embd, 4 * cfg.n_embd, bias=cfg.bias),
            nn.GELU(),
            nn.Linear(4 * cfg.n_embd, cfg.n_embd, bias=cfg.bias),
            nn.Dropout(cfg.dropout),
        )

    def forward(self, x):
        return self.net(x)


# ---------------------------------------------------------------------------
# 5. The block. Pre-norm, exactly as you proved it should be in Step 2.
# ---------------------------------------------------------------------------
class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.ln1 = make_norm(cfg, cfg.n_embd)
        self.attn = Attention(cfg)
        self.ln2 = make_norm(cfg, cfg.n_embd)
        self.ffn = SwiGLU(cfg) if cfg.ffn == "swiglu" else GeluMLP(cfg)

    def forward(self, x, cos=None, sin=None):
        x = x + self.attn(self.ln1(x), cos, sin)      # the `x +` from Step 2, unchanged
        x = x + self.ffn(self.ln2(x))
        return x


class ModernGPT(nn.Module):
    def __init__(self, cfg, vocab_size):
        super().__init__()
        self.cfg = cfg
        self.token_embedding = nn.Embedding(vocab_size, cfg.n_embd)
        # RoPE needs no parameters at all. The learned table is only built if
        # you asked for the old scheme — that saving is real, if small.
        self.position_embedding = (nn.Embedding(cfg.block_size, cfg.n_embd)
                                   if cfg.pos == "learned" else None)
        self.blocks = nn.ModuleList([Block(cfg) for _ in range(cfg.n_layer)])
        self.ln_f = make_norm(cfg, cfg.n_embd)
        self.head = nn.Linear(cfg.n_embd, vocab_size, bias=False)
        self.head.weight = self.token_embedding.weight   # weight tying

        head_dim = cfg.n_embd // cfg.n_head
        cos, sin = build_rope_cache(head_dim, cfg.block_size)
        self.register_buffer("rope_cos", cos, persistent=False)
        self.register_buffer("rope_sin", sin, persistent=False)

        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    def forward(self, idx, targets=None):
        B, T = idx.shape
        x = self.token_embedding(idx)
        if self.position_embedding is not None:
            x = x + self.position_embedding(torch.arange(T, device=idx.device))
        for blk in self.blocks:
            x = blk(x, self.rope_cos, self.rope_sin)
        logits = self.head(self.ln_f(x))
        if targets is None:
            return logits, None
        loss = F.cross_entropy(logits.view(B * T, -1), targets.view(B * T))
        return logits, loss

    @torch.no_grad()
    def generate(self, idx, max_new_tokens, temperature=0.8, top_k=20):
        for _ in range(max_new_tokens):
            logits, _ = self(idx[:, -self.cfg.block_size:])
            logits = logits[:, -1, :] / temperature
            if top_k:
                v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                logits[logits < v[:, [-1]]] = -float("inf")
            nxt = torch.multinomial(F.softmax(logits, dim=-1), num_samples=1)
            idx = torch.cat([idx, nxt], dim=1)
        return idx


# ---------------------------------------------------------------------------
# Data plumbing — unchanged from Step 1, so the comparison stays honest.
# ---------------------------------------------------------------------------
class GraphemeTokenizer:
    name = "grapheme"

    def __init__(self, text):
        self.units = sorted(set(regex.findall(r"\X", text)))
        self.stoi = {u: i for i, u in enumerate(self.units)}
        self.itos = {i: u for u, i in self.stoi.items()}

    @property
    def vocab_size(self): return len(self.units)
    def encode(self, s): return [self.stoi[g] for g in regex.findall(r"\X", s) if g in self.stoi]
    def decode(self, ids): return "".join(self.itos[int(i)] for i in ids)


def get_batch(data, cfg, device):
    ix = torch.randint(len(data) - cfg.block_size, (cfg.batch_size,))
    x = torch.stack([data[i:i + cfg.block_size] for i in ix])
    y = torch.stack([data[i + 1:i + cfg.block_size + 1] for i in ix])
    return x.to(device), y.to(device)


@torch.no_grad()
def estimate_loss(model, splits, cfg, device):
    model.eval()
    out = {}
    for name, data in splits.items():
        losses = torch.zeros(cfg.eval_iters)
        for k in range(cfg.eval_iters):
            xb, yb = get_batch(data, cfg, device)
            _, loss = model(xb, yb)
            losses[k] = loss.item()
        out[name] = losses.mean().item()
    model.train()
    return out


SAMPLE = ("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः ।\n"
          "मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥\n"
          "विद्या ददाति विनयं विनयाद्याति पात्रताम् ।\n"
          "पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥\n"
          "सर्वे भवन्तु सुखिनः सर्वे सन्तु निरामयाः ।\n"
          "सर्वे भद्राणि पश्यन्तु मा कश्चिद्दुःखभाग्भवेत् ॥\n"
          "यदा यदा हि धर्मस्य ग्लानिर्भवति भारत ।\n"
          "अभ्युत्थानमधर्मस्य तदात्मानं सृजाम्यहम् ॥\n") * 12


def run(cfg, splits, vocab_size, device, label=""):
    torch.manual_seed(1337)                            # same seed for every variant
    model = ModernGPT(cfg, vocab_size).to(device)
    params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.learning_rate)
    t0 = time.time()
    for it in range(cfg.max_iters):
        xb, yb = get_batch(splits["train"], cfg, device)
        _, loss = model(xb, yb)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    losses = estimate_loss(model, splits, cfg, device)
    return {"label": label, "params": params, "train": losses["train"],
            "val": losses["val"], "secs": time.time() - t0, "model": model}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--ablate", action="store_true", help="one row per architecture change")
    ap.add_argument("--norm", default=None, choices=["rms", "layer"])
    ap.add_argument("--pos", default=None, choices=["rope", "learned"])
    ap.add_argument("--ffn", default=None, choices=["swiglu", "gelu"])
    ap.add_argument("--n-kv-head", type=int, default=None)
    ap.add_argument("--bias", action="store_true")
    ap.add_argument("--qk-norm", action="store_true")
    ap.add_argument("--iters", type=int, default=None, help="override max_iters")
    ap.add_argument("--n-embd", type=int, default=None, help="override model width")
    args = ap.parse_args()

    cfg = Config()
    for k in ("norm", "pos", "ffn"):
        if getattr(args, k) is not None:
            setattr(cfg, k, getattr(args, k))
    if args.n_kv_head:
        cfg.n_kv_head = args.n_kv_head
    cfg.bias = args.bias
    cfg.qk_norm = args.qk_norm

    if args.smoke:
        cfg.block_size, cfg.n_embd, cfg.n_head, cfg.n_kv_head, cfg.n_layer = 32, 64, 4, 2, 2
        cfg.max_iters, cfg.eval_iters = 100, 10
    if args.n_embd:
        cfg.n_embd = args.n_embd
    if args.iters:
        cfg.max_iters = args.iters

    text = Path(args.corpus).read_text("utf-8") if args.corpus else SAMPLE
    tok = GraphemeTokenizer(text)
    data = torch.tensor(tok.encode(text), dtype=torch.long)
    n = int(0.9 * len(data))
    splits = {"train": data[:n], "val": data[n:]}
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"device={device} vocab={tok.vocab_size} tokens={len(data):,}\n")

    if not args.ablate:
        r = run(cfg, splits, tok.vocab_size, device, "current config")
        print(f"params {r['params']/1e6:.2f}M  train {r['train']:.4f}  "
              f"val {r['val']:.4f}  {r['secs']:.0f}s")
        start = torch.tensor([tok.encode("विद्या")], dtype=torch.long, device=device)
        print("\n----- sample -----")
        print(tok.decode(r["model"].generate(start, 120)[0].tolist()))
        return

    # --- the ablation: start from Step 1's design, add ONE change at a time ---
    variants = [
        ("Step 1 baseline",    dict(norm="layer", pos="learned", ffn="gelu",
                                    n_kv_head=cfg.n_head, bias=True)),
        ("+ RMSNorm",          dict(norm="rms")),
        ("+ RoPE",             dict(pos="rope")),
        ("+ SwiGLU",           dict(ffn="swiglu")),
        ("+ no bias",          dict(bias=False)),
        ("+ GQA (kv=2)",       dict(n_kv_head=2)),
        ("+ QK-norm",          dict(qk_norm=True)),
    ]

    state = {}
    print(f"{'variant':<20} {'params':>9} {'train':>8} {'val':>8} {'Δ val':>8} {'secs':>6}")
    print("-" * 64)
    prev_val = None
    for label, change in variants:
        state.update(change)                           # cumulative: each row keeps the last
        c = Config()
        if args.smoke:
            c.block_size, c.n_embd, c.n_head, c.n_layer = 32, 64, 4, 2
            c.max_iters, c.eval_iters = 100, 10
        if args.n_embd:
            c.n_embd = args.n_embd
        if args.iters:
            c.max_iters = args.iters
        for k, v in state.items():
            setattr(c, k, v)
        if c.n_kv_head > c.n_head:
            c.n_kv_head = c.n_head
        r = run(c, splits, tok.vocab_size, device, label)
        delta = "" if prev_val is None else f"{r['val'] - prev_val:+.4f}"
        print(f"{label:<20} {r['params']/1e6:>8.2f}M {r['train']:>8.4f} "
              f"{r['val']:>8.4f} {delta:>8} {r['secs']:>5.0f}s")
        prev_val = r["val"]

    print("\nRead the params column before the loss column. If a change moved the")
    print("parameter count, it moved capacity too, and the loss delta is not")
    print("telling you what you think it is.")


if __name__ == "__main__":
    main()
