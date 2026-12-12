---
title: "Step 20 — Speech"
short_title: "20. Speech"
---

# Step 20 — Speech

**Goal:** turn hours of recitation, chant and religious lecture — in Sanskrit,
Hindi, Tamil, Telugu and Urdu — into text you can search and cite, using models
that run entirely on your own machine, with the rights and the provenance
written down beside every line.

:::{note} Two ways to read this chapter
This chapter is written for two readers.

**Part 1 — The idea.** What we are making, and why. No code. No mathematics.
No computer skills needed. If you care about these texts but do not write
software, Part 1 is the chapter for you. It is complete on its own. You may
stop at the end of it and you will have missed nothing important.

**Part 2 — The build.** The same work, done in detail, with code to run. It
assumes you can use a terminal and read a little Python.

Part 1 is short. Please do not skip it even if you are a programmer. It holds
the reason for every careful, slow decision in Part 2.
:::

---

## Why this step matters

### Part 1 — The idea

#### What we are making

Think of a very large library of recordings.

A priest reciting the Rigveda. Your grandmother saying the Hanuman Chalisa
before breakfast. The morning aarti at a temple near your home. A teacher
chanting a verse, then explaining it for an hour. A cassette from 1975 that
somebody saved.

Today these are only sound. You can listen to them. You cannot **search** them.
You cannot ask, "in which recordings does this verse appear, and how does the
wording change?" Nobody can, because sound is not searchable. Words on a page
are.

So this step does one thing. It turns the sound into **text**, and it writes a
small note beside every line of that text. The note says:

- which recording this line came from,
- which second of that recording,
- who was reciting, and in which tradition,
- which edition of the text they were reciting,
- whether a human being has checked the line, or only a machine made it.

That small note is the whole value of the work. Text without the note is a
rumour. Text with the note is **evidence**, because anyone can go back to the
recording and listen for themselves.

We call that note the **provenance**. It simply means "the record of where this
came from".

#### Why the spoken layer is the one worth gathering

Printed text is the easy part, and it is largely done. The Rigveda, the Gita,
the Ramcharitmanas, the Quran and the Bible already exist as computer text. You
can download them today.

The spoken tradition does not exist this way. There are many thousands of hours
of recitation. Almost none of it has been written down as text. Almost none of
it is matched to the verse it is reciting. Nobody has gathered it properly.

This matters for a reason that goes beyond convenience.

**People change what they write more easily than what they chant.** A book is
copied by one scribe, alone, at night. He may be tired. He may improve a line
he thinks is wrong. But a verse that a whole community chants every single
morning is guarded by hundreds of mouths at once. If you change it, somebody
stops you in the middle. Daily prayer is the slowest-changing thing a culture
has.

So the sound may still hold things that the books have lost, or quietly tidied
up.

Please read the next sentence carefully, because it is the honest shape of this
whole project. **That is a hope we intend to test. It is not a fact we are
assuming.** We may gather everything, test it, and find the sound agrees with
the books exactly. That would also be a real result, and we would publish it.

Three smaller reasons, in plain order of usefulness:

- **Sanskrit is a language built to be recited.** Its rules of sound and metre
  have been protected out loud, very strictly, for thousands of years. This
  gives us something rare: we often know what the audio *should* sound like
  before we listen to it. So we can measure a machine's mistakes properly.
- **Machines are currently bad at hearing our languages.** Bad, but not
  hopeless. Bad in ways we can measure and improve. A small group of people
  can move this forward, which is not true of most problems in this field.
- **Speaking is easier than reading, for many people.** Many who speak these
  languages well read them slowly. A collection built from speech, and later a
  system you can talk to, reaches far more people than a book does.

#### What a speech model is, without any mathematics

A **speech model** is a computer program that listens to sound and writes down
the words it thinks it heard.

The useful way to picture it is this. Imagine a bright student who has listened
to thousands of hours of a language, but has never once seen it written. Now you
ask that student to sit in a noisy temple hall and write down what the priest is
saying.

The student will do well. The student will also make mistakes, and the mistakes
will not be random. They will be the mistakes of someone guessing.

This is the single most important idea in the chapter: **a speech model is
always guessing.** It is often an excellent guess. It is never knowledge. So
every line it produces is a draft until a human has read it.

These machines have two habits of failure that you should know by name, because
you will meet them both:

