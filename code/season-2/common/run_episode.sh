#!/usr/bin/env bash
# run_episode.sh — the whole Season 2 loop for one episode, on the DGX Spark.
#
#   bash common/run_episode.sh ep03-urdu
#
# Override with environment variables:
#   STUDENT=Qwen/Qwen3-8B         base model to fine-tune        (default Qwen3-4B-Instruct-2507)
#   QLORA=1                       load the base in 4-bit
#   SARVAM_URL=http://localhost:8000/v1   also score Sarvam-30B served by vLLM/SGLang
#   FRONTIER_URL=https://<provider>/v1 FRONTIER_MODEL=<name>   also score a hosted API
#                                 (key in OPENAI_API_KEY)
set -euo pipefail
cd "$(dirname "$0")/.."

EP=${1:?usage: run_episode.sh <episode-folder>}
STUDENT=${STUDENT:-Qwen/Qwen3-4B-Instruct-2507}
TAG=$(basename "$STUDENT" | tr '[:upper:]' '[:lower:]')
ADAPTER="$EP/adapters/$TAG"
FOURBIT=${QLORA:+--4bit}

echo "== 1. validate and build the dataset"
python common/make_dataset.py --episode "$EP"

echo "== 2. baseline: the student model BEFORE fine-tuning"
python common/evaluate.py --episode "$EP" --name "base-$TAG" --backend hf --model "$STUDENT" $FOURBIT

if [[ -n "${SARVAM_URL:-}" ]]; then
  echo "== 2b. baseline: Sarvam-30B"
  python common/evaluate.py --episode "$EP" --name "sarvam-30b" --backend openai \
    --base-url "$SARVAM_URL" --model "${SARVAM_MODEL:-sarvamai/sarvam-30b}"
fi
if [[ -n "${FRONTIER_URL:-}" ]]; then
  echo "== 2c. baseline: frontier API"
  python common/evaluate.py --episode "$EP" --name "frontier-${FRONTIER_MODEL:?set FRONTIER_MODEL}" \
    --backend openai --base-url "$FRONTIER_URL" --model "$FRONTIER_MODEL"
fi

echo "== 3. LoRA fine-tune"
python common/train_lora.py --data "$EP/build/train.jsonl" --eval-data "$EP/build/eval_chat.jsonl" \
  --model "$STUDENT" --out "$ADAPTER" $FOURBIT

echo "== 4. the same student AFTER fine-tuning"
python common/evaluate.py --episode "$EP" --name "tuned-$TAG" --backend hf --model "$STUDENT" \
  --adapter "$ADAPTER" $FOURBIT

echo "== 5. report"
python common/report.py --episode "$EP" --by-lang
