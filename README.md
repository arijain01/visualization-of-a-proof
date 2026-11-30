# visualization of a proof

An interactive map of which results in a long mathematical proof depend on which, for readers who want to follow or check the argument one step at a time.

## Why I built it

In a long proof it is hard to keep track of what a theorem actually rests on: the key input may be a lemma forty pages earlier, a computation buried inside another proof, or a result cited from another paper. I wanted a page where every result is a tile, the dependencies are arrows, and each result has a short proof story next to it. I also wanted to learn how to use AI to build expositions that are visually easier to track and to verify.

The map covers Chapter 3 of my PhD thesis, on the work of Kudla, Funke and Millson: theta series of signature (3,1), their Fourier coefficients, and integer-valued modular symbols. The full thesis is here: [[LINK TO THESIS]](https://www.math.mcgill.ca/darmon/theses/jain/arihant-thesis.pdf). Only the third chapter is in this map.

## Demo

**Live page:** [[LINK TO GITHUB PAGES]](https://arijain01.github.io/visualization-of-a-proof/

Or download `index.html` and open it in any browser. It is one self-contained file and works offline.

| Focus view | All results view |
|---|---|
| ![Focus view: one result with what it needs and what uses it](docs/focus-view.png) | ![All results view: the whole chapter as a graph](docs/all-results-view.png) |

## How it works

- **Each result is a tile.** The map has 19 tiles: 15 results from the chapter (theorems, propositions, lemmas, and computations that the text proves inside another proof) and 4 results cited from other sources.
- **Arrows show use.** An arrow from A to B means B uses A. There are three kinds: *uses* (needed in a proof), *cites* (taken from another paper) and *motivates* (context, not logically needed).
- **Two views.** *Focus* shows one result: what it needs, a numbered proof story, the definitions it uses, and what uses it. Each step has a plain-language line, then a technical line, then buttons that jump to the results that step uses. *All results* shows the whole chapter as a graph.
- **Yellow "worth re-checking" boxes** mark 15 places where the thesis text looked inconsistent while the map was being made: possible typos, sign conventions and missing factors. They are questions to verify, not confirmed errors.
- **Technically:** the content is written by hand as Python data, the LaTeX is rendered to HTML with KaTeX at build time, and everything (data, fonts, script) is placed in one static HTML file with no network requests. See [docs/how-it-was-built.md](docs/how-it-was-built.md).

## Status and limitations

- **Status:** ongoing.
- **Not automated.** I made this by reading the chapter, not by running a program over it. The goal was to learn to use AI to create expositions that are visually easier to track and verify, so the tiles, arrows and proof stories were written in conversation with an AI assistant, working from the thesis source.
- **Dependencies were entered by hand**, not extracted automatically. An error in the hand-entered graph is an error in the map, so check it against the thesis.
- **AI-assisted text.** The proof stories were drafted with AI help. Check a step against the thesis before relying on it.
- **Not tested with readers.** I have not yet tested whether readers understand the proof faster with it.
- **One chapter, one paper.** The content lives inside `build/build_graph.py`, so mapping a new paper means editing Python, not filling in a simple file.
- **Rebuilding needs the thesis source.** The build looks up each result in the chapter's `.tex` file to record its line number. That file is not in this repository; the finished page does not need it.

## Next steps

- **Generate these maps automatically from a paper's text.** This connects directly to my next project.
- Move the content out of Python into a plain data file (for example YAML), so that a new paper can be mapped without touching code.
- Test the map with a few readers and see whether it helps them.

## Rebuilding the page

You only need this to change the map; to view it, just open `index.html`.

```sh
npm install                                  # installs KaTeX 0.16.47, used only at build time
./build.sh path/to/Work_of_Kudla_Funke_Millson.tex
```

This needs Python 3 (standard library only) and Node.js. It regenerates `graph.json` and `index.html`. With the thesis source used here, the rebuild reproduces the published `index.html` byte for byte.

## Files

| Path | What it is |
|---|---|
| `index.html` | The finished page: open it, or serve it with GitHub Pages. |
| `graph.json` | The map as data: tiles, arrows, proof stories, definitions, positions. Generated. |
| `build/build_graph.py` | The hand-written content, plus checks, LaTeX rendering and layout. Writes `graph.json`. |
| `build/template.html` | The page's layout, styles and JavaScript, with two placeholders. |
| `build/make_katex_css.py` | Makes the KaTeX stylesheet with its fonts embedded, for offline use. |
| `build/assemble.py` | Fills the template's placeholders and writes `index.html`. |
| `build.sh` | Runs the three steps in order. |
| `docs/` | Screenshots and the technical write-up. |
