#!/usr/bin/env python3
"""find_definitions_with_several_sentences.py <glossary>

Recall aid for the form of a definition in shared/glossary-format.md, which
follows ISO 704 (Terminology work: Principles and methods). A definition is
one statement, and other information goes into a note (ISO 704:2009, 6.3.2,
6.3.5, 6.4). This detector lists each definition with more than one sentence before
the first "Note:".

The definition is the Definition cell of a concept table, or the text after
the term of a list entry `- **term**: ...` up to a line that starts with API:,
Code:, Avoid:, or Source:. The detector reads the part of the definition
before the first "Note:", without code spans. It prints one finding per definition,
in the format of print_rows.scan_glossary_tables:

    <glossary>:<line>\\tdefinition-with-several-sentences\\t<term>\\t<definition>

This detector lists WARNINGS, not verdicts. The caller must decide for each finding whether it is a violation.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, read_definitions, statement  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('definition-with-several-sentences',)


def find(text):
    """Return the findings of the definitions with more than one sentence."""
    definitions = read_definitions(text)
    rows = []
    for line, terms, definition in definitions:
        head, first = statement(definition)
        if first != head:
            rows.append((line, KINDS[0], terms[0] if terms else '', truncate(definition, CONTEXT_CAP)))
    return f"{len(definitions)} definition(s)", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
