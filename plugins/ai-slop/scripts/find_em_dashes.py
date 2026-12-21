#!/usr/bin/env python3
"""find_em_dashes.py <file> [<file> ...]

Recall aid for **Reserve em-dashes for interruptions and appositives that need
setting off** (`G.em-dashes`). The rule counts the dash, not the character, so
an em-dash glyph and `--` in its place count toward the same density. It prints
one finding per dash, in the format of print_rows.py:

    <file>:<line>:<col>\\t<kind>\\t<context>

`<col>` is the 1-based character column, and `<context>` is the whole line,
whitespace collapsed and capped at 120 characters.

Kinds:

  - em-dash:          U+2014 outside code, i.e., outside the contents of an
                      inline code span and the lines that
                      read_lines_outside_code.py skips.
  - en-dash:          U+2013 on any line. It is a tell as a `term - gloss`
                      separator, but correct in a numeric or page range
                      (`pp. 12-18` with an en-dash), so the caller must decide.
  - hyphens-as-dash:  `--` and `---` in place of a dash: spaced (` -- `),
                      unspaced between letters (`word--word`), or the `---`
                      of LaTeX. Not matched: a command-line option
                      (`--fix`), a numeric range (`12--18`), a table
                      separator or thematic break, a run of four or more
                      hyphens (a comment banner or rule), the contents of
                      an inline code span, and the lines that
                      read_lines_outside_code.py skips: fenced code, LaTeX
                      verbatim environments, and the LaTeX comments, so the
                      ` -- ` separator in the `% GROUNDING:` comments that the
                      plugin writes never counts.

A lone hyphen or minus sign is never matched. This detector lists WARNINGS,
not verdicts. The caller must decide for each dash whether it breaks the rule, and clear an
en-dash in a range and a dash inside quoted source material or code.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files, truncate  # noqa: E402
from read_lines_outside_code import read_lines_outside_code  # noqa: E402

KINDS = ('em-dash', 'en-dash', 'hyphens-as-dash')

# Hyphens in place of a dash. A command-line option (`--fix`) fails both the
# spaced and the letter-letter test, a numeric range (`12--18`) fails the
# letter-letter test, and a run of four or more hyphens is a banner or rule,
# so none of those is matched.
HYPHENS_AS_DASH = (
    re.compile(r'(?<!-)-{3}(?!-)'),
    re.compile(r'(?<=\s)--(?=\s)'),
    re.compile(r'(?<=[A-Za-z])--(?=[A-Za-z])'),
)
SEPARATOR_LINE = re.compile(r'^[\s|:+-]+$')
CODE_SPAN = re.compile(r'`[^`]*`')


def find(path, text):
    """Return the findings of the em-dashes, of the en-dashes, and of the hyphens
    in place of a dash in the text."""
    lines = text.splitlines()
    rows = []
    for line_idx, line in enumerate(lines):
        for col_idx, ch in enumerate(line):
            if ch == '\u2013':
                rows.append((line_idx + 1, col_idx + 1, 'en-dash', truncate(line)))
    for line_idx, line, prose in read_lines_outside_code(path, text):
        if SEPARATOR_LINE.match(line):
            continue
        masked = CODE_SPAN.sub(lambda m: ' ' * len(m.group(0)), prose)
        for col_idx, ch in enumerate(masked):
            if ch == '\u2014':
                rows.append((line_idx + 1, col_idx + 1, 'em-dash', truncate(line)))
        for col_idx in sorted({m.start() for pat in HYPHENS_AS_DASH for m in pat.finditer(masked)}):
            rows.append((line_idx + 1, col_idx + 1, 'hyphens-as-dash', truncate(line)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
