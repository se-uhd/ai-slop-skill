#!/usr/bin/env python3
"""find_quantifiers_used_as_pronouns.py <file> [<file> ...]

Recall aid for **Attach the noun to a quantifier used as a pronoun**
(`G.bare-quantifiers`). The review pass is an LLM reading prose, and a
sentence-initial "Both work" reads as fluently as "This shows". This detector
lists every quantifier that stands for a noun, so the reviewer applies the
criteria of the rule to each one. It prints one finding per quantifier, in the
format of print_rows.py:

    <file>:<line>:<col>\\tquantifier-used-as-pronoun\\t<context>

`<col>` is the 1-based column of the quantifier, and `<context>` is the whole
line, whitespace collapsed and capped at 120 characters.

The detector lists:

  - a sentence-initial quantifier (Both, Neither, Either, Each, None, All,
    Some, Most, Several, Many, Few) followed directly by a verb, under the
    verb test of detect_verbs.py. After Neither, Either, Each, and None, a
    lowercase -s word counts as a verb ("Each requires"), and after a plural
    quantifier the lists stay closed ("Both files"). A quantifier followed by
    its noun ("Neither file is") or by "of" ("None of the reports") is
    anchored and is not listed.
  - each, both, either, or neither after another word at the end of a clause,
    that is, before a comma, a period, a semicolon, a colon, a question mark,
    an exclamation mark, or a closing parenthesis ("write a comment for
    each."). Either and neither are adverbs after a word that is not a
    preposition ("It does not pass either.") and are not listed then, and a
    quantifier after and, or, but, or nor ("the scan, the review, or both.")
    is not listed.

This detector lists WARNINGS, not verdicts. The caller must apply the
criteria of the rule before reporting. It skips the lines that
read_lines_outside_code.py skips: fenced code, LaTeX comments, and the LaTeX
verbatim environments.

Known limitation: a quantifier at the end of a clause is found only before a
punctuation mark, so one at the end of a hard-wrapped line without a mark is
not listed. "each" after a measure ("three lines each") is listed, and the
reviewer clears it.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from detect_verbs import PREPOSITIONS, pronoun_before_verb_re, verb_fits  # noqa: E402
from print_rows import scan_files, truncate  # noqa: E402
from read_lines_outside_code import read_lines_outside_code  # noqa: E402

KINDS = ('quantifier-used-as-pronoun',)

QUANTIFIERS = ('Both', 'Neither', 'Either', 'Each', 'None', 'All', 'Some', 'Most',
               'Several', 'Many', 'Few')
QUANTIFIER_RE = pronoun_before_verb_re(QUANTIFIERS)
# each, both, either, or neither used as a pronoun at the end of a clause
# ("write a comment for each."). Either and neither count only after a
# preposition, because elsewhere they are adverbs ("It does not pass either.").
CLAUSE_END_QUANTIFIER_RE = re.compile(
    r'\b(?P<before>[A-Za-z]+)\s+(?P<q>each|both|either|neither)(?=["\'`*_\]]*[.,;:!?)])'
)
CONJUNCTIONS = frozenset({'and', 'or', 'but', 'nor'})


def find(path, text):
    """Return the findings of the quantifiers used as pronouns."""
    rows = []
    for line_idx, line, prose in read_lines_outside_code(path, text):
        cols = [m.start('pron') for m in QUANTIFIER_RE.finditer(prose)
                if verb_fits(m.group('pron'), m.group('verb'))]
        for m in CLAUSE_END_QUANTIFIER_RE.finditer(prose):
            before, q = m.group('before').lower(), m.group('q')
            if before in CONJUNCTIONS or (q in ('either', 'neither') and before not in PREPOSITIONS):
                continue
            cols.append(m.start('q'))
        rows += [(line_idx + 1, col + 1, 'quantifier-used-as-pronoun', truncate(line)) for col in cols]
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
