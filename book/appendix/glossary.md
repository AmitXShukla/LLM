---
title: Glossary
short_title: Glossary
---

# Glossary

Every technical term used in this book, in plain words.

---

**Activation function** — a small maths function applied between layers that
lets a network learn non-straight-line patterns. SwiGLU is the common one now.

**Adapter** — a small set of extra weights added to a frozen model. LoRA
produces adapters.

**Akshara** — one Devanagari letter as it is written, which is usually several
Unicode code points: a consonant, maybe a nukta, maybe a virama joining it to
another consonant, and a matra for the vowel. The right unit for counting OCR
errors, because it is the unit a reader reads.

**ASR (Automatic Speech Recognition)** — turning recorded speech into text.
Called speech-to-text in product descriptions and ASR in papers.

**Attention** — the mechanism by which each token looks at earlier tokens and
decides which ones matter for predicting the next one.

**Attestation** — the record that a word, name or practice appears in a
surviving source, and so roughly when. An attestation shows a thing existed *by*
a date; it says nothing about when it began.

**Base model** — a model trained only to predict the next token. It has not yet
been taught to follow instructions.

**bf16** — a 16-bit number format that keeps a wide range of magnitudes at the
cost of precision. The default for language model training.

**Binomial** — a plant or animal's two-part scientific name, like *Bacopa
monnieri*. It looks like a hard fact because it is in Latin, but which binomial
a Sanskrit plant name denotes is somebody's claim, with a date and a method.
Binomials also change as taxonomy is revised.

**BPE (Byte Pair Encoding)** — a tokenizer method that repeatedly joins the most
common pair of neighbouring pieces into one new token.

**Break-even volume** — the number of requests per month above which running your own model becomes cheaper than paying a hosted API.

**Calibration data** — a small sample of text used during quantization to decide
which weights matter most.

**Catastrophic forgetting** — when teaching a model something new makes it forget
things it used to know.

**Catastrophic rate** — the fraction of pages or utterances whose error rate is
above 50%, usually because a generative model looped. Reported alongside the
median, because a handful of runaway outputs decides the mean on their own.

**Causal mask** — a block that stops the model from seeing future tokens, so it
cannot cheat by copying the answer.

**CER (Character Error Rate)** — the share of characters a transcript gets
wrong, counted as insertions, deletions and substitutions. The right score for
Sanskrit and other Indian languages, because sandhi and compounding make
word-level counting punish correct transcripts.

**Chat template** — the special markup that marks where the user's turn ends and
the assistant's begins.

**Checkpoint** — a saved copy of the model's weights partway through training.

**Checksum** — a short code computed from a file's bytes, used to prove it
arrived unchanged. File names mislead; checksums do not.

**chrF** — a score from 0 to 100 for how close a model's answer is to the approved answer, counted in small pieces of characters. Works well for Indian languages, where word-based scores break on sandhi and spelling variants.

**Code-mixing** — switching between languages inside one message, as in Hinglish ("claim status kaise check karu?"). Normal in real customer messages.

**Collation** — comparing manuscripts of one text word by word to record where
they differ. The result is the critical apparatus.

**Conformer** — a speech encoder that combines attention with convolution, so
it sees both the whole utterance and the fine detail next to each frame. The
architecture behind most of the strongest open Indian-language ASR models.

**Conjunct** — two or more consonants written as one joined shape, as in
`क्ष`. One akshara, several code points.

**Contamination** — when test data has accidentally ended up in the training
data, making evaluation scores meaningless.

**Contamination (manuscripts)** — a manuscript copied from more than one
exemplar, so its readings come from several branches at once. Common, and it
breaks the family-tree model outright: a contaminated witness cannot be placed
on a single branch of a stemma.

**Context window** — how many tokens the model can look at in one go.

**Continued pretraining (CPT)** — carrying on the pretraining of an
already-trained model, usually on new data such as a new language.

**Corpus** — the collection of texts and recordings being gathered. The
library. In Seasons 3 and 4 it is kept in labelled layers, never as one pile.

**Critical apparatus** — the dense band of notes at the foot of a critical
edition's page, recording what each manuscript actually reads where it differs
from the editor's text. The reconstructed text above it is one scholar's
conclusion; the apparatus is the evidence.

