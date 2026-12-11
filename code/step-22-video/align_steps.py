"""
align_steps.py
==============
Align a ritual recording to the written manual, and let the disagreements show.

This is the same idea as `align.py` in Step 20, one modality along. There, we
already had the verse in print, so instead of asking a model to guess the words
we asked it *where in the audio each word is*. Here we already have the
procedure in writing - a paddhati, a prayoga, a ritual manual, an order of
service - so instead of asking a model "what is happening in this video?" we
ask it **where each step of this known sequence happens**.

That swap changes everything:

  * The output is a citation, not a description. "Step 7 of this manual runs
    from 11:42 to 12:06 in this recording" is checkable. "The priest appears to
    be making an offering" is not.
  * You get labelled training data for free. Thousands of labelled clips from
    one recording and one text, with nobody annotating by hand.
  * **The failures are the findings.** Where the recorded performance does not
    contain a step the manual lists, or does it in a different order, or spends
    four times as long on it as expected, the alignment score collapses at
    exactly that point. A tradition that has quietly dropped a step has told you
    something, and this is how you find out where to look.

How it works
------------
A model gives a score per frame per step - "how much does this frame look like
step 3?" - and we search for the single best way to cut the video into
consecutive segments that spell out the manual's steps **in order, all of them,
once each**. That search is a dynamic program, and it is the same shape as the
CTC forced alignment in Step 20 with two differences:

  * no blanks: every frame belongs to some step, because a ritual has no gaps;
  * a **duration model**: the manual says roughly how long each step takes, and
    using that is what stops the aligner putting a 50-second step in one frame.

In the literature this is transcript-supervised temporal action segmentation,
and the Viterbi-with-a-length-model version is the NN-Viterbi line of work.
It needs only the *order* of the steps as supervision, which is exactly what a
written manual gives you.

Run it
------
    python3 align_steps.py --smoke
    python3 align_steps.py --scores scores.jsonl --steps manual.json --fps 2

scores.jsonl: one line per frame, {"t": 0, "s": [log-prob per step]}
manual.json:  {"fps": 2, "steps": [{"name": "...", "expected_s": 40}, ...]}
"""

import argparse
import json
import math
import sys
from pathlib import Path

NEG = float("-inf")


# ---------------------------------------------------------------------------
# The duration model
# ---------------------------------------------------------------------------
# Ritual timing varies enormously - the same rite takes four minutes in a
# household and forty in a temple - so this prior has to be loose. A log-normal
# on duration says "twice as long is unremarkable, twenty times as long is
# not", which is about right, and it refuses to be surprised by a factor of
# two. Set expected_s to null for a step whose length you have no idea about.

def length_logprob(observed_frames, expected_s, fps, sigma=0.8):
    if not expected_s or observed_frames <= 0:
        return 0.0
    observed_s = observed_frames / fps
    z = (math.log(observed_s) - math.log(expected_s)) / sigma
    return -0.5 * z * z


# ---------------------------------------------------------------------------
# The alignment
# ---------------------------------------------------------------------------

