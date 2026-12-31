#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=${GLIMMER_ROOT:-"$here/lab"}
engine=${1:?radiance o tempest}
case "$engine" in
    radiance|tempest) ;;
    *) exit 2 ;;
esac
if systemctl --user is-active --quiet glimmer; then
    echo "Detén primero glimmer.service" >&2
    exit 1
fi
systemd-run --user --unit=glimmer-test --property=WorkingDirectory="$root" \
    --property=MemoryMax=19328M --property=MemoryHigh=18304M --property=MemorySwapMax=0 \
    --property=OOMScoreAdjust=650 --property=LimitCORE=0 --property=KillMode=control-group \
    --property=TimeoutStopSec=15s --property=OOMPolicy=kill --property=RuntimeMaxSec=45min \
    --setenv=GLIMMER_ROOT="$root" --setenv=GLIMMER_GPU="${GLIMMER_GPU:-0000:03:00.0}" \
    --setenv=UNBOUND_FILE="${UNBOUND_FILE:-$root/models/Muse-Glimmer-1.5-30B-Unbound-STQ-3.00bpw-Attn3.50.basalt}" \
    "$(command -v python)" -u "$here/run.py" "$engine"
