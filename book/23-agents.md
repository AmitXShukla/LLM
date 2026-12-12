---
title: "Step 23 — The acquisition pipeline"
short_title: "23. Acquisition"
---

# Step 23 — The acquisition pipeline

**Goal:** turn "I found a PDF and saved it" into a pipeline that knows what
exists, fetches only what you are allowed to fetch, survives being interrupted
for a week, and records where every single file came from.

:::{note} Two ways to read this chapter
**Part 1 — The idea.** What we are making, and why. No code, no mathematics.
This chapter looks like the most technical of the seven, and its central idea
is the simplest and the most important. Part 1 is complete on its own.

**Part 2 — The build.** The same work in detail, with code to run.

[Step 20's Part 1](20-speech.md) explains the ideas that run through the whole
of Part 6. This Part 1 is about how material gets into the collection at all.
:::

---

## Why this step matters

### Part 1 — The idea

#### The question the other chapters cannot answer

The three chapters before this one each turn one kind of raw material into
text. Recitation audio in Step 20. Manuscript pages in Step 21. Ritual
performance in Step 22.

All three work. None of them answers the question that decides whether any of
it is usable:

**Where did this come from, and am I allowed to have it?**

#### Why you cannot answer it later

Here is the fact that shapes this entire chapter, and it is worth being blunt
about.

You cannot work out a file's history afterwards. You can only guess at it.

Imagine it is March. In front of you are five files of the Bhagavadgita,
gathered over several months. One came from a scholar's critical edition. One
came from a devotional website that quietly corrected the spelling to match
modern usage. The others, you no longer remember.

Which is which? You cannot tell. The texts are nearly identical. Nothing in the
files says. And the difference matters enormously, because one of them is
evidence and another is somebody's tidy-up.

There is exactly one moment when you reliably know where a file came from: **the
moment you fetch it.** If you do not write it down then, that knowledge is gone
for good.

So the pipeline in this chapter is not housekeeping that you add later for
neatness. It is the thing that makes the difference between **a corpus and a
folder**.

#### Asking afterwards is not asking

The same argument applies to permission, and more sharply.

The natural way to work is: download it now, sort out the rights later. Every
project does this. It does not work, for a reason that has nothing to do with
law.

Once a file is on your disk, you have already done the thing you were supposed
to ask about. Deleting it later does not undo that. And you can no longer
honestly say you did not know, because now you do.

So in this pipeline, the check comes **before** the fetch, and there is no route
around it. A source whose permission has not been confirmed is not downloaded
and then thrown away. It is never downloaded at all.

That is one line in a diagram and it is the only design decision in this
chapter that really matters.

#### Why "agent" here does not mean a chatbot

The word *agent* has come to mean a chat model that works its way through a
task by improvising, deciding as it goes what to do next.

For this job that shape is not just unnecessary. It is **wrong**.

Think about what this work involves. It runs for weeks. It touches other
people's servers, which belong to libraries and universities that owe you
nothing. And its whole value rests on every decision being written down, so
that a stranger can check it.

What you want for that is boring:

- Something that moves through a **fixed set of steps**, not a conversation.
- Tools with **fixed shapes**, where the shape itself prevents mistakes.
- A **diary** that is written before the next step begins, not after.
- And one step that is a **hard refusal**, which nothing can talk its way past.

If that sounds less impressive than a clever agent that decides for itself what
to download, good. The clever version is the one that downloads something it
should not have, and afterwards cannot tell you why it did.

There is a sharper reason too. Catalogue records are written by other people.
The description field of a library record is free text that you did not write
and have not read. Anything that can be persuaded to fetch something will
eventually be persuaded by text it found on the internet. A system that cannot
be persuaded has no such weakness.

#### Why it must survive being switched off

A harvest of fifty thousand files takes weeks. In weeks, everything happens:
power cuts, a full disk, a laptop that needs restarting, a library that goes
offline for a day.

If an interruption means starting over, the harvest never finishes. And a
harvest that never finishes gets abandoned, and then the folder of
badly-named PDFs comes back.

So the pipeline writes down each thing it has done, one line at a time, the
moment it does it. If it is killed and started again, it reads its own diary,
sees what is already finished, and skips it. Run it twice on the same list and
the second run does **nothing at all**, and asks the servers for nothing.

That one property is what lets you be relaxed: start it, stop it whenever you
like, point it at fifty thousand sources without anxiety.

#### A success message is not success

This is the failure that quietly ruins more collections than any other, and it
is worth knowing about even if you never write a pipeline.

When a program asks a web server for a file, the server replies with a code
saying whether it worked. The code for "here you are" is **200**.

The trouble is that servers return 200 while handing you something else
entirely. A login page. A notice saying you have made too many requests. A page
that says "temporarily unavailable". A captcha.

Every one of those arrives marked as a success, and every one is perfectly
valid text. So it lands in the collection and nothing looks wrong. Later,
somebody trains a model partly on login pages, and nobody ever finds out.

So the pipeline checks what actually arrived, instead of trusting the code: is
this long enough to be a text at all, does it look like a web page, and does it
match the fingerprint the source promised?

#### The deduplicating trap, which is the most dangerous idea in this chapter

Classical texts are republished endlessly. One file becomes a university
mirror, then a devotional site, then a PDF, then somebody's code repository,
then an archive snapshot. Collect all five and you have quietly counted that
passage five times, which distorts everything built on it.

So the obvious move is to find near-identical texts and keep one. Every data
project does this. Here, done carelessly, **it destroys the entire purpose of
the project.**

Here is why. Two recensions of the same passage — two genuinely different
branches of how the text came down to us — are often 85% to 95% identical.

That remaining 5% to 15% **is the thing we are studying.** It is how a claim
changed as it was passed from hand to hand across centuries. It is the Hanuman
question from Step 20's Part 1, in data form.

A program that merges those two texts has not cleaned your collection. It has
destroyed your evidence, silently. You get no error message. You get a slightly
smaller collection and a research question you can no longer ask.

The protection is simple and it depends entirely on earlier work. The tool
refuses to merge two texts whose recorded recension, witness, layer or language
differ — **however similar they are**. It reports them as a pair to keep, and
sends them on to Step 24, where differences between versions are properly
studied.

In the worked example, one such pair is 94.5% identical: a verse and a
commentary quoting that verse. That is a *higher* similarity than most of the
genuine duplicates in the same run. No measure of similarity could ever have
told them apart.

Only the labels could. Which is the argument for the whole design of this
corpus: deduplicate before you label, and the guard has nothing to protect you
with.

#### Which copy to keep, when you do have duplicates

When several copies really are the same text, the natural instinct is to keep
the longest, or the first one you found.

Both are wrong. Keep the one whose history you can defend: the copy with a
stated licence, a working address it came from, a declared recension, a date.

When two copies are identical in every character, the thing that decides between
them is not the text. It is the paperwork.

#### Being slow on purpose

One last habit, and it is a matter of manners rather than engineering.

The pipeline waits a second between requests to the same library. At that pace,
fifty thousand files takes about fourteen hours. That is the right speed.

A harvester that hits a university library as fast as it can will get the whole
institution blocked, including every other researcher there. And you will have
deserved it.

Three more courtesies that cost nothing: say who you are and what the project
is when you ask; record where you stopped, so you can continue honestly; and
fetch fifty things first and look at them before fetching more. The first fifty
always teach you something that changes the next fifty.

#### Words you will meet

| Word | What it means here |
|---|---|
| **Pipeline** | A fixed series of steps that each piece of material passes through. |
| **Metadata** | Facts *about* an object: its title, its library, its date, its rights. Not the object itself. |
| **Catalogue record** | One library's entry describing one object. |
| **IIIF** | A shared standard libraries use to publish facts and images about their holdings. |
| **Harvest** | To collect records or files in bulk, politely and in order. |
| **Checksum** | A fingerprint of a file, used to prove it arrived unchanged. |
| **Quarantine** | Set aside, not deleted, because something is wrong and a person must look. |
| **Deduplicate** | To find copies of the same thing and keep one. |
| **Witness** | One surviving copy of a text, as evidence of how it was transmitted. |
| **Idempotent** | Running it twice has the same result as running it once. |

#### If you stop reading here

The whole of this chapter is four sentences.

Ask permission before you fetch, not after, because afterwards is not asking.
Write down where each thing came from at the moment you get it, because later
you will only be guessing. Never trust a success message; look at what actually
arrived. And never merge two versions of a text that your records say are
different versions, however alike they look, because that difference is the
entire thing you are trying to study.

---

## What you do

### Part 2 — The build

From here the chapter is technical. It assumes you can use a terminal and read
a little Python.

A note on what this chapter is not. The usual agents material — function
calling, and the think-act-observe loop, shown with a model that helps a student
read a difficult verse — is still here, at §10. It sits at the end because it is
about *using* a corpus rather than building one, and it belongs beside
[Step 15](15-panini-neurosymbolic.md). Everything before §10 is the other kind
of agent, the one almost nobody writes about.

If a section stops making sense, the idea behind it is in Part 1:

| Part 2 section | The Part 1 idea it carries out |
|---|---|
| §1 Harvest metadata | *Why you cannot answer it later* — facts first, files second |
| §2 The gate | *Asking afterwards is not asking* |
| §3 Typed tools | *Why "agent" here does not mean a chatbot* |
| §4 The journal | *Why it must survive being switched off* |
| §5 HTTP 200 | *A success message is not success* |
| §6 Deduplicate | *The deduplicating trap* — never merge two recensions |
| §7 Which copy | *Which copy to keep* — the tie-break is the paperwork |
| §8 Be slow | *Being slow on purpose* |

:::{tip} 🧑‍💻 The code for this step
[`code/step-23-acquire/`](https://github.com/AmitXShukla/LLM/tree/main/code/step-23-acquire)
— three tools. Every `--smoke` run uses **only the Python standard library**:
no requests, no numpy, no network, no GPU. **Every output shown in this chapter
is the real output of these runs**, not an illustration.

```bash
cd code/step-23-acquire
python3 harvest.py  --smoke
python3 dedupe.py   --smoke
python3 pipeline.py --smoke
```
:::

### 1. Harvest metadata before you touch content

Every acquisition project starts in the wrong place. Somebody finds a PDF and
saves it. Six months later there are 9,000 files. Nobody knows which library
they came from. Three of them are the same text under different names. And you
cannot ask anyone for permission, because you cannot even name what you have.

Catalogue metadata is small, quick to fetch, and usually openly licensed. It
tells you the two things that decide everything afterwards: **what this object
is**, and **what the holder says you may do with it**. Two standards carry
almost all of it, and both are plain text sent over HTTP.

**IIIF**, the International Image Interoperability Framework. A *manifest* is
one JSON document describing one object: its title, its pages (which IIIF calls
"canvases"), the addresses of its images, structured metadata, and a `rights`
statement. Libraries publish manifests exactly so that other people can build
on their collections. You met IIIF in [Step 21](21-vision.md) as a way to get
images. Here it is a way to get *facts* about those images.

**OAI-PMH**, the Open Archives Initiative Protocol for Metadata Harvesting.
This is an address that hands you catalogue records in XML, a page at a time,
with a token you use to ask for the next page. Nearly every institutional
repository supports it.

You will meet IIIF version 2 and version 3 in the same week. They use different
names for the same things: `@id` against `id`, `license` against `rights`,
`attribution` against `requiredStatement`. Support both from the start, rather
than discovering the problem halfway through a harvest.

`harvest.py` reads all of this and normalises it into one row per source:

```
id                       pages from   rights
------------------------------------------------------------------------------------
manifest.json                3 iiif   https://creativecommons.org/publicdomain/mar
                                      -> suggest rights_basis: faithful-reproduction-pd
manifest                     2 iiif   https://rightsstatements.org/vocab/CNE/1.0/
                                      ! rights statement is 'Copyright Not Evaluated': the holder has not decided, so neither can you
                                      -> suggest rights_basis: cite-and-link-only
oai:repo.example.org:sa-     0 oai    https://creativecommons.org/publicdomain/zer
                                      -> suggest rights_basis: faithful-reproduction-pd
oai:repo.example.org:sa-     0 oai    (none stated)
                                      ! no rights statement in the catalogue record
                                      -> suggest rights_basis: cite-and-link-only
------------------------------------------------------------------------------------
4 record(s) harvested, 2 with a usable rights statement, 2 needing a human
```

Two of those four rows need a person, and those two are the interesting ones.

**"Copyright Not Evaluated"** is a real rights statement, it is very common, and
it is easy to mistake for permission. It means the institution holding the item
has not yet decided. If they have not decided, you cannot decide for them.

**No rights statement at all** is commoner still. A record with no rights field
is not a record you may use. It is a question you have not asked yet.

:::{important} A suggestion is not a clearance
`harvest.py` prints a suggested `rights_basis`, and then writes `unknown` into
the row anyway. That is on purpose. The ledger's `cleared_by` field wants a
person's name in it, and no tool in this book will put a name there for you.
:::

### 2. The gate: rights before fetch, with no way around it

This is the only architectural decision in the chapter that really matters.

In `pipeline.py` the states are:

```
DISCOVERED -> RIGHTS_CHECKED -> FETCHED -> VERIFIED -> RECORDED
                   |                |
                   v                v
               REFUSED          QUARANTINED
```

`RIGHTS_CHECKED` is the *only* way to reach `FETCHED`. A source whose ledger
row has not been cleared is never fetched. Not fetched and then thrown away.
Never fetched. The smoke run tests this directly instead of trusting it:

```
"refused source was NEVER fetched": refused_urls == []
```

Checking permission after downloading is not checking permission. Once a file
is on your disk, you can no longer say you did not know, and deleting it later
does not give that back to you.

The gate catches a less obvious case as well. A row can name a perfectly good
basis, `cc0` for example, and still fail, because nobody signed it off:

```
basis 'cc0' is plausible but no one signed it off (cleared_by is empty)
```

A clearance that nobody signed is only a guess in smart clothes.

### 3. Typed tools, not improvisation

This is where function calling genuinely earns its place. Each tool in
`pipeline.py` takes a source and returns `(ok, payload, note)`. There is no free
text anywhere, and no model deciding what a result means:

```python
def tool_check_rights(source, ledger): ...   # -> (ok, ledger_row, why)
def tool_fetch(source, fetcher):      ...   # -> (ok, body, why)
def tool_verify(source, body):        ...   # -> (ok, sha256, why)
def tool_record(source, body, ...):   ...   # -> (ok, stem, what_was_written)
```

The loop that calls these tools is forty lines long and contains no cleverness
whatsoever. That is the design: **the intelligence lives in the checks, not in
the controller.**

If you do want a model somewhere in this loop, the honest places are narrow, and
each one has a fixed check standing behind it. Guessing which of six catalogue
fields holds the shelfmark, for instance, or proposing a layer label for a human
to confirm.

A model that decides *whether to fetch* is a model that can be talked into
fetching. This is not a theoretical worry. Catalogue text was written by other
people, and `description` fields are free text that you did not write and have
not read.

### 4. The journal, written before the next step runs

A harvest that takes a week, and cannot survive a restart, will never finish.
So every move from one state to the next adds a single line to a journal that is
only ever added to. That line is written to disk *immediately*: before the next
step runs, not after it:

```python
with open(self.path, "a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    f.flush()                      # before the next step, not after
```

Where a source has got to is then worked out by *replaying* the journal: the
last state recorded for that source is the one that counts.

This gives you something valuable for nothing. Running the pipeline twice has
exactly the same effect as running it once, a property called being
**idempotent**. The second smoke run shows it. Run the pipeline again on the
same list and it does nothing:

```
=== run 2: same inputs, nothing should happen ===
  skip      lib-a/bhg-1  (already RECORDED)
  skip      lib-b/mystery  (already REFUSED)
  skip      lib-c/loginwall  (already QUARANTINED)
  skip      lib-d/flaky  (already RECORDED)
  skip      lib-e/tampered  (already QUARANTINED)
  skip      lib-f/already  (already RECORDED)

----------------------------------------------------------------------
6 source(s):  0 recorded, 0 refused, 0 quarantined, 6 already done
0 network request(s) made
```

**Zero network requests.** Not "fetched it again and found it unchanged".
Not fetched at all. That one property is what lets you run the pipeline from
cron, stop it whenever you like, and point it at 50,000 sources without
anxiety.

The journal is also the record of what truly happened. The files on disk are
only its result. If the two ever disagree, believe the journal and check the
files again.

### 5. HTTP 200 is not success

This is the failure that quietly ruins more corpora than any other.

Servers hand you login pages, notices that you have made too many requests,
captchas and "temporarily unavailable" messages, all with a cheerful **200** and
an HTML body. These end up in training data constantly, and they are hard to
find later, because each one is perfectly valid text.

So `tool_verify` checks three things that have nothing to do with the status
code. Is this long enough to be a text at all? Does it look like a web page? And
if the source declared a checksum or a script, does what arrived match it?
Here is run 1:

```
=== run 1 ===
  RECORDED  lib-a/bhg-1  lib-a_bhg-1.txt + lib-a_bhg-1.json
  REFUSED   lib-b/mystery  no ledger row at all
            not fetched. Nothing was downloaded.
  QUARANTINE lib-c/loginwall  body looks like a web page, not a text (found '<html') - a 200 with a login wall is the commonest silent corruption
  retry 1/2 lib-d/flaky  fetch raised TimeoutError: read timed out
  RECORDED  lib-d/flaky  lib-d_flaky.txt + lib-d_flaky.json
  QUARANTINE lib-e/tampered  sha256 mismatch: expected 000000000000..., got 83ed01e3327b...
  skip      lib-f/already  (already RECORDED)

----------------------------------------------------------------------
6 source(s):  2 recorded, 1 refused, 2 quarantined, 1 already done
5 network request(s) made
3 source(s) need a person. That number is the output that matters:
an agent's score is how much of the work it finished, not how it narrated it.
```

Six sources, and five different real-world outcomes. One clean. One refused at
the gate. One login page hiding behind a 200. One timeout that worked when
tried again. One checksum that did not match.

Notice that the timeout was *tried again* and the login page was *not*. A
network that failed for a moment deserves a second attempt. A server telling
you to sign in does not.

Notice too what gets written when a fetch succeeds. The content and its
provenance, together, in the same step:

```json
{ "id": "lib-a/bhg-1",
  "sha256": "83ed01e3327b...",
  "retrieved": "2026-12-11",
  "layer": "primary-text",
  "recension": "critical-1945",
  "rights_basis": "public-domain",
  "cleared_by": "A. Shukla",
  "machine_generated": false,
  "human_checked": false }
```

Same block as [Step 20](20-speech.md) writes beside a transcript, and
`human_checked` starts `false` for the same reason: nobody has looked yet.

### 6. Deduplicate — and the one thing you must never merge

Classical texts are republished endlessly. One GRETIL file becomes a university
mirror, then a devotional website, then a PDF, then somebody's GitHub
repository, then an archive snapshot. Train on all five and you have quietly
counted that passage five times.

Comparing exact fingerprints will not catch them. One copy has Windows line
endings. One has lost its diacritics. One has gained a `Chapter 1` heading. One
writes `|` where another writes `।`. So you need to find texts that are nearly
the same, which takes three standard steps: **shingling**, **MinHash** and
**banding**. `dedupe.py` writes all three out in plain Python, so that you can
see what each one does.

Use character n-grams and not words. That choice is specific to these
languages. Because of **sandhi**, where Sanskrit words join together, the
boundary between two words is itself a guess, and one wrong guess throws the
whole signature off.

Now the part that matters, and it is a warning:

:::{danger} A naive deduplicator destroys exactly what you came for
Two recensions of the same passage are often 85% to 95% identical. **That
remaining 5% to 15% is the whole object of study.** It is how a claim changed as
it was passed down.

A deduplicator that merges them has not cleaned your corpus. It has destroyed
your evidence, silently, in a way that no later step can undo. You will get no
error message. You will get a slightly smaller corpus, and a research question
that you can no longer ask.
:::

`dedupe.py` therefore refuses to merge two documents whose declared `recension`,
`witness`, `layer` or `language` differ, whatever their similarity. It reports
them instead:

```
Variant groups - KEEP BOTH
------------------------------------------------------------------------------
  [0] gretil/bhagavadgita  vs  [5] kashmir-recension/bhg-1.1
      jaccard 0.853 - near-identical, but recension differs: 'critical-1945' vs 'kashmiri'
      -> not a duplicate. This is transmission evidence. Send it to Step 24.
  [0] gretil/bhagavadgita  vs  [6] shankara-bhashya/1.1-lemma
      jaccard 0.945 - near-identical, but layer differs: 'primary-text' vs 'commentary'
      -> not a duplicate. This is transmission evidence. Send it to Step 24.
------------------------------------------------------------------------------
8 document(s) in: 3 unique, 4 redundant copy/copies to drop, 3 variant pair(s) preserved
```

Look at the two numbers in that last line.

Four copies dropped. Those were five careless mirrors of one witness, and that
is genuine waste.

Three variant pairs kept. And the commentary pair sits at **0.945 similarity**,
which is higher than most of the real duplicates in the same run. No measure of
similarity could ever have separated those two. Only the labels could.

This is the argument for the whole design of the corpus. The guard works only
because `recension`, `witness` and `layer` were recorded at the moment of
acquisition. Deduplicate before labelling, and the guard has nothing to protect
you with.

There is a pleasant side effect. Because the guard makes merging two recensions
impossible at *any* threshold, the threshold for duplicates can be set
aggressively. It only has to tell copies apart from unrelated texts. Without the
guard you would have to set it timidly high, and you would still merge the wrong
things.

### 7. Which copy to keep

Not the longest one. Not the first one you happened to download. Keep the one
whose provenance you can defend:

```python
if doc.get("rights_statement_url"):  score += 3   # a stated licence
if doc["source"].startswith("http"): score += 2   # a resolvable origin
if doc.get("recension"):             score += 2   # a declared recension
if doc.get("edition") or doc.get("date"): score += 1
if doc.get("encoding_checked"):      score += 1
if doc.get("retrieved"):             score += 1
```

In the smoke run this chooses `gretil/bhagavadgita`, which scores 9, over four
mirrors scoring 4, 2, 2 and 2. One of those four is **identical to it, byte for
byte**. When two copies are the same text, what decides between them is not the
text. It is the paperwork.

### 8. Be slow on purpose

By default `pipeline.py` waits one second between requests to the same host. At
that rate 50,000 files takes about fourteen hours, and that is the right speed.
A harvester that hits a university library as fast as it can will get the whole
institution blocked, and you will have deserved it.

Three more habits that cost nothing:

- **A `User-Agent` that names the project**, and says nothing about you
  personally.
- **Follow the resumption token, and record where you stopped.** `harvest.py`
  stops at `--max-pages` and tells you so, instead of quietly handing you page 1
  of a catalogue holding 40,000 records.
- **Use `--limit` on every run.** Fetch fifty things, look at them, then fetch
  more. The first fifty always teach you something that changes the next
  fifty.

### 9. Score the agent on completion, not on prose

The scoreboard ends with the only number that matters:

```
3 source(s) need a person.
```

Not how smooth the run looked. Not whether the model explained itself nicely.
Only this: how much of the work finished, and how much now needs a person.

This is a genuinely different kind of evaluation from everything in
[Step 10](10-evaluation.md). There is no correct answer to compare against. There
is only a task that either finished or did not.

Watch three numbers across a harvest and you will know whether the pipeline is
healthy: **recorded**, **refused**, and **quarantined**. A rising quarantine
count means a server has changed its behaviour. A rising refusal count means
your harvesting has run ahead of your rights work, which is the right way to
fail, and the one to be pleased about.

### 10. The other agent: tools for reading, not gathering

This is the other kind of agent: the same design, pointed the other way. Here
it is an agent that helps a student through a difficult verse:

```
1. Split the sandhi              -> calls your Step 15 splitter
2. Look up each word             -> calls a dictionary
3. Identify grammatical forms    -> calls your parser
4. Check the metre               -> calls your metre checker
5. Propose a translation         -> the neural model's own work
6. Verify the translation is
   consistent with the parse     -> back to the tools
```

Steps 1 to 4, and step 6, are fixed and checkable. Only step 5 needs the neural
model at all. That division is the same one as in the acquisition loop:
intelligence in the checks, not in the controller. And the tools it calls are
the ones you built in [Step 15](15-panini-neurosymbolic.md).

Two warnings if you build this. First, plain GRPO from
[Step 13](13-preference-tuning.md) assumes one turn only, which breaks here.
Versions that handle many turns exist, and they are an active research area.
Second, constrained decoding, which forces the output to match a fixed shape, is
worth far more than a better prompt when you want valid tool calls.

---

## Where people usually get stuck

**Fetching first and asking afterwards.** The commonest mistake in the whole
book, and the only one that cannot be undone.

**Building the pipeline after the corpus.** Provenance worked out afterwards is
provenance you are guessing at. If you have already collected files this way,
the honest move is to fetch again what you can, and quarantine what you cannot.
Do not write down your best recollection.

**Deduplicating before labelling.** `dedupe.py` is safe only once `layer` and
`recension` have been set. Run it on unlabelled text and it will eat your
variants without a word.

**Trusting HTTP 200.** Login pages and rate-limit notices arrive as valid text.
Check what you actually received, not what the status code claimed.

**A pipeline that cannot carry on where it left off.** If a crash means starting
again from the beginning, the harvest never finishes. Then the pipeline gets
abandoned, and the folder of badly-named PDFs comes back.

**Letting a model decide whether to fetch.** Catalogue `description` fields are
free text, written by other people. Anything that can be talked into fetching
will be talked into fetching eventually.

**Treating the quarantine pile as a failure.** It is the pipeline working.
Every item in it is something you would otherwise have trained on without
noticing.

---

## You are ready to move on when

- Every file in your corpus has a provenance file beside it, naming its source,
  its checksum, the date it was fetched, its layer, and who cleared it.
- Stopping the pipeline in the middle and starting it again costs you nothing.
  And you have actually tried this, rather than assuming it.
- You can name a source you deliberately did **not** collect, and point to the
  ledger row that says so.
- `dedupe.py` has reported at least one variant pair that you kept, and you can
  explain why similarity alone would have merged the two.
- Your quarantine pile has something in it, and you have looked at the reason.
- The number you quote about your corpus is not "how many files". It is "how
  many files whose rights basis is cleared and signed".

---

:::{seealso} Related
- [Step 6](06-collect-data.md) — collecting text, which this industrialises
- [Step 7](07-clean-data.md) — cleaning, and the manifest idea this extends
- [Step 15](15-panini-neurosymbolic.md) — the tools the reading agent calls
- [Step 20](20-speech.md) — the shared rights ledger and provenance block
- [Step 21](21-vision.md) — IIIF, met there as a source of images
- [Step 24](24-apparatus.md) — where the variant pairs this keeps are collated
- [Glossary](appendix/glossary.md) — OAI-PMH, MinHash, shingling, Jaccard
  similarity, idempotent, provenance
:::