def align_steps(scores, steps, fps, sigma=0.8):
    """scores: T x N log-scores. steps: N dicts with name and expected_s.

    Returns a list of segments, in order, covering every frame.
    """
    T, N = len(scores), len(steps)
    if N == 0 or T == 0:
        return []
    if T < N:
        raise ValueError(
            f"{T} frames cannot contain {N} steps. Either the recording is "
            f"only part of the rite, or the frame rate is too low."
        )

    # prefix[s][t] = total score of frames 0..t-1 if they were all step s.
    # One pass now makes every candidate segment an O(1) subtraction later.
    prefix = [[0.0] * (T + 1) for _ in range(N)]
    for s in range(N):
        running = 0.0
        column = prefix[s]
        for t in range(T):
            running += scores[t][s]
            column[t + 1] = running

    # D[s][t]: best total score for packing steps 0..s into frames 0..t-1.
    D = [[NEG] * (T + 1) for _ in range(N)]
    back = [[-1] * (T + 1) for _ in range(N)]

    expected = [step.get("expected_s") for step in steps]

    for t in range(1, T + 1):
        D[0][t] = prefix[0][t] + length_logprob(t, expected[0], fps, sigma)
        back[0][t] = 0

    for s in range(1, N):
        row, prev = D[s], D[s - 1]
        col = prefix[s]
        for t in range(s + 1, T + 1):
            best, best_cut = NEG, -1
            # The previous step must end somewhere in [s, t-1]: every earlier
            # step needs at least one frame, and so does this one.
            for cut in range(s, t):
                if prev[cut] == NEG:
                    continue
                total = (prev[cut] + col[t] - col[cut]
                         + length_logprob(t - cut, expected[s], fps, sigma))
                if total > best:
                    best, best_cut = total, cut
            row[t] = best
            back[s][t] = best_cut

    if D[N - 1][T] == NEG:
        raise ValueError("no alignment exists - check the step list")

    # Walk the cuts back out.
    cuts = [T]
    t = T
    for s in range(N - 1, 0, -1):
        t = back[s][t]
        cuts.append(t)
    cuts.append(0)
    cuts.reverse()

    segments = []
    for s in range(N):
        a, b = cuts[s], cuts[s + 1]
        own = (prefix[s][b] - prefix[s][a]) / (b - a)

        # Confidence as a *margin*: how much worse is calling these frames
        # step s than giving each frame its own favourite label? Near zero
        # means the model agrees. Very negative means the aligner was forced to
        # put this step somewhere it does not fit - which is the interesting
        # case, not the broken one.
        best_possible = sum(max(scores[t][k] for k in range(N))
                            for t in range(a, b)) / (b - a)
        margin = own - best_possible

        segments.append({
            "i": s,
            "name": steps[s].get("name", f"step {s}"),
            "start_s": round(a / fps, 2),
            "end_s": round(b / fps, 2),
            "duration_s": round((b - a) / fps, 2),
            "expected_s": expected[s],
            "frames": b - a,
            "mean_score": round(own, 3),
            "margin": round(margin, 3),
        })
    return segments


def flag(segments, margin_floor=-0.5, duration_factor=3.0):
    """Mark the segments a human should look at. Nothing is thrown away."""
    for seg in segments:
        flags = []
        if seg["margin"] < margin_floor:
            flags.append("weak: the model does not see this step here - it may "
                         "be absent from this performance")
        expected = seg["expected_s"]
        if expected:
            ratio = seg["duration_s"] / expected
            if ratio > duration_factor:
                flags.append(f"long: {ratio:.1f}x the manual's duration")
            elif ratio < 1 / duration_factor:
                flags.append(f"short: {ratio:.2f}x the manual's duration")
        seg["flags"] = flags
    return segments


def report(segments):
    print(f"{'#':>2} {'start':>8} {'end':>8} {'dur':>7} {'exp':>6} "
          f"{'margin':>7}  step")
    print("-" * 88)
    for seg in segments:
        expected = f"{seg['expected_s']:.0f}s" if seg["expected_s"] else "  -"
        print(f"{seg['i']:>2} {seg['start_s']:>8.2f} {seg['end_s']:>8.2f} "
              f"{seg['duration_s']:>6.1f}s {expected:>6} "
              f"{seg['margin']:>7.2f}  {seg['name']}")
        for f in seg.get("flags", []):
            print(f"{'':>2} {'':>8} {'':>8} {'':>7} {'':>6} {'':>7}  ! {f}")
    print("-" * 88)
    weak = [s for s in segments if s.get("flags")]
    if weak:
        print(f"{len(weak)} of {len(segments)} steps need a human eye. That is "
              f"not a bug report - it is where this performance and this manual "
              f"disagree.")
    else:
        print("every step aligned cleanly against the manual.")


