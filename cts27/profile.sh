#!/bin/bash
set -eu
cd "$(dirname "$0")"
for n in "$@"; do
  dir=runs/$n/profile
  mkdir -p "$dir"
  for mode in routeopt placeopt; do
    if [[ "$mode" == routeopt ]]; then step=grt; else step=cts; fi
    /usr/bin/time -f '%U %S %e' -o "$dir/$mode.pre.time" ./or env CASE="$n" VIEW="$mode" openroad -threads 1 -no_init -exit overhead.tcl >"$dir/$mode.pre.log" 2>&1
    /usr/bin/time -f '%U %S %e' -o "$dir/$mode.filter.time" awk '/^\*PORTS/{omit=1} /^\*D_NET/{omit=($2 !~ /^clknet/ && $2!="CK" && $2!="clk" && $2!="clk_i")} !omit' "$dir/tmp.spef" >"$dir/$step.spef"
    diff <(grep "^\*D_NET" runs/$n/ref/$step.clock.spef |sort) <(grep "^\*D_NET" "$dir/$step.spef"|sort) >"$dir/$mode.capdiff" || { echo "$n $mode check totals"; exit 1; }
    /usr/bin/time -f '%U %S %e' -o "$dir/$mode.search.time" ./or env CASE="$n" VIEW="$mode" PROFILE=1 openroad -threads 1 -no_init -exit search.tcl >"$dir/$mode.search.log" 2>&1
    cmp runs/$n/$mode/edit.tcl "$dir/$mode/edit.tcl" || { echo "$n $mode mismatch"; exit 1; }
    echo "$n $mode ok"
  done
  rm -f "$dir/tmp.spef"
done
