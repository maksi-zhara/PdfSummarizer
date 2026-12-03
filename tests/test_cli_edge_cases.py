"""Tests for the CLI / file-validation edge cases.

These deliberately do NOT test the highlight extraction logic (that is covered
separately / later). They focus on:

- passing a non-PDF file (wrong content)
- passing a file with a wrong extension
- passing a non-existent path
- passing a directory
- missing / empty required arguments (the script must throw)
- --output wiring through the Output interface
"""

from __future__ import annotations

import io

import pytest

from highlighter.cli import (
    MissingArgumentError,
    PdfValidationError,
    validate_pdf_path,
    main,
)
from highlighter.outputs import (
    FileOutput,
    TerminalOutput,
    format_highlights,
    make_output,
)


# --------------------------------------------------------------------------
# validate_pdf_path edge cases
# --------------------------------------------------------------------------

def test_accepts_valid_pdf(tmp_path):
    pdf = tmp_path / "book.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    assert validate_pdf_path(str(pdf)) == str(pdf)


@pytest.mark.parametrize(
    "name, payload",
    [
        ("note.txt", b"just text, not a pdf"),
        ("image.png", b"\x89PNG\r\n\x1a\n"),
        ("archive.zip", b"PK\x03\x04"),
    ],
)
def test_non_pdf_extension_is_rejected(tmp_path, name, payload):
    """Files whose extension is not .pdf must be rejected."""
    bad = tmp_path / name
    bad.write_bytes(payload)
    with pytest.raises(PdfValidationError, match="expected a .pdf file"):
        validate_pdf_path(str(bad))


def test_uppercase_pdf_extension_accepted(tmp_path):
    """PDF readers accept .PDF; we treat the extension case-insensitively."""
    pdf = tmp_path / "Book.PDF"
    pdf.write_bytes(b"%PDF-1.4 fake")
    assert validate_pdf_path(str(pdf)) == str(pdf)


def test_file_with_no_extension_is_rejected(tmp_path):
    no_ext = tmp_path / "notes"
    no_ext.write_bytes(b"no extension here")
    with pytest.raises(PdfValidationError, match="expected a .pdf file"):
        validate_pdf_path(str(no_ext))


def test_nonexistent_path_is_rejected(tmp_path):
    missing = tmp_path / "ghost.pdf"
    with pytest.raises(PdfValidationError, match="not a file"):
        validate_pdf_path(str(missing))


def test_directory_is_rejected(tmp_path):
    """A directory named *.pdf must not be treated as a file."""
    d = tmp_path / "folder.pdf"
    d.mkdir()
    with pytest.raises(PdfValidationError, match="not a file"):
        validate_pdf_path(str(d))


def test_empty_path_raises_missing_argument():
    with pytest.raises(MissingArgumentError):
        validate_pdf_path("")


# --------------------------------------------------------------------------
# CLI: required argument handling (must throw)
# --------------------------------------------------------------------------

def test_no_arguments_raises_system_exit_2():
    """Running with no args at all must fail (argparse usage + exit 2)."""
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


def test_missing_pdf_argument_raises_system_exit_2():
    """A --color without the required positional PDF must fail."""
    with pytest.raises(SystemExit) as exc:
        main(["--color", "yellow"])
    assert exc.value.code == 2


# --------------------------------------------------------------------------
# Output interface
# --------------------------------------------------------------------------

def test_make_output_defaults_to_terminal():
    assert isinstance(make_output(None), TerminalOutput)


def test_make_output_with_path_returns_file_output():
    out = make_output("out.txt")
    assert isinstance(out, FileOutput)
    assert out.path == "out.txt"


def test_terminal_output_writes_to_provided_stream():
    buf = io.StringIO()
    TerminalOutput(stream=buf).write([])
    assert "No matching highlights found." in buf.getvalue()


def test_file_output_writes_to_disk(tmp_path):
    target = tmp_path / "out.txt"
    FileOutput(str(target)).write([])
    assert "No matching highlights found." in target.read_text()


def test_format_highlights_groups_by_page():
    from highlighter.core import Highlight

    hls = [
        Highlight(page_number=1, color_name="yellow", color_rgb=(255, 255, 0), text="hello"),
        Highlight(page_number=2, color_name="red", color_rgb=(255, 0, 0), text="world"),
    ]
    text = format_highlights(hls)
    assert "--- page 1 ---" in text
    assert "--- page 2 ---" in text
    assert "[yellow] hello" in text
    assert "[red] world" in text


def test_output_interface_is_abstract():
    """Output is an interface; instantiating it directly must fail."""
    from highlighter.outputs import Output

    with pytest.raises(TypeError):
        Output()