**Cross-lingual retrieval** — finding a passage in one language or script from a question in another, e.g. a Tamil question finding an English policy paragraph.

**CTC (Connectionist Temporal Classification)** — a way to train a speech
model to label every short frame of audio with a letter, or with a special
*blank* meaning "nothing new here". Collapse repeats and blanks and you have the
text. A CTC model labels time instead of writing sentences, so it cannot loop or
invent a paragraph.

**Decode** — the slow part of generation: writing the answer one token at a time.

**Distillation** — training a small model to copy a larger one.

**DPO (Direct Preference Optimization)** — training on pairs of better and worse
answers, without needing a separate reward model.

**Embedding** — the vector of numbers that represents one token.

**Embedding model** — a model that turns a whole sentence or passage into one vector, so that texts with similar meaning get similar vectors. Used for search and RAG.

**Epigraphy** — the study of inscriptions: text carved on stone, copper plates,
coins and seals. Valuable here because an inscription is usually dated, located,
and not a copy of anything.

**Escalation tag** — a fixed marker such as `[ESCALATE]` that a support model adds when a human must take over. Making it a tag makes it measurable.

**Estampage** — an inked squeeze impression taken directly off an inscribed
surface. Still the standard record in Indian epigraphy, and a century-old
estampage often preserves text the weathered stone no longer shows.

**Ethnobotany** — the study of how a community actually uses plants, recorded in
place from living practice. Evidence a text cannot supply, and material with
consent and benefit-sharing obligations that copyright does not cover.

**Fertility** — how many tokens one average word becomes. Lower is better.

**Fine-tuning** — further training of an existing model on new data.

**FlashAttention** — a way of computing attention that never writes the full
attention matrix to memory. Same result, much less memory.

**Folio** — one leaf of a manuscript. Two pages, front and back.

**Forced alignment** — finding the start and end time of every word or letter in
audio when you *already know* the text. The same search a speech recognizer
does, with the answer pinned down. It turns a recitation plus a printed verse
into timestamped training data.

**Frontier API** — a large, general model from a big provider, used over the internet and paid per token.

**FSDP (Fully Sharded Data Parallel)** — splitting the model itself across
several GPUs so a large model fits.

**Gateway** — the program between customers and the model server that cleans input, adds the client's rules, checks the output, routes urgent cases to people and keeps masked logs.

**GGUF** — a file format for quantized models, used by llama.cpp for local
running.

**GQA (Grouped-Query Attention)** — several query heads share one set of keys and
values, which saves a lot of memory when serving.

**Gradient accumulation** — running several small batches and adding up their
gradients before updating, to imitate a large batch.

**Gradient checkpointing** — throwing away intermediate values during the forward
pass and recomputing them later, to save memory.

**GRPO (Group Relative Policy Optimization)** — generate several answers, score
them, and push the model toward the ones that scored above average.

**Head** — one independent attention operation. Models run several in parallel.

**Herbarium voucher** — a pressed, labelled specimen kept in a collection, tying
a name in use to a physical plant somebody can go and examine. The only hard
link between a Sanskrit plant name and a modern taxon, and the rarest kind of
evidence for it.

**HTR (Handwritten Text Recognition)** — OCR for handwriting. Distinguished from
OCR because a scribe's hand is a narrower, more individual problem than print:
the practical route is to train on 50–100 pages of one hand.

**Hybrid search** — combining meaning-based search (embeddings) with letter-based search, so both paraphrases and exact codes are found.

**Idempotent** — an operation you can run twice with no extra effect. An
acquisition pipeline must be idempotent, so that a crash costs you nothing and
re-running makes no duplicate requests.

**IIIF (International Image Interoperability Framework)** — a standard way for
libraries to publish images with structured metadata, including a rights field
and citable regions of a page. The format to prefer when gathering manuscript
scans.

**Importance matrix** — llama.cpp's calibration step: sample text shows which weights matter most, and quantization protects those. Use text in your own languages.

**Inference** — the moment of asking a trained model a question and getting an
answer back. The model is no longer learning; it is being used.

**Interpolation** — a passage added to a text later than the rest of it. A
passage absent from a whole family of witnesses is the strongest textual signal
of one.

