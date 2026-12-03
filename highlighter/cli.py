"""Command-line interface: argument parsing, validation and orchestration."""

from __future__ import annotations

import argparse
import os
import sys
from typing import Sequence

import pymupdf

from .core import KNOWN_COLORS, Highlight, extract_highlights, parse_color
from .outputs import Output, make_output


class MissingArgumentError(argparse.ArgumentError):
    """Raised when a required argument is missing.

    Subclassing ``argparse.ArgumentError`` keeps argparse behaviour (usage +
    exit 2) while letting tests assert a specific exception type.
    """


class PdfValidationError(Exception):
    """Raised when the PDF path is invalid (not a file, wrong extension, ...).

    The CLI catches this and prints a clean message before exiting with code 2.
    """


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pdfsummarizer",
        description=(
            "Extract highlighted text from a PDF and print it to the terminal "
            "or write it to a file."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Known colour names: " + ", ".join(sorted(KNOWN_COLORS)) + "\n"
            "You can also pass a colour as three 0-255 RGB numbers, e.g. "
            "255,255,0 for yellow."
        ),
    )

    parser.add_argument(
        "pdf",
        metavar="PDF",
        type=validate_pdf_path,
        help="Path to the PDF file (must exist and end in .pdf).",
    )

    parser.add_argument(
        "-c",
        "--color",
        action="append",
        dest="colors",
        metavar="COLOR",
        help=(
            "Only keep highlights of this colour. May be repeated. "
            "By default all highlight colours are kept."
        ),
    )

    parser.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help=(
            "Write the extracted highlights to FILE instead of the terminal. "
            "The parent directory (if any) must exist."
        ),
    )

    return parser


def validate_pdf_path(path: str) -> str:
    """Validate that ``path`` looks like a readable PDF.

    Raises :class:`PdfValidationError` (or :class:`MissingArgumentError`)
    when it does not. This is the ``type=`` hook for the ``pdf`` argument.
    """
    if not path:
        action = argparse.Action(["--pdf"], "pdf")
        raise MissingArgumentError(action, "empty")

    if not os.path.isfile(path):
        raise PdfValidationError(
            f"not a file or does not exist: {path!r}"
        )

    ext = os.path.splitext(path)[1].lower()
    if ext != ".pdf":
        raise PdfValidationError(
            f"expected a .pdf file, got {ext or 'no extension'!r}: {path!r}"
        )
    return path


def resolve_allowed_colors(
    raw_colors: Sequence[str] | None,
) -> set[tuple[int, int, int]] | None:
    """Turn the ``--color`` values into a set of RGB tuples.

    Returns None when no colours were requested (means "any"). Raises
    :class:`ValueError` on an unknown colour.
    """
    if not raw_colors:
        return None

    allowed: set[tuple[int, int, int]] = set()
    for raw in raw_colors:
        rgb = parse_color(raw)
        if rgb is None:
            raise ValueError(
                f"unknown colour {raw!r}. Use a known name or r,g,b."
            )
        allowed.add(rgb)
    return allowed


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point. Returns the process exit code."""
    parser = build_parser()
    # argparse already prints usage + exits 2 when the required positional is
    # missing. Our validate_pdf_path hook raises PdfValidationError for bad
    # paths; catch it here so we print a clean message instead of a traceback.
    try:
        args = parser.parse_args(argv)
    except PdfValidationError as exc:
        parser.error(str(exc))
        return 2  # unreachable: parser.error raises SystemExit(2)

    # --- resolve colours -------------------------------------------------
    try:
        allowed_rgbs = resolve_allowed_colors(args.colors)
    except ValueError as exc:
        parser.error(str(exc))
        # unreachable: parser.error raises SystemExit(2)
        return 2

    # --- open + extract --------------------------------------------------
    try:
        doc = pymupdf.open(args.pdf)
    except Exception as exc:  # noqa: BLE001 - surface any open failure
        print(f"error: could not open {args.pdf!r}: {exc}", file=sys.stderr)
        return 2

    try:
        highlights: list[Highlight] = extract_highlights(doc, allowed_rgbs)
    finally:
        doc.close()

    # --- output ----------------------------------------------------------
    output: Output = make_output(args.output)
    try:
        output.write(highlights)
    except OSError as exc:
        print(
            f"error: could not write output {args.output!r}: {exc}",
            file=sys.stderr,
        )
        return 2

    if not highlights:
        return 1
    return 0
