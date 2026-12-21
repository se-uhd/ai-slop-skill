#!/usr/bin/env python3
"""find_deprecated_terms.py GLOSSARY [FILE ...] [--exclude=GLOB ...] [--root=DIR] [--no-strings] [--counts]

Recall aid for **Use one term for one concept** (`G.one-term`). It reads the
deprecated terms of a glossary with parse_glossary.py and lists every use of
a deprecated term in the text, so that the caller can decide for each use
whether it falls under the scope in the entry of the term. The glossary skills run it when they check a
document or a repository against its glossary, and the review skills run it
when a project glossary exists. It prints one tab-separated finding per use to
stdout:

    <path>:<line>\\t<deprecated term>\\t<preferred term>\\t<context>

`<deprecated term>` is the term as the glossary lists it, `<preferred term>` is
the term that the glossary lists in its place (capped at 80 characters), and
`<context>` is the text of the line, whitespace collapsed and capped at 160
characters. A one-line summary goes to stderr.

With `--counts`, the script prints one line per deprecated term instead,
with the number of warnings and of files, most warnings first, and the scope
that the glossary defines for the term (capped at 120 characters). The terms
without a warning follow with zero counts, so the list shows every term that
the script read from the glossary:

    <warnings>\t<files>\t<deprecated term>\t<preferred term>\t<scope>

A term that the glossary deprecates only in one sense, such as "run" for a
session, can have hundreds of ordinary uses in a repository. The scope names
that sense. With the counts, the caller can see which terms to check use by
use and which to sample before listing the uses of a term with
`grep -P '\t<term>\t'` over the full output.

Terms listed as deprecated:
    A term of the concept tables is never also a deprecated term, and
    find_terms_listed_as_deprecated.py lists each one that a glossary lists
    as deprecated. This detector leaves such a term out, since its uses are
    uses of the term, and names it on stderr.

Input:
    With FILE arguments, each file is read the way extract_repo_text.py reads it:
    Markdown and other prose files in full without code blocks, LaTeX with its
    comments, and the comments and prose string literals of source and config
    files (strings only without --no-strings). A file of a kind that
    extract_repo_text.py skips is read as plain text. Without FILE arguments, the
    script reads `<path>:<line>:<text>` lines from stdin, the output of
    extract_repo_text.py, so `extract_repo_text.py ROOT --no-commits |
    find_deprecated_terms.py ROOT/GLOSSARY.md --root=ROOT` checks a
    repository. `--root=DIR` resolves the paths read from stdin against DIR
    (default: the current directory), which identifies the lines of the
    glossary itself.

    Lines of the glossary file are never listed. `--exclude=GLOB` (repeatable)
    drops the paths that match a shell pattern, such as `CHANGELOG.md` or
    `docs/adr/*`, for records that keep the terms of their date.

Matching:
    Whole words, ignoring case, except for an acronym of two or more capital
    letters without a lowercase letter, which matches only in capitals, and a
    term with a scope that mentions capitals or case, such as "My Coffee (with
    a capital C)" or "system (in lowercase)", which matches only as written. A
    hyphen counts as part of a word, so "ai" does not match inside "ai-slop".
    The words of a phrase match across spaces, hyphens, and a line break
    between two consecutive lines of the same file, and the last word also
    matches with a plural "s" or "es". Code spans are removed from the text
    before matching, because they hold identifiers, paths, and commands, and
    so are the `[name]` and `{@link name}` references of doc-comments in
    source files. A line of a source file that is one template literal in
    backticks is a string, not a code span, and is matched, and so is a line
    of template text between the `>` and `<` markers of extract_repo_text.py.

    Matching ignores the part of speech. "event store" also matches the verb
    in "a DELETE event stores its id", and "log in" matches the noun and the
    preposition in "replays the log in order". The caller must drop such a
    finding as it drops a use in another sense.

    A use of a glossary term that contains a deprecated term, such as "login
    name" for the deprecated "login", is not a use of the deprecated term.
    The terms are the names of the list entries and the Term cells of the
    concept tables, each variant in parentheses or after a slash counting as
    a term, except the terms that the glossary itself lists as deprecated.

Exit codes:
    0  the detector ran, with or without findings, including a glossary that
       does not list deprecated terms (noted on stderr)
    2  invalid arguments, a glossary that cannot be read, or FILE arguments
       of which none can be read

This detector lists WARNINGS, not verdicts. A term deprecated in one sense
can be correct in another, and quotations, identifiers, and records that keep
the terms of their date must stay as written. The caller must read each warning
in context and apply the scope in the entry of its term.
"""
import bisect
import fnmatch
import re
import sys
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_repo_text  # noqa: E402
from parse_glossary import (CODE_SPAN_RE, CONTEXT_CAP, PREFERRED_TERM_CAP, SCOPE_CAP,  # noqa: E402
                            merge_deprecated_terms, read_deprecated_terms, read_glossary, read_terms,
                            term_pattern, terms_listed_as_deprecated)
