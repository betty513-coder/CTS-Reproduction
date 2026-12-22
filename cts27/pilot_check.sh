#!/bin/bash
set -eu
cd "$(dirname "$0")"
./sense s38584 cts grt
./fast s38584
python3 refine.py s38584
./verify pre s38584
