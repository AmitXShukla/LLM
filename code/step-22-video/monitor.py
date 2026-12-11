"""
monitor.py
==========
Watch a video stream with a model, in something close to real time, on your own
machine - and know when you are falling behind.

"Real-time video monitoring" sounds like one thing and is really two tiers, and
getting the tiers right is the whole job:

  TIER 1, every frame, cheap. Detection, tracking, pose. Milliseconds per
  frame, runs forever, frame-accurate, understands nothing. This is where you
  get *when* and *where*.

  TIER 2, every chunk, expensive. A vision-language model reads a short window
  of sampled frames and says what is happening, in words. Seconds per chunk,
  understands a great deal, and is **not frame-accurate**. This is where you
  get *what*.

Build only tier 2 and you have a system that can describe a ritual but cannot
tell you which second anything happened. Build only tier 1 and you have boxes
and no meaning. This file is tier 2, with the honest bookkeeping that tells you
whether tier 2 is keeping up.

The architecture is the one NVIDIA's own video service uses, reduced to
something you can read in one sitting: decode the stream, cut it into
overlapping chunks, sample frames inside each chunk, ask the model a question
with a yes/no answer, and push the answers onto an event stream. Alerts are
just chunks whose answer was yes.

Three things it gets right that a naive loop does not:

  1. A TOKEN BUDGET PER CHUNK, checked before you start. Vision tokens are the
     resource that runs out, and overrunning it does not slow down - it falls
     over. NVIDIA documents about 8,000 vision tokens per chunk (448x448 at 80
     frames) with more than two concurrent streams crashing a DGX Spark or a
     Jetson Thor; 372x372 at 30 frames, around 2,000 tokens, is the retreat.
  2. AN UNPARSEABLE ANSWER IS 'UNKNOWN', NEVER 'NO'. A monitoring system that
     treats a confused model as an all-clear is worse than no monitoring.
  3. DEDUPLICATION WITH A COOLDOWN. The same condition visible for ten minutes
     is one event, not sixty alerts. Alert fatigue is how monitoring systems
     actually fail.

Run it
------
    python3 monitor.py --smoke
    python3 monitor.py --stream rtsp://camera/live --backend openai \\
        --base-url http://localhost:8000/v1 --model Qwen/Qwen3-VL-30B-A3B-Instruct
"""

import argparse
import datetime
import json
import re
import sys
import time
from pathlib import Path

# Calibrated in sample_frames.py; imported so the two files cannot drift apart.
try:
    from sample_frames import (MAX_SAFE_STREAMS, RISKY_CHUNK_TOKENS,
                               SAFE_CHUNK_TOKENS, tokens_per_frame)
except ImportError:                                   # standalone copy
    SAFE_CHUNK_TOKENS, RISKY_CHUNK_TOKENS, MAX_SAFE_STREAMS = 2_500, 8_000, 2

    def tokens_per_frame(w, h):
        return max(1, round(w * h / 2007))


# ---------------------------------------------------------------------------
# The question. This is 90% of the quality of a monitoring system.
# ---------------------------------------------------------------------------
# A free-text prompt gives you an essay you cannot act on. Demand a structured
# answer whose first field is a yes or a no, and parse it strictly.

ALERT_PROMPT = """You are watching a short clip from a continuous recording.

Question: {question}

Answer in exactly this format, with nothing before or after:
Anomaly Detected: Yes
Reason: <one short sentence, naming what you actually see>

If the answer is no, write "Anomaly Detected: No" and give the reason as
"nothing unusual". Do not speculate about what is outside the clip."""

ANSWER_RE = re.compile(
    r"anomaly\s*detected\s*:\s*(yes|no)\b.*?reason\s*:\s*(.+)",
    re.IGNORECASE | re.DOTALL)


def parse_answer(text):
    """Return (verdict, reason). verdict is 'yes', 'no' or 'unknown'.

    'unknown' is a real outcome and must stay distinct from 'no'. A model that
    returned prose, refused, timed out or hallucinated a different format has
    not told you the scene is fine.
    """
    match = ANSWER_RE.search(text or "")
    if not match:
        return "unknown", (text or "").strip()[:140] or "empty reply"
    verdict = match.group(1).lower()
    reason = " ".join(match.group(2).split())[:200]
    return verdict, reason


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunks(duration_s, chunk_s=60.0, overlap_s=10.0):
    """Overlapping windows over a stream.

    Overlap exists because events happen across a boundary. Ten seconds on
    sixty is the usual default: enough that a gesture is whole in at least one
    chunk, cheap enough that you are not paying twice for everything.
    """
    out, start = [], 0.0
    stride = max(1e-6, chunk_s - overlap_s)
    while start < duration_s:
        out.append((round(start, 2), round(min(duration_s, start + chunk_s), 2)))
        start += stride
    return out


