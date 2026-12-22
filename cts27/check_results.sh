#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 analyze.py --strict
python3 branches.py
python3 audit.py
python3 extend.py
python3 report.py
