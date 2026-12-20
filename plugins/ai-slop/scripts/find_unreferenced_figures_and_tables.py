#!/usr/bin/env python3
r"""find_unreferenced_figures_and_tables.py <root.tex> [<root.tex> ...]

Recall aid for **Refer to every figure and table in the text**
(`S.refer-to-every-figure`) of the scientific rule set. A review that reads a
paper section by section does not notice that nothing references a figure
defined in an \input file. This scan reads the sources of each root with
read_latex_sources.py, resolves labels and references across all files of the
run, and prints one row per figure or table environment (figure, table, their
starred forms, wrapfigure, wraptable, sidewaysfigure, sidewaystable) that has
no \label, or none of whose labels appears in a reference, in the format of
print_rows.py:

    <file>:<line>:<col>\tunreferenced-figure-or-table\t<context>

`<line>` and `<col>` (1-based) point at the `\begin` of the environment.
`<context>` is the list of its labels (or `no label`), then ` | `, then the
start of its caption. A label in a file that the environment pulls in with
\input counts as a label of the environment, and so does a label of a
subfigure.

This scan lists WARNINGS, not verdicts. The caller must apply the rule before
reporting. An unreferenced figure or table is an issue that adds the reference
when a sentence is already about it, and goes to author judgment otherwise,
since only the author can write that sentence or remove the figure or table.
A label or a reference in a comment, an \iffalse block, or a verbatim
environment does not count, so a figure that only a commented-out sentence
references is listed.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import print_rows, print_summary, truncate  # noqa: E402
from read_latex_sources import brace_text, env_end, labels_with_inputs, read_roots, referenced_keys  # noqa: E402

KINDS = ('unreferenced-figure-or-table',)

FLOAT_ENVS = ('figure', 'table', 'wrapfigure', 'wraptable', 'sidewaysfigure', 'sidewaystable')
FLOAT_BEGIN_RE = re.compile(r'\\begin\s*\{(' + '|'.join(FLOAT_ENVS) + r')(\*?)\}')
CAPTION_RE = re.compile(r'\\caption\s*(?:\[[^\]]*\]\s*)?\{')


def floats(src, by_path):
    """Yield (offset, labels, caption) for each float environment in `src`."""
    pos = 0
    while True:
        m = FLOAT_BEGIN_RE.search(src.code, pos)
        if not m:
            return
        end_m = env_end(src.code, m)
        end = end_m.start() if end_m else len(src.code)
        labels = src.labels(m.end(), end)
        for child in src.children(m.end(), end):
            labels += labels_with_inputs(child, by_path, set())
        cap = CAPTION_RE.search(src.code, m.end(), end)
        caption = brace_text(src.code, cap.end() - 1) if cap else ''
        yield m.start(), labels, caption
        pos = end


def main(argv):
    sources = read_roots(argv)
    if sources is None:
        return 2
    by_path = {s.path: s for s in sources}
    refs = set()
    for src in sources:
        refs |= referenced_keys(src)
    counts = dict.fromkeys(KINDS, 0)
    for src in sources:
        rows = []
        for offset, labels, caption in floats(src, by_path):
            if not any(label in refs for label in labels):
                named = ', '.join(labels) if labels else 'no label'
                rows.append((*src.where(offset), KINDS[0], truncate(f"{named} | {caption}")))
        print_rows(src.shown, rows, counts)
    return print_summary(len(sources), len(argv) - 1, counts, 'root')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
