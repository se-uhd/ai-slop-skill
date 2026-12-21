#!/usr/bin/env python3
"""find_no_plus_noun_phrases.py <file> [<file> ...]

Recall aid for **Restate *no* + noun phrase as a negated clause**
(`G.no-plus-noun`). The review pass is an LLM reading prose, and "has no
effect on" reads as fluently as its negated clause. This detector lists
every "no" + noun phrase after a verb, after "there" and a form of be ("there
is", "there will be"), or after "with": "has no effect on", "the messages break
no rule", "there is no way to", "with no loss of precision". It prints one finding
per phrase, in the format of print_rows.py:

    <file>:<line>:<col>\\tno-plus-noun-phrase\\t<context>

`<col>` is the 1-based column of "no", and `<context>` is the whole line,
whitespace collapsed and capped at 120 characters.

Every word before "no" that NOT_VERBS does not name counts as a verb.
NOT_VERBS names the forms of be, the modals, the prepositions other than
"with", conjunctions, and words that start a clause, after which "no" is on a
subject ("because no key appears twice") or after be ("a count is no
signal"). "no" before a word in NOT_NOUNS ("no longer", "no one", "no
different") is not listed, and neither are "no evidence" and "no
significant", which the rule keeps. A sentence-initial "No" quantifies over a
set ("No key appears twice") and is not listed.

This detector lists WARNINGS, not verdicts. The reviewer decides whether the text
of a finding breaks the rule. The detector skips the lines that
read_lines_outside_code.py skips: fenced code, LaTeX comments, and the LaTeX
verbatim environments.

Known limitations: a phrase is found within one line, so a verb at the end of
a hard-wrapped line and "no" at the start of the next is not listed. "no"
before the absent thing itself after have ("has no tests") is listed, and the
reviewer keeps it under the exception of the rule. A noun before the subject
of a relative clause without "that" ("a page no reader opens") counts as a
verb, and the reviewer clears the finding.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from detect_verbs import PREPOSITIONS  # noqa: E402
from print_rows import scan_files, truncate  # noqa: E402
from read_lines_outside_code import read_lines_outside_code  # noqa: E402

KINDS = ('no-plus-noun-phrase',)

# The words before "no" after which "no" is not the object of a verb: the
# forms of be, the modals, the prepositions other than "with", conjunctions,
# and words that start a clause. After them, "no" is on a subject ("because no
# key appears twice") or after be ("a count is no signal"), which
# G.no-plus-noun keeps. Every other word before "no" counts as a verb.
NOT_VERBS = frozenset("""
am is are was were be been being isn't aren't wasn't weren't
there's here's it's that's what's
will would can could shall should may might must
and or but nor so yet than as because since if when whenever where wherever
while whereas though although unless until once whether that which who whom
whose then almost nearly virtually practically
""".split()) | (PREPOSITIONS - {'with'})
# Words after "no" that do not start a noun phrase, including those after a
# mention of the word ("the form with no is shorter"), and the forms that
# G.no-plus-noun keeps ("there is no evidence that", "no significant difference").
NOT_NOUNS = frozenset("""
longer more less matter sooner later one different better worse fewer
is are was were be and or but nor than as to in on at by for of if
evidence significant
""".split())
# "there" and a form of be, with up to two words between them, or one word
# before "no" that NOT_VERBS does not name.
NO_NOUN_RE = re.compile(
    r"(?:(?i:\bthere(?:['\u2019]s|\s+(?:\w+\s+){0,2}?(?:is|are|was|were|be|been)))"
    r"|(?<![\w'\u2019-])(?P<before>[A-Za-z][A-Za-z'\u2019]*))\s+"
    r"(?P<no>no)\s+(?P<word>[A-Za-z][\w-]*)"
)


def no_plus_noun_matches(prose):
    """Yield the matches of NO_NOUN_RE in a line that the detector lists.
    Group `no` holds "no", and group `word` the first word of the noun
    phrase."""
    for m in NO_NOUN_RE.finditer(prose):
        if m.group('word').lower() in NOT_NOUNS:
            continue
        before = m.group('before')
        if before and before.lower().replace('\u2019', "'") in NOT_VERBS:
            continue
        yield m


def find(path, text):
    """Return the findings of "no" + noun phrase."""
    return [(line_idx + 1, m.start('no') + 1, 'no-plus-noun-phrase', truncate(line))
            for line_idx, line, prose in read_lines_outside_code(path, text)
            for m in no_plus_noun_matches(prose)]


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