**Jaccard similarity** — the size of the overlap between two sets divided by the
size of their union. Used here to measure how near-identical two documents are
after turning each into a set of character n-grams.

**Keypoints** — the joints of a body, stored as numbers rather than pixels: a
stick figure. Records a hand position almost exactly and contains no faces.

**KV cache** — stored keys and values from earlier tokens, kept during generation
so they are not recomputed.

**Lemma** — in a critical apparatus, the reading the editor printed, against
which the variants are listed; written before the `]` bracket. In a dictionary
or a tokenizer, the same word means the base form of a word, and the two senses
are unrelated.

**Locus** — the exact place in a text that an apparatus entry refers to:
chapter, verse, line.

**LoRA (Low-Rank Adaptation)** — training small add-on matrices instead of
updating the whole model.

**Materia medica** — the body of knowledge about medicinal substances: which
substance, which part, prepared how, with what declared properties. In Sanskrit
the nighantu literature is its lexical layer.

**Matra** — a Devanagari vowel sign attached to a consonant, written above,
below, before or after it. Because matras sit above the headline and below the
baseline, a line crop made for Latin script cuts them off.

**Mel spectrogram** — a picture of sound: time across, frequency up, loudness as
brightness, with the frequency axis spaced the way human hearing is. What a
speech model actually reads instead of the raw waveform.

**Memory bandwidth** — how many gigabytes per second a device can read from memory. On small devices it sets the writing speed: roughly bandwidth divided by model size.

**Merging an adapter** — adding a LoRA adapter's small matrices into the base model's weights for good, producing one ordinary model file.

**MinHash** — a way to compare documents without comparing them. Hash every
n-gram many different ways and keep each smallest value; the chance two
documents share a minimum equals their Jaccard similarity, so a few hundred
integers stand in for a document of any length.

**MoE (Mixture of Experts)** — many small expert layers with a router that uses
only a few of them per token.

**MRR (Mean Reciprocal Rank)** — a search score: 1 if the right answer is ranked first, 1/2 if second, 1/3 if third, averaged over all questions.

**Mudra** — a named, taught hand gesture used in ritual and dance. Because the
set is closed and named, mudras can be recognised and *checked* against what a
manual prescribes, in the way metre can be checked against a recitation.

**Multi-LoRA serving** — one server holding one base model and many LoRA adapters, choosing the adapter per request: one GPU serving many clients.

**muP** — a way of setting hyperparameters on a small model so they transfer
correctly to a large one.

**Nastaliq** — the sloping, cascading style in which Urdu is normally written,
where letters overlap and sit at varying heights. Much harder to recognise than
the Naskh style used for Arabic, and the reason off-the-shelf Urdu OCR is weak.

**Neural audio codec** — a model that turns audio into a short sequence of
discrete tokens and back again. Once sound is tokens, every text technique in
this book applies to it unchanged. EnCodec, DAC and Mimi are examples.

**Neuro-symbolic** — combining a neural model with explicit rule-based code.

**Nighantu** — a lexicon in the Ayurvedic tradition, listing a plant's synonyms
and declared properties (rasa, guna, virya and so on). A name set and a
pharmacological classification, not a botanical description — which is why it
cannot by itself identify a plant.

**Normalization** — rescaling values so they stay in a sensible range. RMSNorm is
the common one now.

**OAI-PMH (Open Archives Initiative Protocol for Metadata Harvesting)** — an XML
endpoint that hands out catalogue records in pages, with a resumption token to
continue. Nearly every institutional repository speaks it, which makes it the
fastest way to learn what a collection holds.

**Otsu's method** — choosing the grey level that best separates ink from paper by
trying every threshold and keeping the one where the two groups are most
internally alike. The right default for a clean scan; uneven pages need a local
threshold such as Sauvola's instead.

**Overfitting** — when a model learns your specific training file instead of
general patterns. Also called memorisation.

**p95 latency** — the response time that 95% of requests beat; 1 request in 20 is slower. Closer to what customers complain about than the average.

**Panini** — the grammarian who codified Sanskrit in the *Ashtadhyayi*, around
four thousand rules that form a near-formal system.

**Perplexity** — a measure of how surprised a model is by some text. Lower is
better.

