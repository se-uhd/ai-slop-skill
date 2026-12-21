#!/usr/bin/env python3
"""find_ungrounded_citations.py <texfile> [<texfile> ...]

Recall aid for the grounding of citations (`S.ground-claims`) of the
scientific rule set. This detector reads one or more LaTeX files, plus every
file that they pull in with \\input / \\include, and prints one finding per
\\cite-style call without a grounding comment, in the format of
parse_citations.scan_citation_calls:

    <file>:<line>\\tungrounded-citation\\t<keys>\\t<context>

A grounding comment is attached when it is on the line of the call or in the
contiguous run of blank and `%`-comment lines directly below it. It leads with
the GROUNDING marker in any key-placement form (`% GROUNDING: "..."`,
`% GROUNDING: <key> -- "..."`, or `% GROUNDING <key>: "..."`, as defined in
parse_citations.py). A quote-less `TODO verify` stub also counts as attached,
since the citation is marked, not missing. insert_grounding.py fills the
stubs, so this script does not list them.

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
call(s) across 1 file(s); 41 finding(s) [ungrounded-citation=41]`. "Considered"
counts the calls of the recognized commands that resolved to at least one key.

Known limitations:
  - \\cite-style calls inside \\verb, listings, or other non-`%`-comment LaTeX
    constructs are still scanned. See find_latex_root.py for the same
    limitation.
  - Multi-cite biblatex forms \\textcites / \\autocites / \\fullcites use
    multiple {key} groups. This script reads only the first group and
    undercounts keys.
  - "Nearby grounding" is the comment block attached to the citation: the same
    line plus the contiguous run of blank and `%`-comment lines below it. The
    first code line ends the block, so a grounding comment placed after
    intervening code or prose is not credited. Blank lines and unrelated
    `%` comments inside the block are skipped over. The marker is matched
    in any of the key-placement forms of parse_citations.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_citations import has_grounding, scan_citation_calls, split_code_and_comment  # noqa: E402


def is_ungrounded(lines, call):
    """True for a call without a grounding comment below the line it ends on."""
    return not has_grounding(lines, call.end, split_code_and_comment(lines[call.end])[1])


def main(argv):
    return scan_citation_calls(argv, 'ungrounded-citation', is_ungrounded)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
