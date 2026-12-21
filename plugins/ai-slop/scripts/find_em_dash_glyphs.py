#!/usr/bin/env python3
"""find_em_dash_glyphs.py <file> [<file> ...]

Recall aid for **Type dashes in their ASCII form in source**
(`G.em-dash-glyphs`). The review pass is an LLM reading prose, and it
undercounts glyphs. It reports "twelve em-dashes" when there are fifteen, or
misses one in a code comment. This detector is the ground truth. It reads
each file byte for byte and prints one finding per em-dash glyph (U+2014), in the
format of print_rows.py:

    <file>:<line>:<col>\\tem-dash-glyph\\t<context>

`<col>` is the 1-based character column, so two em-dashes on one line give two
findings and the count is exact. `<context>` is the whole line, whitespace
collapsed and capped at 120 characters.

Code editors never turn `-` or `--` into an em-dash, so a literal one in
Markdown, plain text, a comment, or a `.tex` file is a tell. The fix is the
ASCII form for the format: a colon, a comma, a period, or `---` in LaTeX.

This detector lists WARNINGS, not verdicts. The caller must clear a glyph
inside quoted source material or a code string or identifier before reporting.
A glyph in a *code comment* is still a tell and is meant to be reported, since
the comment is prose. The detector reads every line, fenced code and quoted
strings included, because telling a comment from a string in each language is
the job of the comment extractor in extract_repo_text.py. With the `<context>`,
the caller can decide for each glyph.

Known limitation: splitlines() consumes the Unicode line separators U+2028,
U+2029, and U+0085, so a glyph that is itself a line separator is not
reported as content.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files, truncate  # noqa: E402

KINDS = ('em-dash-glyph',)


def find(path, text):
    """Return the findings of the em-dash glyphs in the text."""
    rows = []
    for line_idx, line in enumerate(text.splitlines()):
        for col_idx, ch in enumerate(line):
            if ch == '\u2014':
                rows.append((line_idx + 1, col_idx + 1, 'em-dash-glyph', truncate(line)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
