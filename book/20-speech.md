---
title: "Step 20 — Speech"
short_title: "20. Speech"
---

# Step 20 — Speech

**Goal:** turn hours of recitation, chant and religious lecture — in Sanskrit,
Hindi, Tamil, Telugu and Urdu — into text you can search and cite, using models
that run entirely on your own machine, with the rights and the provenance
written down beside every line.

---

## Why this step matters

Part 6 of this book changes what we are doing. Steps 1 to 19 built the machine.
From here we use it to **gather a corpus**. This step gathers the layer nobody
else has: the spoken one.

Printed text is the easy layer. Editions of the Rigveda, the Gita, the
Ramcharitmanas, the Quran and the Bible already exist as text files. The oral
layer does not. Recitation, chant, ritual performance and commentary delivered
aloud exist as thousands of hours of audio, almost none of it transcribed, and
almost none of it aligned to the text it is reciting.

That matters for a reason beyond convenience. **Liturgy is the most conservative
channel a culture has.** A verse people chant every morning changes far more
slowly than a verse people only copy. So the spoken layer is where you would
expect to find material that the written tradition has lost, or has smoothed
over. That is a hypothesis, not a conclusion — but it is the hypothesis that
makes this step worth a season of work.

Three more reasons, in plain order of usefulness:

- **Sanskrit is a recited language.** Metre and pronunciation have been
  preserved orally, under strict rules, for thousands of years. That gives you
  something almost no other speech project has: **rule-based ground truth for
  what the audio should sound like**. [Step 15](15-panini-neurosymbolic.md) is
  where those rules live.
- **Speech recognition for these languages is bad, and improvable.** Not
  hopeless — bad in specific, measurable, fixable ways. A small team can move
  the number.
- **Voice is the natural interface.** Many people who speak these languages
  read them less easily than they speak them.

And one warning, which is the real subject of this chapter: **the hard part is
not the neural network.** It is the audio format, the rights, and knowing
whether the transcript you just produced is any good. Most of what follows is
about those three.

---

## What you do

