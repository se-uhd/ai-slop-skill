#!/usr/bin/env python3
"""find_repeated_sentences.py <file> [<file> ...]

Recall aid for **Refer back instead of repeating** (`G.refer-back`). The review
pass is an LLM reading prose, and it misses a sentence that a writer pasted
from one place of a document into another, such as the weaknesses of a review
form copied into its detailed comments. The copy reads fluently where it
stands, and the first occurrence may be pages away. This detector lists
every sentence that repeats text from an earlier sentence of the same file. It
prints one finding per sentence, in the format of print_rows.py:

    <file>:<line>:<col>\\trepeated-sentence\\t<context>

`<line>` and `<col>` (1-based) point at the first character of the later
sentence. `<context>` gives the line of the earlier sentence, then ` | `, then
the later sentence with whitespace collapsed, capped at 120 characters, as in
`line 25 | The comparison with cargo-fuzz is not fair because ...`.

A sentence is a warning when it shares a run of at least MIN_RUN words with an
earlier sentence, or repeats an earlier sentence of at least MIN_EXACT words
whole, after case, punctuation, and whitespace are normalized. That covers a
verbatim copy, a copy with a changed ending, and a short sentence pasted twice.
A sentence that occurs word for word more than MAX_OCCURRENCES times is left
out, because a template or form label that every section repeats is not a
paste, and a paste usually occurs twice. Text that such a sentence shares with a
differently worded one is still listed. Each later sentence is listed once, at
the earliest sentence it repeats. Repeats inside one sentence are not listed.
On a set of 126 peer-review files, the detector listed about eight warnings
per file, and about half of them were form labels that the review skips.

This detector lists WARNINGS, not verdicts. The
caller must apply the criteria of the rule before reporting: a brief reminder that the
argument needs is acceptable, and a second copy is a violation. The paragraph and
sentence splitting come from split_sentences.py, so the same text is skipped:
fenced code blocks, YAML front matter, Markdown headings, the header rows of
tables, block quotes, and HTML comments, and in a `.tex` file the comments,
the preamble, the sectioning commands, and the verbatim, code, and math
environments. Each table cell is a sentence of its own. A quotation counts as
one word, so a quote that two sentences share does not make them repeats.
"""

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files, truncate  # noqa: E402
from split_sentences import read_paragraphs  # noqa: E402

KINDS = ('repeated-sentence',)

MIN_RUN = 6
MIN_EXACT = 5
MAX_OCCURRENCES = 2
TOKEN_RE = re.compile(r"[a-z0-9]+(?:['\u2019][a-z]+)?")


def keys(tokens):
    """Return the word runs of a sentence, plus the whole sentence when it is
    long enough for an exact match."""
    out = [tuple(tokens[k:k + MIN_RUN]) for k in range(len(tokens) - MIN_RUN + 1)]
    if len(tokens) >= MIN_EXACT:
        out.append(('',) + tuple(tokens))
    return out


def find(path, text):
    """Return the findings of the sentences that repeat text from an earlier
    sentence of the text."""
    found = [(*p.locate(s), p.text[s:e], TOKEN_RE.findall(p.norm[s:e].lower()))
             for p in read_paragraphs(path, text) for s, e, _ in p.sentences]
    occurrences = Counter(k for *_, tokens in found for k in set(keys(tokens)))
    variants = {}  # key -> the distinct sentences that contain it
    for *_, tokens in found:
        for k in keys(tokens):
            variants.setdefault(k, set()).add(tuple(tokens))

    def template(k):
        return occurrences[k] > MAX_OCCURRENCES and len(variants[k]) == 1

    seen = {}  # key -> (sentence index, line)
    rows = []
    for index, (line, col, sentence, tokens) in enumerate(found):
        mine = [k for k in keys(tokens) if not template(k)]
        earlier = [seen[k] for k in mine if k in seen and seen[k][0] != index]
        if earlier:
            first = min(earlier)[1]
            rows.append((line, col, 'repeated-sentence',
                         truncate(f'line {first} | ' + ' '.join(sentence.split()))))
        for k in mine:
            seen.setdefault(k, (index, line))
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
