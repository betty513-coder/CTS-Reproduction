#!/bin/bash
# Extend a complete original experiment using only new result directories.
set -euo pipefail
cd "$(dirname "$0")/.."
mapfile -t cases <tasklist
for n in "${cases[@]}"; do
  [[ -s runs/$n/ref/grt.estimate.gz && -s runs/$n/cts.odb && -s runs/$n/ref/drt.spef ]] || { echo "Missing physical checkpoints. Run bash v2/fresh.sh from a complete code copy." >&2; exit 1; }
done
for n in "${cases[@]}"; do
  if ! grep -qs '^SEARCH_MS' "runs/$n/guard/search.log"; then v2/search "$n"; fi
  v2/evaluate "$n"
  v2/pairs "$n"
  v2/prefix "$n"
  v2/controls "$n"
  v2/stop "$n"
  v2/endpoints "$n"
done
v2/extra_engine "${cases[@]}"
bash v2/check.sh
