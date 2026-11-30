#!/bin/sh
# Rebuild index.html from the thesis chapter.
#   Usage: ./build.sh path/to/Work_of_Kudla_Funke_Millson.tex
# Needs python3 (standard library only) and node. Run `npm install` once first.
set -e
TEX="$1"
[ -n "$TEX" ] || { echo "usage: ./build.sh CHAPTER.tex"; exit 1; }
KATEX="${KATEX:-node_modules/katex}"
export KATEX

python3 build/build_graph.py "$TEX" graph.json                         # content -> graph.json
python3 build/make_katex_css.py "$KATEX/dist" build/katex_inline.css   # KaTeX CSS + fonts
python3 build/assemble.py build/template.html graph.json build/katex_inline.css index.html
