#!/usr/bin/env bash
# serve_vllm.sh — ONE base model, THREE clients' LoRA adapters, one server
#
#   bash serve_vllm.sh
#
# Each client's adapter becomes its own "model name" on the same server:
#   insuranceplus  (Episode 2, Hindi/Hinglish insurance)
#   hamrah         (Episode 3, Roman Urdu banking)
#   bazaarkart     (Episode 4, Tamil/Telugu/Kannada triage)
# A request with "model": "hamrah" runs the base model + HamRah's adapter.
# The base model's weights sit in GPU memory once, not three times.
#
# DGX Spark: use a vLLM build that supports its GPU and ARM CPU (NVIDIA's vLLM
# container is the easy route). Check `vllm serve --help` if a flag changed.
set -euo pipefail
cd "$(dirname "$0")/.."

BASE=${BASE:-Qwen/Qwen3-4B-Instruct-2507}
TAG=$(basename "$BASE" | tr '[:upper:]' '[:lower:]')
PORT=${PORT:-8000}

vllm serve "$BASE" \
  --port "$PORT" \
  --dtype bfloat16 \
  --max-model-len 4096 \
  --gpu-memory-utilization 0.85 \
  --enable-lora \
  --max-lora-rank 16 \
  --max-loras 4 \
  --lora-modules \
    insuranceplus="ep02-hindi-sanskrit/adapters/$TAG" \
    hamrah="ep03-urdu/adapters/$TAG" \
    bazaarkart="ep04-dravidian/adapters/$TAG"
