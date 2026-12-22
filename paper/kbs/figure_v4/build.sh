#!/bin/sh
# Compile Figs. 1-4 to vector PDF and 300-dpi preview PNG.
cd "$(dirname "$0")" || exit 1
B=$(mktemp -d)
for f in fig1_solving_principle fig1_solving_principle_trellis fig2_overview fig3_pattern_predictor fig4_execution_trace; do
  pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$B" "$f.tex" >"$B/$f.out" || { tail -25 "$B/$f.out"; exit 1; }
  cp "$B/$f.pdf" . && pdftoppm -r 300 -png -singlefile "$f.pdf" "$f"
done
