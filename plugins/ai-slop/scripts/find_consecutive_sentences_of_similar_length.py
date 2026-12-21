#!/usr/bin/env python3
"""find_consecutive_sentences_of_similar_length.py <file> [<file> ...]

Recall aid for **Vary sentence length** (`T.vary-length`) of the STE rule
set, which applies the criteria of `G.sentence-length`. The review pass is an LLM
reading prose, and it does not count the words of the sentences that it reads.
This detector splits each file into sentences with split_sentences.py and
prints one finding for each stretch of three or more consecutive sentences in one
paragraph with word counts within 5 of each other, in the format of
print_rows.py:

    <file>:<line>:<col>\\tconsecutive-sentences-of-similar-length\\t<context>

`<line>` and `<col>` (1-based) point at the first character of the first
sentence of the stretch. `<context>` gives the word counts, then ` | `, then
the first sentence with whitespace collapsed, capped at 120 characters, as in
`12/14/11 words | The ...`. Each cell of a table is a paragraph of its own,
so the rows of a table are not compared with each other.

This detector lists WARNINGS, not verdicts. The caller must apply the
criteria of the rule before reporting.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files  # noqa: E402
from split_sentences import read_paragraphs  # noqa: E402

KINDS = ('consecutive-sentences-of-similar-length',)

MIN_SENTENCES = 3  # T.vary-length, the same criterion as G.sentence-length:
MAX_SPREAD = 5     # three sentences in a row within 5 words of each other


def similar_stretches(counts):
    """Return (first, last) index pairs of the longest stretches of at least
    MIN_SENTENCES counts that lie within MAX_SPREAD of each other."""
    stretches, i = [], 0
    while i < len(counts):
        j, lo, hi = i, counts[i], counts[i]
        while j + 1 < len(counts) and max(hi, counts[j + 1]) - min(lo, counts[j + 1]) <= MAX_SPREAD:
            j += 1
            lo, hi = min(lo, counts[j]), max(hi, counts[j])
        if j - i + 1 >= MIN_SENTENCES:
            stretches.append((i, j))
            i = j + 1
        else:
            i += 1
    return stretches


def find(path, text):
    """Return the findings of the stretches of sentences of similar length."""
    rows = []
    for p in read_paragraphs(path, text):
        for first, last in similar_stretches([words for _, _, words in p.sentences]):
            s, e, _ = p.sentences[first]
            counts = '/'.join(str(p.sentences[j][2]) for j in range(first, last + 1))
            rows.append((*p.locate(s), KINDS[0], p.context(f"{counts} words", s, e)))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
