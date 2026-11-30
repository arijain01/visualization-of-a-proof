#!/usr/bin/env python3
"""Put the page together: template + graph data + KaTeX stylesheet -> one HTML file.

Usage: python3 build/assemble.py build/template.html graph.json build/katex_inline.css index.html

The template contains two placeholders:
  %%KATEX_CSS%%   inside <style>, replaced by the stylesheet with embedded fonts;
  %%GRAPH_JSON%%  in `const G = %%GRAPH_JSON%%;`, replaced by the graph data.
Every "</" in the data is written as "<\\/". In JavaScript the two mean the same
string, but the escaped form stops a "</script>" inside the KaTeX output from
closing the <script> tag early.
"""
import json, sys

template, graph, css, out = sys.argv[1:5]
page = open(template, encoding="utf-8").read()
for ph in ("%%KATEX_CSS%%", "%%GRAPH_JSON%%"):
    if page.count(ph) != 1:
        raise SystemExit(f"{template}: expected exactly one {ph}")
data = json.dumps(json.load(open(graph, encoding="utf-8")), ensure_ascii=False).replace("</", "<\\/")
page = page.replace("%%KATEX_CSS%%", open(css, encoding="utf-8").read())
page = page.replace("%%GRAPH_JSON%%", data)
open(out, "w", encoding="utf-8").write(page)
print("wrote", out, len(page.encode("utf-8")), "bytes")
