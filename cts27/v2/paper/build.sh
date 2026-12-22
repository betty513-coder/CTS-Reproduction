#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if command -v tectonic >/dev/null; then
  tectonic --keep-logs manuscript.tex
else
  pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
  pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
fi