from print_rows import truncate  # noqa: E402
from report_unreadable_paths import report_unreadable_path  # noqa: E402

TEMPLATE_LITERAL_RE = re.compile(r'^`[^`]*`$')
# A reference of a doc-comment: KDoc and Dokka `[name]`, Javadoc and JSDoc
# `{@link name}` and its relatives.
DOC_REF_RE = re.compile(r'\{@\w+[^}]*\}|\[[A-Za-z_][\w.#]*\](?![(\[:])')
JOIN_BREAK = '\n\x00\n'  # between lines that are not consecutive: no match crosses it


def matchable(path, text):
    """The text of one record with the parts that hold identifiers blanked:
    code spans, and in a source file the references of doc-comments. A source
    line that is one template literal in backticks is kept as a string."""
    if extract_repo_text.classify(path)[0] != 'comment':
        return CODE_SPAN_RE.sub(' ', text)
    if TEMPLATE_LITERAL_RE.match(text):
        return text
    if text.startswith('>') and text.endswith('<'):  # template text, see extract_repo_text.py
        return ' ' + text[1:-1] + ' '
    return DOC_REF_RE.sub(' ', CODE_SPAN_RE.sub(' ', text))


def deprecated_term_uses(records, entries, terms=()):
    """Yield (path, line, deprecated, preferred, context) for each use of a
    deprecated term in `records`, a list of (path, line, text) in scan order.
    `entries` are the merged entries of merge_deprecated_terms(), and a use
    inside one of the glossary `terms` that contains the deprecated term is
    skipped."""
    deprecated = {word.lower() for word, _, _, _ in entries}
    patterns = []
    for word, use, _, ignore_case in entries:
        pattern = term_pattern(word, ignore_case)
        guards = [term_pattern(t) for t in terms
                  if t.lower() not in deprecated and pattern.search(t)]
        patterns.append((word, truncate(use, PREFERRED_TERM_CAP), pattern, guards))
    for path, group in groupby(records, key=lambda r: r[0]):
        starts, parts, pos, prev = [], [], 0, None
        for _, lineno, text in group:
            if parts:
                sep = ' ' if prev is not None and lineno == prev + 1 else JOIN_BREAK
                parts.append(sep)
                pos += len(sep)
            starts.append((pos, lineno, text))
            stripped = matchable(path, text)
            parts.append(stripped)
            pos += len(stripped)
            prev = lineno
        joined = ''.join(parts)
        offsets = [s[0] for s in starts]
        found, guarded = {}, {}
        for word, use, pattern, guards in patterns:
            spans = []
            for guard in guards:
                if guard.pattern not in guarded:
                    guarded[guard.pattern] = [g.span() for g in guard.finditer(joined)]
                spans += guarded[guard.pattern]
            for m in pattern.finditer(joined):
                if any(a <= m.start() and m.end() <= b for a, b in spans):
                    continue
                k = bisect.bisect_right(offsets, m.start()) - 1
                _, lineno, text = starts[k]
                key = (lineno, word, use)
                if key not in found:
                    found[key] = (path, lineno, word, use, truncate(text, CONTEXT_CAP))
        for key in sorted(found, key=lambda k: (k[0], k[1].lower())):
            yield found[key]


def stdin_records(glossary, excludes, root):
    """Read extract_repo_text.py output from stdin as (path, line, text) records, with
    each path resolved against `root` to recognize the glossary."""
    records = []
    for raw in sys.stdin:
        m = re.match(r'^(?P<path>.*?):(?P<line>\d+):(?P<text>.*)$', raw.rstrip('\n'))
        if not m:
            continue
        path = m.group('path')
        if skipped(path, glossary, excludes, root):
            continue
        records.append((path, int(m.group('line')), m.group('text')))
    return records


def file_records(paths, glossary, excludes, strings, unreadable):
    """Read FILE arguments as (path, line, text) records, extracted as
    extract_repo_text.py extracts them. Appends each unreadable path to `unreadable`."""
    records = []
    for path in paths:
        if skipped(path, glossary, excludes):
            continue
        try:
            text = Path(path).read_text(encoding='utf-8', errors='replace')
        except OSError as e:
            report_unreadable_path(path, e)
            unreadable.append(path)
            continue
        kind, spec = extract_repo_text.classify(path)
        if kind == 'skip':
            kind, spec = 'prose', None
        for lineno, line, _ in extract_repo_text.extract_file(path, text, strings, kind, spec):
            records.append((path, lineno, line))
    return records


