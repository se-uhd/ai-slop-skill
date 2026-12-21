#!/usr/bin/env python3
"""find_quotes_without_the_term.py <glossary>

Recall aid for the term check of shared/glossary-format.md. The quoted
sentence of a source shows that the source uses the term. This detector
lists each Source cell with the verdict established, narrower, or broader, a
URL, and sentences in double quotes after the verdict, none of which contains
the term, a plural of it, or another term of the Term cell outside its
parentheses.

The verdict of the term check follows the label "Term check:" in the Source
cell of a row of a concept table, a table with Term as its first header
(shared/glossary-format.md, section Term check), and ends at a comma, a
period, a semicolon, or the end of the cell. A cell without the label counts
as unchecked. The detector prints one finding per cell, in the format of
print_rows.scan_glossary_tables:

    <glossary>:<line>\\tquote-without-the-term\\t<term>\\t<source cell>

This detector lists WARNINGS, not verdicts. The detector cannot tell
whether the source uses the term for the concept, so the caller must read the
evidence.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from find_verdicts_without_evidence import URL_RE  # noqa: E402
from parse_glossary import CONTEXT_CAP, EVIDENCE_VERDICTS, quotes, source_cells, term_pattern  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('quote-without-the-term',)


def find(text):
    """Return the findings of the Source cells with quotes that do not contain
    the term."""
    cells = source_cells(text)
    rows = []
    for line, names, verdict, rest, cell in cells:
        found = quotes(rest)
        if (verdict in EVIDENCE_VERDICTS and found and URL_RE.search(rest)
                and not any(term_pattern(n).search(q) for n in names for q in found)):
            rows.append((line, KINDS[0], names[0] if names else '', truncate(cell, CONTEXT_CAP)))
    return f"{len(cells)} term(s) with a Source cell", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
