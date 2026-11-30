# How the map was built

This note explains how the theorem map is put together, for anyone who wants to change it or map another paper. The short version: the content is written by hand, a Python script checks it and renders the mathematics, and a second step packs everything into one HTML file.

## The pipeline

```
thesis chapter (.tex) ──┐
                        ├─> build/build_graph.py ──> graph.json ──┐
hand-written content ───┘                                         │
                                                                  ├─> build/assemble.py ──> index.html
KaTeX (npm) ──> build/make_katex_css.py ──> katex_inline.css ─────┤
                                                                  │
build/template.html (layout, styles, JavaScript) ─────────────────┘
```

`./build.sh CHAPTER.tex` runs the three scripts in this order.

## Step 1: the content and `graph.json`

**Where the content lives.** Everything a reader sees is written by hand inside `build/build_graph.py`, in three blocks:

- `D`, the glossary: 20 terms such as "Symmetric space B(V)" or "Proper length m", each with a one-line explanation.
- `T`, the tiles, made by calls to `tile(...)`. Each tile has an id, a label, a kind (`thm`, `prop`, `lemma`, `impl` for a result proved inside another proof, `ext` for a cited result), its section, a short piece of thesis text used to find it (the *anchor*), a plain-language summary, a technical statement, the glossary terms it uses, a list of proof steps, and an optional list of "worth re-checking" notes. Each proof step, made with `S(plain, tech, uses)`, has a plain line, a technical line and the ids of the tiles it uses.
- `E`, the arrows: `(from, to, kind, reason)`, where kind is `uses`, `cites` or `motivates`, and the reason is the short phrase shown on the arrow's tile.

Mathematics is written as LaTeX between `$...$` (inline) or `$$...$$` (displayed).

**What the script does with it.**

1. **Finds each result in the thesis.** For each tile it searches the `.tex` file for the anchor text and records the line number, which the page shows as "LINE 744". Text between `\iffalse` and `\fi` is ignored, so commented-out drafts are never matched. If an anchor is not found, the build stops. This catches tiles that no longer match the thesis after an edit.
2. **Checks the references.** Every arrow, every step's `uses` and every glossary key must point to something that exists. The arrows must also contain no cycle, since "A uses B uses A" would be a mistake and would break the layout. Any failure stops the build with a message.
3. **Renders the mathematics.** All 387 LaTeX snippets are collected and sent to KaTeX in a single call to Node.js, which turns each one into HTML. Doing this at build time means the page needs no JavaScript maths library and no network access, and a LaTeX mistake is caught when building, not when a reader opens the page. Any KaTeX error stops the build. Plain text around the maths is HTML-escaped.
4. **Lays out the graph.** The *All results* view places tiles in columns, with arrows going left to right. This is a standard layered-graph layout:
   - a tile's column is the length of the longest chain of chapter results leading to it;
   - a tile that nothing in the chapter feeds into is moved right, to sit just before the first result that uses it;
   - cited results go one column before whatever cites them;
   - within each column, tiles start in the order they appear in the thesis, then are reordered ten times by the average position of their neighbours (the "barycentre" heuristic), sweeping alternately left-to-right and right-to-left, which reduces crossing arrows.
5. **Writes `graph.json`**, containing the tiles with their positions, the arrows and the glossary.

## Step 2: offline fonts, `make_katex_css.py`

KaTeX's HTML needs KaTeX's stylesheet and fonts. Normally these are separate files fetched over the network. To keep the page a single file that works offline, this script reads `katex.min.css`, replaces each font reference with the font file itself, encoded as text (a base64 *data URL*), and drops the seven font faces the map never uses (Fraktur, Script, Typewriter, and some bold and italic variants). The result is about 260 KB.

## Step 3: one file, `assemble.py`

`build/template.html` is the page itself: HTML, CSS and about 160 lines of plain JavaScript, with no framework. It has two placeholders:

- `%%KATEX_CSS%%` inside the `<style>` element, replaced by the stylesheet from step 2;
- `%%GRAPH_JSON%%` in the line `const G = %%GRAPH_JSON%%;`, replaced by the contents of `graph.json`.

One detail matters here. The data contains HTML, and a browser ends a `<script>` element at the first `</script>` it sees, even inside a JavaScript string. So every `</` in the data is written as `<\/`. JavaScript reads the two the same way, but the browser no longer mistakes it for the end of the script.

The finished `index.html` is about 1 MB, mostly fonts and pre-rendered maths, and makes no network requests.

## How the page behaves

- **Navigation uses the address bar.** The page shows the tile named after the `#` in the address (for example `index.html#thmInv`), and `#all` shows the whole map. So the browser's Back button retraces your steps, and any tile can be linked to directly.
- **Focus view** lists the tile's direct inputs and outputs, and counts all results that feed into it, directly or not. A small overview map highlights them in blue (needed) and orange (used by).
- **All results view** draws the arrows as curves in an SVG layer over the grid of tiles, and redraws them when the window is resized. Hovering a tile highlights everything it needs and everything that uses it.
- **Filters** hide cited results and *motivates* arrows; the counts and highlights respect the filters.
- **The "How to use" guide** opens on the first visit. Its closed state is remembered in the browser's local storage, which is skipped silently if the browser blocks it.
- **Dark mode** follows the system setting.

## How the content was made

The map was made by working through the chapter, not by a program reading it. The tiles, arrows, proof stories and re-checking notes were written in a conversation with an AI assistant (Claude), working from the thesis source, with me deciding what to include, how detailed each level should be, and how the page should look. The assistant wrote the build scripts and the page in the same conversation.

So the structure of the map, and any mistake in it, comes from that reading, not from automatic extraction. The anchors and the checks in step 1 guarantee that every tile points at a real place in the thesis and that the graph is consistent. They do not guarantee that a proof story is correct.

## Checks performed

- A full rebuild from the thesis source reproduces the published `index.html` and `graph.json` byte for byte.
- In a headless Chrome browser the page loads with no JavaScript errors and no KaTeX rendering errors, and the *All results* view draws all 19 tiles and 24 arrows.

## Mapping another paper

At present this means editing `build/build_graph.py`: replace the `D`, `T` and `E` blocks with the new paper's content, keeping the same structure, and run `./build.sh` on the new paper's `.tex` file. The section names and colours, and the opening tile, are set in `build/template.html` for this chapter and would need changing too. Moving the content into a plain data file is the first planned improvement.