def budget_check(width, height, frames_per_chunk, streams=1):
    per_frame = tokens_per_frame(width, height)
    total = per_frame * frames_per_chunk
    notes = []
    level = "ok"
    if total > RISKY_CHUNK_TOKENS:
        level = "over"
        notes.append(f"{total} vision tokens per chunk is above the "
                     f"{RISKY_CHUNK_TOKENS} that is documented to crash a DGX "
                     f"Spark or Jetson Thor with concurrent streams")
    elif total > SAFE_CHUNK_TOKENS:
        level = "tight"
        notes.append(f"{total} vision tokens per chunk is above the safe "
                     f"{SAFE_CHUNK_TOKENS}; fine for one stream, risky for more")
    if streams > MAX_SAFE_STREAMS and total > SAFE_CHUNK_TOKENS:
        level = "over"
        notes.append(f"{streams} concurrent streams at this token count is the "
                     f"documented failure case; cap at {MAX_SAFE_STREAMS} or "
                     f"shrink the frames")
    if not notes:
        notes.append(f"{total} vision tokens per chunk "
                     f"({per_frame}/frame x {frames_per_chunk} frames)")
    return {"tokens_per_frame": per_frame, "tokens_per_chunk": total,
            "level": level, "notes": notes}


# ---------------------------------------------------------------------------
# Backends
# ---------------------------------------------------------------------------

class MockVLM:
    """A scripted model, so the loop is testable with no GPU and no stream.

    It misbehaves on purpose: twice with the same condition (to prove the
    cooldown works), once with a different one, and once with prose instead of
    the format it was asked for (to prove that becomes UNKNOWN, not an
    all-clear).
    """

    name, model_id = "mock", "mock-vlm"

    def __init__(self, latency_s=0.02):
        self.latency_s = latency_s

    SCRIPT = {
        2: "Anomaly Detected: Yes\nReason: an oil lamp is left unattended "
           "near cloth",
        3: "Anomaly Detected: Yes\nReason: an oil lamp is left unattended "
           "near cloth",
        5: "Anomaly Detected: Yes\nReason: a participant has stepped into the "
           "roped-off area",
        7: "I am not able to determine whether anything is wrong here.",
    }

    def ask(self, chunk_index, start_s, end_s, prompt, frames):
        time.sleep(self.latency_s)            # stand in for inference latency
        return self.SCRIPT.get(chunk_index,
                               "Anomaly Detected: No\nReason: nothing unusual")


class OpenAICompatVLM:
    """Any OpenAI-compatible server: vLLM, SGLang, Ollama, llama.cpp, a NIM.

    This is the one interface worth coding against, because every local serving
    stack speaks it, and so does NVIDIA's own real-time video service when you
    point it at a remote endpoint. Start the server yourself:

        vllm serve Qwen/Qwen3-VL-30B-A3B-Instruct --limit-mm-per-prompt image=32

    Models worth trying for this job, all open-weight and all runnable:

      * Cosmos Reason (NVIDIA) - built for physical and spatiotemporal
        reasoning rather than documents, which is what "is this procedure being
        performed correctly" actually needs. The Edge variant is the one that
        fits a 16 GB Jetson Orin NX.
      * Nemotron Nano / Nemotron Omni (NVIDIA) - Nemotron-3-Nano-Omni takes
        audio as well as video, which matters here: a ritual is chanting *and*
        gesture, and splitting them loses the sync.
      * Qwen3-VL - the one with adaptive video-token pruning, so it stretches
        the furthest on a fixed budget.

    Do not send frames to a hosted API unless your rights ledger says you may.
    """

    name = "openai"

    def __init__(self, base_url, model, api_key="not-needed", timeout=120):
        from openai import OpenAI

        self.model_id = model
        self._client = OpenAI(base_url=base_url, api_key=api_key,
                              timeout=timeout)

    def ask(self, chunk_index, start_s, end_s, prompt, frames):
        content = [{"type": "text", "text": prompt}]
        for data_url in frames:                       # base64 data: URLs
            content.append({"type": "image_url",
                            "image_url": {"url": data_url}})
        reply = self._client.chat.completions.create(
            model=self.model_id,
            messages=[{"role": "user", "content": content}],
            temperature=0.0,            # monitoring is not a creative task
            max_tokens=120,             # the format is two short lines
        )
        return reply.choices[0].message.content