def skipped(path, glossary, excludes, root=None):
    """True for the glossary itself and for a path that an exclude pattern
    matches. A relative path is resolved against `root` when one is given."""
    if any(fnmatch.fnmatch(path, pat) for pat in excludes):
        return True
    try:
        return (Path(root or '.') / path).resolve() == glossary
    except OSError:
        return False


def deprecated_entries(glossary_text):
    """Return the merged entries of the deprecated terms of a glossary,
    without the terms of the concept tables, the terms, and the left-out
    deprecated terms."""
    entries = merge_deprecated_terms(read_deprecated_terms(glossary_text))
    terms = read_terms(glossary_text)
    listed = {word for word, _ in terms_listed_as_deprecated(entries, terms)}
    return [e for e in entries if e[0] not in listed], terms, listed


def find(path, text, glossary_path):
    """Return the (line, deprecated, preferred, context) findings of the uses
    of the deprecated terms of the glossary in the text of a file, which is
    read as extract_repo_text.py reads it, and none for the glossary itself."""
    glossary_text = read_glossary(glossary_path)
    if glossary_text is None or Path(path).resolve() == Path(glossary_path).resolve():
        return []
    entries, terms, _ = deprecated_entries(glossary_text)
    kind, spec = extract_repo_text.classify(str(path))
    if kind == 'skip':
        kind, spec = 'prose', None
    records = [(str(path), lineno, line)
               for lineno, line, _ in extract_repo_text.extract_file(str(path), text, True, kind, spec)]
    return [(lineno, word, use, context) for _, lineno, word, use, context in deprecated_term_uses(records, entries, terms)]


def main(argv):
    excludes, strings, counts, root, positional = [], True, False, None, []
    for arg in argv[1:]:
        if arg.startswith('--exclude='):
            excludes.append(arg.split('=', 1)[1])
        elif arg.startswith('--root='):
            root = arg.split('=', 1)[1] or None
        elif arg == '--no-strings':
            strings = False
        elif arg == '--counts':
            counts = True
        elif arg.startswith('--'):
            print(f"find_deprecated_terms: unknown option {arg}", file=sys.stderr)
            return 2
        else:
            positional.append(arg)
    if not positional:
        print("usage: find_deprecated_terms.py GLOSSARY [FILE ...] [--exclude=GLOB ...] "
              "[--root=DIR] [--no-strings] [--counts]", file=sys.stderr)
        return 2
    glossary_path, files = positional[0], positional[1:]
    glossary_text = read_glossary(glossary_path)
    if glossary_text is None:
        return 2
    glossary = Path(glossary_path).resolve()
    entries, terms, listed = deprecated_entries(glossary_text)
    for word in sorted(listed):
        print(f'find_deprecated_terms: {glossary_path} lists the term "{word}" as deprecated, '
              'so the detector leaves it out. Run find_terms_listed_as_deprecated.py.', file=sys.stderr)
    if not entries:
        print(f"find_deprecated_terms: {glossary_path} does not list deprecated terms: it has neither "
              "a table headed Deprecated term, Avoid, Do not use, or Retired nor an Avoid: line",
              file=sys.stderr)
        return 0
    unreadable = []
    if files:
        records = file_records(files, glossary, excludes, strings, unreadable)
        if len(unreadable) == len(files):
            print(f"find_deprecated_terms: cannot read any of the {len(files)} file(s)",
                  file=sys.stderr)
            return 2
    else:
        records = stdin_records(glossary, excludes, root)
    scopes = {word: truncate(scope, SCOPE_CAP) for word, _, scope, _ in entries}
    n, paths, per_word = 0, set(), {}
    for path, lineno, word, use, context in deprecated_term_uses(records, entries, terms):
        if counts:
            count = per_word.setdefault((word, use), [0, set()])
            count[0] += 1
            count[1].add(path)
        else:
            print(f"{path}:{lineno}\t{word}\t{use}\t{context}")
        n += 1
        paths.add(path)
    for (word, use), (hits, used_in) in sorted(
            per_word.items(), key=lambda kv: (-kv[1][0], kv[0][0].lower())):
        print(f"{hits}\t{len(used_in)}\t{word}\t{use}\t{scopes[word]}")
    if counts:
        found_words = {word for word, _ in per_word}
        for word, use, scope, _ in entries:
            if word not in found_words:
                print(f"0\t0\t{word}\t{truncate(use, PREFERRED_TERM_CAP)}\t{scopes[word]}")
    print(f"{len(entries)} deprecated term(s) from {glossary_path}; "
          f"{n} finding(s) in {len(paths)} file(s).", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
