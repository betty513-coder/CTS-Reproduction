#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
for n in "$@"; do
 d=runs/$n/slack
 mkdir -p "$d"
 if ! grep -qs '^SEARCH_MS' "$d/search.log"; then
   /usr/bin/time -f '%U %S %e' -o "$d/search.time" v2/or env CASE="$n" VIEW=slack openroad -threads 1 -no_init -exit external/slack.tcl > "$d/search.log" 2>&1 || { tail -20 "$d/search.log"; exit 1; }
 fi
 if [[ -s "$d/edit.tcl" ]];then
  for mode in routeopt placeopt leafopt guard pair;do
   if cmp -s "$d/edit.tcl" "runs/$n/$mode/edit.tcl";then
    if [[ -s "runs/$n/$mode/reuse" ]];then cat "runs/$n/$mode/reuse" > "$d/reuse";else echo "$mode" > "$d/reuse";fi
    break
   fi
  done
 else
  echo ref > "$d/reuse"
 fi
 echo "$n edits $(wc -l < "$d/edit.tcl")  $(cat "$d/reuse" 2>/dev/null || echo NEW)"
done
