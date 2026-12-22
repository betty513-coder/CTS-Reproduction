#!/bin/bash
# This is the only entry point required to rebuild both physical studies.
set -euo pipefail
cd "$(dirname "$0")/.."
test -r ../flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
dst=$(mktemp -d ../cts27-guard-XXXXXX)
echo "New directory $(realpath "$dst")"
cp -a inputs *.tcl *.py *.sh or export_rc fast job measure optimize physical route sense tasklist verify "$dst"/
mkdir -p "$dst/v2"
find v2 -maxdepth 1 -type f ! -name '*.zip' ! -name '*.sha256' ! -name '*.html' -exec cp -p {} "$dst/v2/" \;
cd "$dst"
# Use the local wrapper in this new copy only.
printf '%s\n' '#!/bin/bash' 'cd "$(dirname "$0")"' 'exec v2/or "$@"' >or
chmod +x or
bash rerun.sh
bash v2/run.sh
