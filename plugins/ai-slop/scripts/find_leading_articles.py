#!/usr/bin/env python3
"""find_leading_articles.py <glossary>

Recall aid for the form of a definition in shared/glossary-format.md, which
follows ISO 704 (Terminology work: Principles and methods). A definition
starts with its superordinate concept, and the article is implied (ISO
704:2009, 6.3.2). This detector lists each definition that starts with "a",
"an", or "the", in any case.

The definition is the Definition cell of a concept table, or the text after
the term of a list entry `- **term**: ...` up to a line that starts with API:,
Code:, Avoid:, or Source:. The detector reads the part of the definition
before the first "Note:", without code spans. It prints one finding per definition,
in the format of print_rows.scan_glossary_tables:

    <glossary>:<line>\\tleading-article\\t<term>\\t<definition>

This detector lists WARNINGS, not verdicts. The caller must decide for each finding whether it is a violation.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, read_definitions, statement  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('leading-article',)

ARTICLE_RE = re.compile(r'^(?:a|an|the)\s', re.IGNORECASE)


def find(text):
    """Return the findings of the definitions that start with an article."""
    definitions = read_definitions(text)
    rows = [(line, KINDS[0], terms[0] if terms else '', truncate(definition, CONTEXT_CAP))
            for line, terms, definition in definitions if ARTICLE_RE.match(statement(definition)[1])]
    return f"{len(definitions)} definition(s)", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
