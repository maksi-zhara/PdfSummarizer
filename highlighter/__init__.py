"""pdfsummarizer - extract highlighted text from PDF files."""

from .core import (
    KNOWN_COLORS,
    Highlight,
    extract_highlights,
    nearest_color_name,
    parse_color,
)
from .outputs import (
    FileOutput,
    Output,
    TerminalOutput,
    format_highlights,
    make_output,
)

__all__ = [
    "KNOWN_COLORS",
    "Highlight",
    "Output",
    "TerminalOutput",
    "FileOutput",
    "make_output",
    "format_highlights",
    "extract_highlights",
    "parse_color",
    "nearest_color_name",
]
