#!/usr/bin/env python3
"""find_non_ascii_glyphs.py <file> [<file> ...]

Recall aid for **Type arrows, quotes, and ellipses in ASCII**
(`G.ascii-glyphs`). The review pass is an LLM reading prose, and it
undercounts glyphs. This detector reads each file byte for byte and prints
one finding per glyph, in the format of print_rows.py:

    <file>:<line>:<col>\\t<kind>\\t<context>

`<col>` is the 1-based character column, so two glyphs on one line give two
findings and the count is exact. `<context>` is the whole line, whitespace
collapsed and capped at 120 characters.

Kinds (the codepoint -> kind map in GLYPHS is the authoritative list):

  - arrow:              U+2192 and the rest of the family (U+2190, U+2194,
                        U+21D2, U+21D0, U+21D4). Writers type `->`.
  - curly-quote:        U+2018, U+2019, U+201C, U+201D, and the low-9 forms
                        U+201A and U+201E. Text editors produce straight
                        quotes, so a curly quote was pasted in.
  - ellipsis:           U+2026, typed as `...`.
  - non-breaking-space: U+00A0, typed as a normal space, or as `~` in
                        LaTeX. A literal one is a paste artifact.

This detector lists WARNINGS, not verdicts. The caller must clear a glyph
inside quoted source material or a code string or identifier before reporting.
A glyph in a *code comment* is still a tell, since the comment is prose. The
scan reads every line, fenced code and quoted strings included, because telling
a comment from a string in each language is the job of the comment extractor in
extract_repo_text.py.

Known limitation: splitlines() consumes the Unicode line separators U+2028,
U+2029, and U+0085, so a glyph that is itself a line separator is not
reported as content.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files, truncate  # noqa: E402

# Codepoint -> kind. Adding a glyph to a kind is a one-line edit here.
GLYPHS = {
    '\u2192': 'arrow', '\u2190': 'arrow', '\u2194': 'arrow',
    '\u21d2': 'arrow', '\u21d0': 'arrow', '\u21d4': 'arrow',
    '\u2018': 'curly-quote', '\u2019': 'curly-quote',
    '\u201c': 'curly-quote', '\u201d': 'curly-quote',
    '\u201a': 'curly-quote', '\u201e': 'curly-quote',
    '\u2026': 'ellipsis',
    '\u00a0': 'non-breaking-space',
}
KINDS = ('arrow', 'curly-quote', 'ellipsis', 'non-breaking-space')


def find(path, text):
    """Return the findings of the glyphs of GLYPHS in the text."""
    rows = []
    for line_idx, line in enumerate(text.splitlines()):
        for col_idx, ch in enumerate(line):
            kind = GLYPHS.get(ch)
            if kind:
                rows.append((line_idx + 1, col_idx + 1, kind, truncate(line)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
