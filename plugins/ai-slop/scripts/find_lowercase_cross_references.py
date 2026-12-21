#!/usr/bin/env python3
r"""find_lowercase_cross_references.py <root.tex> [<root.tex> ...]

Recall aid for **Capitalize cross-references**
(`S.capitalize-cross-references`) of the scientific rule set. A review that
reads a paper section by section overlooks one lowercase "section~\ref" among
a few hundred references. This detector reads the sources of each root with
read_latex_sources.py and prints one finding per lowercase name (section, figure,
fig., table, tab., chapter, appendix, equation, eq., listing, algorithm, and
their plurals) directly before a reference that does not print a name, as in
"section~\ref{...}", in the format of print_rows.py:

    <file>:<line>:<col>\tlowercase-cross-reference\t<context>

`<line>` and `<col>` (1-based) point at the first character of the name.
`<context>` is the source line with whitespace collapsed, capped at 120
characters.

This detector lists WARNINGS, not verdicts. A confirmed finding is a violation with
the capitalized name as its suggested change. The name that \autoref prints
comes from the \...autorefname macros, which the detector does not read, so
their capitalization is not checked.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import print_rows, print_summary, truncate  # noqa: E402
from read_latex_sources import NAME_BEFORE_REF_RE, NAME_PRINTING, NOT_REFS, read_roots  # noqa: E402

KINDS = ('lowercase-cross-reference',)


def find(src):
    """Return the findings of the lowercase names before a reference in `src`."""
    rows = []
    for m in NAME_BEFORE_REF_RE.finditer(src.text):
        cmd = m.group('cmd')
        if cmd in NOT_REFS or cmd.lower() in NAME_PRINTING or not m.group('name')[0].islower():
            continue
        line, col = src.where(m.start('name'))
        rows.append((line, col, KINDS[0], truncate(src.lines[line - 1])))
    return rows


def main(argv):
    sources = read_roots(argv)
    if sources is None:
        return 2
    counts = dict.fromkeys(KINDS, 0)
    for src in sources:
        print_rows(src.shown, find(src), counts)
    return print_summary(len(sources), len(argv) - 1, counts, 'root')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
