#!/usr/bin/env bash
# Full loop for this episode: dataset -> baselines -> LoRA -> tuned eval -> REPORT.md
# See ../common/run_episode.sh for options (STUDENT, QLORA, SARVAM_URL, FRONTIER_URL).
exec bash "$(dirname "$0")/../common/run_episode.sh" ep02-hindi-sanskrit