- **It writes the right words in the wrong alphabet.** You give it Sanskrit. It
  hears the Sanskrit correctly. Then it writes it in English letters, as
  "agnim ile purohitam". Many people see this, decide the technology cannot
  handle their language, and give up. The machine heard perfectly. It simply
  wrote in the wrong script.
- **It gets stuck and repeats itself.** Given a long recording, some models
  begin repeating one phrase again and again, forty or fifty times, and then
  carry on as if nothing happened. A human reader notices this instantly. A
  computer counting words does not.

Part 2 spends a great deal of effort on catching exactly these two faults. Now
you know why.

#### Why we are building our own collection

You may reasonably ask: these big AI systems already answer questions about the
Gita. Why gather anything?

First, a plain word. A **large language model**, or LLM, is a program that has
read an enormous amount of text and can answer in full sentences. When you type
a question and it replies, that moment of asking and answering is called
**inference**. It means the model is no longer learning. It is being used.

Now the problem.

When one of those large systems answers your question about a verse, it answers
out of everything it has ever read, all mixed together. It cannot tell you which
page the answer came from. It usually cannot tell you which version of the text
it used, or whether it was the verse itself or somebody's commentary on the
verse. If you ask it to be sure, it will sound sure. Sounding sure is not the
same as being right.

For these questions, that is not good enough. "The computer said so" is worth
nothing in a serious argument about a sacred text. "This recording, this
reciter, this second, this edition — go and listen" is worth a great deal.

So we are building the opposite kind of system. Every line in our collection
carries its provenance. When we eventually ask it questions, in Season 4, every
answer can point back to a source that **you** can check, even if you disagree
with us completely.

That is the entire reason for this season of work. The collection is not a
side task before the interesting part. The collection **is** the interesting
part.

#### The promise we make: auditable, not unbiased

We will never claim this project is unbiased. We ask you not to trust anyone
who claims that about theirs.

The reason is simple. Somebody has to choose which recordings go into the
library. That person's choices shape every answer that comes out of it. This is
true of us, and it is equally true of the largest AI companies in the world.
The difference is not that one side has no bias. The difference is whether the
choices are written down where you can inspect them.

So the word we use is **auditable**. It means: every choice is recorded, and
anyone may examine it and argue with it.

Think of a shop that keeps its account book open on the counter. The shopkeeper
is not claiming to be a saint. He is letting you check the arithmetic.

The same honesty applies to the recordings themselves. There is no such thing
as a perfectly pure text. Every manuscript carries the choices of the scribe who
copied it. Every printed edition carries the choices of the editor who prepared
it. When we say "primary source", we do not mean a text untouched by human
hands. We mean a text whose human handling has been **written down**.

#### Three kinds of question, and why we must keep them apart

People come to a project like this with very different questions. Mixing them
is the fastest way to produce nonsense that cannot be argued with. So we sort
every question into one of three boxes, and we keep the boxes separate in every
report we ever write.

**Box A — What do the texts say?** These questions have answers.

Take a famous one. Did Hanuman fly across the ocean? As a question about the
world, we cannot settle it here. But as a question about texts, it becomes
sharp and answerable: *which word does the oldest recoverable version use — fly,
or leap, or cross? How does the description grow between Valmiki and Tulsidas,
across about a thousand years? Where does the version everybody knows today
first appear?*

That is measurable. It is also genuinely unknown to most readers, and it is the
most useful thing this project can do.

**Box B — Who wrote it, one person or many?** These questions have answers too,
by counting. Writers have habits they cannot feel. How often they use small
joining words. Which word they reach for when two would do. Scholars have
counted such habits for a century to test whether one hand wrote a whole work.

We will begin with Ramcharitmanas, where Tulsidas's authorship is already well
established. That is deliberate. If our method cannot get the known case right,
it has no business being pointed at a disputed one.

**Box C — Did it actually happen? Does the plant actually exist?** **These
questions cannot be answered from texts at all.** Not by us, not by anyone, not
with any amount of computing.

Take the Sanjivani herb. A text can tell us what was claimed, who claimed it,
when, and which plant they plausibly meant. Whether such a plant exists is a
question for botanists and for people who study traditional plant knowledge. It
needs fieldwork, not reading.

We accept this openly. But we do not abandon the question. We reshape it into
one we can honestly work on: *collect every plant and preparation named in the
corpus; map the old Sanskrit names to the names botanists use today; line them
up against the classical medical works and against modern plant research.*