**PII (Personally Identifiable Information)** — data that identifies a person: phone, card, national ID numbers, email. Mask it in logs.

**Pose estimation** — finding body or hand keypoints in an image: 21 points per
hand, up to 133 for a whole body. For gesture work it beats using pixels, and it
stores no faces.

**Prefill** — the fast part of generation: reading the whole prompt at once before writing anything.

**Pre-tokenization** — the rough splitting of text, usually by a regular
expression, that happens before the tokenizer's main algorithm runs.

**Pretraining** — the first, large training run on raw text.

**Projection profile** — the count of ink pixels per row of a page image. Peaks
are lines of text and troughs are the gaps between them, which is how a page is
cut into lines without any model. Assumes a single column.

**Projector** — the small network that maps image or audio vectors into a
language model's space.

**Provenance** — the record of where something came from and who has touched
it: which source, which edition, which second of which recording, and whether a
human has checked it. Text without it is a rumour; text with it is evidence.

**QLoRA** — LoRA applied on top of a quantized model. The cheapest way to
fine-tune.

**Quantization** — storing weights with fewer bits to save memory.

**Quarantine** — set aside rather than deleted, because something is wrong and
a person must look. A quarantine pile with things in it is the pipeline working.

**RAG (Retrieval-Augmented Generation)** — searching your documents and putting
the relevant passages into the prompt, instead of expecting the model to know
everything.

**Real-time factor** — mean processing time for a chunk of video divided by how
often chunks arrive. Below 1.0 the system keeps up; above 1.0 the backlog grows
for ever and "live" is a fiction.

**Recall@k** — the share of questions whose right passage appears in the top k search results.

**Recension** — a version of a text as transmitted by one branch of the
tradition, often regional: the Kashmiri recension, the southern recension. Two
recensions of a passage can be 90% identical, and the remaining 10% is exactly
what a transmission question is about — so they must never be deduplicated into
one.

**Reciprocal rank fusion (RRF)** — a simple way to merge several ranked lists: each item scores the sum of 1 / (60 + rank) over the lists.

**Regnal year** — a date given as a year of a ruler's reign. Converting one needs
the ruler's accession date, which was itself usually established from
inscriptions, so a regnal date is derived rather than independent.

**Replay data** — general data mixed into specialised training to stop the model
forgetting what it already knew.

**Residual connection** — a side road that lets information skip past a block.
Essential for training deep networks.

**Reward hacking** — when a model finds a way to score well without actually
being better.

**RLHF (Reinforcement Learning from Human Feedback)** — training a reward model
on human preferences, then optimising against it.

**RLVR (Reinforcement Learning with Verifiable Rewards)** — using an automatic
checker as the reward, for tasks where correctness can be verified.

**RMSNorm** — a simpler, faster form of normalization that skips subtracting the
mean.

**Romanized text** — a language written in Latin letters instead of its own script, such as Roman Urdu or "Tanglish". Usually has no standard spelling.

**RoPE (Rotary Position Embeddings)** — encoding position by rotating query and
key vectors, so the model learns about distance between tokens.

**Router** — the small network in an MoE model that decides which experts handle
which token.

**RTI (Reflectance Transformation Imaging)** — many photographs from one fixed
camera position with the light moved between them, combined so the surface can
be relit from any angle afterwards. Recovers worn carved text that no single
photograph shows.

**Saka era** — the standard era of most of peninsular India, with its epoch in
78 CE. A Saka year normally straddles two Gregorian years, so it converts to a
range, not a year.

**Samasa** — a Sanskrit compound word, formed by joining several words.

**Sandhi** — the Sanskrit rules by which sounds change where words join.

**Script drift** — when a speech model hears the words correctly but writes them
in the wrong alphabet, such as Hindi audio transcribed in Latin letters. Every
word counts as wrong, so the error rate can pass 100% and a working model looks
useless. Check the script before trusting any error rate.

**Seed data** — the small, human-written and human-reviewed set of examples a project starts from.

**SFT (Supervised Fine-Tuning)** — training on example question and answer pairs.

**Shelfmark** — the code a library uses to identify one manuscript on its
shelves. Part of a manuscript's identity, like a recension.

