#!/usr/bin/env python3
"""find_coined_label_mismatches.py <glossary>

Recall aid for the term check of shared/glossary-format.md. The Source cell of
a coined term starts with "Coined:", and its verdict is "not established".
This detector lists each Source cell that starts with "Coined:" and has
another known verdict, and each cell with the verdict "not established" that
does not start with "Coined:".

The verdict of the term check follows the label "Term check:" in the Source
cell of a row of a concept table, a table with Term as its first header
(shared/glossary-format.md, section Term check), and ends at a comma, a
period, a semicolon, or the end of the cell. A cell without the label counts
as unchecked. The detector prints one finding per cell, in the format of
print_rows.scan_glossary_tables:

    <glossary>:<line>\\tcoined-label-mismatch\\t<term>\\t<source cell>

This detector lists WARNINGS, not verdicts. The caller must correct the
label or the verdict.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, VERDICTS, plain, source_cells  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('coined-label-mismatch',)

COINED_RE = re.compile(r'^Coined:', re.IGNORECASE)


def find(text):
    """Return the findings of the cells in which the label "Coined:" does not
    match the verdict."""
    cells = source_cells(text)
    rows = [(line, KINDS[0], names[0] if names else '', truncate(cell, CONTEXT_CAP))
            for line, names, verdict, _, cell in cells
            if verdict in VERDICTS and (verdict == 'not established') != bool(COINED_RE.match(plain(cell)))]
    return f"{len(cells)} term(s) with a Source cell", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
