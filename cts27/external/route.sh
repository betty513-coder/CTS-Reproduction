#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
for n in "$@"; do
 d=runs/$n/slack
 grep -q ^SEARCH_MS "$d/search.log"
 # When the order differs, only share a route after exact binary checkpoint equality.
 if [[ ! -f "$d/reuse" && ! -e "$d/route.log" ]]; then
  for method in routeopt placeopt leafopt guard pair; do
   p=runs/$n/$method
   [[ -s "$p/edit.tcl" && -s "$p/grt.odb" ]] || continue
   if cmp -s <(sort "$d/edit.tcl") <(sort "$p/edit.tcl");then
    v2/or env CASE="$n" MODE=slack openroad -no_init -threads 1 -exit external/precheck.tcl >"$d/precheck.log" 2>&1
    sha256sum "$d/grt.odb" "$p/grt.odb" >"$d/grt_hashes"
    if cmp -s "$d/grt.odb" "$p/grt.odb";then echo "$method" >"$d/reuse"; fi
    break
   fi
  done
 fi
 MODE=slack bash v2/evaluate "$n"
done
