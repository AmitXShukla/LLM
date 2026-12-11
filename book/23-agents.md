---
title: "Step 23 — The acquisition pipeline"
short_title: "23. Acquisition"
---

# Step 23 — The acquisition pipeline

**Goal:** turn "I found a PDF and saved it" into a pipeline that knows what
exists, fetches only what you are allowed to fetch, survives being interrupted
for a week, and records where every single file came from.

---

## Why this step matters

The three chapters before this one each convert one kind of raw material into
text: [recitation audio](20-speech.md), [manuscript pages](21-vision.md),
[ritual performance](22-video.md). Each produces good output. None of them
answers the question that decides whether any of it is usable: **where did this
come from, and may I have it?**

That question cannot be answered retrospectively. This is the hard part, and it
is worth being blunt about: a corpus whose provenance you reconstruct
afterwards is a corpus you are guessing about. You will not remember in March
which of five copies of the Bhagavadgita came from the critical edition and
which came from a devotional website that silently normalised the spelling. The
only moment you reliably know a file's origin is the moment you fetch it.

So the pipeline is not plumbing you add later for tidiness. It is the thing that
makes the difference between a corpus and a folder.

### Why this is the agents chapter

An earlier draft of this step was about function calling and the
think-act-observe loop in the abstract, with a worked example of a model that
helps a student read a difficult verse. That example is still good, and it still
lives at the end of this chapter — but it belongs next to
[Step 15](15-panini-neurosymbolic.md), because it is about *using* a corpus.

What belongs here is the other kind of agent, and it is the one almost nobody
writes about. "Agent" has drifted to mean a chat model that improvises its way
through a task. That shape is actively wrong for acquisition. This job runs for
weeks, touches other people's servers, and produces an artefact whose
defensibility rests on every decision being recorded. What you want is boring:

- a **state machine**, not a conversation
- **typed tool calls**, where the schema does real work
- a **journal** written before the next step runs
- and one transition that is a **hard refusal** no model output can override

If that sounds less exciting than an agent that reasons about what to download,
good. The exciting version is the one that downloads something it should not
have, and cannot tell you why.

---

## What you do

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
saves it. Six months later there are 9,000 files, no idea which library they
came from, three copies of the same text under different names, and no way to
ask anyone for permission because nothing can be named.

Catalogue metadata is small, fast, usually openly licensed, and it tells you the
two things that decide everything downstream: **what this object is**, and
**what the holder says you may do with it**. Two standards carry almost all of
it, and both are plain text over HTTP.

**IIIF** — the International Image Interoperability Framework. A *manifest* is
one JSON document describing one object: its label, its pages (called
"canvases"), image service URLs, structured metadata, and a `rights` statement.
Libraries publish manifests precisely so other people can build on their
collections. You met IIIF in [Step 21](21-vision.md) as a way to get images;
here it is a way to get *facts* about images.

**OAI-PMH** — Open Archives Initiative Protocol for Metadata Harvesting. An XML
endpoint that hands you catalogue records in pages, with a resumption token to
continue. Nearly every institutional repository speaks it.

You will meet IIIF version 2 and version 3 in the same week, and they use
different key names for the same things (`@id` vs `id`, `license` vs `rights`,
`attribution` vs `requiredStatement`). Handle both from the start rather than
discovering it halfway through a harvest.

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

Two of those four need a person, and they are the interesting two.

**"Copyright Not Evaluated"** is a real and very common rights statement, and it
is easy to misread as permissive. It means the holding institution has not
decided. If they have not decided, you cannot decide on their behalf.

**No rights statement at all** is commoner still. A record with no rights field
is not a record you may use; it is a question you have not asked yet.

:::{important} A suggestion is not a clearance
`harvest.py` prints a suggested `rights_basis` and then writes `unknown` into
the row anyway. That is deliberate. The ledger's `cleared_by` field wants a
person's name in it, and no tool in this book will put one there for you.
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

`RIGHTS_CHECKED` is the *only* route to `FETCHED`. A source whose ledger row is
not cleared is never fetched — not fetched and then discarded, never fetched.
The smoke run asserts this directly rather than trusting it:

```
"refused source was NEVER fetched": refused_urls == []
```

Checking permission after downloading is not checking permission. Once a file is
on your disk, "I didn't know" stops being available to you, and no later
deletion puts that back.

The gate also catches a subtler case. A row can name a perfectly good basis —
`cc0`, say — and still fail, because nobody signed it off:

```
basis 'cc0' is plausible but no one signed it off (cleared_by is empty)
```

An unsigned clearance is a guess with good manners.

### 3. Typed tools, not improvisation

