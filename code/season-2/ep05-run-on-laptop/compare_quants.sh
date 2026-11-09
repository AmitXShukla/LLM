#!/usr/bin/env bash
# compare_quants.sh — evaluate every quantized GGUF with the episode's test set via Ollama
#
#   bash compare_quants.sh out/hamrah-4b ../ep03-urdu support
#
# Arguments: <folder with .gguf files> <episode folder> <task in prompts.json>
# Needs: Ollama running (ollama serve). Uses its OpenAI-compatible endpoint, so
# the scores come from exactly the same evaluate.py as Episodes 2–4.
set -euo pipefail

DIR=${1:?usage: compare_quants.sh <gguf-dir> <episode-dir> <task>}
EP=${2:?usage: compare_quants.sh <gguf-dir> <episode-dir> <task>}
TASK=${3:?usage: compare_quants.sh <gguf-dir> <episode-dir> <task>}
HERE="$(cd "$(dirname "$0")" && pwd)"
COMMON="$HERE/../common"
URL=${OLLAMA_URL:-http://localhost:11434/v1}
RUNS=()

python "$COMMON/make_dataset.py" --episode "$EP" >/dev/null     # makes sure build/eval.jsonl exists

for GGUF in "$DIR"/*.gguf; do
  Q=$(basename "$GGUF" .gguf); Q=${Q##*-}          # e.g. hamrah-4b-Q4_K_M -> Q4_K_M
  NAME=$(echo "local-$Q" | tr '[:upper:]' '[:lower:]' | tr '_' '-')
  echo "== $Q -> ollama model $NAME"
  python "$HERE/make_modelfile.py" --gguf "$GGUF" --episode "$EP" --task "$TASK" --name "$NAME" >/dev/null
  (cd "$DIR" && ollama create "$NAME" -f "Modelfile.$NAME" >/dev/null)
  python "$COMMON/evaluate.py" --episode "$EP" --name "$NAME" --backend openai --base-url "$URL" --model "$NAME"
  RUNS+=(--run "$NAME=$GGUF")
done

# bf16 first if present, so it becomes the reference row
ORDERED=()
for ((i=0; i<${#RUNS[@]}; i+=2)); do [[ ${RUNS[i+1]} == *bf16* ]] && ORDERED=("${RUNS[i]}" "${RUNS[i+1]}" "${ORDERED[@]}") || ORDERED+=("${RUNS[i]}" "${RUNS[i+1]}"); done
python "$HERE/quant_table.py" --episode "$EP" "${ORDERED[@]}"
