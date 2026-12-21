#!/usr/bin/env python3
"""find_circular_definitions.py <glossary>

Recall aid for the form of a definition in shared/glossary-format.md, which
follows ISO 704 (Terminology work: Principles and methods). This detector
lists each circular definition (ISO 704:2009, 6.5.2):

  - a definition with its term or a variant of it in its first sentence,
    an inner circle, and
  - two definitions, each with the term of the other in its first sentence,
    an outer circle that the substitution test reveals (ISO 704:2009, 6.3.4).
    The term column of such a finding contains both terms.

A term inside a longer glossary term that contains it, such as "release" in
"release tag", does not count.

The definition is the Definition cell of a concept table, or the text after
the term of a list entry `- **term**: ...` up to a line that starts with API:,
Code:, Avoid:, or Source:. The detector reads the part of the definition
before the first "Note:", without code spans. It prints one finding per definition,
in the format of print_rows.scan_glossary_tables:

    <glossary>:<line>\\tcircular-definition\\t<term>\\t<definition>

This detector lists WARNINGS, not verdicts. Two definitions can name each
other without a circle when each also states its own delimiting
characteristics, so the caller must apply the substitution test to each finding.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import CONTEXT_CAP, mentions, read_definitions, statement  # noqa: E402
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('circular-definition',)


def find(text):
    """Return the findings of the definitions that contain their own term, and of
    the pairs of definitions that contain the term of the other."""
    definitions = read_definitions(text)
    firsts = [(line, terms, statement(definition)[1], definition) for line, terms, definition in definitions]
    glossary_terms = list(dict.fromkeys(t for _, terms, _ in definitions for t in terms))
    rows = []
    for a, (line, terms, first, definition) in enumerate(firsts):
        context = truncate(definition, CONTEXT_CAP)
        if terms and mentions(first, terms, glossary_terms):
            rows.append((line, KINDS[0], terms[0], context))
        for _, other_terms, other_first, _ in firsts[a + 1:]:
            if (terms and other_terms and set(terms).isdisjoint(other_terms)
                    and mentions(first, other_terms, glossary_terms)
                    and mentions(other_first, terms, glossary_terms)):
                rows.append((line, KINDS[0], f'{terms[0]} / {other_terms[0]}', context))
    return f"{len(definitions)} definition(s)", rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
