#!/usr/bin/env python3
"""find_long_sentences.py <file> [<file> ...]

Recall aid for **Keep most sentences short** (`T.short-sentences`) of the STE
rule set. The review pass is an LLM reading prose, and it counts words as
badly as it counts glyphs. A 27-word sentence that reads smoothly does not
look long. This scan splits each file into sentences with split_sentences.py,
counts their words, and prints one row per sentence of more than 25 words, in
the format of print_rows.py:

    <file>:<line>:<col>\\tlong-sentence\\t<context>

`<line>` and `<col>` (1-based) point at the first character of the sentence.
`<context>` gives the word count, then ` | `, then the sentence with
whitespace collapsed, capped at 120 characters, as in `27 words | The ...`.

This scan lists WARNINGS, not verdicts. The context gives the count, so the
caller can apply the tolerance band of the rule: a sentence of 26 to 35 words
gets the clause test of the rule, and a longer sentence is split.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files  # noqa: E402
from split_sentences import read_paragraphs  # noqa: E402

KINDS = ('long-sentence',)

MAX_WORDS = 25   # T.short-sentences target. The caller must apply the band up to 35.


def find(path, text):
    """Return the rows of the sentences of more than MAX_WORDS words."""
    return [(*p.locate(s), 'long-sentence', p.context(f"{words} words", s, e))
            for p in read_paragraphs(path, text) for s, e, words in p.sentences if words > MAX_WORDS]


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
