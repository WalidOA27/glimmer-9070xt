#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
model=${1:?Indica el modelo}
case "$model" in
    coder393|coder393-lora|glimmer-unbound) ;;
    *) exit 2 ;;
esac
out=${GLIMMER_RESULTS:-"$here/runs"}
mkdir -p "$out"
cd "$out"
mkdir -p logs "$model"
cp "$here/eval/worker-prompt.txt" .
case "${2:-short}" in
    short)
        python "$here/eval/quality.py" "$model" low --worker --resume
        python "$here/eval/practical.py" "$model" low
        python "$here/eval/challenge.py" "$model" low
        python "$here/eval/sensitive.py" "$model" --worker
        python "$here/eval/extra.py" "$model" --worker
        ;;
    long)
        python "$here/eval/worker.py" "$model" schema 32000 200000 --free-json --switch-effort
        ;;
    *) exit 2 ;;
esac
