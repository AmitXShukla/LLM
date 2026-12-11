---
title: "Step 22 — Video"
short_title: "22. Video"
---

# Step 22 — Video

**Goal:** use video for the one job it does better than anything else —
documenting a performed procedure against the text that describes it — running
locally, in real time, inside a token budget you worked out before you started.

---

## Why this step matters

Video is images plus time, which in practice means video is images plus an
enormous number of tokens. It is the most expensive modality in this book, and
for a project about text it is mostly a distraction. That part of the old
advice stands: do this **after** the text and audio layers exist, not instead
of them.

But there is one job video does that no amount of text will ever do.

**Ritual is the part of a tradition that was never written down in full.** A
manual says *offer flowers*. It does not say with which hand, in what order,
how many times, facing which direction, at what point in the chant, or what the
officiant does with the left hand while the right one moves. A performance
carries all of that, and it has carried it, in an unbroken chain of imitation,
for as long as the text has existed. The text records what to do. The
performance records **how**, and nobody has that as structured data.

That is the real argument for this step, and it is a research claim rather than
a demo:

- **The gesture vocabulary is discrete and named.** Mudras are a closed,
  taught, named set — like a script, or a phoneme inventory. So they are
  learnable, and more importantly **checkable**: you can ask whether a
  performance used the gesture the manual specifies, which is the same kind of
  rule-based ground truth that metre gave you in
  [Step 20](20-speech.md). [Step 15](15-panini-neurosymbolic.md) is where that
  habit of mind comes from.
- **Sequence is the content.** A rite is an ordered procedure. Which step, in
  which order, for how long, and which steps a particular lineage has quietly
  dropped — these are answerable, and §7 is how.
- **The tools are finally open and local.** Video-language models good enough
  to describe a scene, and the streaming machinery to run them on a live feed,
  are now open-weight and fit on one workstation. A year ago this section would
  have been aspirational.

One honest warning before the arithmetic: **everything here costs more than you
think**, and the step that fails is not the model, it is the budget. So the
budget comes first.

---

## What you do

