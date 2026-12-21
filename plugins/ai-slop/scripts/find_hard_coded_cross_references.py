#!/usr/bin/env python3
r"""find_hard_coded_cross_references.py <root.tex> [<root.tex> ...]

Recall aid for **Use cross-reference macros** (`L.cross-reference-macros`) of
the LaTeX rule set. A review that reads a paper section by section overlooks a
typed "Table 2" among a few hundred references. This detector reads the
sources of each root with read_latex_sources.py and prints one finding per name
(section, figure, fig., table, tab., chapter, appendix, equation, eq., listing,
algorithm, and their plurals, in any case) that a macro should print, in the
format of print_rows.py:

    <file>:<line>:<col>\t<kind>\t<context>

`<line>` and `<col>` (1-based) point at the first character of the name.
`<context>` is the source line with whitespace collapsed, capped at 120
characters.

Kinds:

  - typed-name:    a name directly before a command that prints the name
                   itself (\autoref, \Autoref, \cref, \Cref, \zcref), which
                   renders as "Section Section 3".
  - typed-number:  a name followed by a typed number ("Table 2", "section
                   3.1") or, for an appendix, a letter ("Appendix A"),
                   instead of a reference.

This detector lists WARNINGS, not verdicts. A confirmed typed-name finding is a
violation with the doubled name removed. A typed-number finding is a violation
when the label that it stands for is identifiable, and a reference to the
section or table of another paper ("Table 2 of \citet{...}") is not a
violation.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import print_rows, print_summary, truncate  # noqa: E402
from read_latex_sources import GAP, NAME_BEFORE_REF_RE, NAME_PRINTING, NAMES, NOT_REFS, read_roots  # noqa: E402

KINDS = ('typed-name', 'typed-number')

HARD_CODED_RE = re.compile(
    r'(?<![A-Za-z\\])(?:(?P<name>' + NAMES + r')' + GAP + r'\d'
    r'|(?P<app>appendix|appendices)' + GAP + r'(?-i:[A-Z])(?![A-Za-z]))',
    re.IGNORECASE)


def find(src):
    """Return the findings of the typed names and numbers in `src`."""
    found = []
    for m in NAME_BEFORE_REF_RE.finditer(src.text):
        cmd = m.group('cmd')
        if cmd not in NOT_REFS and cmd.lower() in NAME_PRINTING:
            found.append((m.start('name'), 'typed-name'))
    for m in HARD_CODED_RE.finditer(src.text):
        if not (m.group('name') or '').startswith('listing'):  # "listing 5 tools" is a verb
            found.append((m.start(), 'typed-number'))
    rows = []
    for offset, kind in found:
        line, col = src.where(offset)
        rows.append((line, col, kind, truncate(src.lines[line - 1])))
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
