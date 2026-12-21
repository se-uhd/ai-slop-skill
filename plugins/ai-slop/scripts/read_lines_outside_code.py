#!/usr/bin/env python3
"""read_lines_outside_code.py: the lines of a text outside code.

`read_lines_outside_code(path, text)` yields the lines that a detector for
prose reads. It skips fenced code blocks (nesting honored) and, in a `.tex`
file, the verbatim, lstlisting, minted, and comment environments, the LaTeX
comments, and the lines that hold only a comment.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from track_fenced_code_blocks import FencedCodeBlockTracker  # noqa: E402

LATEX_SKIP_ENVS = ('verbatim', 'lstlisting', 'minted', 'comment')
LATEX_BEGIN_RE = re.compile(r'\\begin\{(' + '|'.join(LATEX_SKIP_ENVS) + r')\*?\}')
LATEX_END_RE = re.compile(r'\\end\{(' + '|'.join(LATEX_SKIP_ENVS) + r')\*?\}')
LATEX_COMMENT_RE = re.compile(r'(?<!\\)%.*$')


def read_lines_outside_code(path, text):
    """Yield (line_idx, line, prose) for the lines to scan, where `prose` is
    the line without its LaTeX comment. `line` is the original line, for the
    context and the column numbers."""
    is_tex = Path(path).suffix.lower() == '.tex'
    fences = FencedCodeBlockTracker()
    in_env = False
    for idx, line in enumerate(text.splitlines()):
        if fences.feed(line):
            continue
        if is_tex:
            if in_env:
                if LATEX_END_RE.search(line):
                    in_env = False
                continue
            if LATEX_BEGIN_RE.search(line):
                in_env = True
                continue
            prose = LATEX_COMMENT_RE.sub('', line)
            if not prose.strip():
                continue
        else:
            prose = line
        yield idx, line, prose