Here is where function calling actually earns its keep. Each tool in
`pipeline.py` takes a source and returns `(ok, payload, note)`. No free text, no
model deciding what a result means:

```python
def tool_check_rights(source, ledger): ...   # -> (ok, ledger_row, why)
def tool_fetch(source, fetcher):      ...   # -> (ok, body, why)
def tool_verify(source, body):        ...   # -> (ok, sha256, why)
def tool_record(source, body, ...):   ...   # -> (ok, stem, what_was_written)
```

The loop that calls them is forty lines and contains no cleverness at all. That
is the design: **the intelligence lives in the checks, not in the controller.**

If you want a model in this loop, the honest places to put one are narrow and
each has a deterministic check behind it — guessing which of six catalogue
fields holds a shelfmark, or proposing a layer label for a human to confirm. A
model that decides *whether to fetch* is a model that can be talked into
fetching, and prompt injection from a hostile catalogue record is not a
hypothetical: catalogue text is third-party input, and `description` fields are
free text that you did not write.

### 4. The journal, written before the next step runs

A week-long harvest that cannot survive a reboot will not finish. So every
transition appends one line to an append-only journal and flushes it
*immediately* — before the next step runs, not after:

```python
with open(self.path, "a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    f.flush()                      # before the next step, not after
```

Current state is then a *replay*: the last recorded state for a source wins.
This gives you idempotence for free, which is what the second smoke run
demonstrates. Run the pipeline again on the same inputs and it does nothing:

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

**Zero network requests.** Not "fetched and found unchanged" — not fetched. That
property is what lets you run the pipeline from cron, kill it whenever you like,
and point it at 50,000 sources without fear.

The journal is also the source of truth about what happened. The files on disk
are its consequence. If the two ever disagree, believe the journal and
re-verify.

### 5. HTTP 200 is not success

This is the failure that quietly ruins more corpora than any other. Servers
return login walls, rate-limit notices, captchas and "temporarily unavailable"
pages with a cheerful **200** and a `text/html` body. Those land in training
data constantly, and they are hard to spot later because they are perfectly
valid text.

`tool_verify` therefore checks three things that have nothing to do with the
status code: is it long enough to be a text at all; does it smell like a web
page; and if a checksum or a script was declared, does it match. Run 1:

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

Six sources, five distinct real-world outcomes: one clean, one refused at the
gate, one login wall behind a 200, one transient timeout that succeeded on
retry, one checksum mismatch. Note that the timeout was *retried* and the login
wall was *not* — a transient network failure deserves another attempt, and a
server telling you to sign in does not.

And note what gets written on success. Content and provenance, together, in the
same step:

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
mirror, a devotional website, a PDF, somebody's GitHub repo, and an archive
snapshot. Train on all five and you have quietly weighted that passage five
times.

Exact hashing will not catch it: one copy has Windows line endings, one lost its
diacritics, one added a `Chapter 1` header, one uses `|` instead of `।`. So you
need near-duplicate detection, which is three standard steps — **shingling**,
**MinHash**, **banding** — written out in `dedupe.py` in plain Python so you can
see what each one does.

Character n-grams, not words, and that choice is specific to these languages:
**sandhi** means Sanskrit word boundaries are a guess, and a wrong guess puts
the whole signature off.

Now the part that matters, and it is a warning:

:::{danger} A naive deduplicator destroys exactly what you came for
Two recensions of the same passage are often 85–95% identical. **That remaining
5–15% is the entire object of study** — it is how a claim changed as it was
transmitted.

A deduplicator that merges them has not cleaned your corpus. It has destroyed
the evidence, silently, in a way no later step can recover. You will not get an
error. You will get a slightly smaller corpus and a research question you can
no longer answer.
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

Look at the two numbers in that last line. Four copies dropped — those were five
sloppy mirrors of one witness, which is real waste. Three variant pairs kept —
and the commentary pair is at **0.945 similarity**, higher than most of the
genuine duplicates. Similarity alone could never have told these apart. Only the
labels could.

Which is the argument for the whole corpus design: this guard only works because
`recension`, `witness` and `layer` were recorded at acquisition time. Dedupe
before labelling and the guard has nothing to protect you with.

There is a pleasant consequence. Because the guard makes merging recensions
impossible at *any* threshold, the duplicate threshold itself can be aggressive
— it only has to separate copies from unrelated texts. Without the guard you
would have to set it timidly high, and still merge the wrong things.

### 7. Which copy to keep

Not the longest. Not the first one you happened to download. The one whose
provenance you can defend:

