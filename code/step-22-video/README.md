# Step 22 — Video: ritual performance, and watching a stream 🎥

Video is images plus time, which in practice means video is images plus an
enormous number of tokens. These four files are about spending that budget
well, and about the one job where video earns its cost for this project:
**documenting a performed procedure against the text that describes it.**

| Script | What it does | Needs |
|---|---|---|
| `sample_frames.py` | The token arithmetic (how many frames *fit*), plus uniform vs. content-adaptive sampling, scored by **did every step survive?** | stdlib |
| `align_steps.py` | Align a recording to a **known ordered list of ritual steps** — Viterbi with a duration model. Where it fails is the finding. | stdlib |
| `monitor.py` | A real-time monitoring loop: overlapping chunks, a yes/no alert prompt, deduplication, and real-time-factor bookkeeping. | stdlib |
| `video_behavior.py` | Per-frame CNN → temporal Transformer → a class. The simplest strong video model. | `torch`, `torchvision` |

The first three use **only the Python standard library** — no numpy, no torch,
no download, no GPU — so the pipeline is testable anywhere.

## Run it

```bash
python3 sample_frames.py --smoke     # uniform misses a 4s step; adaptive does not
python3 align_steps.py   --smoke     # recovers boundaries to 1 frame, flags a missing step
python3 monitor.py       --smoke     # dedup, UNKNOWN handling, falling-behind detection

pip install torch torchvision
python video_behavior.py --smoke     # synthetic clips, offline, ~15s
python video_behavior.py --smoke --freeze    # linear probing (train only the head)
```

- **Hardware:** CPU for all the smoke runs. **Time:** 1–3 seconds for the first
  three; ~15 s for `video_behavior.py`.

## Then for real

```bash
# 0. What can you actually afford? Do this before anything else.
python3 sample_frames.py --plan --duration 3600 --width 448 --height 448

# 1. Serve an open video VLM locally, then monitor a stream through it.
vllm serve Qwen/Qwen3-VL-30B-A3B-Instruct --limit-mm-per-prompt image=32
python3 monitor.py --stream rtsp://camera/live --backend openai \
    --base-url http://localhost:8000/v1 --model Qwen/Qwen3-VL-30B-A3B-Instruct \
    --chunk 60 --overlap 10 --frames 30 --width 372 --height 372

# 2. Align a recording to the written procedure.
python3 align_steps.py --scores scores.jsonl --steps manual.json --fps 2
```

## Which model 🧭

All open-weight, all runnable locally:

- **Cosmos Reason** (NVIDIA) — built for physical and spatiotemporal reasoning
  rather than documents, which is what "is this procedure being performed
  correctly" actually needs. The `Cosmos3-Edge` variant is the one that fits a
  16 GB Jetson Orin NX.
- **Nemotron Omni / Nemotron Nano VL** (NVIDIA) — `Nemotron-3-Nano-Omni` takes
  **audio as well as video**, which matters here: a ritual is chanting *and*
  gesture, and splitting them loses the sync. Note that
  `Llama-3.1-Nemotron-Nano-VL-8B` is a *document* model (single image), not a
  video one — use the Omni or 12B-v2-VL line for video.
- **Qwen3-VL** — the one with adaptive video-token pruning, so a fixed budget
  stretches furthest.

For gesture work, keypoints beat pixels: **MediaPipe Hands** (21 points per
hand) on device, **RTMPose** / **RTMW** (up to 133 whole-body points) for
accuracy, **Sapiens** when hands occlude each other — a 2026 sign-language
evaluation found Sapiens correct in 15/15 occlusion cases where lighter models
failed.

## The number that decides everything ⚠️

Vision tokens per chunk. NVIDIA documents about **8,000 vision tokens**
(448×448 at 80 frames) with **more than two concurrent streams** crashing a
**DGX Spark** or Jetson Thor; **372×372 at 30 frames**, around 2,000 tokens, is
the retreat. `monitor.py` checks this before it starts and refuses to run a
configuration that is over — because that failure takes the machine down rather
than merely running slowly.

The second number is the **real-time factor**: mean inference time divided by
the chunk *stride* (not the chunk length). Above 1.0 the queue grows for ever.

:::
Privacy: for any recording with people in it, prefer the **pose-based** route —
keypoints first, then a model on the keypoint sequence. It is accurate, cheaper,
and stores **no faces**. See the note in `video_behavior.py`.

See [Step 22 of the book](../../book/22-video.md) for the explanation.
