#!/usr/bin/env python3
"""find_negative_definitions.py <glossary>

Recall aid for the form of a definition in shared/glossary-format.md, which
follows ISO 704 (Terminology work: Principles and methods). A definition
states what the concept is, not what it is not (ISO 704:2009, 6.5.4). This
detector lists each definition with a first sentence that starts with "not",
"no", or "non-", after an optional article, or that contains "other than".

The definition is the Definition cell of a concept table, or the text after
the term of a list entry `- **term**: ...` up to a line that starts with API:,
Code:, Avoid:, or Source:. The detector reads the part of the definition
before the first "Note:", without code spans. It prints one finding per definition,
in the format of print_rows.scan_glossary_tables:

    <glossary>:<line>\\tnegative-definition\\t<term>\\t<definition>

This detector lists WARNINGS, not verdicts. An opposite concept can have a
negative definition (ISO 704:2009, 6.5.4), so the caller must decide for each finding whether it is a
violation.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, read_definitions, statement  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('negative-definition',)

NEGATIVE_RE = re.compile(r'^(?:not|no|non-)\b|\bother than\b', re.IGNORECASE)


def find(text):
    """Return the findings of the negative definitions."""
    definitions = read_definitions(text)
    rows = []
    for line, terms, definition in definitions:
        first = re.sub(r'^(?:a|an|the)\s+', '', statement(definition)[1], flags=re.IGNORECASE)
        if NEGATIVE_RE.search(first):
            rows.append((line, KINDS[0], terms[0] if terms else '', truncate(definition, CONTEXT_CAP)))
    return f"{len(definitions)} definition(s)", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
