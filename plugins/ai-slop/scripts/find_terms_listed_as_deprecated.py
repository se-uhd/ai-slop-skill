#!/usr/bin/env python3
"""find_terms_listed_as_deprecated.py <glossary>

Lists each term of a glossary that the glossary also lists as deprecated. A
term of the concept tables is never also a deprecated term, not even in one
sense. When readers use a term for a neighboring concept, such as "rating"
for the score of a rating, a note of the term states the distinction
(shared/glossary-format.md). The detector reads the glossary with
parse_glossary.py and lists each deprecated term that matches a term or a
variant of one in full, such as "rating" for the terms "rating" and
"ratings". A term deprecated only in lowercase does not match a term in
capitals, such as "system" and "SYSTEM". It prints one finding per deprecated
term, at the line that lists it, in the format of
print_rows.scan_glossary_tables:

    <glossary>:<line>\\tterm-listed-as-deprecated\\t<deprecated term>\\t<terms>

`<terms>` names the terms of the concept tables that the deprecated term
matches, and the scope of the deprecated term when the glossary gives one.

Each finding is a defect, since a glossary must never list a term as deprecated.
Remove the deprecated term from the table of deprecated terms and state the
distinction in a note of the term.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_glossary import (SCOPE_CAP, merge_deprecated_terms, read_deprecated_terms,  # noqa: E402
                            read_terms, terms_listed_as_deprecated)
from print_rows import scan_glossary_tables, truncate  # noqa: E402

KINDS = ('term-listed-as-deprecated',)


def find(text):
    listed = read_deprecated_terms(text)
    entries = merge_deprecated_terms(listed)
    terms = read_terms(text)
    lines = {}
    for word, _, _, line in listed:
        lines.setdefault(word.lower(), line)
    scopes = {word: scope for word, _, scope, _ in entries}
    by_word = {}
    for word, term in terms_listed_as_deprecated(entries, terms):
        by_word.setdefault(word, []).append(f'"{term}"')
    rows = []
    for word, matched in by_word.items():
        context = f'the term{"s" * (len(matched) > 1)} {" and ".join(matched)}'
        if scopes[word]:
            context += f' ({truncate(scopes[word], SCOPE_CAP)})'
        rows.append((lines[word.lower()], KINDS[0], word, context))
    return f'{len(terms)} term(s) and {len(entries)} deprecated term(s)', rows


def main(argv):
    return scan_glossary_tables(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