# ---------------------------------------------------------------------------
# Smoke: a planted performance, with one step deliberately missing
# ---------------------------------------------------------------------------
MANUAL = [
    {"name": "sankalpa", "expected_s": 20},
    {"name": "achamana", "expected_s": 3},
    {"name": "pranayama", "expected_s": 12},
    {"name": "nyasa", "expected_s": 2},
    {"name": "invocation", "expected_s": 25},
    {"name": "offering", "expected_s": 9},
    {"name": "arati", "expected_s": 6},
    {"name": "closing", "expected_s": 11},
]
# What the recording actually contains. Step 3 (nyasa) was NOT performed, so
# its frames do not exist: the invocation starts early instead.
PERFORMED = [(0, 22), (22, 25), (25, 38), None, (38, 66),
             (66, 74), (74, 80), (80, 92)]


def synthetic_scores(seed=3):
    import random
    rng = random.Random(seed)
    T = PERFORMED[-1][1]
    N = len(MANUAL)
    truth = [None] * T
    for s, span in enumerate(PERFORMED):
        if span is None:
            continue
        for t in range(*span):
            truth[t] = s

    scores = []
    for t in range(T):
        row = [math.log(0.05 + 0.02 * rng.random()) for _ in range(N)]
        if truth[t] is not None:
            row[truth[t]] = math.log(0.80 + 0.1 * rng.random())
        scores.append(row)
    return scores, truth, T


def smoke():
    fps = 1.0
    scores, truth, T = synthetic_scores()
    print(f"{T} frames at {fps:.0f} fps, manual lists {len(MANUAL)} steps")
    print("the recording is missing one of them (nyasa) on purpose\n")

    segments = flag(align_steps(scores, MANUAL, fps))
    report(segments)

    # Did we recover the boundaries of the steps that were actually performed?
    errors = []
    for s, span in enumerate(PERFORMED):
        if span is None:
            continue
        got = segments[s]
        errors.append(abs(got["start_s"] * fps - span[0]))
        errors.append(abs(got["end_s"] * fps - span[1]))
    worst = max(errors)
    print(f"\nworst boundary error on the performed steps: {worst:.0f} frame(s)")

    missing = segments[3]
    weakest = min(segments, key=lambda s: s["margin"])
    print(f"weakest step: '{weakest['name']}' (margin {weakest['margin']:.2f})")
    print(f"the step we removed: '{missing['name']}' "
          f"(margin {missing['margin']:.2f}, flags: {len(missing['flags'])})")

    ok = (worst <= 3
          and weakest["name"] == "nyasa"
          and any("absent" in f for f in missing["flags"]))
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Align a video to a known list of ritual steps.")
    p.add_argument("--scores", type=Path, help="JSONL of per-frame step scores")
    p.add_argument("--steps", type=Path, help="JSON manual: ordered steps")
    p.add_argument("--fps", type=float, default=None)
    p.add_argument("--sigma", type=float, default=0.8,
                   help="how loose the duration prior is; bigger = looser")
    p.add_argument("--out", type=Path, default=Path("aligned_steps.json"))
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.scores and args.steps):
        p.error("give --scores FILE.jsonl --steps FILE.json, or --smoke")

    manual = json.loads(args.steps.read_text(encoding="utf-8"))
    steps = manual["steps"] if isinstance(manual, dict) else manual
    fps = args.fps or (manual.get("fps") if isinstance(manual, dict) else None) or 1.0

    rows = [json.loads(line) for line in
            args.scores.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows.sort(key=lambda r: r.get("t", 0))
    scores = [r["s"] for r in rows]

    if len(scores) * len(steps) > 4_000_000:
        print(f"  ! {len(scores)} frames x {len(steps)} steps: the search is "
              f"quadratic in frames. Downsample the score matrix "
              f"(1-2 fps is plenty for step boundaries).")

    segments = flag(align_steps(scores, steps, fps, args.sigma))
    report(segments)

    args.out.write_text(json.dumps({
        "fps": fps,
        "frames": len(scores),
        "steps_source": args.steps.name,
        "scores_source": args.scores.name,
        "segments": segments,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
