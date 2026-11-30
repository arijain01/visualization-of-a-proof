#!/usr/bin/env python3
"""Make a KaTeX stylesheet with its fonts embedded, so the page works offline.

Reads katex.min.css from a KaTeX install, replaces each font file reference by the
woff2 file encoded in base64 (a "data URL"), and drops the seven font faces that
the map never uses, to keep the page smaller.

Usage: python3 build/make_katex_css.py KATEX_DIST_DIR build/katex_inline.css
KATEX_DIST_DIR is the folder containing katex.min.css, for example
node_modules/katex/dist after `npm install katex@0.16.47`.
"""
import base64, re, sys, os

dist, out_path = sys.argv[1], sys.argv[2]
css = open(os.path.join(dist, "katex.min.css"), encoding="utf-8").read()

# (family, style, weight) of the font faces the map never uses.
UNUSED = {("KaTeX_Caligraphic", "normal", "700"), ("KaTeX_Fraktur", "normal", "400"),
          ("KaTeX_Fraktur", "normal", "700"), ("KaTeX_SansSerif", "italic", "400"),
          ("KaTeX_SansSerif", "normal", "700"), ("KaTeX_Script", "normal", "400"),
          ("KaTeX_Typewriter", "normal", "400")}

def face(m):
    block = m.group(0)
    fam = re.search(r'font-family:"?(\w+)', block).group(1)
    style = re.search(r"font-style:(\w+)", block).group(1)
    wt = re.search(r"font-weight:(\d+)", block).group(1)
    if (fam, style, wt) in UNUSED:
        return ""
    woff2 = re.search(r"url\((fonts/[^)]+\.woff2)\)", block).group(1)
    data = base64.b64encode(open(os.path.join(dist, woff2), "rb").read()).decode()
    return re.sub(r"src:[^;}]+", f'src:url(data:font/woff2;base64,{data}) format("woff2")', block)

css = re.sub(r"@font-face\{[^}]*\}", face, css)
open(out_path, "w", encoding="utf-8").write(css)
print("wrote", out_path, len(css), "bytes")
