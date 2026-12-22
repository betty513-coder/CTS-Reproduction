#!/bin/bash
# Start the full experiment in a clean sibling of the delivered directory.
set -euo pipefail
cd "$(dirname "$0")"
test -r ../flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
dst=$(mktemp -d ../cts27-repeat-XXXXXX)
cp -a inputs *.tcl *.py *.sh or export_rc fast job measure optimize physical route sense tasklist verify "$dst"/
echo "Working directory $(realpath "$dst")"
cd "$dst"
bash rerun.sh
python3 report.py
