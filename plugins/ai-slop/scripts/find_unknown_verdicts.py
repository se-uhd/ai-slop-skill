#!/usr/bin/env python3
"""find_unknown_verdicts.py <glossary>

Recall aid for the term check of shared/glossary-format.md. This detector
lists each Source cell with a word after the label "Term check:" other than
established, narrower, broader, not established, or unchecked. Its summary
counts the cells of each verdict.

The verdict of the term check follows the label "Term check:" in the Source
cell of a row of a concept table, a table with Term as its first header
(shared/glossary-format.md, section Term check), and ends at a comma, a
period, a semicolon, or the end of the cell. A cell without the label counts
as unchecked. The detector prints one finding per cell, in the format of
print_rows.scan_glossary_tables:

    <glossary>:<line>\\tunknown-verdict\\t<term>\\t<source cell>

This detector lists WARNINGS, not verdicts. The caller must correct each
cell.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, VERDICTS, source_cells  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('unknown-verdict',)


def find(text):
    """Return the findings of the Source cells with an unknown verdict."""
    cells = source_cells(text)
    found = ', '.join(f'{v} {sum(c[2] == v for c in cells)}' for v in VERDICTS)
    rows = [(line, KINDS[0], names[0] if names else '', truncate(cell, CONTEXT_CAP))
            for line, names, verdict, _, cell in cells if verdict not in VERDICTS]
    return f"{len(cells)} term(s) with a Source cell ({found})", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
