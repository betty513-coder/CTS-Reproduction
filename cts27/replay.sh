#!/bin/bash
set -eu
cd "$(dirname "$0")"
for n in "$@"; do
  d=runs/$n/leafopt
  mkdir -p "$d"
  if ! grep -qs '^SEARCH_MS' "$d/search.log"; then
    ./or env CASE="$n" VIEW=leafopt openroad -threads 1 -no_init -exit search.tcl >"$d/search.log" 2>&1 || { tail -10 "$d/search.log"; exit 1; }
  fi
  grep -q '^RCX_MS' "runs/$n/ref/route.log"
  for m in ref placeopt leafopt routeopt; do
    f=runs/$n/$m/replay.log
    if ! grep -qs '^VERIFY_MS' "$f"; then
      ./or env CASE="$n" MODE="$m" STAGE=replay openroad -threads 1 -no_init -exit verify.tcl >"$f" 2>&1 || { tail -10 "$f"; exit 1; }
    fi
  done
  echo "$(date) replay $n"
done
