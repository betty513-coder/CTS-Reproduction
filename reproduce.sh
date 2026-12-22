#!/usr/bin/env bash
# Never mix old checkpoints with a new physical run.
set -euo pipefail
cd "$(dirname "$0")"
top=$PWD
src=$top/cts27
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
mode=${1:-verify}
case "$mode" in
  verify|paper|smoke|full) ;;
  *) echo "Usage: bash reproduce.sh {verify|paper|smoke|full} [ORFS_root]" >&2; exit 2 ;;
esac
(
  cd "$src"
  for manifest in checksums.sha256 v2/checksums.sha256 external/upstream.sha256 iseda2027-compare/manifest.sha256; do
    sha256sum --quiet -c "$manifest"
  done
)
recompute() {
  python3 external/compare.py
  python3 external/sensitivity.py
  python3 dsize/check.py
  python3 iseda2027-compare/recheck.py
}
if [[ $mode == verify || $mode == paper ]]; then
  out=$(mktemp -d "${TMPDIR:-/tmp}/cts-replay.XXXXXXXX")
  echo "Output: $out"
  cp -a "$src" "$out/cts27"
  cd "$out/cts27"
  # Force the study scripts to recreate the final CSVs from the archived reports.
  rm -f external/*.csv dsize/*.csv iseda2027-compare/*.csv
  { bash v2/check.sh; recompute; } >"$out/replay.log" 2>&1 || { tail -25 "$out/replay.log"; exit 1; }
  for f in "$src"/{external,dsize,iseda2027-compare}/*.csv; do
    cmp "$f" "${f#"$src"/}"
  done
  if [[ $mode == paper ]]; then
    "${FIGURE_PYTHON:-python3}" external/brief.py
    "${FIGURE_PYTHON:-python3}" iseda2027-compare/render.py
    for f in "$src"/iseda2027-compare/*.tex; do cmp "$f" "${f#"$src"/}"; done
    bash iseda2027-compare/build.sh
    [[ $(pdfinfo iseda2027-compare/manuscript.pdf | awk '/^Pages:/{print $2}') == 6 ]]
    pdftotext -layout iseda2027-compare/manuscript.pdf "$out/built.txt"
    pdftotext -layout "$src/iseda2027-compare/manuscript.pdf" "$out/reference.txt"
    cmp "$out/reference.txt" "$out/built.txt"
  fi
  python3 "$top/summary.py"
  echo "PASS: all comparison CSVs match."
  exit 0
fi
orfs=${2:-${ORFS_ROOT:-}}
[[ -n "$orfs" && -d "$orfs/flow/platforms/nangate45" ]] || { echo 'Supply the OpenROAD-flow-scripts root as the second argument.' >&2; exit 2; }
orfs=$(realpath "$orfs")
out=$(mktemp -d "$orfs/cts-rebuild-XXXXXXXX")
echo "Output: $out"
# Stage only source files and inputs. The sibling flow/ path belongs to ORFS.
(
  cd "$src"
  tar --exclude='./runs' --exclude='./tables' --exclude='./v2/tables' --exclude='./v2/selected' \
      --exclude='*.log' --exclude='*.csv' --exclude='*.pdf' --exclude='*.html' --exclude='__pycache__' -cf - .
) | tar -xf - -C "$out"
cd "$out"
sha256sum --quiet -c platform.sha256
printf '%s\n' '#!/bin/bash' 'cd "$(dirname "$0")"' 'exec v2/or "$@"' > or
chmod +x or
./or openroad -version
./or yosys -V
if [[ $mode == smoke ]]; then
  mkdir -p runs tables
  ./job place gcd
  bash extra.sh snitch_serial_divider
  for n in gcd snitch_serial_divider; do
    ./route ref "$n"
    ./measure ref drt "$n"
    ./export_rc "$n"
    v2/stop "$n"
    cmp "runs/$n/stop/edit.tcl" "$src/runs/$n/stop/edit.tcl"
    cmp "runs/$n/ref/drt.tsv" "$src/runs/$n/ref/drt.tsv"
    if [[ -s runs/$n/stop/edit.tcl ]]; then
      ./route stop "$n"
      ./measure stop drt "$n"
      cmp "runs/$n/stop/drt.tsv" "$src/runs/$n/routeopt/drt.tsv"
      cmp "runs/$n/stop/drt.tree" "$src/runs/$n/routeopt/drt.tree"
    fi
  done
  echo 'PASS: GCD and Divider physical smoke test.'
  exit 0
fi
python3 -c 'import numpy'
bash rerun.sh
bash v2/run.sh
mapfile -t cases < tasklist
bash external/run.sh "${cases[@]}"
bash external/route.sh "${cases[@]}"
python3 external/hill.py
bash external/hill_route.sh "${cases[@]}"
python3 external/check_tie.py
python3 external/tie_control.py
python3 dsize/driver.py
bash dsize/route.sh "${cases[@]}"
recompute
python3 "$top/summary.py"
cmp iseda2027-compare/per_design.csv "$src/iseda2027-compare/per_design.csv"
echo 'PASS: rebuilt physical study and matched the reference per-design table.'
