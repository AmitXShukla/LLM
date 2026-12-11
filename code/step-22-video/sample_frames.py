"""
sample_frames.py
================
Deciding which frames to keep is not a detail of video work. It is the work.

A one-hour ritual recording at 30 frames per second is 108,000 frames. No model
will see them. So the first question in video is never "which model?" - it is
"how many frames can I afford, and which ones?" This file answers both, with
arithmetic you can check and a sampler you can read.

Part 1: THE ARITHMETIC
    How many vision tokens does a frame cost, and how many frames therefore fit
    in the model's context? Do this before you download anything. It usually
    rules out the plan you had.

Part 2: THE SAMPLER
    Uniform sampling is what everybody does and it misses short events, which
    in a ritual is the pouring, the touch, the single gesture that the whole
    sequence is about. Content-adaptive sampling spends the same budget on the
    frames where something changes.

Part 3: THE MEASUREMENT
    The honest score for a sampler is not "how many frames did you drop". It is
    **did every step of the thing you are documenting survive?** That number is
    `step_coverage` below, and it is the only reason to prefer one sampler over
    another.

Run it
------
    python3 sample_frames.py --smoke
    python3 sample_frames.py --plan --duration 3600 --width 448 --height 448
    python3 sample_frames.py --features feats.jsonl --budget 64
"""

import argparse
import json
import math
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# PART 1 - The arithmetic
# ---------------------------------------------------------------------------
# A vision transformer cuts a frame into patches and often merges neighbouring
# patches, so tokens-per-frame scales with *area*. Rather than guess a model's
# internals, calibrate from two numbers NVIDIA publishes for its real-time
# video service: 448x448 at 80 frames is about 8,000 vision tokens, and
# 372x372 at 30 frames is about 2,000. Both land on roughly 2,000 pixels per
# token, and they agree with each other, which is the only reason to trust a
# single-constant model like this.
#
# Use it as an order-of-magnitude tool. Check your own model card before you
# size a machine on it.

PIXELS_PER_TOKEN = 2007


def tokens_per_frame(width, height, pixels_per_token=PIXELS_PER_TOKEN):
    return max(1, round(width * height / pixels_per_token))


def plan(duration_s, width, height, context_tokens=32_768,
         reserve_tokens=4_000, native_fps=30.0):
    """What can you actually run? Returns a dict, and it is usually bad news."""
    per_frame = tokens_per_frame(width, height)
    usable = max(0, context_tokens - reserve_tokens)
    max_frames = usable // per_frame
    native_frames = int(duration_s * native_fps)

    return {
        "duration_s": duration_s,
        "frame_size": f"{width}x{height}",
        "tokens_per_frame": per_frame,
        "context_tokens": context_tokens,
        "tokens_for_video": usable,
        "frames_that_fit": max_frames,
        "frames_at_native_fps": native_frames,
        "fps_you_can_afford": round(max_frames / duration_s, 3) if duration_s else 0,
        "seconds_per_frame": round(duration_s / max_frames, 2) if max_frames else None,
        "compression_needed": round(native_frames / max_frames, 1) if max_frames else None,
    }


def describe_plan(p):
    print(f"  {p['duration_s']:.0f}s of video at {p['frame_size']}")
    print(f"  {p['tokens_per_frame']} tokens per frame, "
          f"{p['tokens_for_video']} tokens available for video")
    print(f"  -> {p['frames_that_fit']} frames fit "
          f"({p['fps_you_can_afford']} fps, one frame every "
          f"{p['seconds_per_frame']}s)")
    print(f"  -> native 30 fps would be {p['frames_at_native_fps']} frames: "
          f"{p['compression_needed']}x too many")
    if p["seconds_per_frame"] and p["seconds_per_frame"] > 2:
        print(f"  ! one frame every {p['seconds_per_frame']:.0f}s cannot see a "
              f"gesture. Chunk the video instead (see monitor.py) or sample "
              f"adaptively.")


