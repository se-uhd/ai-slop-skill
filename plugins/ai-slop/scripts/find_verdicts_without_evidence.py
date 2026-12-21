#!/usr/bin/env python3
"""find_verdicts_without_evidence.py <glossary>

Recall aid for the term check of shared/glossary-format.md. A verdict of
established, narrower, or broader names its source. This detector lists each
Source cell with one of these verdicts and without a URL or without a sentence
in double quotes after the verdict.

The verdict of the term check follows the label "Term check:" in the Source
cell of a row of a concept table, a table with Term as its first header
(shared/glossary-format.md, section Term check), and ends at a comma, a
period, a semicolon, or the end of the cell. A cell without the label counts
as unchecked. The detector prints one finding per cell, in the format of
print_rows.scan_glossary_tables:

    <glossary>:<line>\\tverdict-without-evidence\\t<term>\\t<source cell>

This detector lists WARNINGS, not verdicts. The caller must add the evidence
or change the verdict.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, EVIDENCE_VERDICTS, quotes, source_cells  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('verdict-without-evidence',)

URL_RE = re.compile(r'https?://', re.IGNORECASE)


def find(text):
    """Return the findings of the verdicts without a URL or a quoted sentence."""
    cells = source_cells(text)
    rows = [(line, KINDS[0], names[0] if names else '', truncate(cell, CONTEXT_CAP))
            for line, names, verdict, rest, cell in cells
            if verdict in EVIDENCE_VERDICTS and (not quotes(rest) or not URL_RE.search(rest))]
    return f"{len(cells)} term(s) with a Source cell", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