# ---------------------------------------------------------------------------
# The loop
# ---------------------------------------------------------------------------

class Monitor:
    def __init__(self, backend, question, cooldown_s=120.0,
                 chunk_s=60.0, overlap_s=10.0):
        self.backend = backend
        self.question = question
        self.cooldown_s = cooldown_s
        self.chunk_s = chunk_s
        self.overlap_s = overlap_s
        self.events = []
        self._last_alert = {}          # reason -> stream time of last alert
        self.stats = {"chunks": 0, "yes": 0, "no": 0, "unknown": 0,
                      "suppressed": 0, "slow_chunks": 0,
                      "total_infer_s": 0.0}

    def _dedupe_key(self, reason):
        # Crude on purpose: the first few words of the reason. A smarter key
        # (embedding similarity) is a small change and a real improvement, but
        # start here, because most repeat alerts are literally identical.
        return " ".join(reason.lower().split()[:6])

    def handle_chunk(self, index, start_s, end_s, frames):
        prompt = ALERT_PROMPT.format(question=self.question)
        t0 = time.monotonic()
        reply = self.backend.ask(index, start_s, end_s, prompt, frames)
        infer_s = time.monotonic() - t0

        verdict, reason = parse_answer(reply)
        self.stats["chunks"] += 1
        self.stats[verdict] += 1
        self.stats["total_infer_s"] += infer_s

        # Real time means: finish a chunk before the next one has gone by. The
        # stride, not the chunk length, is the deadline.
        stride = self.chunk_s - self.overlap_s
        behind = infer_s > stride
        if behind:
            self.stats["slow_chunks"] += 1

        emit = verdict in ("yes", "unknown")
        if verdict == "yes":
            key = self._dedupe_key(reason)
            last = self._last_alert.get(key)
            if last is not None and start_s - last < self.cooldown_s:
                emit = False
                self.stats["suppressed"] += 1
            else:
                self._last_alert[key] = start_s

        event = {
            "chunk": index,
            "start_s": start_s,
            "end_s": end_s,
            "verdict": verdict,
            "reason": reason,
            "infer_s": round(infer_s, 3),
            "behind_real_time": behind,
            "emitted": emit,
            "model": self.backend.model_id,
            "at_utc": datetime.datetime.now(datetime.timezone.utc)
            .isoformat(timespec="seconds"),
        }
        if emit:
            self.events.append(event)
        return event

    def summary(self):
        s = self.stats
        mean = s["total_infer_s"] / s["chunks"] if s["chunks"] else 0
        stride = self.chunk_s - self.overlap_s
        return {
            **s,
            "mean_infer_s": round(mean, 3),
            "stride_s": stride,
            "real_time_factor": round(mean / stride, 3) if stride else None,
            "events_emitted": len(self.events),
        }


