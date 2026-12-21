#!/usr/bin/env python3
"""find_nominalizations.py <file> [<file> ...]

Recall aid for **Replace nominalizations with verbs** (`T.verbs-not-nouns`)
of the STE rule set. The review pass is an LLM reading prose, and "make a
decision" reads as smoothly as "decide". This detector splits each file into
sentences with split_sentences.py and prints one finding per light verb followed
by an action noun ("make a decision", "perform an analysis", "carry out the
validation"), in the format of print_rows.py:

    <file>:<line>:<col>\\tnominalization\\t<context>

`<line>` and `<col>` (1-based) point at the light verb. `<context>` gives the
matched words, then ` | `, then the sentence with whitespace collapsed,
capped at 120 characters.

This detector lists WARNINGS, not verdicts. The caller must apply the
criteria of the rule before reporting: a light verb before a noun that names a thing
rather than an action is not a nominalization.

Known limitation: an action noun used as a sentence subject ("Validation of
the input happens in the parser") is not scanned. Only the light-verb pattern
is.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files  # noqa: E402
from split_sentences import read_paragraphs  # noqa: E402

KINDS = ('nominalization',)

LIGHT_VERBS = (
    'make|makes|made|making|perform|performs|performed|performing|'
    'conduct|conducts|conducted|conducting|carry out|carries out|carried out|'
    'carrying out|undertake|undertakes|undertook|undertaken|undertaking|'
    'give|gives|gave|giving|provide|provides|provided|providing|'
    'offer|offers|offered|offering|take|takes|took|taken|taking|'
    'reach|reaches|reached|reaching|achieve|achieves|achieved|achieving|doing'
)
MAKE_FORMS = frozenset('make makes made making'.split())
DETERMINERS = (
    'a|an|the|some|any|this|that|these|those|its|their|our|another|further|'
    'final|full|quick|brief|careful|detailed|thorough|initial|first|second|'
    'manual|automatic|regular|explicit|proper|separate|new'
)
ACTION_NOUNS = (
    r'[a-z]+(?:tion|sion|ment|ance|ence|ancy|ency|ysis|yses)s?'
    r'|use|choice|attempt|change|changes|check|checks|search|review|request'
    r'|reply|comparison|look|update|fix|test|tests|estimate|guess|mention'
    r'|approval|removal|proposal|refusal|denial|renewal|withdrawal|reversal'
    r'|retrieval|disposal|referral'
)
NOMINAL_RE = re.compile(
    r'\b(?P<verb>' + LIGHT_VERBS + r')(?P<det>(?:\s+(?:' + DETERMINERS + r'))*)'
    r'\s+(?P<noun>' + ACTION_NOUNS + r')\b', re.I)
# Nouns with a suffix that marks an action but that name a thing, a state, or a
# fixed phrase ("takes precedence"), so a light verb before them is plain use.
THING_NOUNS = frozenset("""
environment government department apartment moment element segment fragment
instrument equipment document sentence science audience evidence sequence
instance distance substance presence absence difference silence confidence
section function option caption position portion version session dimension
extension condition question application documentation information attention
tradition edition division mission tension precedence impression performance
experience relevance importance significance maintenance balance entrance
circumstance conference consequence intelligence independence existence
""".split())


def find(path, text):
    """Return the findings of the nominalizations."""
    rows = []
    for p in read_paragraphs(path, text):
        for s, e, _ in p.sentences:
            for m in NOMINAL_RE.finditer(p.norm[s:e]):
                det = m.group('det').split()
                if m.group('verb').lower() in MAKE_FORMS and any(d.lower() not in ('a', 'an') for d in det):
                    continue  # "makes the configuration easier" is causative
                noun = m.group('noun').lower()
                if noun.rstrip('s') in THING_NOUNS or noun in THING_NOUNS:
                    continue
                a, b = s + m.start(), s + m.end()
                rows.append((*p.locate(a), 'nominalization', p.context(' '.join(p.text[a:b].split()), s, e)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
