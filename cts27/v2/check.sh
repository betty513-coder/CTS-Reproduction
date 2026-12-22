#!/bin/bash
# No physical databases or external packages are required for this reanalysis.
set -euo pipefail
cd "$(dirname "$0")/.."
bash check_results.sh
if [[ -x /usr/bin/tclsh ]]; then /usr/bin/tclsh v2/test_limits.tcl; else tclsh v2/test_limits.tcl; fi
python3 v2/results.py
python3 v2/choose.py
python3 v2/stop_first.py
python3 v2/engine_audit.py
python3 v2/report_v2.py
