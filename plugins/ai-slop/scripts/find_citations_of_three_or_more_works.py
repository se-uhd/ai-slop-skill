#!/usr/bin/env python3
"""find_citations_of_three_or_more_works.py <texfile> [<texfile> ...]

Recall aid for the rule on citation clusters (`S.citation-clusters`) of the
scientific rule set, which requires an explanation of each work that one
citation cites. This detector reads one or more LaTeX files, plus every file
that they pull in with \\input / \\include, and prints one finding per \\cite-style
call with three or more keys, in the format of
parse_citations.scan_citation_calls:

    <file>:<line>\\tcitation-of-three-or-more-works\\t<keys>\\t<context>

The detector only finds the citation. The caller decides whether the prose
around it explains each work.

Recognized commands:
  - natbib:   \\cite, \\citep, \\citet, \\citealp, \\citealt, \\citetext.
  - biblatex: \\parencite, \\textcite, \\autocite, \\fullcite, \\smartcite,
              \\footcite, and their plural multi-cite forms (\\cites,
              \\parencites, \\textcites, ..., of which only the first key group
              is read).
  - Capitalized variants of all of the above (\\Cite, \\Textcite, ...) are
    also matched.

Recognized but skipped (style-only helpers, typically paired with a grounded
citation nearby): \\citeauthor, \\citeyear, \\citeyearpar, \\citenum. Their
sentence-start capitalized variants (\\Citeauthor, \\Citeyear, ...) are
also matched and skipped.

Recognized and ignored entirely: \\nocite (BibTeX-only marker, not textual).

Other commands are not flagged. The recognized list is an allowlist.

Comment handling: only the code portion of each line (before the first
unescaped `%`) is scanned, so \\cite-style calls inside comments do not count.
The detector runs over the lines joined, which finds a call with a key list
that spans lines and reports it at the line it starts on. Its grounding comment
is looked for below the line it ends on, where a comment under the citation is
placed. The parser and the \\input walker are shared with extract_cites.py
(parse_citations.py), so the two tools see the same files and the same calls.

A one-line summary is always printed to stderr, as in `considered 41 cite
call(s) across 1 file(s); 1 finding(s) [citation-of-three-or-more-works=1]`.
"Considered" counts the calls of the recognized commands that resolved to at
least one key.

Known limitations:
  - \\cite-style calls inside \\verb, listings, or other non-`%`-comment LaTeX
    constructs are still scanned. See find_latex_root.py for the same
    limitation.
  - Multi-cite biblatex forms \\textcites / \\autocites / \\fullcites use
    multiple {key} groups. This script reads only the first group and
    undercounts keys.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_citations import scan_citation_calls  # noqa: E402

MIN_KEYS = 3


def main(argv):
    return scan_citation_calls(argv, 'citation-of-three-or-more-works',
                               lambda lines, call: len(call.keys) >= MIN_KEYS)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