# A documented operational limit worth keeping in the file, because it is the
# kind of thing you otherwise learn at 2am: on NVIDIA's own real-time video
# service, about 8,000 vision tokens per chunk (448x448 at 80 frames) with more
# than two concurrent live streams can crash a Jetson Thor or a DGX Spark.
# 372x372 at 30 frames - about 2,000 tokens - is the suggested retreat.
# 372x372 at 30 frames is the documented retreat and lands near 2,000 tokens;
# 2,500 is that figure with a little headroom, so a frame size a few pixels
# over does not read as a warning.
SAFE_CHUNK_TOKENS = 2_500
RISKY_CHUNK_TOKENS = 8_000
MAX_SAFE_STREAMS = 2


# ---------------------------------------------------------------------------
# PART 2 - The samplers
# ---------------------------------------------------------------------------
# A sampler takes per-frame feature vectors - anything cheap: a colour
# histogram, a small CNN embedding, even a downscaled thumbnail flattened - and
# returns the indices worth keeping. The features do not need to be good. They
# need to change when the scene changes.

def cosine_distance(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(y * y for y in b)) or 1e-9
    return 1.0 - dot / (na * nb)


def uniform_sample(n_frames, budget):
    """Equally spaced. The default everywhere, and the one that misses things."""
    if budget >= n_frames:
        return list(range(n_frames))
    step = n_frames / budget
    return [min(n_frames - 1, int(i * step)) for i in range(budget)]


