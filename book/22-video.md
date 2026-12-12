---
title: "Step 22 — Video"
short_title: "22. Video"
---

# Step 22 — Video

**Goal:** use video for the one job it does better than anything else —
documenting a performed procedure against the text that describes it — running
locally, in real time, inside a token budget you worked out before you started.

:::{note} Two ways to read this chapter
**Part 1 — The idea.** What we are making, and why. No code, no mathematics.
If you care about ritual and tradition but do not write software, Part 1 is the
chapter for you. It is complete on its own, and you may stop at the end of it.

**Part 2 — The build.** The same work in detail, with code to run.

[Step 20's Part 1](20-speech.md) explains the ideas that run through the whole
of Part 6: why the word is *auditable* and never *unbiased*, the three kinds of
question, and why the layers must stay apart. This Part 1 is about performance.
:::

---

## Why this step matters

### Part 1 — The idea

#### The thing that was never written down

Here is the whole reason for this chapter.

Open any ritual manual. It says: *offer flowers*.

Now think about everything it does not say. With which hand. In what order.
How many times. Facing which direction. At which point in the chant. What the
left hand is doing while the right hand moves. Whether you step forward first.
How long you pause.

A manual records **what** to do. A performance records **how**. And the how has
never been written down, in any tradition, because it was never meant to be
written down. It was meant to be watched and copied.

That is remarkable when you think about it. For as long as these texts have
existed, the gestures have travelled beside them, passed from teacher to
student by imitation, generation after generation, without a single line of
text. An unbroken chain of people copying what they saw.

Nobody has that as organised data. Not one tradition. That is what this step
gathers.

#### Why video, and why it is the last layer

Video is pictures plus time, which means video is pictures multiplied by
thousands. It is far and away the most expensive material in this book, and for
a project about *texts* it is mostly a distraction.

So be honest about the order of work. Gather the text layer first. Gather the
recitation audio next. Come to video **after** those exist, not instead of
them. Anybody who starts a corpus project with video runs out of money, disk
and patience before they have anything to show.

But once the other layers exist, video answers a question they cannot. And
three things make it worth doing now rather than later:

- **The gestures have names.** Mudras are a closed, taught, named set. They are
  not vague movements that happen to look meaningful; they are more like an
  alphabet. Because they have names, a machine can learn them, and, more
  importantly, we can **check** them. We can ask whether a performance used the
  gesture the manual asks for. That is the same kind of firm ground that metre
  gave us in Step 20.
- **The order is the content.** A rite is a sequence of steps. Which step, in
  what order, for how long, and which steps a particular lineage has quietly
  stopped doing. These are real questions with findable answers.
- **The tools finally run on your own machine.** Models good enough to describe
  what is happening in a scene now fit on one workstation. A year ago this
  chapter would have been a wish.

#### The one thing to understand before anything else

Every video system in this chapter is shaped by one hard fact, so it is worth
understanding even if you never write a line of code.

A model can only look at a limited amount at once. Pictures use up that
allowance very fast. Work out the arithmetic for one hour of ritual video and
you find the model can afford about **one picture every thirteen seconds**.

Think about what that means. A hand moves into position, completes a gesture,
and moves away, all inside thirteen seconds. The model sees none of it. It sees
a hand here, then later a hand somewhere else. It cannot possibly tell you what
gesture was made.

Now do the same arithmetic for **one minute** of video instead of one hour. The
same allowance buys you about five pictures every second. That is plenty.

So the rule is: never give the machine a long recording. Give it one minute at a
time, and keep track of what happened in the earlier minutes yourself. That is
not a clever trick to get around a limitation. It is the reason every system in
Part 2 is built the way it is.

#### Skeletons instead of pictures

Here is an idea that is cheaper, more accurate, and kinder to the people
filmed, all at the same time. It is unusual for one choice to win on all three.

Instead of keeping the pictures, you can run each picture through a program that
finds the body in it and keeps only the joints: the shoulders, the elbows, the
wrists, and twenty-one separate points on each hand. What is left is a stick
figure. Then you study how the stick figure moves.

For gesture this is better than keeping the pictures, for three separate
reasons:

- **It is more accurate.** A mudra *is* a hand position. A stick figure records
  the hand position almost exactly, and throws away the lighting, the clothing,
  the skin colour and the background. All of those are distractions for this
  task, and a model working on pictures has to learn to ignore them.
- **It is far cheaper.** A stick figure is a few hundred numbers. A picture is
  many thousands. So you can afford to look at *every* moment instead of
  sampling.
- **There are no faces in it.** This is not a small point. For recordings of
  real people in a real community, being able to say "we kept skeletons, not
  images" changes what you may gather, keep and publish at all.

A useful comparison: sign language research has the same structure as ritual
gesture. A closed set of hand shapes, changed by movement and position,
combined into ordered sequences with rules. That field is years ahead of this
one, and its methods carry straight across.

You still need the pictures when the **objects** matter: which vessel, which
flower, how much water, what is on the plate. A skeleton throws all of that
away. A serious system keeps both.

#### Why "watch it and describe it" is the wrong question

The natural thing to do with a video and a clever model is to ask: what is
happening here?

That is the wrong question, and seeing why is the heart of this chapter.

An answer like *"the priest appears to be making an offering"* cannot be
checked by anyone. It is a description. It might be right. You cannot tell, and
neither can anybody who reads it later.

So we ask a different question. We already have the procedure in writing: a
paddhati, a prayoga, a ritual manual, an order of service. So instead of asking
the machine *what is happening*, we tell it the steps and ask **where each one
happens**.

Now the answer is: *"step 7 of this manual runs from 11:42 to 12:06 in this
recording."* Anyone can open the recording at 11:42 and judge for themselves.
That is a citation, not an opinion. It is the same move as Step 20 made with
audio, one medium along.

And then comes the part that makes this genuinely worth doing.

#### The failures are the findings

When you match a written procedure against a real performance, sometimes it
does not fit. A step in the manual is nowhere in the video.

That is not an error in your software. **That is the discovery.**

A lineage that has quietly stopped doing one step of a rite has just told you
something that no text records, and that nobody may have written down in
centuries. The place where the manual and the performance disagree is exactly
the place worth studying.

So the tool in Part 2 is built to point at disagreements rather than hide them.
When it cannot find a step, it says so and asks for a human to look. It never
smooths the problem away to produce a tidy result.

Collect many recordings of the same rite, from different places and different
teachers, and you can see how a practice varies and where it has changed. That
is turning performance into evidence.

And, as everywhere in Season 3: this is **gathering**. We record where the
manual and the performance differ. We do not announce what that difference
means.

#### Asking before taking, for recordings of people

This is the most sensitive material in the whole corpus, and it needs the
strongest rule.

For audio there were three clocks. For manuscript photographs, three questions.
For video of people there are the rights **and two further things**, and the
two further things matter more.

**The people.** A recording of a rite is a recording of the people performing
it: their families, their faces, their home. You might own the copyright
completely. That settles nothing at all. Ask them. Get the answer in writing.
Write down who is allowed to see it. And offer the skeleton-only route, which
for gesture research costs you almost nothing and removes every face.

**The practice itself.** Some rites are not meant to be recorded. Some are not
meant to be recorded by an outsider. Some are not meant to be shown outside the
people who perform them. Initiation rites, certain household and lineage rites,
and a great deal of living indigenous practice all sit here. The text may be
free for anyone to read while the performance is closed.

Here is the test to apply, and it is not a legal test:

:::{important} The question that comes before the rights
**Would the people who taught this agree to what you are about to do with it?**

If you cannot ask them, or the answer is no, then you record that you did not
gather it. "Not collected, by request" is a proper entry in the ledger, and a
finding in its own right. A corpus that writes down its own refusals is worth
more than one that pretends there was nothing there.
:::

For ritual, recording it yourself with permission is usually not just the
cleanest route. It is the **only** route, because nobody else has filmed it.

#### Words you will meet

| Word | What it means here |
|---|---|
| **Frame** | One single picture out of a video. |
| **Mudra** | A named, taught hand position used in ritual and dance. |
| **Keypoints** | The joints of a body, kept as numbers. A stick figure. |
| **Pose estimation** | The program that finds those joints in a picture. |
| **Paddhati / prayoga** | A written manual setting out how a rite is performed. |
| **Alignment** | Matching a written procedure to the video, step by step, with times. |
| **Vision token** | The unit in which a model's attention to pictures is counted and paid for. |
| **Chunk** | One short piece of video, usually a minute, handled on its own. |
| **Real-time factor** | Whether the machine keeps up with the live feed. Above 1, it is falling behind. |
| **Lineage** | A line of teachers and students through which a practice was passed. |

#### If you stop reading here

You now know the argument of this chapter: that the *how* of ritual has never
been written down, that it can be recorded as data, that the honest way to do
it is to match a written manual against a real performance rather than to ask a
machine for its opinion, and that where the two disagree is the finding rather
than the fault.

You also know the rule that outranks all the technical content: some of this
should not be gathered at all, and the refusal gets written down.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python. If a section stops making sense, the idea behind it is in
Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 Arithmetic | *The one thing to understand before anything else* — a minute at a time |
| §2 Keypoints | *Skeletons instead of pictures* — cheaper, more accurate, no faces |
| §3 Sampling | Short steps vanish if you sample evenly |
| §4–6 Two tiers | Timing comes from the cheap tier, meaning from the expensive one |
| §7 Align | *Why "watch it and describe it" is the wrong question* — and *the failures are the findings* |
| §9 Consent | *Asking before taking, for recordings of people* |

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

A frame does not cost one token. A vision transformer cuts each frame into
patches, so the cost of a frame grows with its **area**. The resource that runs
out is vision tokens.

`sample_frames.py` works this out from two figures NVIDIA publishes for its own
real-time video service: 448×448 at 80 frames is about 8,000 vision tokens, and
372×372 at 30 frames is about 2,000. Those two agree with each other at roughly
2,000 pixels per token. Treat that as the right order of magnitude and nothing
more. Check your own model card before you buy a machine on the strength of it.
Then:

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

Read those two blocks together. They contain the whole design of every video
system in this chapter.

**One hour in one context is impossible.** 287 frames spread over an hour is one
frame every thirteen seconds, and that cannot see a hand move.

**One minute at a time is comfortable.** The same 287 frames now give you
nearly 5 frames per second.

So you never hand a long recording to the model as one piece. You cut it into
chunks, and you keep track of what happened in earlier chunks yourself.

That is not a way around the problem. It is the reason the streaming design in
§6 looks the way it does.

### 2. Decide what you are looking at: pixels or keypoints

Before you choose a model, choose what you are going to keep. For a ritual
there are two sensible answers, and the cheaper one is usually the better one as
well.

**Keypoints.** Run a pose model once on every frame and keep only the skeleton:
21 points for each hand, and up to 133 for the whole body. Then study how that
sequence of poses changes. For gesture this should be your first choice, for
three separate reasons:

- **Accuracy.** A mudra *is* a hand position. Keypoints record that position
  almost exactly, and throw away the lighting, the clothing, the skin tone and
  the background. All of those are distractions for this task, and a model
  working on pixels has to learn to ignore every one of them.
- **Cost.** A pose takes a few hundred numbers per frame, instead of hundreds
  of vision tokens. So you can afford to look at every frame, and that is how
  you get timing accurate to the frame (§4).
- **Privacy, which is not a small point.** Keypoints contain **no faces**. For
  recordings of real people in a real community, being able to say "we kept
  skeletons, not images" changes what you may gather, keep and publish at
  all.

Practical choices, all of which run on your own machine. **MediaPipe Hands** is
the standard starting point and still the right first try. **RTMPose** and
**RTMW** go up to 133 whole-body points and are more accurate. **Sapiens** is
the heavy option, and it is the one to reach for when the hands hide each
other, which in ritual they do constantly. A 2026 study of sign language found
Sapiens correct in **15 out of 15** cases where one hand covered the other, and
lighter models failed. That study also found that the quality of the pose, not
the quality of the translation model, decided the final result.

That comparison deserves a moment's thought. Ritual gesture and sign language
have the same structure: a closed set of hand shapes, changed by movement and
position, combined into ordered sequences with rules. So the methods carry
across, and sign language research is far ahead of this field.

**Pixels.** Keep the frames themselves and use a video-language model. You need
this when the *objects* matter: which vessel, which flower, how much water,
what is on the plate. Keypoints throw away everything that is not a body. In
practice, a serious system uses both.

### 3. Sample frames so the short steps survive

Suppose you can afford 24 frames out of a three-minute recording. Which 24?

The obvious answer is to take them at even intervals. Everybody does this, and
it reliably destroys the very thing you are trying to document.

Here is the real output, run on an artificial rite of nine steps, three of them
short. That is what a real procedure looks like: long stretches of chanting
around brief, decisive actions.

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

The four-second step is gone. Not blurred, not partly captured. **Absent**, with
no warning. Meanwhile seven frames went on the fifty-second invocation, and
nobody would have missed three of them.

The fix is to spend your frames where the picture is changing.
`adaptive_sample()` measures how different each frame is from the last frame it
kept, takes the biggest changes first, and keeps a minimum gap so that one noisy
passage cannot swallow the whole budget. It is about fifteen lines of code.

The way you measure this matters more than the method itself. **The honest score
for a sampler is not how many frames it dropped. It is whether every step of the
thing you are documenting survived.** That is what `step_coverage()` reports,
and it is the only good reason to prefer one sampler over another.

:::{note} The same idea, one level down
Modern video models do the same thing *inside* each frame. It is called
"efficient video sampling": the model removes visual tokens that repeat
information before it starts work, so patches that are almost identical from
one frame to the next are not paid for twice. NVIDIA's service offers this as a
pruning rate, and the adaptive version currently works only with models built
on the Qwen3-VL architecture. Dropping repeated frames and dropping repeated
tokens are the same idea at two different scales, and using both at once is
normal.
:::

### 4. Two tiers, and never confuse them

This is the architectural idea that makes real-time video work.

| | Tier 1 — every frame | Tier 2 — every chunk |
|---|---|---|
| What runs | detection, tracking, pose | a vision-language model |
| Cost | milliseconds per frame | seconds per chunk |
| Gives you | **when** and **where**, frame-accurate | **what**, in words |
| Understands | nothing | a great deal |

Build only tier 2 and you get a system that describes a ritual beautifully and
cannot tell you which second anything happened. That is not a flaw you can
patch: a model that saw 30 sampled frames out of a 60-second window genuinely
does not know. Build only tier 1 and you get boxes and stick figures with no
meaning attached.

You want both. Tier 1 gives you the timeline. Tier 2 gives you the words. And
§7 is how you join the two to a written text.

### 5. Choose a model you can run

All of these are open-weight and run on your own hardware.

| Model | Why it is here | Watch out |
|---|---|---|
| **Cosmos Reason** (NVIDIA) | built for *physical and spatiotemporal* reasoning rather than documents — which is what "is this procedure being performed correctly" actually needs | the `Cosmos3-Edge` variant is the only one that fits a 16 GB Jetson Orin NX |
| **Nemotron Omni** (NVIDIA) | `Nemotron-3-Nano-Omni` takes **audio as well as video** | needs `trust_remote_code`; audio has to be switched on explicitly |
| **Nemotron Nano VL** (NVIDIA) | strong document VLM; good for filmed *manuscript* pages | it is a **single-image** document model — VideoMME 54.7% — so it is not your video model. Use the Omni or 12B-v2-VL line for that |
| **Qwen3-VL** | adaptive video-token pruning, so a fixed budget stretches furthest | the 30B-A3B is a mixture-of-experts: plan memory for all the weights |

The point about audio deserves emphasis, because it is particular to this
project. **A ritual is chanting and gesture happening together.** Which syllable
goes with which movement is exactly the knowledge that neither the written text
nor a silent video keeps. So a model that accepts both, or a pipeline that holds
the two in step with each other, is not a luxury here. It is the thing you came
for.

The licences in this family are usually generous: the NVIDIA Open Model License
and similar, with commercial use allowed. But the training code is usually not
released. So these are **open weights**, not open source. Read the card.

And the rule from Steps 20 and 21 holds here unchanged: **do not send frames to
an outside service unless your rights ledger says you may.** Video of people in
a community setting is the most sensitive material in this entire corpus.

### 6. Build the monitoring loop properly

`monitor.py` is a smaller version of the design NVIDIA's own video service
uses. Decode the stream. Cut it into chunks that overlap each other. Sample
frames inside each chunk. Ask the model a question that has a **yes or no**
answer. Push the answers onto a list of events. An alert is simply a chunk
whose answer was yes.

Use chunks of 60 seconds that overlap by 10 seconds. The overlap is there
because events happen across the boundary between two chunks, and ten seconds
in sixty is enough that any one gesture appears whole inside at least one chunk.

Here are three things this loop does that a simple one does not.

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

That second block is a real, published limit for **the DGX Spark** this book
targets, and for the Jetson Thor. Around 8,000 vision tokens per chunk, with
more than two streams running at once, can bring the machine down. This kind of
fault does not slow the system; it crashes it. That is why the check refuses to
continue instead of printing a warning.

**It demands a parseable answer, and treats a confused model as UNKNOWN — never
as "no".**

```python
ALERT_PROMPT = """...
Answer in exactly this format, with nothing before or after:
Anomaly Detected: Yes
Reason: <one short sentence, naming what you actually see>
..."""
```

Ask an open question and you get an essay that you cannot act on. Ask for a
fixed format whose first field is yes or no, and you get an event you can use.
And when the model replies in prose anyway, or refuses, or invents its own
format, that counts as a third answer:

```text
chunk           window  verdict   infer  reason
--------------------------------------------------------------------------------
    2     100-160           yes   0.02s  an oil lamp is left unattended near cloth
    3     150-210           yes   0.02s  an oil lamp is left unattended near cloth
                                           <- suppressed, same condition still visible
    5     250-310           yes   0.02s  a participant has stepped into the roped-off a
    7     350-410       unknown   0.02s  I am not able to determine whether anything is
```

**A monitoring system that treats a confused model as an all-clear is worse
than no monitoring system at all.** So `unknown` is kept separate from `no`, and
it is reported as an event, because somebody should go and look.

**It removes duplicates, with a waiting period.** One condition that stays
visible for ten minutes is a single event, not sixty alerts. This is how
monitoring systems really fail. Not by missing things, but by calling out so
often that nobody reads the log any more. Chunk 3 above is held back for
exactly that reason.

Then comes the number that tells you whether any of this is really keeping up:

```text
  7 chunks, mean inference 0.20s against a 0.15s deadline
  real-time factor 1.3 -> 7/7 chunks late. A factor above 1 means the
  queue grows for ever: lengthen the chunk, cut the frames, or quantize the model.
```

The **real-time factor** is the average time the model takes, divided by the
*stride* between chunks. Note: the stride, not the length of a chunk. The
deadline it has to meet is this: finish chunk N before chunk N+1 has already
gone past. Above 1.0, the queue of unfinished work grows for ever, and the
system is not live however much it claims to be.

Measure this from the first day. It is the one operational number you cannot
work out later.

### 7. Align the video to the manual

This is the centre of the chapter, and it is the same move as
[Step 20 §8](20-speech.md) one modality along.

In Step 20 we already had the verse in print. So instead of asking a model to
guess the words, we asked it **where** each word was in the audio.

Here we already have the procedure in writing: a paddhati, a prayoga, a ritual
manual, an order of service. So instead of asking a model "what is happening in
this video?", we give it the list of steps and ask **where each step happens**.

That one change alters what you get:

- **A citation instead of a description.** "Step 7 of this manual runs from
  11:42 to 12:06 in this recording" can be checked by anyone. "The priest
  appears to be making an offering" cannot.
- **Labelled training data for nothing.** Thousands of labelled clips out of one
  recording and one text, with nobody marking them up by hand.
- **The failures are the findings.** This is the real point, and it comes below.

The method searches over the frames for the single best way to cut the video
into consecutive pieces that spell out the manual's steps: in order, all of
them, each one once. It has the same shape as the CTC forced alignment you have
already read, with two differences. There are **no blanks**, because a rite has
no gaps in it. And there is a **duration model**, because the manual says
roughly how long each step should take. Using that is what stops the aligner
from squeezing a fifty-second step into a single frame.

```python
# code/step-22-video/align_steps.py — the duration prior
def length_logprob(observed_frames, expected_s, fps, sigma=0.8):
    if not expected_s or observed_frames <= 0:
        return 0.0
    observed_s = observed_frames / fps
    z = (math.log(observed_s) - math.log(expected_s)) / sigma
    return -0.5 * z * z      # log-normal: 2x is unremarkable, 20x is not
```

That expectation has to be loose. The same rite takes four minutes in a
household and forty minutes in a temple. So the code uses a log-normal
distribution with a generous sigma, which in plain terms says: twice as long is
unremarkable, twenty times as long is not. That is about right.

In the research literature this job is called **transcript-supervised temporal
action segmentation**, and the version that uses Viterbi with a length model is
known as the NN-Viterbi line of work. It needs only the *order* of the steps in
order to learn. A written manual gives you exactly that, for nothing, for
thousands of rites.

The smoke run deliberately uses a performance that is **missing one of the
manual's steps**, because that is the realistic case:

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

Every step that was performed is located to within one frame. The step that was
not performed stands out on its own, with a margin of −2.70 while everything
else sits near 0.00.

Notice what the aligner does **not** do. It never declares a step missing. It is
required to place all eight steps somewhere, so it squeezes the absent one into
a single frame and then tells you that the model does not see it there. That is
the right behaviour.

The signal to read is `margin`. It measures how much worse it is to call these
frames step *s* than to let each frame choose its own favourite label. A
strongly negative margin is a question for a human being, not a fault to be
hidden.

**A lineage that has quietly dropped a step has just told you where to look.**
Do this across many recordings of the same rite, from different places and
different teachers, and you turn performance into evidence. That is
[gathering](23-agents.md) work, and not a conclusion.

### 8. Train a small model when you need one

A ready-made model will not know your steps. When that happens, the model you
need is a small one: take frame features from an image encoder that is already
trained, put a little Transformer over the sequence, and give one label per
clip.

[`code/step-22-video/video_behavior.py`](https://github.com/AmitXShukla/LLM/tree/main/code/step-22-video)
is that model, runnable, in one file.

There are three ways to model video, in order of cost. **(1)** Frame features
plus a model over time: simple, strong and cheap. **(2)** 3D CNNs and video
transformers such as VideoMAE or SlowFast: these can go further, at more
expense. **(3)** Pose-based: find the keypoints first, then model the sequence
of keypoints. For gesture this is both the cheapest and often the most accurate
(§2).

:::{note} 🏷️ The real bottleneck is labelling, and §7 is the way out
Marking up times by hand — *when* does this step start, and when does it stop?
— is punishingly slow and expensive. That is the whole reason §7 exists. Align
once against a written manual, and the alignment labels the clips for you.
After that: sample frames instead of using all of them, start from a backbone
already trained on video, and keep machine-made labels out of your evaluation
set.
:::

### 9. Consent is not the same question as copyright

For audio ([Step 20 §1](20-speech.md)) and for manuscripts
([Step 21 §1](21-vision.md)), the question was rights. For video of people it is
rights **and two more things**, and the two more things are the ones that
matter.

:::{warning} ⚠️ Some of this material should not be gathered at all
**People who can be recognised.** A recording of a rite is a recording of the
people performing it: their families, and their faces. The copyright may be
entirely yours, and that settles nothing. Ask them. Get the answer in writing.
Write down who may see it. And offer the keypoint-only route from §2, which for
gesture research costs you almost nothing and removes every face.

**Practice that is closed.** Some rites are not meant to be recorded. Some are
not meant to be recorded by an outsider. Some are not meant to be shown beyond
the people who perform them. Initiation rites, certain household and lineage
rites, and a great deal of living indigenous practice all sit here. A text may
be free for anyone to read while the performance itself is closed, and *"it was
technically possible to film it"* is not a reason.

Here is the test to apply. **Would the people who taught this agree to what you
are about to do with it?** If you cannot ask them, or the answer is no, then
you write down that you did not gather it. A ledger row saying "not collected,
by request" is a finding in itself. A corpus that records its own refusals is
worth more than one that pretends there was nothing there.
:::

In practice: use the same ledger as Steps 20 and 21, and add the consent
reference, who may see the material, and an expiry date if one was agreed. And
prefer, as always, **recording it yourself with permission**. For ritual that is
usually the *only* clean route, because nobody else has filmed it.

### 10. Keep the layers separate

The same rule as in both previous steps. A recording of a performance, the
manual that prescribes it, and a modern commentary explaining it are **three
layers**, not one.

Each is evidence about something different. The performance is evidence about
what is done. The manual is evidence about what is prescribed. The gap between
the two is the interesting part, and you can only see that gap if you never
merged them.

---

## Where people usually get stuck

**They run a video-language model over sampled frames and expect timing
accurate to the frame.** A model that saw 30 frames out of a 60-second window
does not know when anything happened. It will answer confidently all the same.
Timing comes from the cheap per-frame tier, or from alignment (§7). Asking tier
2 *when* something happened is the commonest mistake in video work.

Four more, in the order you will meet them:

- **Sampling frames at even intervals**, which deletes the short steps and gives
  no warning (§3).
- **Treating a reply you cannot parse as an all-clear** (§6).
- **Going over the vision-token budget**, which crashes the machine rather than
  slowing it down (§1, §6).
- **Never measuring the real-time factor**, then finding out months later that
  "live" meant a queue that kept growing (§6).

---

## You are ready to move on when

You can take one recording of a rite that you have consent to use, align it
against the written procedure, and give a start and end time for every step,
with the weakly matched steps flagged rather than hidden.

And when you can state two numbers without looking them up: the **vision tokens
per chunk** your setup uses, and your **real-time factor**.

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
