#!/usr/bin/env bash
# serve_sglang.sh — the same multi-adapter setup with SGLang instead of vLLM
#
#   bash serve_sglang.sh
#
# Same idea as serve_vllm.sh: one base model in memory, one adapter per client,
# chosen per request with "model": "<adapter name>". SGLang's flag names change
# between versions; check `python -m sglang.launch_server --help`.
set -euo pipefail
cd "$(dirname "$0")/.."

BASE=${BASE:-Qwen/Qwen3-4B-Instruct-2507}
TAG=$(basename "$BASE" | tr '[:upper:]' '[:lower:]')
PORT=${PORT:-30000}

python -m sglang.launch_server \
  --model-path "$BASE" \
  --port "$PORT" \
  --dtype bfloat16 \
  --context-length 4096 \
  --enable-lora \
  --max-lora-rank 16 \
  --max-loras-per-batch 4 \
  --lora-paths \
    insuranceplus="ep02-hindi-sanskrit/adapters/$TAG" \
    hamrah="ep03-urdu/adapters/$TAG" \
    bazaarkart="ep04-dravidian/adapters/$TAG"
