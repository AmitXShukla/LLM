#!/usr/bin/env bash
# export_gguf.sh — merged Hugging Face model -> GGUF files at several quantization levels
#
#   bash export_gguf.sh merged/hamrah-4b out/hamrah-4b ../ep03-urdu
#
# Arguments
#   1  merged model folder (from merge_adapter.py)
#   2  output folder for .gguf files
#   3  episode folder for calibration text (optional; enables the importance matrix)
#
# Environment
#   LLAMA_CPP=~/llama.cpp           where llama.cpp is cloned and built
#   QUANTS="Q8_0 Q5_K_M Q4_K_M"     which levels to produce
#
# One-time setup of llama.cpp (on the DGX Spark, a Mac or any Linux box):
#   git clone https://github.com/ggml-org/llama.cpp ~/llama.cpp
#   cmake -S ~/llama.cpp -B ~/llama.cpp/build && cmake --build ~/llama.cpp/build -j --target llama-quantize llama-imatrix
#   pip install -r ~/llama.cpp/requirements/requirements-convert_hf_to_gguf.txt
set -euo pipefail

MERGED=${1:?usage: export_gguf.sh <merged-model-dir> <out-dir> [episode-dir]}
OUT=${2:?usage: export_gguf.sh <merged-model-dir> <out-dir> [episode-dir]}
EPISODE=${3:-}
LLAMA_CPP=${LLAMA_CPP:-$HOME/llama.cpp}
QUANTS=${QUANTS:-"Q8_0 Q5_K_M Q4_K_M"}
BIN="$LLAMA_CPP/build/bin"
HERE="$(cd "$(dirname "$0")" && pwd)"
NAME=$(basename "$OUT")
mkdir -p "$OUT"

echo "== 1. convert to one 16-bit GGUF file (no quality loss yet)"
python "$LLAMA_CPP/convert_hf_to_gguf.py" "$MERGED" --outtype bf16 --outfile "$OUT/$NAME-bf16.gguf"

IMATRIX_ARGS=()
if [[ -n "$EPISODE" ]]; then
  echo "== 2. importance matrix from calibration text in the episode's own languages"
  python "$HERE/make_calibration.py" --episode "$EPISODE" --out "$OUT/calibration.txt"
  "$BIN/llama-imatrix" -m "$OUT/$NAME-bf16.gguf" -f "$OUT/calibration.txt" -o "$OUT/imatrix.dat"
  IMATRIX_ARGS=(--imatrix "$OUT/imatrix.dat")
else
  echo "== 2. no episode given: skipping the importance matrix"
fi

echo "== 3. quantize"
for Q in $QUANTS; do
  "$BIN/llama-quantize" "${IMATRIX_ARGS[@]}" "$OUT/$NAME-bf16.gguf" "$OUT/$NAME-$Q.gguf" "$Q"
done

echo "== done"
ls -lh "$OUT"/*.gguf
