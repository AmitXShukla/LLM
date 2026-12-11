---
title: "Watch the series"
short_title: "🎥 Watch the series"
---

# Watch the series 🎥

Every chapter of this book has been filmed. Two seasons so far, both free:

- **Season 1 — Build your own LLM from scratch.** A line-by-line walk through
  [Step 1](01-build-transformer.md) and [Step 2](02-break-it.md): one short
  video per part of the transformer. Complete.
- **Season 2 — Fine-tuning small language models for business.** One episode
  per real client use case, in Hindi, Urdu, Tamil, Telugu and Kannada, each
  ending in a measured before/after number. In production — more episodes are
  on the way.

You do not have to choose. Read the chapter, then watch the video for the part
that did not click. They cover the same ground in different ways: the book has
the detail you can copy and paste, the video has the part that is easier to see
than to read.

---

## Season 1 — Build your own LLM from scratch 🧠

:::{iframe} https://www.youtube.com/embed/videoseries?list=PLDVmV30T-kdA
:width: 100%
The full Season 1 playlist — 15 videos, start to finish.
:::

| # | Video | Read alongside |
|---|---|---|
| 1 | [Build Your Own LLM — from scratch, in any language](https://www.youtube.com/watch?v=HeEi56rVuJE&list=PLDVmV30T-kdA) | [Introduction](intro.md) |
| 2 | [What a language model actually does](https://www.youtube.com/watch?v=Pa8krKkWnOw&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 3 | [Run a transformer in 5 minutes](https://www.youtube.com/watch?v=f_4dmxobWLM&list=PLDVmV30T-kdA) | [Step 0](00-setup.md), [Step 1](01-build-transformer.md) |
| 4 | [Every setting in a transformer, explained](https://www.youtube.com/watch?v=W02D6txbMqw&list=PLDVmV30T-kdA) | [Step 1 · `Config`](01-build-transformer.md) |
| 5 | [How LLMs train without labels — self-supervision](https://www.youtube.com/watch?v=Tfm-E_5O8HA&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 6 | [What are embeddings? Token and position embeddings](https://www.youtube.com/watch?v=Qya0DHdhIys&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md), [Step 3](03-tokenizers.md) |
| 7 | [Attention — query, key and value](https://www.youtube.com/watch?v=yk6eFYPPbI8&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 8 | [Masked self-attention — the causal mask](https://www.youtube.com/watch?v=8ca_kreHYhs&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md), [Step 2](02-break-it.md) |
| 9 | [Multi-head attention, with PyTorch code](https://www.youtube.com/watch?v=vyvP04Lk9CM&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 10 | [The feed-forward network (MLP)](https://www.youtube.com/watch?v=C4n6G5bSopY&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 11 | [The transformer block — residuals and layer norm](https://www.youtube.com/watch?v=FIT7NDMQEds&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md), [Step 8](08-modern-architecture.md) |
| 12 | [What are logits? Cross-entropy loss](https://www.youtube.com/watch?v=_EOJVVKDZtg&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 13 | [How LLMs write text — temperature, top-k, sampling](https://www.youtube.com/watch?v=T9WgBoLZhLM&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md) |
| 14 | [Learning or memorising? Train, validation, overfitting](https://www.youtube.com/watch?v=Sj7i1b9psIQ&list=PLDVmV30T-kdA) | [Step 2](02-break-it.md), [Step 9](09-training-run.md) |
| 15 | [The 4 lines that train every neural network](https://www.youtube.com/watch?v=ri9ET2kV2wA&list=PLDVmV30T-kdA) | [Step 1](01-build-transformer.md), [Step 9](09-training-run.md) |

---

## Season 2 — Fine-tuning small models for business 💼

Each episode takes one fictional client, one language problem, and one GPU, and
proves the result against a baseline. The code is in
[`code/season-2/`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2).

:::{iframe} https://www.youtube.com/embed/videoseries?list=PLLD6UcH5FLEs
:width: 100%
The Season 2 playlist. New episodes are added as they are published.
:::

| # | Video | Code | Read alongside |
|---|---|---|---|
| 1 | [Build vs. buy AI models, explained simply](https://www.youtube.com/watch?v=g3RuXoGBA7I&list=PLLD6UcH5FLEs) | — | [Scratch or fine-tune?](appendix/scratch-or-finetune.md) |
| 2 | [Small model vs. GPT API — real cost for 10 businesses](https://www.youtube.com/watch?v=Er5a9taRE14&list=PLLD6UcH5FLEs) | [`ep01`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep01-small-models-win) | [Ten business use cases](appendix/business-use-cases.md), [Step 18](18-quantization-serving.md) |
| 3 | [Health insurance — fine-tune a small model (Hindi)](https://www.youtube.com/watch?v=_TPl60C-t4g&list=PLLD6UcH5FLEs) | [`ep02`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep02-hindi-sanskrit) | [Step 11](11-adapt-base-model.md), [Step 12](12-instruction-tuning.md) |
| 4 | [Fine-tuning for Roman Urdu banking](https://www.youtube.com/watch?v=oaXz2XAp1Oo&list=PLLD6UcH5FLEs) | [`ep03`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep03-urdu) | [Step 5](05-urdu-tokenizer.md), [Step 11](11-adapt-base-model.md), [Step 17](17-distillation.md) |
| 5 | [Tamil, Telugu and Kannada — LoRA for business](https://www.youtube.com/watch?v=oOaGbzcWxDE&list=PLLD6UcH5FLEs) | [`ep04`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep04-dravidian) | [Step 10](10-evaluation.md), [Step 12](12-instruction-tuning.md) |

### Still filming 🎬

The code for these episodes is already in the repository, so you can run them
before the video arrives.

| Episode | Code | Read alongside |
|---|---|---|
| Run it on a laptop — merge, quantize, Ollama | [`ep05`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep05-run-on-laptop) | [Step 18](18-quantization-serving.md) |
| One GPU, three clients — multi-LoRA serving | [`ep06`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep06-serve-production) | [Step 18](18-quantization-serving.md) |
| Raspberry Pi, Jetson, phone | [`ep07`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep07-small-devices) | [Hardware notes](appendix/hardware.md) |
| Ask in any language — cross-lingual search and RAG | [`ep08`](https://github.com/AmitXShukla/LLM/tree/main/code/season-2/ep08-crosslingual-search) | [Step 19](19-long-context-rag.md) |

---

:::{seealso} Subscribe
New episodes go out on [youtube.com/@amit.shukla](https://youtube.com/@amit.shukla).
If a video saved you an afternoon, a comment telling me which part was unclear
is the most useful thing you can send back.
:::
