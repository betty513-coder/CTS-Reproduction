#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
while read -r n; do
  grep -qs '^DONE' "runs/$n/ref/cts.log" || ./measure ref cts "$n" </dev/null
  for mode in ref routeopt placeopt; do
    out=runs/$n/$mode
    [[ ! -e $out/reuse ]] || continue
    grep -q '^RCX_MS' "$out/route.log"
    for stage in grt drt; do
      grep -qs '^DONE' "$out/$stage.log" || ./measure "$mode" "$stage" "$n" </dev/null
      grep -q '^DONE' "$out/$stage.log"
    done
  done
done <tasklist
