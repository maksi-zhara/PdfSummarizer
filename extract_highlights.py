#!/usr/bin/env python3
"""Thin command-line entry point for pdfsummarizer.

Run with:  uv run python extract_highlights.py <pdf> [options]

The real logic lives in the ``highlighter`` package; this file only delegates
to it so the tool can be invoked as a plain script.
"""

from __future__ import annotations

import sys

from highlighter.cli import main

if __name__ == "__main__":
    sys.exit(main())