That is a real contribution. It also corrects the popular story in two places
straight away. In the standard telling, the herbs are fetched for Lakshmana,
not for Rama. And the episode names several herbs, not one. Settling which
text and which verses actually say what is research task number one.

Here is the rule that holds all of this together, and we will not break it:

:::{important} The sentence we will never write
"The corpus says X" and "X happened" are different statements. We will always
say which one we mean.
:::

#### What this step does not do

Season 3 gathers. It does not conclude.

This feels strange, so here is the reason. If you go looking for your answer
while you are still choosing what to collect, you will collect the things that
agree with you. You will not notice yourself doing it. Nobody does. By the end
you will have a library shaped like your opinion, and every answer it gives you
will be your own voice coming back.

So we separate the two jobs completely. This season we gather, label, and record
where everything came from. We draw no conclusions at all, however tempting.
The asking comes later, in Season 4, on top of a collection that was built
before we knew what it would say.

#### Asking before taking

One recording of one hymn has, surprisingly, three different owners.

1. **The person who recited it.** They have a right in their own performance.
2. **The person who recorded and published it.** They have a separate right in
   the recording.
3. **Whoever owns the words**, if the words are modern. The Rigveda itself is
   free for anyone to use. But a scholar's critical edition, a translation, or a
   commentary is somebody's recent work, and it is not free.

All three must be clear before you may pass a recording on to others. The
mistake almost everyone makes is to assume that because the hymn is three
thousand years old, the recording of it must be free. It is not. The age of the
hymn tells you nothing about the rights in the recording.

And there is a question that comes before all of the legal ones. **Some things
should not be recorded, even when you are able to record them.** Some rites are
not meant for outsiders. Some are not meant to leave the family. If the person
performing a rite asks you not to record it, that is the end of the matter, and
"it was technically possible to film it" is not a reason.

We write those refusals down too, as proper entries in our records. A library
that records what it chose not to take is more trustworthy than one that
pretends there was nothing there.

The cheapest clean collection is the one you record yourself. Ask a temple for permission. Ask a
reciter. Ask an elder who would be pleased that you asked. One afternoon of
your own recording is worth more than a hundred hours downloaded with unclear
terms.

#### Keeping things separate — the one mistake you cannot undo

Three recordings may sound similar to a visitor and are not the same thing at
all:

1. A recitation of Rigveda 1.1 — **the text itself**.
2. A nineteenth-century scholar's explanation of that verse, read aloud —
   **a commentary**.
3. A 2019 lecture discussing that scholar's explanation — **a modern
   discussion**.

Each must be stored in its own labelled group, with its own provenance. They
must never be mixed together.

If they are mixed, you permanently lose the ability to tell *what the text says*
from *what people have said it means*. And that distinction is the only reason
this project exists.

This is a one-way door. Mixing takes one careless afternoon. Separating them
again afterwards is not difficult — it is **impossible**, because the
information that told them apart is the very thing you destroyed.

#### Words you will meet

| Word | What it means here |
|---|---|
| **Corpus** | The collection of texts and recordings we are gathering. The library. |
| **Provenance** | The note recording where something came from, and who touched it. |
| **Speech model** | A program that listens to sound and writes down the words. It guesses. |
| **Transcript** | The text a speech model wrote down from a recording. |
| **LLM** | A program that has read a great deal of text and answers in sentences. |
| **Inference** | The moment of asking a model a question and getting an answer. |
| **Recension** | One branch of how a text was passed down. Two recensions of the same text differ, and both are genuine. |
| **Critical edition** | A modern scholar's careful reconstruction of a text, comparing many old copies. Recent work, so not free to copy. |
| **Auditable** | Every choice is written down, so anyone can check it and argue with it. |
| **Layer** | One labelled group in the collection: the text, the commentary, the recordings, and so on. |
| **Alignment** | Matching a recording to a text you already have, so you know which second each word is spoken. |

#### If you stop reading here

You now have the whole idea of this step, and the reason for it. That is not a
consolation prize. It is the part that matters, and the part that most technical
writing on this subject leaves out.

Part 2 is the workshop. It turns each of these ideas into something that runs.
If you ever want to check whether we did what we promised in Part 1, Part 2 is
where you look, and the code is free for you or anyone you trust to examine.

And one warning to carry into it, which is the real subject of the rest of this
chapter: **the hard part is not the neural network.** The hard part is the audio
format, the rights, and knowing whether the transcript you just produced is any
good. Most of what follows is about those three.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python. Every section does one of the jobs Part 1 described, in the
same order: rights first, then the model, then the audio, then the checking.

