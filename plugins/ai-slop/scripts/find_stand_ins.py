#!/usr/bin/env python3
"""find_stand_ins.py <file> [<file> ...]

Recall aid for **Keep stand-in references clear** (`G.stand-ins`). The review
pass is an LLM reading prose, and it reads past "the latter" without checking
what the word stands for. This detector lists every word that stands in for
a noun that the sentence could name: ones, the former, the latter,
respectively, do / does / did / doing / done so, and "those" followed by of,
that, which, or with. It prints one finding per stand-in, in the format of
print_rows.py:

    <file>:<line>:<col>\\tstand-in\\t<context>

`<col>` is the 1-based column of the stand-in, and `<context>` is the whole
line, whitespace collapsed and capped at 120 characters.

"one" is not scanned, because the numeral and the generic "one" would
outnumber the real stand-ins. This detector lists WARNINGS, not verdicts.
The caller must apply the criteria of the rule before reporting. "the latter" as an
adjective ("the latter half") is listed like the stand-in, and the reviewer
clears it. The detector skips the lines that read_lines_outside_code.py
skips: fenced code, LaTeX comments, and the LaTeX verbatim environments.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import scan_files, truncate  # noqa: E402
from read_lines_outside_code import read_lines_outside_code  # noqa: E402

KINDS = ('stand-in',)

STAND_IN_RE = re.compile(
    r'\b(?P<standin>[Oo]nes|[Tt]he former|[Tt]he latter|[Rr]espectively|(?:[Dd]o|[Dd]oes|[Dd]id|[Dd]oing|[Dd]one) so'
    r'|[Tt]hose (?:of|that|which|with))\b'
)


def find(path, text):
    """Return the findings of the stand-ins."""
    return [(line_idx + 1, m.start('standin') + 1, 'stand-in', truncate(line))
            for line_idx, line, prose in read_lines_outside_code(path, text)
            for m in STAND_IN_RE.finditer(prose)]


def main(argv):
    return scan_files(argv, find, KINDS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
