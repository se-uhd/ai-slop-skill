#!/usr/bin/env python3
"""find_summarizing_nouns.py <file> [<file> ...]

Recall aid for **A summarizing noun must name something that the text has
listed** (`G.summarizing-nouns`). The review pass is an LLM reading prose,
and "such tools" reads fluently whether or not the text has named any tool.
This detector lists every "such" + noun in running prose ("such tools",
"such an approach"). It prints one finding per phrase, in the format of
print_rows.py:

    <file>:<line>:<col>\\tsummarizing-noun\\t<context>

`<col>` is the 1-based column of "such", and `<context>` is the whole line,
whitespace collapsed and capped at 120 characters.

The reviewer decides whether the text has listed the members of the
category, and the detector only guarantees recall. "such as" and "such
that" are not matched. A "no such" that find_no_plus_noun_phrases.py lists is
not listed here as well, since the fix of `G.no-plus-noun` names the category
that "such" points back to. The detector skips the lines that
read_lines_outside_code.py skips: fenced code, LaTeX comments, and the LaTeX
verbatim environments.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from find_no_plus_noun_phrases import no_plus_noun_matches  # noqa: E402
from print_rows import scan_files, truncate  # noqa: E402
from read_lines_outside_code import read_lines_outside_code  # noqa: E402

KINDS = ('summarizing-noun',)

SUCH_RE = re.compile(r'\b(?P<such>[Ss]uch)\s+(?:an?\s+)?(?!as\b|that\b)[A-Za-z][\w-]*')


def find(path, text):
    """Return the findings of "such" + noun."""
    rows = []
    for line_idx, line, prose in read_lines_outside_code(path, text):
        no_such = {m.start('word') for m in no_plus_noun_matches(prose)}
        rows += [(line_idx + 1, m.start('such') + 1, 'summarizing-noun', truncate(line))
                 for m in SUCH_RE.finditer(prose) if m.start('such') not in no_such]
    return rows


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
