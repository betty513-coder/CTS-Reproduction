#!/bin/bash
# Run in a clean sibling directory under the mounted ORFS checkout.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -e runs ]]; then
  echo "Use a fresh copy (see README.md) to keep existing measurements." >&2
  exit 1
fi
mkdir -p runs tables
bash synth.sh
bash extra.sh fifo_v3 snitch_serial_divider salsa20
./job place gcd s38584 dynamic_node_top_wrap aes_cipher_top ibex_core
mapfile -t all <tasklist
for n in "${all[@]}"; do
  [[ -s runs/$n/cts.odb ]]
  ./job geometry "$n"
  ./route ref "$n"
  grep '^RCX_MS' "runs/$n/ref/route.log"
  ./export_rc "$n"
  ./optimize "$n"
  ./physical routeopt "$n"
  ./physical placeopt "$n"
  for mode in ref routeopt placeopt; do
    if [[ ! -f runs/$n/$mode/reuse ]]; then
      grep '^RCX_MS' "runs/$n/$mode/route.log"
    fi
  done
done
bash collect.sh
python3 analyze.py --strict
python3 branches.py
./replay.sh "${all[@]}"
./profile.sh "${all[@]}"
python3 audit.py
./leaf.sh "${all[@]}"
python3 extend.py
./pilot_check.sh
