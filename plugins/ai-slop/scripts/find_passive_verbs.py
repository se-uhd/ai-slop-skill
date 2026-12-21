#!/usr/bin/env python3
"""find_passive_verbs.py <file> [<file> ...]

Recall aid for **Use active voice** (`T.active-voice`) of the STE rule set.
The review pass is an LLM reading prose, and a passive such as "is generated"
reads as smoothly as its active form. This detector splits each file into
sentences with split_sentences.py and prints one finding per form of "be"
followed by a past participle, with an adverb such as "also" or "not" allowed
in between ("is generated", "was not found"), in the format of print_rows.py:

    <file>:<line>:<col>\\tpassive-verb\\t<context>

`<line>` and `<col>` (1-based) point at the form of "be". `<context>` gives
the matched words, then ` | `, then the sentence with whitespace collapsed,
capped at 120 characters.

This detector lists WARNINGS, not verdicts. The caller must apply the
criteria of the rule before reporting: a passive with an unknown actor stays.

Known limitation: the list of irregular participles is closed, and an
adjective ending in -ed after "be" ("is detailed") is listed as a passive. The
reviewer clears it.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files  # noqa: E402
from split_sentences import read_paragraphs  # noqa: E402

KINDS = ('passive-verb',)

BE = r'(?:am|is|are|was|were|be|been|being)'
ADVERBS = (
    'not|also|often|then|usually|always|never|only|already|still|typically|'
    'generally|automatically|currently|now|first|later|easily|directly|rarely|'
    'largely|widely|mostly|fully|partly|simply|just|commonly|frequently|further|'
    'thus|therefore|explicitly|implicitly|manually|separately|once|previously|'
    'originally|properly|correctly|silently|internally|actually|all|both|each'
)
# The lookahead keeps the match on the "be" form, so "is being reviewed" still
# finds "being reviewed" after "is being" fails the participle test.
PASSIVE_RE = re.compile(
    r'\b' + BE + r'(?=((?:\s+(?:' + ADVERBS + r'))*\s+(?P<part>[A-Za-z]+))\b)', re.I)
IRREGULAR_PARTICIPLES = frozenset("""
built done made given taken written shown known seen found set put kept held
sent left lost met paid read said sold told thought brought bought caught
taught chosen driven drawn broken spoken frozen hidden forgotten begun
overridden rewritten withdrawn understood split cut run spread bound fed led
spent meant dealt felt heard laid struck thrown grown torn worn shaken ridden
fallen beaten proven won shut hit stuck shot lit hung swept upheld withheld
mistaken undertaken forbidden rebuilt reset rerun
""".split())
EED_PARTICIPLES = frozenset('agreed freed guaranteed decreed refereed'.split())
NOT_PARTICIPLES = frozenset("""
embed hundred naked wicked sacred kindred rugged ragged crooked jagged
wretched beloved shred
""".split())


def is_participle(word):
    w = word.lower()
    if w in IRREGULAR_PARTICIPLES:
        return True
    if not w.endswith('ed') or len(w) < 4 or w in NOT_PARTICIPLES:
        return False
    return not w.endswith('eed') or w in EED_PARTICIPLES


def find(path, text):
    """Return the findings of the passive verbs."""
    rows = []
    for p in read_paragraphs(path, text):
        for s, e, _ in p.sentences:
            for m in PASSIVE_RE.finditer(p.norm[s:e]):
                if is_participle(m.group('part')):
                    a, b = s + m.start(), s + m.end() + len(m.group(1))
                    rows.append((*p.locate(a), 'passive-verb', p.context(' '.join(p.text[a:b].split()), s, e)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
