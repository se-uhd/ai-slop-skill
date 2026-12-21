#!/usr/bin/env python3
"""find_sentence_initial_pronouns.py <file> [<file> ...]

Recall aid for **Anchor sentence-initial pronouns** (`G.anchor-pronouns`). The
per-section review pass is an LLM reading prose, and it misses unanchored
references the same way it undercounts Unicode glyphs. A sentence-initial
"This shows that ..." reads fluently, so the reviewer does not stop on it.
This detector lists every sentence-initial This, These, That, or It that a
verb follows directly, so the reviewer applies the criteria of the rule to
each one. It prints one finding per pronoun, in the format of print_rows.py:

    <file>:<line>:<col>\\tsentence-initial-pronoun\\t<context>

`<col>` is the 1-based column of the pronoun, and `<context>` is the whole
line, whitespace collapsed and capped at 120 characters.

A verb is an auxiliary, a modal, or one of the commentary verbs in the lists
of detect_verbs.py, optionally after an adverb such as "also" or "in turn".
After This, That, or It, any other lowercase word of four or more letters
that ends in -s counts as a verb too ("This produces"), unless its ending
marks a noun or an adjective (-ss, -us, -is, -os, -as, -ics, as in "This
process", "This previous", "This analysis") or it is one of
NOUNS_ENDING_IN_S. After These the lists stay closed, because a plural noun
ends in -s as well ("These tests"). A demonstrative followed by a noun
("These tests were") is anchored and is not listed.

This detector lists WARNINGS, not verdicts. The caller must apply the
criteria and the exceptions of the rule before reporting. Skipped up front,
because they are never violations: the lines that read_lines_outside_code.py skips (fenced code,
LaTeX comments, and the LaTeX verbatim, lstlisting, minted, and comment
environments), the common dummy-it frames ("It is possible that", "It is
unclear whether", "It follows that", "It turns out", "It remains to be seen",
with the full cue list in DUMMY_IT_CUES), and the connectives "That is," and
"That said,".

Known limitations:
  - Matching is case-sensitive on the capitalized forms, and a sentence start is
    detected from punctuation on the same line (or the line start). A "This" at
    the start of a hard-wrapped LaTeX line mid-sentence is therefore listed. The
    criteria apply to it either way, so the extra finding costs the reviewer
    one glance.
  - A dummy "it" outside the cue list ("It seems odd that") is listed. The
    reviewer skips it.
  - A past participle used as an adjective after a demonstrative ("This limited
    scope") can be listed as a verb. The reviewer clears it.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from detect_verbs import ADVERB_RE, pronoun_before_verb_re, verb_fits  # noqa: E402
from print_rows import scan_files, truncate  # noqa: E402
from read_lines_outside_code import read_lines_outside_code  # noqa: E402

KINDS = ('sentence-initial-pronoun',)

PRONOUN_RE = pronoun_before_verb_re(('This', 'These', 'That', 'It'))

# Words that mark an extraposition or weather "it" when they follow the verb:
# "It is possible that", "It is unclear whether", "It turns out", "It follows that".
DUMMY_IT_CUES = (
    'that', 'whether', 'to', 'out', 'possible', 'impossible', 'likely', 'unlikely',
    'clear', 'unclear', 'worth', 'important', 'necessary', 'essential', 'hard',
    'difficult', 'easy', 'plausible', 'tempting', 'reasonable', 'surprising',
    'unsurprising', 'notable', 'noteworthy', 'obvious', 'evident', 'true', 'false',
    'the case', 'no surprise', 'an open question', 'unknown', 'uncertain',
    'natural', 'common', 'rare', 'useful', 'helpful', 'instructive', 'interesting',
    'striking', 'remarkable', 'crucial', 'conceivable', 'doubtful', 'questionable',
    'known', 'well known', 'well-known', 'time', 'raining',
)
DUMMY_RE = re.compile(
    r'^(?:(?:' + ADVERB_RE + r'),?\s+)*(?:' + '|'.join(re.escape(c) for c in DUMMY_IT_CUES) + r')\b'
)


def is_dummy_it(pron, rest):
    """True for the listed extraposition frames ("It is possible that ...")."""
    return pron == 'It' and bool(DUMMY_RE.match(rest.lstrip()))


def is_connective(pron, verb, rest):
    """'That is,' and 'That said,' are connectives, not references."""
    if pron != 'That':
        return False
    if verb == 'said':
        return True
    return verb == 'is' and rest.lstrip().startswith((',', 'to say'))


def find(path, text):
    """Return the findings of the sentence-initial pronouns before a verb."""
    rows = []
    for line_idx, line, prose in read_lines_outside_code(path, text):
        for m in PRONOUN_RE.finditer(prose):
            pron, verb, rest = m.group('pron'), m.group('verb'), prose[m.end():]
            if not verb_fits(pron, verb) or is_dummy_it(pron, rest) or is_connective(pron, verb, rest):
                continue
            rows.append((line_idx + 1, m.start('pron') + 1, 'sentence-initial-pronoun', truncate(line)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