:::{tip} 🧑‍💻 The code for this step
[`code/step-20-speech/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-20-speech)
— four small tools. Each has a `--smoke` run that needs **only the Python
standard library**: no numpy, no torch, no download, no GPU. **Every output
shown in this chapter is the real output of these runs**, not an illustration.

```bash
cd code/step-20-speech
python3 rights_ledger.py --smoke     # 9 sources, 5 decisions, 3 quarantined
python3 transcribe.py    --smoke     # synthetic recitation → 3 segments found
python3 audit_asr.py     --smoke     # 4 cases: OK, drift, loop, format
python3 align.py         --smoke     # recovers a planted alignment
```
:::

### 1. Decide the rights before you download anything

This comes first because by the time you have 400 hours on a disk it is too
late to ask.

:::{warning} ⚠️ An ancient text does not make a recording free
A recording of a 3,000-year-old hymn is **not** in the public domain because the
hymn is. Three separate rights stack on top of one audio file, each with its own
clock:

1. **The sound recording** — owned by whoever recorded and published it. In
   India this runs **60 years** from publication; in the United States commonly
   95 years; in the European Union 70.
2. **The performer's right** — owned by the reciter, separate from the
   recording. In India this runs **50 years** from the performance. This is the
   clock people forget.
3. **The underlying work** — the words themselves. For the Rigveda this expired
   long ago. For a **critical edition**, a **translation** or a **commentary**
   it did not: those are modern authored works with their own term, and "the
   subject matter is ancient" is no defence at all.

**All three must clear before you may pass the audio on.** One "yes" is not
enough.

Treat scraped video platforms as unavailable. A publicly visible recording is
not a licensed one, and a site's terms of service bind you whatever copyright
says.

**The cheapest clean corpus is the one you record yourself.** A temple that
gives you permission, a reciter who agrees, a family elder who is glad to be
asked — one afternoon of your own recording, with consent written down, is worth
more than a hundred hours of unclear downloads. Second best: explicitly
CC-licensed or CC0 collections, and institutional archives that state their
terms in writing. Everything else you **cite and link** instead of copying.

This is a working checklist, not legal advice. Research exceptions and
text-and-data-mining carve-outs differ by country. For anything you intend to
publish, ask a lawyer in your jurisdiction.
:::

So the first tool is not a model, it is a ledger. `rights_ledger.py` holds one
row per recording and refuses to let a row through on one clock alone:

```text
id                     lang  basis                          size  decision
------------------------------------------------------------------------------------
rv-own-2026-01         sa    self-recorded               0.51 hr  REDISTRIBUTE
gita-cc-by-01          sa    cc-by                       0.76 hr  REDISTRIBUTE
aiir-1931-vedic        sa    public-domain-expired       0.05 hr  REDISTRIBUTE
                                                                    . recording: expired 1991
                                                                    . performance: expired 1981
                                                                    . underlying work: public domain
lecture-2019-yt        hi    unknown                     1.50 hr  QUARANTINE
                                                                    ! rights_basis is 'unknown': find the
                                                                      terms, or set 'cite-and-link-only'
                                                                      as a deliberate decision
crit-ed-reading        sa    public-domain-expired       0.33 hr  QUARANTINE
                                                                    . recording: expired 2014
                                                                    . performance: expired 2004
                                                                    . underlying work: critical-edition is
                                                                      a modern authored work - ancient
                                                                      subject matter does not clear it
------------------------------------------------------------------------------------
REDISTRIBUTE     3 source(s)    1.32 hours     0 pages
QUARANTINE       2 source(s)    1.83 hours     0 pages
```

(The real run has four more rows. Manuscript images stack differently — see
[Step 21 §1](21-vision.md) — and recordings of people need consent and a named
audience on top of any rights, which [Step 22 §9](22-video.md) covers. **One
ledger covers the whole corpus**, including a `not-collected` row for material
you deliberately did not gather.)

Look at the last row. The recording and the performance have both expired, and
it is still quarantined, because what is being read aloud is a critical edition
from 1954. That is the mistake this script exists to catch.

Two decisions are kept apart, because they are not the same decision:
`may_redistribute` (may you publish the audio?) and `may_train` (may you train
a model on it and publish the model?). Whether you may train on material you may
not redistribute is a live, jurisdiction-specific question. The ledger's default
is the conservative answer and it makes you write down your basis either way.

Run it as a gate, so the answer cannot be skipped:

```bash
python3 rights_ledger.py --ledger my_ledger.jsonl --strict   # non-zero if anything is unclear
```

### 2. Understand what a speech model is, in one picture

Audio arrives as a long list of numbers — 16,000 of them per second. The model
slices that into short frames of about 20 to 30 milliseconds, turns each frame
into a small summary of which frequencies are present (a **mel spectrogram** —
think of it as one thin column of a picture of the sound), and then asks the
same question a language model asks: *what comes next?*

Two families answer that question differently, and the difference decides which
one you should use.

**Family one: encoders that label frames.** Conformer and wav2vec models with a
**CTC** head (Connectionist Temporal Classification) output, for every frame,
either a letter or a special **blank** meaning "nothing new here". Collapse the
repeats and the blanks, and you have the text. Examples: AI4Bharat's
IndicConformer, SraVaani, NVIDIA's Parakeet.

- They do one pass. They are fast and small.
- They cannot invent a sentence, because they never generate text — they only
  label time. **A CTC model physically cannot loop or hallucinate a paragraph.**
- They stay inside the alphabet they were trained on.
- They give you no punctuation and no capitals, and they are rigid: they write
  what the sound was, not what the grammar should have been.

**Family two: models that generate text.** Whisper, Voxtral, and the
audio-reading large language models are encoder-decoder models: the encoder
reads the sound, the decoder *writes* a sentence, token by token, exactly like
[Step 1](01-build-transformer.md).

- They punctuate, they handle accents and noise better, and one model covers
  about 99 languages.
- Because they generate, they can go wrong in ways family one cannot: they get
  **stuck in a loop** and repeat a phrase forty times, and they can write the
  right words in the **wrong alphabet**.

Choose on that axis, not on fame. For this corpus — where the script must be
right and a hallucinated verse would be a disaster — family one is the default
and family two is the convenience.

### 3. Choose a model you can actually run

You do not work at a frontier lab, you have no special access, and the corpus
must not leave your machine. That is a constraint, and in 2026 it costs you
almost nothing: the best open-weight model for Indian-language speech is a
**600-million-parameter** model that fits in about 2 GB of memory.

For Indian languages the ranking is **not** the one you would guess from English
leaderboards. An independent 2026 benchmark re-ran 16 open-weight models over
[AI4Bharat](https://ai4bharat.iitm.ac.in/)'s IndicVoices test audio with
identical scoring ([Sthānika AI](https://sthanika.ai/research/what-it-actually-said)):

| Model | Size | Languages | WER pooled | WER Sanskrit | CER Sanskrit |
|---|---|---|---|---|---|
| **IndicConformer** (AI4Bharat) | 600M | 22 | **22.0%** | **19.6%** | **5.1%** |
| SraVaani 1.0 (ARTPARK–IISc) | 430M | 19 | 22.9% | 21.5% | 6.0% |
| Shrutam-2 (BharatGen) | — | 12 | 27.7% | — | — |
| Voxtral Mini (Mistral) | 3B | Hindi only | 33.7% | — | — |
| Meta MMS | — | 15 | 65.3% | — | — |
| **Whisper large-v3-turbo** | 809M | 14 | **138%** ⚠️ | — | — |

Two results on that table are worth more than the rest of it.

**Whisper scored over 100%.** A word error rate above 100% sounds impossible —
it means the model produced *more* wrong words than there were words to get
right. It happens because Whisper writes Indic speech in **Latin letters**
instead of the script it was asked for. On Assamese it romanised more than half
the utterances. The model heard correctly and wrote in the wrong alphabet, and
the score collapsed. This is the trap in Step 20, and §7 is about catching it.

**A 600M model beats a 3B one, and beats every text-generating model on the
list.** On this task, being unable to hallucinate is worth more than being
clever.

A few more results from the same work, because they save you a weekend each:

- **SeamlessM4T v2** and **Krutrim Dhwani-1** could not be scored at all: they
  **translated** the audio into English instead of transcribing it. Forty-six
  per cent of Hindi utterances came back in English.
- **Sarvam Shuka-1** is an audio **question-answering** model, not a
  transcriber. Different job.
- **Meta Omnilingual ASR** (300M) sometimes writes Hindi audio in Perso-Arabic
  script.
- Hosted commercial APIs did win on some individual languages. They are also
  the one option this project cannot use: you cannot send a corpus you do not
  own the rights to redistribute to a third party, and you cannot audit what
  you cannot run.

So, concretely:

| You have | Use | Why |
|---|---|---|
| Sanskrit, Tamil, Telugu, Kannada, Malayalam recitation | **IndicConformer 600M**, CTC or RNN-T decoding | best measured, stays in script, cannot loop |
| Modern Hindi/Urdu lecture, mixed with English | **faster-whisper** `large-v3` | handles code-switching and noise, punctuates |
| You already have the printed text | **neither** — go to §8 and align | the text is not a guess, so stop guessing it |

Practical notes: IndicConformer is released under the MIT licence — check the
model card yourself before you ship anything — and its Hugging Face repo is
*gated*: you accept the terms once with `huggingface-cli login`, which is not
the same thing as an API key and costs nothing. `faster-whisper` is one `pip install`
and runs on a CPU, slowly. On a DGX Spark, run everything in **bf16**, never
fp16 (see [the hardware appendix](appendix/hardware.md)).

:::{note} Read the benchmark, then ignore it
IndicVoices is read and prompted speech recorded on reasonable microphones. Your
corpus is a temple hall with an echo, a 1960s gramophone transfer, and a phone
in someone's shirt pocket. Published numbers tell you where to *start*. §7 tells
you what you actually got.
:::

### 4. Get the audio into one shape

Every model in this chapter wants the same thing: **16,000 samples per second,
one channel, 16-bit**. Convert once, at the door, and never think about it
again:

```bash
ffmpeg -i recitation.m4a -ac 1 -ar 16000 -sample_fmt s16 audio/recitation.wav
```

`transcribe.py` reads WAV with Python's standard library and refuses anything
else on purpose. That looks unhelpful and it is deliberate: the moment a
pipeline accepts mp3, m4a and opus directly, it starts resampling silently, and
a silent resampling bug is exactly the kind of fault that ruins a corpus you
only notice six months later. Keep the original file untouched, keep the 16 kHz
copy for the models, and keep the hash of both.

### 5. Split long recordings at the pauses

You cannot hand a two-hour recitation to a speech model in one piece. Whisper
thinks in fixed **30-second windows**. Conformer models were trained on
utterances of a few seconds and start to drift well before a minute. Long input
is also where the loop hallucinations of §7 are born.

Recitation is unusually kind here. **It pauses** — at the end of every line,
because the metre requires it. You do not need a clever model to find those
pauses, only loudness:

```python
# code/step-20-speech/transcribe.py
def find_speech_segments(samples, rate, max_chunk_s=25.0, min_silence_s=0.30, ...):
    energies, n = frame_energies(samples, rate)      # loudness per 30 ms frame
    ordered = sorted(energies)
    floor = ordered[int(0.10 * len(ordered))]        # the room's noise floor
    peak  = ordered[int(0.95 * len(ordered))]
    threshold = max(floor * 3.0, floor + 0.15 * (peak - floor), 1.0)
    voiced = [e > threshold for e in energies]
```

This is a **voice activity detector** (VAD) built from one idea: speech is
louder than silence. Three details in those six lines are what make it work on
real recordings:

- The threshold is **estimated per file**, from the quietest tenth of frames.
  Half your corpus is a marble hall and half is a phone; a fixed threshold fails
  on one of them.
- Short gaps are **filled back in**, so a breath between two words is not
  mistaken for a line break.
- Anything still longer than `max_chunk_s` (25 seconds, just inside Whisper's
  window) is **hard-split**. A sixteen-minute unbroken chant exists, and the
  model must never see it whole.

The smoke run builds a synthetic three-line recitation and checks the splitter
finds exactly three lines:

```text
made synthetic_recitation.wav: 8.3s, 3 'lines'
splitter found 3 segments (expected 3)
    0.36 -   2.64  [mock sa 2.3s level=2985]
    2.97 -   5.25  [mock sa 2.3s level=2985]
    5.55 -   7.83  [mock sa 2.3s level=2985]
SMOKE PASS
```

For speech recorded next to a road, swap in a neural VAD such as Silero. The
function signature is the same, so it is a small change.

### 6. Transcribe, and write the provenance beside the text

```bash
python3 transcribe.py --audio ./audio --backend indicconformer --lang sa
python3 transcribe.py --audio ./audio --backend faster-whisper --lang hi
```

A backend takes `(samples, rate, language)` and returns text. That is the whole
contract, which is why next year's model will be a ten-line class in that file
and nothing else will change.

What comes out is not a text file. It is this:

```json
{
  "provenance": {
    "audio_file": "recitation.wav",
    "sha256": "9f2a…",
    "duration_s": 1840.0,
    "speech_s": 1612.4,
    "silence_ratio": 0.124,
    "asr_backend": "indicconformer",
    "asr_model": "ai4bharat/indic-conformer-600m-multilingual",
    "language_asked": "sa",
    "transcribed_utc": "2026-12-11T08:14:03+00:00",
    "tool": "transcribe.py/1.0",
    "machine_generated": true,
    "human_checked": false,
    "rights_id": "rv-own-2026-01"
  },
  "segments": [{"i": 0, "start": 0.36, "end": 2.64, "text": "…"}]
}
```

Every field in that block is there because leaving it out costs you later:

- **`sha256`** is the id that survives renaming and re-downloading. File names
  lie; hashes do not.
- **`asr_model`** means that when a better model arrives, you know exactly which
  transcripts to redo.
- **`machine_generated` and `human_checked`** are the two most important
  booleans in the corpus. A machine transcript is a *draft*. The day you cannot
  tell a draft from a checked line is the day the corpus stops being auditable.
- **`rights_id`** points back at §1. No row in the ledger, no place in the
  corpus.

This is the same instinct as [Step 7](07-clean-data.md) and the same rule the
Season 2 seed format follows: the artifact a human can review is the one that
matters.

### 7. Audit it before you believe it

Here is the most useful thing in this chapter.

A word error rate is a single number, and on Indian languages it very often
means nothing at all. `audit_asr.py` reports WER and CER **and a verdict on
whether those numbers should be believed**. This is its smoke run — four
hand-made cases, one for each way the number lies:

```text
id               lang      WER     CER  script  verdict
------------------------------------------------------------------------------
good             sa      50.0%    5.6%    100%  OK
script-drift     sa     150.0%  102.8%      0%  SCRIPT DRIFT
                                                -> only 0% of letters are devanagari,
                                                   mostly latin - the error rates below
                                                   are meaningless
repetition       hi     125.0%  122.0%    100%  REPETITION LOOP
                                                -> "है शांत होता" repeats 6x in a row
numerals         hi      37.5%   26.9%    100%  FORMAT MISMATCH
                                                -> digits vs. spelled-out numbers;
                                                   normalise first
------------------------------------------------------------------------------
comparable rows: 1/4   mean CER 5.6%   mean WER 50.0%
3 row(s) excluded. Fix the cause, do not average over it.
```

Read the four rows in order.

**`script-drift`** is the Whisper failure from §3, reproduced in four lines of
data. The model wrote `agnim ile purohitam yajnasya devam rtvijam` — which is
*correct* — and scored 150% WER, because the reference is in Devanagari. The
check is simple: count which Unicode block the letters came from and compare it
with the script the language is written in. If fewer than half the letters are
in the expected script, the error rates are not reported as bad, they are
reported as **meaningless**.

**`repetition`** is the generative failure. An n-gram repeated back to back four
or more times is a loop, not speech. The single best prevention is
`condition_on_previous_text=False`, which `transcribe.py` sets; the second best
is the 25-second chunks of §5.

**`numerals`** is not an error at all. The reference says *do sau teen* and the
model wrote `203`. That is a normalisation job you have not done, and averaging
it into a WER hides a model that is working.

**And now look at the first row again.** `good` scores 50% WER and 5.6% CER on a
transcript that is, to a human eye, right. The only difference is that the
reference writes `देवमृत्विजम्` as one word and the model split it into
`देवम् ऋत्विजम्`. That is **sandhi** — the Sanskrit rule that joins words at
their boundaries. Word-level scoring treats a sandhi split as two substitutions
and a deletion; character-level scoring barely notices.

So, for Sanskrit and for every Indian language in this book: **report CER, and
treat WER as a rough signal.** This is the same conclusion
[Step 10](10-evaluation.md) reached for text with chrF, for the same reason.

The workflow is dull and non-negotiable: hand-transcribe **twenty lines** of
your own audio, run the audit, and only then decide which model you are using.
Twenty lines is an afternoon. Choosing the wrong model is a season.

### 8. Where you already have the text, align instead of recognising

This is the step that makes the whole chapter worth doing.

For a podcast you need speech recognition, because nobody knows what was said.
For the Rigveda, the Gita or the Ramcharitmanas **you already have the words** —
in print, in several recensions. What you do not have is the link between those
words and the sound.

**Forced alignment** produces exactly that link. Give it audio plus the
transcript you believe is correct, and it returns a start and end time for every
token. The algorithm is the Viterbi search you already met, with the answer
pinned down: a CTC model gives you a grid of per-frame letter scores, ordinary
recognition searches that grid for the best *any* text, and forced alignment
searches it for the best path that spells **your** text and nothing else.

It is about forty lines, and `align.py` implements it from scratch so you can
read it rather than trust it:

```python
# code/step-20-speech/align.py — the heart of it
for t in range(1, T):
    row, prev = alpha[t], alpha[t - 1]
    for s in range(S):                                  # S = 2N+1 states
        best, best_s = prev[s], s                       # stay on this symbol
        if s > 0 and prev[s - 1] > best:                # advance one
            best, best_s = prev[s - 1], s - 1
        if (s > 1 and labels[s] != blank
                and labels[s] != labels[s - 2]          # skip the blank, but
                and prev[s - 2] > best):                # only between different letters
            best, best_s = prev[s - 2], s - 2
        row[s] = best + log_probs[t][labels[s]]
        back[t][s] = best_s
```

The `labels[s] != labels[s - 2]` condition is the one worth pausing on. CTC puts
an optional blank between every pair of letters, and the skip is only legal when
the two letters differ — otherwise `aa` would collapse into `a`, which is the
entire reason blanks exist. (If that sentence felt familiar, it should: it is the
same kind of structural constraint as the causal mask in
[Step 1](01-build-transformer.md).)

The smoke run plants a known alignment, builds a score grid that agrees with it,
and checks the algorithm gets it back:

```text
verse lines:
  अग्निमीळे पुरोहितं     ->  agnimiile purohitan
  यज्ञस्य देवमृत्विजम्   ->  yajnyasya devamritvijam
  होतारं रत्नधातमम्      ->  hotaaran ratnadhaatamam

260 frames, 62 tokens, per-frame score -0.201
  start     end    cov  line
   0.00    1.50   100%  अग्निमीळे पुरोहितं
   1.50    3.34   100%  यज्ञस्य देवमृत्विजम्
   3.36    5.20   100%  होतारं रत्नधातमम्

frame accuracy vs. the planted truth: 98.5%
lines in order and non-overlapping: True
SMOKE PASS
```

On real audio the score grid comes from torchaudio's **MMS forced-alignment**
model, which covers over a thousand languages:

```bash
python3 align.py --audio audio/recitation.wav --text verses.txt --out aligned.json
```

One honest wrinkle. The MMS aligner shares a single small Latin alphabet across
every language, so Devanagari has to be romanised before it can be aligned.
`align.py` includes a plain, sound-oriented romanizer for exactly this purpose —
it is never shown to a reader and never stored, it only has to be consistent.
(If you can get the character vocabulary out of an Indic CTC model —
IndicConformer's CTC head, for instance — you can align in Devanagari directly
and skip the romanization. That is the better path when it is available.)

**Why this is the centre of the chapter.** Alignment buys four things at once:

1. **Training data, for free.** Timestamped audio-text pairs are precisely what
   you need to fine-tune a speech model on Sanskrit. One three-hour recitation
   with a printed text becomes thousands of labelled clips, and you labelled
   none of them by hand.
2. **Pronunciation and metre, as numbers.** Syllable durations fall straight out
   of the timings. Long and short syllables are the whole basis of Sanskrit
   metre, so you can now **check a recitation against the metre it claims** —
   the rule-based ground truth from
   [Step 15](15-panini-neurosymbolic.md), finally measurable.
3. **Where the oral tradition differs from the printed one.** Alignment fails
   *locally*, with a low score, exactly where the reciter says something the
   edition does not have. **Those failures are not noise. They are the
   finding.** A reciter who consistently adds a line that your critical edition
   omits has told you something about transmission, and alignment is what points
   at the second it happens.
4. **A citation.** Every clip you keep can name its verse, its edition, its
   recording and its second.

Point 3 is why `align.py` reports a per-frame score and a `trustworthy` flag
rather than silently returning timings. A low score is a question to answer, not
an error to suppress.

### 9. Fine-tune only after §8, and only with what §8 gave you

Now you have labelled Sanskrit audio, so the rest is
[Step 11](11-adapt-base-model.md) and [Step 12](12-instruction-tuning.md) with a
different input shape. LoRA on a Whisper encoder-decoder, or a fine-tune of the
IndicConformer CTC head, both on aligned clips of 2 to 20 seconds.

Three rules carried over from Season 2, which apply unchanged:

- **Measure before and after, on the same held-out audio.** A fine-tune that you
  did not measure is a story.
- **Keep machine-made rows out of the evaluation set.** Aligned clips are
  machine-made. They are excellent training data and they are not ground truth;
  the eval set is the twenty lines you transcribed by hand, and the hundred you
  will transcribe next.
- **Expect a narrow win.** A model fine-tuned on Vedic recitation will get
  better at Vedic recitation and worse at a telephone call. That is the trade
  you chose.

### 10. Keep the layers separate — this is the decision that cannot be undone

A recitation of Rigveda 1.1, a 19th-century commentary read aloud, and a 2019
discourse about that commentary are **three different objects**. Store them in
three labelled layers, with provenance on each, and never merge them.

If they mix, you lose the ability to separate *what the text says* from *what
people have said it means* — and that separation is the entire point of
Seasons 3 and 4. It is a one-way door: merging takes a second, and unmerging a
corpus is not possible.

For every recording, record at least: layer, language, recension or edition
being recited, reciter and tradition, place, date, equipment, rights id, and
whether the transcript is machine-made or human-checked.

### 11. Where this goes next: audio as tokens

One idea to carry forward, because it is the bridge back to Part 1.

A **neural audio codec** (EnCodec, DAC, Mimi and their successors) turns audio
into a short sequence of **discrete tokens** and back again, with little
audible loss. Once sound is a sequence of tokens, **everything you learned in
Steps 1 to 19 applies to it directly** — the same transformer, the same
training loop, the same tricks. That is how text-to-speech, voice cloning and
audio-in-audio-out models are built today, and it is why "speech" is less
special than it looks.

For this part of the book it stays on the shelf: we are gathering, not
generating. But it is the reason this step sits in the same book as Step 1, and
the obvious place to go once the corpus exists is **recitation synthesis with
correct metre** —
and a pronunciation teacher that can tell a student precisely which syllable
was short when it should have been long.

---

## Where people usually get stuck

**They run Whisper on Sanskrit, get Latin letters back, and conclude that the
technology does not work for their language.** It does. The model heard
correctly and wrote in the wrong alphabet, the WER came back above 100%, and the
project stopped on a measurement error. `audit_asr.py --smoke` reproduces this
failure in two seconds so that you recognise it on sight.

Four more, in the order they bite:

- **Feeding a two-hour file to the model in one piece**, then blaming the model
  for the repeated phrases. Split at the pauses first (§5).
- **Quoting WER on a Sanskrit corpus.** Sandhi makes word-level scoring punish
  a correct transcript. Report CER (§7).
- **Gathering first and asking about rights later.** The cost of this is not a
  fine, it is that you cannot publish the result (§1).
- **Losing the difference between a machine draft and a checked line.** Set
  `human_checked` honestly, by hand, and never in code.

---

## You are ready to move on when

You can take **one hour of recitation you have a recorded right to use**,
produce a verse-level transcript with timestamps, and state a **measured CER**
against twenty lines you transcribed by hand yourself.

And when, for any verse in that hour, you can answer all four of these: which
file, which second, which edition, and whether a human has checked it.

---

:::{seealso} Related
- [Step 7](07-clean-data.md) — the same provenance discipline, for text
- [Step 10](10-evaluation.md) — why CER here, like chrF there
- [Step 11](11-adapt-base-model.md) — LoRA, for the fine-tune in §9
- [Step 15](15-panini-neurosymbolic.md) — metre rules as ground truth for audio
- [Step 21](21-vision.md) — the same job for manuscripts
- [Medical appendix](24-medical.md) — the same techniques on heart sounds
- [Glossary](appendix/glossary.md) — CTC, forced alignment, script drift, VAD, WER
:::
