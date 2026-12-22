#!/bin/bash
set -eu
cd "$(dirname "$0")"
for n in "$@"; do
  d=runs/$n/leafopt
  grep -q '^SEARCH_MS' "$d/search.log"
  if [[ ! -s "$d/edit.tcl" ]]; then echo ref >"$d/reuse"; continue; fi
  if cmp -s "$d/edit.tcl" "runs/$n/routeopt/edit.tcl"; then echo routeopt >"$d/reuse"; continue; fi
  if cmp -s "$d/edit.tcl" "runs/$n/placeopt/edit.tcl"; then echo placeopt >"$d/reuse"; continue; fi
  if ! grep -qs '^RCX_MS' "$d/route.log"; then ./route leafopt "$n"; fi
  grep '^RCX_MS' "$d/route.log"
  for stage in grt drt; do
    ./measure leafopt "$stage" "$n"
    grep '^DONE' "$d/$stage.log"
  done
done