def adaptive_sample(features, budget, min_gap=None):
    """Keep a frame when the picture has changed since the last one kept.

    The method in three lines: walk forward, measure how far this frame is from
    the last frame you kept, and keep it when that distance is large. Then
    spend whatever budget is left on the largest remaining changes.

    This is the same idea as the token-pruning ("efficient video sampling")
    built into modern video models, moved one level up: they drop redundant
    *tokens* inside a frame, we drop redundant *frames*. Doing both is normal.
    """
    n = len(features)
    if budget >= n:
        return list(range(n))

    # Spacing, so that one noisy stretch cannot eat the budget. Half the
    # average spacing a uniform sampler would use: loose enough to cluster
    # frames where the action is, tight enough that a long, slightly noisy
    # passage does not swallow everything. This is the knob to tune first if a
    # sampler is over-attending to one part of a recording.
    if min_gap is None:
        min_gap = max(1, n // (budget * 2))

    # Distance of every frame from its predecessor: the change signal.
    change = [0.0] + [cosine_distance(features[i - 1], features[i])
                      for i in range(1, n)]

    # Always keep the first and last frame: the beginning and end of a ritual
    # are exactly the moments a uniform sampler is most likely to clip.
    keep = {0, n - 1}

    # Greedily take the biggest changes, respecting a minimum spacing so a
    # single flicker cannot eat the whole budget.
    order = sorted(range(1, n - 1), key=lambda i: -change[i])
    for i in order:
        if len(keep) >= budget:
            break
        if all(abs(i - k) >= min_gap for k in keep):
            keep.add(i)

    # If the video barely changes we will not have filled the budget. Top up
    # uniformly, so a static recording still gets even coverage.
    if len(keep) < budget:
        for i in uniform_sample(n, budget):
            keep.add(i)
            if len(keep) >= budget:
                break
    return sorted(keep)


# ---------------------------------------------------------------------------
# PART 3 - The measurement
# ---------------------------------------------------------------------------

def step_coverage(kept, steps):
    """Did every step survive the sampling? steps: [(name, start, end), ...]

    This is the number that matters. A sampler that keeps 64 beautiful frames
    and drops the one step the ritual exists for has failed, and no
    frames-dropped statistic will tell you so.
    """
    kept_set = set(kept)
    rows = []
    for name, start, end in steps:
        hits = sum(1 for i in kept_set if start <= i < end)
        rows.append({"step": name, "frames": end - start, "kept": hits,
                     "covered": hits > 0})
    covered = sum(1 for r in rows if r["covered"])
    return rows, covered, len(rows)


# ---------------------------------------------------------------------------
# A synthetic ritual, for --smoke
# ---------------------------------------------------------------------------
# Nine steps at one frame per second. Three of them are short - a few seconds -
# because that is what a real procedure looks like: long stretches of chanting
# around brief, decisive actions. The short steps are the whole test.

SYNTHETIC_STEPS = [
    ("sankalpa (statement of intent)", 40),
    ("achamana (sipping water)", 6),
    ("pranayama", 25),
    ("nyasa (touching the body)", 4),
    ("invocation", 50),
    ("offering of flowers", 18),
    ("arati (circling the lamp)", 12),
    ("pradakshina (circumambulation)", 3),
    ("closing", 22),
]


def synthetic_features(seed=5):
    import random
    rng = random.Random(seed)
    dim = 8
    features, steps, t = [], [], 0
    for k, (name, length) in enumerate(SYNTHETIC_STEPS):
        # Each step has its own direction in feature space, plus noise.
        centre = [rng.uniform(-1, 1) for _ in range(dim)]
        for _ in range(length):
            features.append([c + rng.gauss(0, 0.12) for c in centre])
        steps.append((name, t, t + length))
        t += length
    return features, steps


def smoke():
    print("PART 1 - the arithmetic\n")
    print("one hour of ritual video, 448x448, in a 32k context:")
    describe_plan(plan(3600, 448, 448))
    print("\nthe same hour, chunked into one minute at a time:")
    describe_plan(plan(60, 448, 448))
    print(f"\n  safe vision tokens per chunk: {SAFE_CHUNK_TOKENS} "
          f"(372x372 at 30 frames)")
    print(f"  known to crash on a DGX Spark / Jetson Thor: "
          f"{RISKY_CHUNK_TOKENS} tokens with more than "
          f"{MAX_SAFE_STREAMS} live streams")

    print("\n\nPART 2 and 3 - the samplers, on a synthetic ritual\n")
    features, steps = synthetic_features()
    budget = 24
    print(f"{len(features)} frames (1 fps), {len(steps)} steps, "
          f"budget {budget} frames\n")

    results = {}
    for name, kept in (("uniform", uniform_sample(len(features), budget)),
                       ("adaptive", adaptive_sample(features, budget))):
        rows, covered, total = step_coverage(kept, steps)
        results[name] = (rows, covered, total, kept)
        print(f"{name}: kept {len(kept)} frames, "
              f"covered {covered}/{total} steps")
        for row in rows:
            flag = "" if row["covered"] else "   <- MISSED"
            print(f"    {row['kept']:>2} frame(s)  {row['frames']:>3}s  "
                  f"{row['step']}{flag}")
        print()

    u_cov = results["uniform"][1]
    a_cov = results["adaptive"][1]
    print(f"uniform covered {u_cov}/{len(steps)}, "
          f"adaptive covered {a_cov}/{len(steps)}")
    ok = a_cov > u_cov and a_cov == len(steps)
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Choose the frames worth keeping.")
    p.add_argument("--plan", action="store_true", help="just do the arithmetic")
    p.add_argument("--duration", type=float, default=3600)
    p.add_argument("--width", type=int, default=448)
    p.add_argument("--height", type=int, default=448)
    p.add_argument("--context", type=int, default=32_768)
    p.add_argument("--features", type=Path,
                   help="JSONL: one {\"i\": int, \"f\": [floats]} per frame")
    p.add_argument("--budget", type=int, default=64)
    p.add_argument("--out", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if args.plan:
        describe_plan(plan(args.duration, args.width, args.height, args.context))
        return 0
    if not args.features:
        p.error("give --plan, or --features FILE.jsonl, or --smoke")

    rows = [json.loads(line) for line in
            args.features.read_text(encoding="utf-8").splitlines() if line.strip()]
    features = [r["f"] for r in rows]
    kept = adaptive_sample(features, args.budget)
    print(f"{len(features)} frames -> kept {len(kept)}")
    print(f"indices: {kept}")
    if args.out:
        args.out.write_text(json.dumps({"kept": kept}, indent=2),
                            encoding="utf-8")
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
