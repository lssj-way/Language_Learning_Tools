#!/usr/bin/env bash
# Download Piper neural voices (free, local) so English/German/Italian sound natural.
# Usage: ./scripts/setup_piper.sh [voice ...]
#   default voices: en_US-lessac-medium en_GB-alba-medium de_DE-thorsten-medium it_IT-paola-medium
#   list all voices: (cd backend && uv run python -m piper_tts.download_voices)
# Voices go to backend/data/piper-voices (override with MLP_PIPER_VOICES_DIR).
# Restart the backend afterwards so it picks the new voices up.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
uv sync --quiet
DIR="${MLP_PIPER_VOICES_DIR:-$ROOT/backend/data/piper-voices}"
mkdir -p "$DIR"
VOICES=("$@")
[ ${#VOICES[@]} -eq 0 ] && VOICES=(en_US-lessac-medium en_GB-alba-medium de_DE-thorsten-medium it_IT-paola-medium)
for v in "${VOICES[@]}"; do
  echo "==> $v"
  uv run python -m piper_tts.download_voices --data-dir "$DIR" "$v" || echo "   (skipped: could not download $v)"
done
echo "Voices in $DIR:"; ls -1 "$DIR"/*.onnx 2>/dev/null || echo "  (none)"
