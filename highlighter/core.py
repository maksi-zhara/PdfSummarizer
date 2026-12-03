"""Core extraction logic: finding highlight annotations in a PDF."""

from __future__ import annotations

from dataclasses import dataclass

import pymupdf

# Colour names -> approximate RGB (0-255) as stored by common PDF readers.
# Yellow highlight is typically (1.0, 1.0, 0.0).
KNOWN_COLORS: dict[str, tuple[int, int, int]] = {
    "yellow": (255, 255, 0),
    "green": (0, 255, 0),
    "cyan": (0, 255, 255),
    "blue": (0, 0, 255),
    "pink": (255, 0, 255),
    "red": (255, 0, 0),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "white": (255, 255, 255),
    "black": (0, 0, 0),
}


@dataclass
class Highlight:
    """One highlighted snippet on a page."""

    page_number: int
    color_name: str
    color_rgb: tuple[int, int, int]
    text: str

    def __str__(self) -> str:
        return (
            f"[page {self.page_number}] ({self.color_name}) "
            f"{self.text.strip()}"
        )


def parse_color(value: str) -> tuple[int, int, int] | None:
    """Return the RGB tuple for a colour name or an 'r,g,b' literal.

    Returns None when the value is not a known name and not a valid RGB list.
    """
    if value.lower() in KNOWN_COLORS:
        return KNOWN_COLORS[value.lower()]

    parts = [p.strip() for p in value.split(",")]
    if len(parts) == 3:
        try:
            rgb = tuple(int(p) for p in parts)
        except ValueError:
            return None
        if all(0 <= c <= 255 for c in rgb):
            return rgb
    return None


def nearest_color_name(rgb: tuple[int, int, int]) -> str:
    """Pick the closest known colour name by Euclidean distance."""
    best_name, best_dist = "unknown", float("inf")
    for name, target in KNOWN_COLORS.items():
        dist = sum((a - b) ** 2 for a, b in zip(rgb, target))
        if dist < best_dist:
            best_name, best_dist = name, dist
    return best_name


def _annotation_rgb(annot) -> tuple[int, int, int] | None:
    """Extract the highlight stroke colour as an (r, g, b) 0-255 tuple."""
    colors = annot.colors
    if not colors or "stroke" not in colors:
        return None
    # PyMuPDF stores colours in 0..1 float space; convert to 0..255 ints.
    stroke = colors["stroke"]
    return tuple(round(c * 255) for c in stroke)


def extract_highlights(
    doc: pymupdf.Document,
    allowed_rgbs: set[tuple[int, int, int]] | None = None,
) -> list[Highlight]:
    """Collect highlight annotations from an open document.

    `allowed_rgbs` is the set of RGB colours to accept; None means "any".
    """
    results: list[Highlight] = []

    for page_number in range(doc.page_count):
        page = doc[page_number]
        annots = page.annots()  # may be None
        if not annots:
            continue

        for annot in annots:
            # 8 == pymupdf.PDF_ANNOT_HIGHLIGHT
            if annot.type != (8, "Highlight"):
                continue

            rgb = _annotation_rgb(annot)
            if allowed_rgbs is not None and rgb is not None and rgb not in allowed_rgbs:
                continue

            text = page.get_textbox(annot.rect).strip()
            if not text:
                continue

            color_name = nearest_color_name(rgb) if rgb else "unknown"
            results.append(
                Highlight(
                    page_number=page_number + 1,  # 1-based page numbers
                    color_name=color_name,
                    color_rgb=rgb or (0, 0, 0),
                    text=text,
                )
            )

    return results