If a section stops making sense, the idea behind it is in Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 Rights | *Asking before taking* — three owners, and the refusals we record |
| §2–3 Models | *What a speech model is* — it guesses, so prefer the model that cannot invent |
| §5 Splitting | *It gets stuck and repeats itself* |
| §6 Transcribe | *What we are making* — the note beside every line |
| §7 Audit | *A speech model is always guessing* — including the wrong-alphabet fault |
| §8 Align | *Alignment* — when you already have the text, stop guessing it |
| §10 Layers | *Keeping things separate* — the one mistake you cannot undo |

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

Do this first. Once you have 400 hours of audio on a disk, it is too late to
ask.

:::{warning} ⚠️ An ancient text does not make a recording free
The hymn may be 3,000 years old and free for anyone to use. That does not make
a recording of it free. Three separate rights sit on top of one audio file. Each
one has its own clock, and the clocks run out at different times:

1. **The sound recording** — owned by whoever recorded and published it. In
   India this runs **60 years** from publication; in the United States commonly
   95 years; in the European Union 70.
2. **The performer's right** — owned by the reciter, and separate from the
   recording. In India this runs **50 years** from the performance. Most people
   forget this one.
3. **The underlying work** — the words themselves. For the Rigveda, this right
   ended long ago. For a **critical edition**, a **translation** or a
   **commentary**, it did not. Those are modern works by named authors, and
   they have their own clock. Saying "but the subject is ancient" will not help
   you.

**All three must be clear before you may pass the audio on.** One "yes" out of
three is not enough.

Do not take audio from video websites. Anyone can watch those recordings, but
that does not mean anyone may use them. A website's terms of use are an
agreement, and they bind you even where copyright does not.

**The cheapest clean corpus is the one you record yourself.** Ask a temple for
permission. Ask a reciter. Ask a family elder who would be glad that you asked.
One afternoon of your own recording, with consent written down, is worth more
than a hundred hours of downloads with unclear terms.

Second best are collections with a clear CC or CC0 licence, and the archives of
institutions that state their terms in writing. Everything else you **cite and
link** instead of copying.

This is a working checklist, not legal advice. Many countries allow special
exceptions for research, and for reading large amounts of data by machine.
These exceptions are different in every country. Before you publish anything,
ask a lawyer in your own country.
:::

So the first tool in this chapter is not a model. It is a **ledger**: a list
with one row for each recording. `rights_ledger.py` keeps that list, and it will
not pass a recording on the strength of one clock alone:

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

(The real run prints four more rows. Manuscript images work differently: see
[Step 21 §1](21-vision.md). Recordings of people need consent and a named
audience as well as rights, and [Step 22 §9](22-video.md) covers that. **One
ledger covers the whole corpus.** It also holds a `not-collected` row for
anything you decided not to gather.)

Look at the last row. Both clocks have run out, so the recording and the
performance are old enough. The row is still held back. This is because the
words being read aloud come from a critical edition of 1954. `QUARANTINE` means
held back until somebody fixes the row. This is the mistake the script exists
to catch.

The ledger keeps two decisions apart, because they are not the same decision.
`may_redistribute` asks: may you publish the audio? `may_train` asks: may you
train a model on it, and then publish that model? Whether you may train on
material you may not publish is still being argued, and the answer differs from
country to country. The ledger answers no unless you say otherwise, and it makes
you write down your reason either way.

Run it as a **gate**, so that nobody can skip the question. A gate is a check
that stops the work when it fails:

```bash
python3 rights_ledger.py --ledger my_ledger.jsonl --strict   # non-zero if anything is unclear
```

### 2. Understand what a speech model is, in one picture

Audio arrives as a long list of numbers: 16,000 of them for every second of
sound. The model cuts that list into short pieces of about 20 to 30
milliseconds each. These pieces are called **frames**. For each frame, the
model works out which frequencies are present, and keeps a small summary of
them. That summary is called a **mel spectrogram**. Think of it as one thin
column of a picture of the sound. Then the model asks the same question a
language model asks: *what comes next?*

Two families of model answer that question in different ways. The difference
decides which one you should use.

**Family one: models that label each frame.** Conformer and wav2vec models with
a **CTC** head (Connectionist Temporal Classification) look at every frame and
write one of two things: a letter, or a special **blank** mark meaning "nothing
new here". Remove the blanks, join up the repeated letters, and the text is
left. Examples: AI4Bharat's IndicConformer, SraVaani, NVIDIA's Parakeet.

