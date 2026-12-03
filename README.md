# PdfSummarizer

Extract **highlighted text** from PDF files with Python, with optional color
filtering. This is the first, pure-Python milestone of a bigger project that
will later feed highlights into an AI summarizer that produces well-grouped
Markdown files for **LogSeq**.

Currently the tool just reads a PDF, finds every highlight annotation, and
prints the highlighted snippets (grouped by page). Color filtering lets you
keep only the highlights you care about.

## Requirements

- [uv](https://docs.astral.sh/uv/) (Python package + environment manager).
  The whole project runs through `uv`, so it works identically on Linux,
  macOS, and Windows.

## Setup

```bash
uv sync
```

This creates a virtual environment (`.venv/`) and installs the dependency
list from `pyproject.toml` (currently [PyMuPDF](https://pymupdf.readthedocs.io/)
for PDF parsing).

## Usage

```bash
# Extract ALL highlights from a book
uv run python extract_highlights.py book.pdf

# Only yellow highlights
uv run python extract_highlights.py book.pdf --color yellow

# Multiple colors at once
uv run python extract_highlights.py book.pdf --color yellow --color green

# A custom color given as 0-255 RGB (e.g. 0,0,255 for blue)
uv run python extract_highlights.py book.pdf --color 0,0,255

# Write the output to a file instead of the terminal
uv run python extract_highlights.py book.pdf --output highlights.md

# Help message
uv run python extract_highlights.py --help
```

### `--output <FILE>`

By default the extracted highlights are printed to the terminal. If you pass
`--output <FILE>` (short: `-o`), they are written to that file instead. Both
paths go through the same `Output` interface (see below).

### Known color names

`yellow`, `green`, `cyan`, `blue`, `pink`, `red`, `orange`, `purple`,
`white`, `black`.

Color matching is fuzzy (nearest color by distance), because PDF readers rarely
store the exact RGB you picked. If your specific highlighter shade isn't
matched well, pass it directly as RGB — e.g. your reader's "yellow" might be
`255,255,0`.

### Exit codes

| Code | Meaning                                        |
|------|------------------------------------------------|
| 0    | Highlights found and output written             |
| 1    | No matching highlights found                    |
| 2    | Bad arguments / invalid PDF path / IO error     |

## Project layout

```
extract_highlights.py   # thin CLI entry point
highlighter/            # real logic, as an importable package
  core.py               # Highlight model + extraction + color helpers
  outputs.py            # Output interface + TerminalOutput / FileOutput
  cli.py                # argument parsing, validation, orchestration
tests/                  # pytest edge-case tests
```

### Output interface

`highlighter/outputs.py` defines an abstract `Output` base class with a single
`write(highlights)` method. Two implementations ship today:

- `TerminalOutput` — prints to stdout (default)
- `FileOutput` — writes to the `--output` file

`make_output(path)` picks the right one (`None` → terminal). A future AI
component that produces a structured LogSeq Markdown file will simply add
another `Output` implementation — no changes to the CLI needed.

## Testing

```bash
uv run pytest
```

Tests cover the CLI edge cases (non-PDF files, wrong extensions, missing /
non-existent paths, directories, missing required arguments) and the `Output`
interface wiring. Extraction logic itself is intentionally not unit-tested yet
(it needs fixture PDFs and will get tests alongside the AI step).

## How it works

- `pymupdf.open(pdf)` loads the document.
- `page.annots()` gives the page's annotations; highlights are type 8
  (`Highlight`).
- Each highlight's `stroke` color decides whether it matches your filter.
- The highlighted snippet is the text inside the annotation rectangle
  (`page.get_textbox(...)`).

## Roadmap

- [x] Extract highlights from a PDF
- [x] Filter by highlight color (named or raw RGB)
- [x] Output to terminal or file (`--output`), behind an `Output` interface
- [x] CLI edge-case tests
- [ ] Group highlights logically (by page, section, theme)
- [ ] AI step that turns highlights into a well-structured `.md` file for
      LogSeq (as a new `Output` implementation)
- [ ] Cross-platform (Windows) support — already covered by using `uv`
