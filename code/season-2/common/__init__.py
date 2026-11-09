"""Shared toolkit for Season 2: small, fine-tuned models for real business tasks.

Modules
-------
data.py        load / validate / convert / split JSONL seed files
metrics.py     chrF, script detection, JSON-field checks, citation + escalation checks
backends.py    one `generate()` interface for a local HF model (+ LoRA adapter)
               and for any OpenAI-compatible server (vLLM, SGLang, Ollama, hosted APIs)
train_lora.py  LoRA / QLoRA supervised fine-tuning (CLI)
evaluate.py    score any backend on an eval file, write a summary (CLI)
report.py      merge several evaluation summaries into one comparison table (CLI)
expand_with_teacher.py   grow a small seed set with a bigger "teacher" model (CLI)
tiny_model.py  build a tiny offline model so every script can be smoke-tested on a laptop
"""