- They read the audio once. They are fast and small.
- They cannot invent a sentence. They never write text of their own; they only
  put a label on each moment of time. **A CTC model is unable to repeat itself
  in a loop, and unable to invent a paragraph.** It is built so that it cannot.
- They stay inside the alphabet they were trained on.
- They give you no punctuation and no capital letters. They are also strict:
  they write the sound they heard, not the words that grammar says should be
  there.

**Family two: models that write text.** Whisper, Voxtral and the large language
models that can listen are **encoder-decoder** models. They have two halves.
The encoder reads the sound. The decoder then *writes* a sentence, one token at
a time, exactly as in [Step 1](01-build-transformer.md).

- They add punctuation. They deal with accents and background noise better. One
  model covers about 99 languages.
- Because they write, they can fail in ways family one cannot. They get **stuck
  in a loop** and repeat one phrase forty times. They also write the right words
  in the **wrong alphabet**.

Choose on this difference, not on which name you have heard of. In this corpus
the script must be correct, and an invented verse would be a disaster. So family
one is our normal choice, and family two is for convenience.

### 3. Choose a model you can actually run

You do not work at one of the big AI labs. You have no special access. And the
corpus must not leave your own machine. That sounds like a hard limit. In 2026
it costs you almost nothing: the best open model for Indian-language speech has
**600 million parameters** and fits in about 2 GB of memory.