:::{tip} 🧑‍💻 The code for this step
[`code/step-22-video/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-22-video)
— three new tools, plus the small video model from before. The three new ones
use **only the Python standard library**: no numpy, no torch, no download, no
GPU. **Every output shown in this chapter is the real output of these runs**,
not an illustration.

```bash
cd code/step-22-video
python3 sample_frames.py --smoke   # uniform misses a 4s step; adaptive does not
python3 align_steps.py   --smoke   # boundaries to 1 frame; flags a missing step
python3 monitor.py       --smoke   # dedup, UNKNOWN handling, falling behind
```
:::

### 1. Do the arithmetic first. It will change your plan

A frame is not one token. A vision transformer cuts it into patches, so the
cost of a frame scales with its **area**, and the resource that runs out is
vision tokens.

`sample_frames.py` calibrates that from two figures NVIDIA publishes for its own
real-time video service — 448×448 at 80 frames is about 8,000 vision tokens,
and 372×372 at 30 frames about 2,000 — which agree with each other at roughly
2,000 pixels per token. Order of magnitude, not gospel; check your model card
before you size a machine on it. Then:

```text
one hour of ritual video, 448x448, in a 32k context:
  3600s of video at 448x448
  100 tokens per frame, 28768 tokens available for video
  -> 287 frames fit (0.08 fps, one frame every 12.54s)
  -> native 30 fps would be 108000 frames: 376.3x too many
  ! one frame every 13s cannot see a gesture. Chunk the video instead
    (see monitor.py) or sample adaptively.

the same hour, chunked into one minute at a time:
  60s of video at 448x448
  100 tokens per frame, 28768 tokens available for video
  -> 287 frames fit (4.783 fps, one frame every 0.21s)
  -> native 30 fps would be 1800 frames: 6.3x too many
```

Read those two blocks together, because they are the whole design of every
video system in this chapter. **One hour in one context is impossible** — 287
frames over an hour is one frame every thirteen seconds, which cannot see a
hand move. **One minute at a time is comfortable** — the same 287 frames give
you nearly 5 fps. So you never process a long recording as one object. You
chunk it, and you carry state between chunks yourself.

That is not a workaround. It is the reason the streaming architecture in §6
looks the way it does.

### 2. Decide what you are looking at: pixels or keypoints

Before choosing a model, choose a representation. For a ritual there are two
sensible answers, and the cheaper one is usually also the better one.

**Keypoints.** Run a pose model once per frame and keep only the skeleton: 21
points per hand, up to 133 for the whole body. Then model the *sequence of
poses*. This is the right default for gesture, for three independent reasons:

- **Accuracy.** A mudra *is* a hand configuration. Keypoints are a nearly exact
  encoding of it, with lighting, clothing, skin tone and background thrown
  away — all of which are noise for this task and all of which a pixel model
  must learn to ignore.
- **Cost.** A pose sequence is a few hundred numbers per frame instead of
  hundreds of vision tokens. You can afford every frame, which is how you get
  frame-accurate timing (§4).
- **Privacy, and it is not a small point.** Keypoints store **no faces**. For
  recordings of real people in a real community, being able to say "we kept
  skeletons, not images" changes what you are allowed to gather, keep and
  publish.

Practical choices, all local: **MediaPipe Hands** is the on-device baseline and
still the right first try; **RTMPose / RTMW** go up to 133 whole-body points
with better accuracy; **Sapiens** is the heavy option and is the one to reach
for when hands occlude each other, which in ritual they constantly do. A 2026
sign-language evaluation found Sapiens correct in **15 of 15** occlusion cases
where lighter models failed, and found pose quality — not the translation model
— to be what decided end-to-end results.

That sign-language comparison is worth sitting with. Ritual gesture and sign
language have the same structure: a closed vocabulary of hand shapes, modified
by movement and position, composed into ordered sequences with rules. The
methods transfer, and that field is far ahead of this one.

**Pixels.** Keep the frames and use a video-language model. You need this when
the *objects* matter — which vessel, which flower, how much water, what is on
the plate — because keypoints discard everything that is not a body. In
practice a serious system uses both.

### 3. Sample frames so the short steps survive

With a budget of, say, 24 frames for a three-minute recording, which 24?

Everybody uses uniform sampling, and uniform sampling systematically destroys
exactly what you are documenting. Here is the real output, on a synthetic rite
of nine steps where three of them are short — because that is what a real
procedure looks like: long stretches of chanting around brief, decisive
actions.

```text
180 frames (1 fps), 9 steps, budget 24 frames

uniform: kept 24 frames, covered 8/9 steps
     6 frame(s)   40s  sankalpa (statement of intent)
     1 frame(s)    6s  achamana (sipping water)
     3 frame(s)   25s  pranayama
     0 frame(s)    4s  nyasa (touching the body)   <- MISSED
     7 frame(s)   50s  invocation
     3 frame(s)   18s  offering of flowers
     1 frame(s)   12s  arati (circling the lamp)
     1 frame(s)    3s  pradakshina (circumambulation)
     2 frame(s)   22s  closing

adaptive: kept 24 frames, covered 9/9 steps
```

The four-second step is gone. Not degraded — **absent**, with no warning, and
the seven frames spent on the fifty-second invocation would not have been
missed.

The fix is to spend the budget where the picture changes. `adaptive_sample()`
measures how far each frame is from the last frame it kept, takes the largest
changes first, and enforces a minimum spacing so one noisy passage cannot eat
everything. It is about fifteen lines.

And the measurement matters more than the method. **The honest score for a
sampler is not how many frames it dropped, it is whether every step of the
thing you are documenting survived.** That is `step_coverage()`, and it is the
only reason to prefer one sampler over another.

:::{note} The same idea, one level down
Modern video models do this *inside* the frame: "efficient video sampling"
prunes redundant visual tokens before inference, so near-identical patches
across frames are not paid for twice. NVIDIA's service exposes it as a pruning
rate, and the adaptive variant currently only works for Qwen3-VL-architecture
models. Dropping redundant frames and dropping redundant tokens are the same
trick at two scales, and using both is normal.
:::

### 4. Two tiers, and never confuse them

This is the architectural idea that makes real-time video work.

| | Tier 1 — every frame | Tier 2 — every chunk |
|---|---|---|
| What runs | detection, tracking, pose | a vision-language model |
| Cost | milliseconds per frame | seconds per chunk |
| Gives you | **when** and **where**, frame-accurate | **what**, in words |
| Understands | nothing | a great deal |

Build only tier 2 and you have a system that can describe a ritual beautifully
and cannot tell you which second anything happened — because a model that saw
30 sampled frames of a 60-second window genuinely does not know. Build only
tier 1 and you have boxes and skeletons with no meaning.

The combination is what you want: tier 1 gives you the timeline, tier 2 gives
you the labels, and §7 is how you join them to a text.

### 5. Choose a model you can run

All of these are open-weight and run on your own hardware.

| Model | Why it is here | Watch out |
|---|---|---|
| **Cosmos Reason** (NVIDIA) | built for *physical and spatiotemporal* reasoning rather than documents — which is what "is this procedure being performed correctly" actually needs | the `Cosmos3-Edge` variant is the only one that fits a 16 GB Jetson Orin NX |
| **Nemotron Omni** (NVIDIA) | `Nemotron-3-Nano-Omni` takes **audio as well as video** | needs `trust_remote_code`; audio has to be switched on explicitly |
| **Nemotron Nano VL** (NVIDIA) | strong document VLM; good for filmed *manuscript* pages | it is a **single-image** document model — VideoMME 54.7% — so it is not your video model. Use the Omni or 12B-v2-VL line for that |
| **Qwen3-VL** | adaptive video-token pruning, so a fixed budget stretches furthest | the 30B-A3B is a mixture-of-experts: plan memory for all the weights |

The audio point deserves emphasis, because it is specific to this project. **A
ritual is chanting and gesture at the same time**, and the relationship between
them — which syllable accompanies which movement — is exactly the knowledge
that neither the text nor a silent video preserves. A model that takes both,
or a pipeline that keeps them time-aligned, is not a luxury here. It is the
thing you came for.

Licences are generally permissive for this family (NVIDIA Open Model License
and similar, commercial use allowed), but training code is usually not released
— so "open weights", not "open source". Check the card.

And the rule from Steps 20 and 21 applies unchanged: **do not send frames to a
hosted API unless your rights ledger says you may.** Video of people in a
community setting is the most sensitive material in this whole corpus.

### 6. Build the monitoring loop properly

`monitor.py` is a reduced version of the architecture NVIDIA's own video service
uses: decode the stream, cut it into overlapping chunks, sample frames inside
each chunk, ask the model a question with a **yes or no** answer, and push the
answers onto an event stream. Alerts are simply the chunks whose answer was yes.

Chunk 60 seconds with 10 seconds of overlap — the overlap exists because events
happen across boundaries, and ten on sixty is enough that a gesture is whole in
at least one chunk.

Three things it does that a naive loop does not.

**It checks the token budget before it starts, and refuses if you are over.**

```text
budget: OK
  . 2070 vision tokens per chunk (69/frame x 30 frames)

the configuration NVIDIA documents as failing: OVER
  ! 8000 vision tokens per chunk is above the safe 2500; fine for one stream,
    risky for more
  ! 3 concurrent streams at this token count is the documented failure case;
    cap at 2 or shrink the frames
```

That second block is a real, documented limit on **the DGX Spark** this book
targets, and on Jetson Thor: roughly 8,000 vision tokens per chunk with more
than two concurrent streams can take the machine down. This is the kind of
failure that crashes rather than slows, which is why the check is a refusal and
not a warning.

**It demands a parseable answer, and treats a confused model as UNKNOWN — never
as "no".**

```python
ALERT_PROMPT = """...
Answer in exactly this format, with nothing before or after:
Anomaly Detected: Yes
Reason: <one short sentence, naming what you actually see>
..."""
```

A free-text prompt gives you an essay you cannot act on. A structured answer
whose first field is yes or no gives you an event. And when the model returns
prose, refuses, or invents a different format, that is a third outcome:

```text
chunk           window  verdict   infer  reason
--------------------------------------------------------------------------------
    2     100-160           yes   0.02s  an oil lamp is left unattended near cloth
    3     150-210           yes   0.02s  an oil lamp is left unattended near cloth
                                           <- suppressed, same condition still visible
    5     250-310           yes   0.02s  a participant has stepped into the roped-off a
    7     350-410       unknown   0.02s  I am not able to determine whether anything is
```

**A monitoring system that reads a confused model as an all-clear is worse than
no monitoring system.** `unknown` stays distinct from `no`, and it is emitted
as an event, because somebody should look.

**It deduplicates with a cooldown.** The same condition visible for ten minutes
is one event, not sixty alerts. Alert fatigue is how monitoring systems
actually fail — not by missing things, but by crying so often that nobody
reads the log. Chunk 3 above is suppressed for exactly that reason.

Then the number that tells you whether any of this is real time:

```text
  7 chunks, mean inference 0.20s against a 0.15s deadline
  real-time factor 1.3 -> 7/7 chunks late. A factor above 1 means the
  queue grows for ever: lengthen the chunk, cut the frames, or quantize the model.
```

The **real-time factor** is mean inference time divided by the chunk *stride* —
not the chunk length. The deadline is "finish chunk N before chunk N+1 has
already gone past". Above 1.0 the backlog grows without limit and the system
is lying about being live. Measure it from the first day; it is the one
operational number that cannot be recovered after the fact.

### 7. Align the video to the manual

This is the centre of the chapter, and it is the same move as
[Step 20 §8](20-speech.md) one modality along.

There, we already had the verse in print, so instead of asking a model to guess
the words we asked it **where** each word was in the audio. Here we already have
the procedure in writing — a paddhati, a prayoga, a ritual manual, an order of
service — so instead of asking a model "what is happening in this video?" we
ask it **where each step of this known sequence happens**.

That swap changes what you get:

- **A citation instead of a description.** "Step 7 of this manual runs from
  11:42 to 12:06 in this recording" is checkable by anyone. "The priest appears
  to be making an offering" is not.
- **Labelled training data for free.** Thousands of labelled clips from one
  recording and one text, with nobody annotating by hand.
- **The failures are the findings** — and this is the point.

The algorithm is a dynamic program over the frames: find the single best way to
cut the video into consecutive segments that spell out the manual's steps, in
order, all of them, once each. It is the same shape as the CTC forced alignment
you have already read, with two differences: **no blanks**, because a rite has
no gaps; and a **duration model**, because the manual says roughly how long each
step takes, and using that is what stops the aligner putting a fifty-second
step in a single frame.

```python
# code/step-22-video/align_steps.py — the duration prior
def length_logprob(observed_frames, expected_s, fps, sigma=0.8):
    if not expected_s or observed_frames <= 0:
        return 0.0
    observed_s = observed_frames / fps
    z = (math.log(observed_s) - math.log(expected_s)) / sigma
    return -0.5 * z * z      # log-normal: 2x is unremarkable, 20x is not
```

That prior has to be loose. The same rite takes four minutes in a household and
forty in a temple, so a log-normal on duration with a generous sigma says "twice
as long is unremarkable, twenty times as long is not", which is about right.

In the literature this is **transcript-supervised temporal action
segmentation**, and the Viterbi-with-a-length-model version is the NN-Viterbi
line of work. It needs only the *order* of the steps as supervision — which is
exactly what a written manual gives you, for free, for thousands of rites.

The smoke run plants a performance that is **missing one of the manual's
steps**, on purpose, because that is the realistic case:

```text
92 frames at 1 fps, manual lists 8 steps
the recording is missing one of them (nyasa) on purpose

 #    start      end     dur    exp  margin  step
----------------------------------------------------------------------------
 0     0.00    22.00   22.0s    20s    0.00  sankalpa
 1    22.00    25.00    3.0s     3s    0.00  achamana
 2    25.00    37.00   12.0s    12s   -0.00  pranayama
 3    37.00    38.00    1.0s     2s   -2.70  nyasa
                                             ! weak: the model does not see this
                                               step here - it may be absent from
                                               this performance
 4    38.00    66.00   28.0s    25s   -0.00  invocation
 5    66.00    74.00    8.0s     9s    0.00  offering
 6    74.00    80.00    6.0s     6s    0.00  arati
 7    80.00    92.00   12.0s    11s   -0.00  closing
----------------------------------------------------------------------------
1 of 8 steps need a human eye. That is not a bug report - it is where this
performance and this manual disagree.

worst boundary error on the performed steps: 1 frame(s)
```

Every performed step is located to within one frame, and the step that was not
performed is isolated by itself, with a margin of −2.70 against roughly 0.00 for
everything else.

Note what the aligner does **not** do: it never reports a step as missing. It is
required to place all eight, so it squeezes the absent one into a single frame
and tells you the model does not see it there. That is the right behaviour.
`margin` — how much worse it is to call these frames step *s* than to let each
frame pick its own favourite label — is the signal, and a very negative margin
is a question for a human, not an error to suppress.

**A lineage that has quietly dropped a step has just told you where to look.**
Doing this across many recordings of the same rite, from different places and
teachers, is how you turn performance into evidence — and it is a
[gathering](23-agents.md) job, not a conclusion.

### 8. Train a small model when you need one

When an off-the-shelf model does not know your steps — and it will not — the
model you need is small. Frame features from a pretrained image encoder, then a
little Transformer over the sequence, then a class per clip:

[`code/step-22-video/video_behavior.py`](https://github.com/AmitXShukla/LLM/tree/main/code/step-22-video)
is that model, runnable, in one file. The three ways to model video, in order of
cost: **(1)** frame features plus a temporal model — simple, strong, cheap;
**(2)** 3D CNNs and video transformers such as VideoMAE or SlowFast — a higher
ceiling; **(3)** pose-based — keypoints first, then a model on the keypoint
sequence, which for gesture is both the cheapest and often the most accurate
(§2).

:::{note} 🏷️ The real bottleneck is labelling, and §7 is the way out
Temporal annotation — *when* does this step start and stop? — is brutally
expensive by hand. That is the whole reason §7 exists: align once against a
written manual, and the alignment labels the clips for you. Then sample frames
rather than using all of them, start from a video-pretrained backbone, and keep
machine-made labels out of your evaluation set.
:::

### 9. Consent is not the same question as copyright

For audio ([Step 20 §1](20-speech.md)) and manuscripts
([Step 21 §1](21-vision.md)) the question was rights. For video of people it is
rights **and** two more things, and the two more things are the ones that
matter.

:::{warning} ⚠️ Some of this material should not be gathered at all
**Identifiable people.** A recording of a rite is a recording of the people
performing it, their families and their faces. Copyright may be yours and that
settles nothing. Ask; get it in writing; name who may see it; offer the
keypoint-only route from §2, which for gesture research costs you almost
nothing and removes the faces entirely.

**Restricted practice.** Some rites are not meant to be recorded, or not by an
outsider, or not shown beyond the people who perform them. Initiation, some
household and lineage rites, and much living indigenous practice fall here. A
text may be public domain while the performance is closed, and *"it was
technically filmable"* is not a reason.

The test to apply: **would the people who taught this agree to how you are
about to use it?** If you cannot ask, or the answer is no, then you document
that you did not gather it. A ledger row saying "not collected, by request" is
a finding too, and a corpus that records its own refusals is more trustworthy
than one that pretends there was nothing there.
:::

The practical shape: the same ledger as Steps 20 and 21, with the consent
reference, who may see it, and an expiry if one was agreed. And prefer, as
always, **recording it yourself with permission** — which for ritual is usually
the *only* clean route, because nobody else has filmed it.

### 10. Keep the layers separate

As in both previous steps. A recording of a performance, the manual that
prescribes it, and a modern commentary explaining it are **three layers**, not
one. The performance is evidence about what is done; the manual is evidence
about what is prescribed; and the gap between them is the interesting part —
which you can only see if you never merged them.

---

## Where people usually get stuck

**They run a video-language model over sampled frames and expect frame-accurate
timing.** A model that saw 30 frames of a 60-second window does not know when
anything happened, and it will answer confidently anyway. Timing comes from the
cheap per-frame tier, or from alignment (§7). Asking tier 2 for *when* is the
single most common mistake in video work.

Four more, in the order they bite:

- **Uniform frame sampling**, which deletes the short steps without any warning
  (§3).
- **Treating an unparseable model reply as an all-clear** (§6).
- **Blowing the vision-token budget**, which crashes the machine rather than
  slowing it (§1, §6).
- **Never measuring the real-time factor**, and discovering months later that
  "live" meant a growing backlog (§6).

---

## You are ready to move on when

You can take one recording of a rite you have consent to use, align it against
the written procedure, and give a start and end time for every step — with the
weakly-matched steps flagged rather than hidden.

And when you can state two numbers without looking them up: the **vision tokens
per chunk** your configuration uses, and your **real-time factor**.

---

:::{seealso} Related
- [Step 15](15-panini-neurosymbolic.md) — rules as ground truth, here for gesture
- [Step 19](19-long-context-rag.md) — the context-length problem, which video
  hits hardest
- [Step 20](20-speech.md) — forced alignment, the same algorithm; and the
  shared rights ledger
- [Step 21](21-vision.md) — the vision encoder and projector pattern
- [Medical appendix](24-medical.md) — the same small video model, different classes
- [Glossary](appendix/glossary.md) — vision token, real-time factor, pose
  estimation, temporal action segmentation, mudra
:::
