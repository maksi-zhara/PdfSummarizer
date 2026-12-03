"""Output abstraction for extracted highlights.

The CLI does not print anything itself: it builds a formatted text block and
hands it to an :class:`Output`. Two implementations ship today:

- :class:`TerminalOutput` — writes to ``sys.stdout`` (default).
- :class:`FileOutput` — writes to a file path given via ``--output``.

Later an AI component will add another implementation that turns the same
highlights into a structured Markdown block for LogSeq; it just has to
implement the same :class:`Output` interface.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from typing import TextIO

from .core import Highlight


class Output(ABC):
    """Abstract sink for formatted highlight output."""

    @abstractmethod
    def write(self, highlights: Sequence[Highlight]) -> None:
        """Emit the given highlights (as formatted text) to this sink."""


def format_highlights(highlights: Sequence[Highlight]) -> str:
    """Render highlights as human-readable text grouped by page.

    This is shared by every :class:`Output` implementation so the layout stays
    consistent, regardless of where the result goes.
    """
    if not highlights:
        return "No matching highlights found."

    lines: list[str] = [f"Found {len(highlights)} highlight(s):", ""]
    current_page: int | None = None
    for hl in highlights:
        if hl.page_number != current_page:
            current_page = hl.page_number
            lines.append(f"--- page {current_page} ---")
        lines.append(f"[{hl.color_name}] {hl.text.strip()}")
        lines.append("")
    return "\n".join(lines)


class TerminalOutput(Output):
    """Write the formatted highlights to a text stream (default stdout)."""

    def __init__(self, stream: TextIO | None = None) -> None:
        self._stream: TextIO = stream if stream is not None else sys.stdout

    def write(self, highlights: Sequence[Highlight]) -> None:
        self._stream.write(format_highlights(highlights))
        self._stream.write("\n")


class FileOutput(Output):
    """Write the formatted highlights to a file (via ``--output``)."""

    def __init__(self, path: str, encoding: str = "utf-8") -> None:
        self.path = path
        self.encoding = encoding

    def write(self, highlights: Sequence[Highlight]) -> None:
        text = format_highlights(highlights)
        with open(self.path, "w", encoding=self.encoding) as handle:
            handle.write(text)
            handle.write("\n")


def make_output(output_path: str | None) -> Output:
    """Build the right :class:`Output` for the given CLI option.

    ``None`` -> terminal; otherwise a :class:`FileOutput` for that path.
    This is the seam where a future AI/Markdown output will be added.
    """
    if output_path is None:
        return TerminalOutput()
    return FileOutput(output_path)
