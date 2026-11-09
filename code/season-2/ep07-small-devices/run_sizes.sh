#!/usr/bin/env bash
# run_sizes.sh — the size-vs-quality curve: same episode, smaller and smaller students
#
#   bash run_sizes.sh ep03-urdu
#   SIZES="Qwen/Qwen3-0.6B Qwen/Qwen3-1.7B" bash run_sizes.sh ep04-dravidian
#
# Runs the full Episode 2–4 loop (baseline -> LoRA -> tuned eval) for each base
# model, then one report with every size side by side. A small device needs the
# SMALLEST model whose tuned scores are still good enough: this is how you find it.
# Run it on the DGX Spark; then quantize the winner (Episode 5) for the device.
set -euo pipefail
cd "$(dirname "$0")/.."

EP=${1:?usage: run_sizes.sh <episode-folder>}
SIZES=${SIZES:-"Qwen/Qwen3-0.6B Qwen/Qwen3-1.7B Qwen/Qwen3-4B-Instruct-2507"}

for S in $SIZES; do
  echo "################ $S"
  STUDENT="$S" bash common/run_episode.sh "$EP"
done

python common/report.py --episode "$EP" --by-lang