def smoke():
    width, height, frames_per_chunk = 372, 372, 30
    check = budget_check(width, height, frames_per_chunk, streams=1)
    print(f"budget: {check['level'].upper()}")
    for note in check["notes"]:
        print(f"  . {note}")
    risky = budget_check(448, 448, 80, streams=3)
    print(f"\nthe configuration NVIDIA documents as failing: "
          f"{risky['level'].upper()}")
    for note in risky["notes"]:
        print(f"  ! {note}")

    windows = chunks(duration_s=450, chunk_s=60, overlap_s=10)
    print(f"\n450s of stream -> {len(windows)} chunks of 60s with 10s overlap")

    monitor = Monitor(MockVLM(),
                      question="Is anything unsafe or out of place?",
                      cooldown_s=120.0, chunk_s=60, overlap_s=10)
    print(f"\n{'chunk':>5} {'window':>16} {'verdict':>8} {'infer':>7}  reason")
    print("-" * 92)
    for i, (a, b) in enumerate(windows):
        event = monitor.handle_chunk(i, a, b, frames=[])
        if event["verdict"] == "yes" and not event["emitted"]:
            mark = "  <- suppressed, same condition still visible"
        else:
            mark = ""
        print(f"{i:>5} {a:>7.0f}-{b:<8.0f} {event['verdict']:>8} "
              f"{event['infer_s']:>6.2f}s  {event['reason'][:46]}{mark}")

    summary = monitor.summary()
    print("-" * 92)
    print(f"chunks {summary['chunks']}   yes {summary['yes']}   "
          f"no {summary['no']}   unknown {summary['unknown']}   "
          f"suppressed {summary['suppressed']}")
    print(f"events emitted {summary['events_emitted']}   "
          f"mean inference {summary['mean_infer_s']:.2f}s against a "
          f"{summary['stride_s']:.0f}s deadline "
          f"(real-time factor {summary['real_time_factor']:.3f})")

    print("\ndeliberate failures caught: the duplicate alert was suppressed, "
          "and the\nunparseable reply became UNKNOWN rather than an all-clear.")

    # What falling behind looks like. The deadline is the stride, not the
    # chunk: finish chunk N before chunk N+1 has already gone past.
    print("\n\nthe same loop, with a model too slow for the stream:\n")
    slow = Monitor(MockVLM(latency_s=0.2), question="anything unsafe?",
                   chunk_s=0.2, overlap_s=0.05)
    for i, (a, b) in enumerate(chunks(1.0, 0.2, 0.05)):
        slow.handle_chunk(i, a, b, frames=[])
    slow_summary = slow.summary()
    print(f"  {slow_summary['chunks']} chunks, mean inference "
          f"{slow_summary['mean_infer_s']:.2f}s against a "
          f"{slow_summary['stride_s']:.2f}s deadline")
    print(f"  real-time factor {slow_summary['real_time_factor']:.1f} -> "
          f"{slow_summary['slow_chunks']}/{slow_summary['chunks']} chunks late. "
          f"A factor above 1 means the\n  queue grows for ever: lengthen the "
          f"chunk, cut the frames, or quantize the model.")

    ok = (summary["yes"] == 3 and summary["suppressed"] == 1
          and summary["unknown"] == 1 and summary["events_emitted"] == 3
          and check["level"] == "ok" and risky["level"] == "over"
          and slow_summary["real_time_factor"] > 1
          and slow_summary["slow_chunks"] == slow_summary["chunks"])
    print("\nSMOKE PASS" if ok else f"\nSMOKE FAIL: {summary} {slow_summary}")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Monitor a video stream locally.")
    p.add_argument("--stream", help="RTSP/file URL (needs ffmpeg + a backend)")
    p.add_argument("--duration", type=float, default=600.0)
    p.add_argument("--backend", default="mock", choices=["mock", "openai"])
    p.add_argument("--base-url", default="http://localhost:8000/v1")
    p.add_argument("--model", default="Qwen/Qwen3-VL-30B-A3B-Instruct")
    p.add_argument("--question", default="Is anything unsafe or out of place?")
    p.add_argument("--chunk", type=float, default=60.0)
    p.add_argument("--overlap", type=float, default=10.0)
    p.add_argument("--frames", type=int, default=30, help="frames per chunk")
    p.add_argument("--width", type=int, default=372)
    p.add_argument("--height", type=int, default=372)
    p.add_argument("--streams", type=int, default=1)
    p.add_argument("--cooldown", type=float, default=120.0)
    p.add_argument("--events", type=Path, default=Path("events.jsonl"))
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()

    check = budget_check(args.width, args.height, args.frames, args.streams)
    for note in check["notes"]:
        print(("  ! " if check["level"] == "over" else "  . ") + note)
    if check["level"] == "over":
        raise SystemExit("refusing to start: shrink --frames, --width/--height, "
                         "or --streams. This is the failure that takes the "
                         "machine down, not the one that runs slowly.")

    if args.backend == "openai":
        backend = OpenAICompatVLM(args.base_url, args.model)
    else:
        backend = MockVLM()

    if args.stream:
        print(f"  ! this file does not decode video. Point ffmpeg at the "
              f"stream, write sampled frames as data: URLs, and feed them to "
              f"Monitor.handle_chunk(). The loop, the budget, the parsing and "
              f"the deduplication are what this file is for.")

    monitor = Monitor(backend, args.question, args.cooldown,
                      args.chunk, args.overlap)
    for i, (a, b) in enumerate(chunks(args.duration, args.chunk, args.overlap)):
        event = monitor.handle_chunk(i, a, b, frames=[])
        if event["emitted"]:
            print(f"[{event['verdict'].upper()}] {a:.0f}-{b:.0f}s  "
                  f"{event['reason']}")

    with open(args.events, "w", encoding="utf-8") as f:
        for event in monitor.events:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
    summary = monitor.summary()
    print(f"\n{summary['events_emitted']} event(s) -> {args.events}")
    print(f"real-time factor {summary['real_time_factor']}: "
          + ("keeping up" if (summary['real_time_factor'] or 0) < 1
             else "FALLING BEHIND - lengthen the chunk, cut the frames, or "
                  "quantize the model"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
