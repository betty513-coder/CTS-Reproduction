#!/bin/bash
# Evaluate the exact list emitted by upstream hill_climbing. Share only exact lists.
set -euo pipefail
cd "$(dirname "$0")/.."
for n in "$@"; do
 d=runs/$n/hill
 grep -q '^ANSWER ' "$d/search.log"
 for mode in guard slack routeopt leafopt placeopt pair; do
   if cmp -s "$d/edit.tcl" "runs/$n/$mode/edit.tcl";then
    if [[ -s "runs/$n/$mode/reuse" ]];then cat "runs/$n/$mode/reuse" > "$d/reuse";else echo "$mode" > "$d/reuse";fi
    break
   fi
 done
 mode=hill
 if [[ -s "$d/reuse" ]]; then
   echo "$n identical to $(cat "$d/reuse")"
 else
   if ! grep -qs '^RCX_MS' "$d/route.log"; then
      echo "$(date) route $n"
      /usr/bin/time -f '%U %S %e' -o "$d/route.time" v2/or env CASE="$n" MODE="$mode" openroad -no_init -threads 1 -exit route.tcl >"$d/route.log" 2>&1 || { tail -16 "$d/route.log"; exit 1; }
   fi
   grep '^RCX_MS' "$d/route.log"
   for stage in grt drt; do
     v2/or env CASE="$n" MODE="$mode" STAGE="$stage" openroad -no_init -threads 1 -exit measure.tcl >"$d/$stage.log" 2>&1 || { tail -12 "$d/$stage.log"; exit 1; }
     grep '^DONE' "$d/$stage.log"
   done
 fi
 v2/or env CASE="$n" MODE="$mode" STAGE=replay openroad -no_init -threads 1 -exit verify.tcl >"$d/replay.log" 2>&1 || { tail -12 "$d/replay.log"; exit 1; }
 grep '^VERIFY_MS' "$d/replay.log"
done