**Shingling** — cutting a document into overlapping fixed-length pieces
("shingles") so it becomes a set that can be compared with another. Character
n-grams rather than words, for Sanskrit, because sandhi makes word boundaries a
guess.

**Shirorekha** — the horizontal headline that joins the letters of a Devanagari
word. It makes lines easy to find and is also a trap: it is the densest row of
the line, so cutting there removes every vowel sign.

**Siglum** — the short symbol standing for one manuscript in an apparatus, like
`B1` or `Ś`. Sigla are defined per edition and mean different manuscripts in
different editions, so they are only interpretable alongside the edition's
witness list. Plural: sigla.

**Stemma** — a family tree of manuscripts, showing which was copied from which.
Building one requires deciding which readings are secondary, which is editorial
judgement; measured agreement between witnesses is evidence for a stemma, not a
stemma.

**Survival bias** — the earliest surviving record of something is a fact about
materials, climate and excavation before it is a fact about the thing. Stone
lasts millennia and palm leaf about three centuries, and most surviving
inscriptions are land grants — so epigraphic silence is weak evidence of
absence.

**SwiGLU** — a gated activation function, standard in modern models.

**Sycophancy** — when a model learns to agree with the user rather than be
correct.

**Synonym set** — the group of names a nighantu gives for one plant. The unit of
meaning is the set, not any single name, and the same name can appear in more
than one set. Those collisions are where most modern identification disputes
come from.

**Synthetic data** — examples written by a model rather than a person. Useful for growing training data; never use it as test data.

**System prompt** — instructions placed before the user's message that set the rules the model must follow, such as a company's support policy.

**Taxon** — a named group in biological classification, such as a species.
Plural: taxa. A Sanskrit plant name resolves to a *candidate* taxon at best;
deciding between candidates needs a specimen and a botanist.

**Teacher and student** — in distillation, the large model that produces examples (teacher) and the small model trained on them (student).

**TEI (Text Encoding Initiative)** — the standard XML vocabulary for scholarly
text editions. Its apparatus module encodes variants directly (`<app>`,
`<lem>`, `<rdg wit="...">`), so a TEI edition needs no footnote parsing at all.
Always look for one before writing a parser.

**Temporal action segmentation** — cutting a video into segments, one per step of
an activity. When the order of the steps is known in advance (from a written
procedure) the problem becomes an alignment, solvable by the same Viterbi search
used for audio.

**Terminus post quem** — "the limit after which": the date by which something
must already have existed. What an attestation gives you. It is not an origin,
and the gap between "attested by 1150" and "began in 1150" is unbounded.

**Token** — one piece of text, as cut by the tokenizer.

**Tokenizer** — the tool that cuts text into tokens.

**Transliteration** — rewriting text in another script without translating it, such as Roman Urdu "card" to Urdu script "کارڈ".

**TTFT (Time To First Token)** — how long until the first word of a reply appears. What makes a chat feel responsive.

**Unicode normalization** — converting text so that visually identical strings
are stored identically. NFC is the usual form.

**VAD (Voice Activity Detection)** — deciding which parts of a recording contain
speech and which are silence, so a long file can be split into pieces a model
can handle.

**Vector index** — stored embeddings of every passage, searched by similarity. For small collections, just a matrix.

**Vikrama era** — a northern Indian era with its epoch in 57 BCE. Like the Saka
era it converts to a range, and the regional new year (Caitradi or Karttikadi)
decides which Gregorian year a given month falls in.

**Virama** — the Devanagari mark that removes a consonant's inherent vowel, used
to form conjunct letters.

**Vision token** — one unit of a frame as a vision model sees it. Cost scales
with the frame's *area*, so vision tokens, not seconds, are the resource that
runs out in video work. Overrunning the budget tends to crash rather than slow
down.

**WER (Word Error Rate)** — the share of words a transcript gets wrong. The usual
headline number for speech recognition, and a misleading one for Sanskrit: see
CER and script drift.

**Witness** — one manuscript, as evidence for a text. The word keeps the right
idea in view: a manuscript testifies to what its exemplar said, and witnesses
can agree, disagree, be damaged, or have been copied from more than one source.

**ZWNJ (zero-width non-joiner)** — an invisible character that stops two letters
from joining. Common and inconsistent in Urdu text.