```python
if doc.get("rights_statement_url"):  score += 3   # a stated licence
if doc["source"].startswith("http"): score += 2   # a resolvable origin
if doc.get("recension"):             score += 2   # a declared recension
if doc.get("edition") or doc.get("date"): score += 1
if doc.get("encoding_checked"):      score += 1
if doc.get("retrieved"):             score += 1
```

In the smoke run this picks `gretil/bhagavadgita` (provenance 9) over four
mirrors scoring 4, 2, 2 and 2 — including one that is **byte-identical** to it.
When two copies are the same text, the tie-break is not the text. It is the
paperwork.

### 8. Be slow on purpose

`pipeline.py` sleeps one second between requests to a host by default. At that
rate 50,000 files is about fourteen hours, which is the right speed. A harvester
that hammers a university library gets the whole institution blocked, and you
will deserve it.

Three more habits that cost nothing:

- **A `User-Agent` that names the project** and nothing about you personally.
- **Follow the resumption token, and record where you stopped.** `harvest.py`
  stops at `--max-pages` and says so, rather than silently handing you page 1
  of a 40,000-record catalogue.
- **`--limit` on every run.** Fetch fifty things, look at them, then fetch more.
  The first fifty always teach you something that changes the next fifty.

### 9. Score the agent on completion, not on prose

The scoreboard ends with the only number that matters:

```
3 source(s) need a person.
```

Not how fluent the run looked. Not whether the model explained itself nicely.
How much of the work finished, and how much needs a human. This is a genuinely
different kind of evaluation from everything in
[Step 10](10-evaluation.md) — there is no reference answer to compare against,
only a task that either completed or did not.

Track three numbers over a harvest and you will know whether the pipeline is
working: **recorded**, **refused**, **quarantined**. A rising quarantine count
means a server changed its behaviour. A rising refusal count means your
harvesting is running ahead of your rights work, which is the correct failure
and the one to be pleased about.

### 10. The other agent: tools for reading, not gathering

The example from the earlier draft of this chapter is worth keeping, because it
is the same architecture pointed the other way. An agent that helps a student
through a difficult verse:

```
1. Split the sandhi              -> calls your Step 15 splitter
2. Look up each word             -> calls a dictionary
3. Identify grammatical forms    -> calls your parser
4. Check the metre               -> calls your metre checker
5. Propose a translation         -> the neural model's own work
6. Verify the translation is
   consistent with the parse     -> back to the tools
```

Steps 1–4 and 6 are deterministic and checkable. Only step 5 needs the neural
model. That division is the same one as in the acquisition loop — intelligence
in the checks, not the controller — and the tools it calls are the ones you
built in [Step 15](15-panini-neurosymbolic.md).

Two warnings if you build it. Plain GRPO from
[Step 13](13-preference-tuning.md) assumes a single turn, which breaks here;
multi-turn extensions exist and are an active research area. And constrained
decoding, which forces output to match a schema, is worth far more than a
better prompt for getting valid tool calls.

---

## Where people usually get stuck

**Fetching first and asking later.** The commonest mistake in the whole book,
and the only one that cannot be undone.

**Building the pipeline after the corpus.** Provenance reconstructed
afterwards is provenance you are guessing at. If you have already collected
files this way, the honest move is to re-fetch what you can and quarantine what
you cannot — not to write down your best recollection.

**Deduplicating before labelling.** `dedupe.py` is only safe once `layer` and
`recension` are set. Run it on unlabelled text and it will eat your variants
without a word.

**Trusting HTTP 200.** Login walls and rate-limit pages arrive as valid text.
Check what you got, not what the status code claimed.

**A pipeline that cannot resume.** If a crash means starting over, the harvest
never finishes, so the pipeline gets abandoned and the folder-of-PDFs comes
back.

**Letting a model decide whether to fetch.** Catalogue `description` fields are
free text written by other people. Anything that can be talked into fetching
will eventually be talked into fetching.

**Treating the quarantine pile as failure.** It is the pipeline working.
Everything in it is something you would otherwise have silently trained on.

---

## You are ready to move on when

- Every file in your corpus has a provenance sidecar naming its source, its
  checksum, its retrieval date, its layer, and who cleared it.
- Killing the pipeline mid-run and restarting it costs you nothing, and you have
  actually tried this rather than assuming it.
- You can name a source you deliberately did **not** collect, and point at the
  ledger row that says so.
- `dedupe.py` has reported at least one variant pair that you kept — and you can
  explain why similarity alone would have merged it.
- Your quarantine pile has something in it, and you have looked at why.
- The number you quote about your corpus is not "how many files" but "how many
  files whose rights basis is cleared and signed".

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