For Indian languages, the best models are **not** the ones that lead the English
score tables. An independent test in 2026 ran 16 open models over the same
audio, [AI4Bharat](https://ai4bharat.iitm.ac.in/)'s IndicVoices test set, and
scored them all in the same way
([Sthānika AI](https://sthanika.ai/research/what-it-actually-said)):

| Model | Size | Languages | WER pooled | WER Sanskrit | CER Sanskrit |
|---|---|---|---|---|---|
| **IndicConformer** (AI4Bharat) | 600M | 22 | **22.0%** | **19.6%** | **5.1%** |
| SraVaani 1.0 (ARTPARK–IISc) | 430M | 19 | 22.9% | 21.5% | 6.0% |
| Shrutam-2 (BharatGen) | — | 12 | 27.7% | — | — |
| Voxtral Mini (Mistral) | 3B | Hindi only | 33.7% | — | — |
| Meta MMS | — | 15 | 65.3% | — | — |
| **Whisper large-v3-turbo** | 809M | 14 | **138%** ⚠️ | — | — |

Two results in that table matter more than all the rest.

**Whisper scored over 100%.** A word error rate above 100% sounds impossible. It
means the model produced *more* wrong words than there were words to get right.
Here is why it happens. Whisper writes Indian-language speech in **Latin
letters** instead of the script you asked for. In Assamese it did this to more
than half the sentences. The model heard correctly. It then wrote in the wrong
alphabet, and the score fell apart. This is the main trap in Step 20, and §7 is
about catching it.

**A 600M model beats a 3B model, and beats every text-writing model in the
list.** For this job, a model that *cannot* invent is worth more than a model
that is clever.

A few more results from the same study. Each one can save you a wasted
weekend:

- **SeamlessM4T v2** and **Krutrim Dhwani-1** could not be scored at all. They
  **translated** the audio into English instead of writing down the Hindi.
  Forty-six per cent of the Hindi sentences came back in English.
- **Sarvam Shuka-1** is an audio **question-answering** model, not a
  transcriber. Different job.
- **Meta Omnilingual ASR** (300M) sometimes writes Hindi audio in Perso-Arabic
  script.
- Paid online services did win on some single languages. They are also the one
  choice this project cannot make. You may not send a corpus to another company
  when you do not hold the right to pass that corpus on. And you cannot check a
  model that you are unable to run yourself.

So, in practice:

| You have | Use | Why |
|---|---|---|
| Sanskrit, Tamil, Telugu, Kannada, Malayalam recitation | **IndicConformer 600M**, CTC or RNN-T decoding | best measured, stays in script, cannot loop |
| Modern Hindi/Urdu lecture, mixed with English | **faster-whisper** `large-v3` | handles code-switching and noise, punctuates |
| You already have the printed text | **neither** — go to §8 and align | the text is not a guess, so stop guessing it |

Some practical notes. IndicConformer is released under the MIT licence. Read
the model card yourself before you publish anything. Its page on Hugging Face
is *gated*, which means you must accept the terms once with
`huggingface-cli login`. That is not an API key, and it costs nothing.
`faster-whisper` installs with one `pip install` and runs on a CPU, slowly. On a
DGX Spark, run everything in **bf16** and never fp16 (see
[the hardware appendix](appendix/hardware.md)).

:::{note} Read the benchmark, then ignore it
The IndicVoices audio was recorded on decent microphones, from people reading
aloud or answering prompts. Your corpus is not like that. It is a temple hall
with an echo, a 1960s gramophone record, and a phone in somebody's shirt
pocket. Published numbers tell you where to *start*. §7 tells you what you
really got.
:::

### 4. Get the audio into one shape

Every model in this chapter wants the audio in the same shape: **16,000 samples
per second, one channel, 16-bit**. Convert each file once, as it arrives, and
then never think about the question again:

```bash
ffmpeg -i recitation.m4a -ac 1 -ar 16000 -sample_fmt s16 audio/recitation.wav
```

`transcribe.py` reads WAV files using Python's standard library, and refuses
every other format. That looks unhelpful, and it is on purpose. As soon as a
pipeline accepts mp3, m4a and opus directly, it begins changing sample rates
quietly, without telling you. A quiet fault of that kind is exactly what ruins
a corpus, and you often do not notice it for six months.

So keep three things: the original file untouched, the 16 kHz copy for the
models, and the **hash** of both. A hash is a short code worked out from the
contents of a file. Change one byte of the file and the code changes too, so it
is a reliable way to tell whether two files are identical.

### 5. Split long recordings at the pauses

You cannot give a two-hour recitation to a speech model in one piece. Whisper
works in fixed **30-second windows**. Conformer models were trained on sentences
of a few seconds, and they begin to wander well before a minute has passed. Long
input is also where the repetition loops of §7 come from.

Recitation makes this unusually easy. **It pauses.** There is a pause at the end
of every line, because the metre demands one. You do not need a clever model to
find those pauses. You only need loudness:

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

This is a **voice activity detector**, or VAD. It is built from one idea:
speech is louder than silence. Three details in those six lines are what make it
work on real recordings:

- The threshold is **worked out for each file separately**, from the quietest
  tenth of the frames. Half of your corpus is a marble hall and half is a phone
  recording. One fixed threshold would fail on one of the two.
- Short gaps are **filled back in**, so a breath between two words is not
  mistaken for the end of a line.
- Any piece still longer than `max_chunk_s` (25 seconds, just inside Whisper's
  window) is **cut by force**. Chants of sixteen minutes without a pause do
  exist, and the model must never see one whole.

The smoke run makes an artificial three-line recitation, then checks that the
splitter finds exactly three lines:

```text
made synthetic_recitation.wav: 8.3s, 3 'lines'
splitter found 3 segments (expected 3)
    0.36 -   2.64  [mock sa 2.3s level=2985]
    2.97 -   5.25  [mock sa 2.3s level=2985]
    5.55 -   7.83  [mock sa 2.3s level=2985]
SMOKE PASS
```

For audio recorded beside a busy road, replace this with a neural VAD such as
Silero. It takes the same inputs and returns the same thing, so the change is a
small one.

### 6. Transcribe, and write the provenance beside the text

```bash
python3 transcribe.py --audio ./audio --backend indicconformer --lang sa
python3 transcribe.py --audio ./audio --backend faster-whisper --lang hi
```

A **backend** is the piece of code that talks to one particular model. Every
backend takes `(samples, rate, language)` and returns text. That is all it has
to do. This is why next year's model will be ten lines of new code in that one
file, and nothing else in the pipeline will have to change.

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

Every field in that block is there because leaving it out will cost you later:

- **`sha256`** is the hash of the audio. It stays the same when the file is
  renamed or downloaded again. File names mislead you. Hashes do not.
- **`asr_model`** means that when a better model arrives, you know exactly which
  transcripts to do again.
- **`machine_generated` and `human_checked`** are the two most important
  yes-or-no fields in the corpus. A machine transcript is a *draft*. On the day
  you can no longer tell a draft from a checked line, the corpus stops being
  auditable.
- **`rights_id`** points back to the ledger in §1. No row in the ledger means no
  place in the corpus.

This follows the same rule as [Step 7](07-clean-data.md), and the same rule as
the Season 2 seed format: the file a human being can read and check is the one
that matters.

### 7. Audit it before you believe it

Here is the most useful thing in this chapter.

A word error rate is a single number. For Indian languages that number very
often means nothing at all. `audit_asr.py` reports WER and CER, **and also a
verdict on whether you should believe them**. Here is its smoke run: four cases
made by hand, one for each way the number misleads you:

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

**`script-drift`** is the Whisper fault from §3, reproduced in four lines of
data. The model wrote `agnim ile purohitam yajnasya devam rtvijam`. That is
*correct*. It still scored 150% WER, because the reference text is in
Devanagari. The check is simple. Count which script the letters belong to, then
compare that with the script the language uses. If fewer than half the letters
are in the expected script, the tool does not report the error rates as bad. It
reports them as **meaningless**.

**`repetition`** is the fault of the text-writing family. When the same short
group of words appears four or more times in a row, that is a loop, not speech.
The best way to prevent it is the setting `condition_on_previous_text=False`,
which `transcribe.py` already uses. The second best way is the 25-second pieces
of §5.

**`numerals`** is not an error at all. The reference says *do sau teen* and the
model wrote `203`. Both are right. You have simply not yet chosen which form to
store, and made the two agree. That work is called **normalisation**. If you
average this case into a WER, you hide a model that is working well.

**Now look at the first row again.** `good` scores 50% WER and 5.6% CER, and to
a human eye that transcript is right. There is only one difference. The
reference writes `देवमृत्विजम्` as one word, and the model wrote it as two,
`देवम् ऋत्विजम्`. This is **sandhi**, the Sanskrit rule that joins words
together where they meet. Scoring by words counts that one split as three
separate mistakes. Scoring by characters hardly notices it.

So for Sanskrit, and for every Indian language in this book: **report CER, and
treat WER as a rough guide only.** [Step 10](10-evaluation.md) reached the same
conclusion for text with chrF, for the same reason.

The method is boring, and you should not skip it. Write out **twenty lines** of
your own audio by hand. Run the audit. Only then choose your model. Twenty lines
takes an afternoon. Choosing the wrong model wastes a season.

### 8. Where you already have the text, align instead of recognising

This is the step that makes the whole chapter worth doing.

For a podcast you need speech recognition, because nobody knows what was said.
For the Rigveda, the Gita or the Ramcharitmanas, **you already have the words**.
They are in print, in several recensions. What you do not have is the link
between those words and the sound.

**Forced alignment** makes that link. Give it the audio, and the text you
believe is correct. It returns a start time and an end time for every token.

The method is the Viterbi search you have already met, but with the answer
fixed in advance. A CTC model gives you a grid of scores: for every frame, how
likely each letter is. Ordinary recognition searches that grid for the best text
of any kind. Forced alignment searches the same grid for the best path that
spells **your** text, and nothing else.

It is about forty lines of code. `align.py` writes it out in full, from nothing,
so that you can read it instead of trusting it:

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

Stop for a moment at the line `labels[s] != labels[s - 2]`. CTC allows a blank
between every pair of letters. The algorithm may skip over that blank, but only
when the two letters are different. If it could skip between two identical
letters, `aa` would collapse into `a`, and preventing exactly that is the whole
reason blanks exist. (If this feels familiar, it should. It is the same kind of
built-in rule as the causal mask in [Step 1](01-build-transformer.md).)

The smoke run hides a known alignment inside a score grid, then checks that the
algorithm finds it again:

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

One honest difficulty. The MMS aligner uses one small Latin alphabet for every
language it supports. So Devanagari has to be written in Latin letters before it
can be aligned. `align.py` includes a simple converter for this, based on how
the letters sound. Nobody ever reads its output, and it is never stored. It only
has to be consistent with itself. (If you can get the list of characters out of
an Indic CTC model, such as IndicConformer's CTC head, you can align in
Devanagari directly and skip this conversion. That is the better path when it is
open to you.)

**Why this is the centre of the chapter.** Alignment gives you four things at
once:

1. **Training data, for free.** Audio and text joined by timestamps are exactly
   what you need to fine-tune a speech model on Sanskrit. One three-hour
   recitation with a printed text becomes thousands of labelled clips, and you
   labelled none of them by hand.
2. **Pronunciation and metre, as numbers.** The timings give you the length of
   every syllable directly. Long and short syllables are the whole basis of
   Sanskrit metre. So you can now **check a recitation against the metre it
   claims to follow**. The rules from
   [Step 15](15-panini-neurosymbolic.md) become measurable at last.
3. **Where the spoken tradition differs from the printed one.** When the reciter
   says something the printed edition does not contain, alignment fails at that
   exact place, and its score drops. **Those failures are not noise. They are
   the finding.** A reciter who always adds a line that your critical edition
   leaves out has told you something about how the text was passed down.
   Alignment points at the very second it happens.
4. **A citation.** Every clip you keep can name its verse, its edition, its
   recording and its second.

Point 3 is why `align.py` reports a score for each frame and a `trustworthy`
flag, instead of quietly returning timings. A low score is a question to answer,
not a fault to hide.

### 9. Fine-tune only after §8, and only with what §8 gave you

You now have labelled Sanskrit audio. The rest is
[Step 11](11-adapt-base-model.md) and [Step 12](12-instruction-tuning.md), with
input of a different shape. Use LoRA on a Whisper encoder-decoder, or fine-tune
the IndicConformer CTC head. Both work on aligned clips of 2 to 20 seconds.

Three rules carried over from Season 2, which apply here unchanged:

- **Measure before and after, on the same audio that you kept aside for
  testing.** A fine-tune you did not measure is only a story.
- **Keep machine-made rows out of the evaluation set.** Aligned clips are made
  by machine. They are excellent training data, but they are not ground truth.
  Your evaluation set is the twenty lines you wrote out by hand, plus the
  hundred you will write out next.
- **Expect a narrow win.** A model fine-tuned on Vedic recitation gets better at
  Vedic recitation and worse at a telephone call. That is the exchange you
  agreed to.

### 10. Keep the layers separate — this is the decision that cannot be undone

A recitation of Rigveda 1.1, a 19th-century commentary read aloud, and a 2019
discourse about that commentary are **three different things**. Store them in
three labelled layers, with provenance on each, and never merge them.

If they are mixed, you lose the ability to tell *what the text says* from *what
people have said it means*. That difference is the entire point of Seasons 3
and 4. This is a one-way door. Mixing them takes one second. Separating them
again afterwards is not possible.

For every recording, write down at least these: the layer, the language, the
recension or edition being recited, the reciter and their tradition, the place,
the date, the equipment, the rights id, and whether the transcript was made by
machine or checked by a human.

### 11. Where this goes next: audio as tokens

One idea to carry forward, because it leads straight back to Step 1 of this
book.

A **neural audio codec** (EnCodec, DAC, Mimi, and the models that follow them)
turns audio into a short sequence of **discrete tokens**, and turns those
tokens back into audio again. Very little is lost that the ear can hear. Once
sound is a sequence of tokens, **everything you learned in Steps 1 to 19
applies to it directly**: the same transformer, the same training loop, the
same methods. This is how text-to-speech, voice cloning and speech-in
speech-out models are built today. It is also why speech is less special than
it first looks.

In this part of the book we leave the idea aside, because we are gathering and
not generating. But it is the reason this step belongs in the same book as
Step 1. Once the corpus exists, the obvious thing to build next is **a system
that recites with correct metre**, and a pronunciation teacher that can tell a
student exactly which syllable was short when it should have been long.

---

## Where people usually get stuck

**They run Whisper on Sanskrit, get Latin letters back, and decide that the
technology does not work for their language.** It does work. The model heard the
Sanskrit correctly and then wrote it in the wrong alphabet. The WER came back
above 100%, and the project stopped because of a measurement error.
`audit_asr.py --smoke` reproduces this failure in two seconds, so that you will
recognise it the moment you see it.

Four more, in the order you will meet them:

- **Giving the model a two-hour file in one piece**, and then blaming the model
  for the repeated phrases. Split the audio at the pauses first (§5).
- **Quoting WER on a Sanskrit corpus.** Because of sandhi, scoring by words
  punishes a transcript that is correct. Report CER instead (§7).
- **Gathering first and asking about rights afterwards.** What this costs you is
  not a fine. It is that you cannot publish the result at all (§1).
- **Losing track of which lines are machine drafts and which a human has
  checked.** Set `human_checked` honestly, by hand, and never in code.

---

## You are ready to move on when

You can do all three of these with **one hour of recitation that you have a
recorded right to use**:

- produce a transcript with a timestamp for every verse;
- state a **measured CER** for it;
- measure that CER against twenty lines you transcribed by hand yourself.

And when, for any verse in that hour, you can answer four questions. Which
file? Which second? Which edition? And has a human being checked it?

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
