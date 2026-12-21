#!/usr/bin/env python3
"""print_rows.py: the command-line loop of a detector.

Each `find_*` detector finds the places of one rule and calls this module to
print them. A detector prints one tab-separated finding per place to stdout:

    <file>:<line>:<col>\\t<kind>\\t<context>

`<line>` and `<col>` are 1-based. The findings of a file are sorted by line
and column. A one-line summary is always printed to stderr, with the count of
each kind of the detector:

    scanned 1 file(s); 2 finding(s) [repeated-sentence=2]

A detector exits 0 when it read at least one of the files that it was given,
whether or not it found something. It exits 2 for invalid arguments: no
arguments, or paths of which none can be read. The exit code 2 guards against
a common zsh mistake. An unquoted variable is not split on whitespace, so a
whole file list arrives as one unreadable argument, which would otherwise
look like a run without findings.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_unreadable_paths import report_unreadable_path  # noqa: E402


def truncate(text, limit=120):
    """Collapse runs of whitespace in `text` and cap the result at `limit`
    characters, ending with '...' on truncation."""
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + '...'


def read_text(path):
    """Return the text of the file, or None after the note for a path that
    cannot be read."""
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError as e:
        report_unreadable_path(path, e)
        return None


def print_rows(shown, rows, counts):
    """Print the (line, col, kind, context) findings of one file, sorted by
    line and column, with `shown` as the name of the file, and add each
    finding to the count of its kind."""
    for line, col, kind, context in sorted(rows, key=lambda r: (r[0], r[1])):
        counts[kind] += 1
        print(f"{shown}:{line}:{col}\t{kind}\t{context}")


def print_summary(files, given, counts, what='path'):
    """Print the summary of a detector on stderr and return its exit code: 2
    when it read none of the `given` paths, and 0 otherwise."""
    breakdown = ' '.join(f"{kind}={count}" for kind, count in counts.items())
    print(f"scanned {files} file(s); {sum(counts.values())} finding(s) [{breakdown}]", file=sys.stderr)
    if files == 0:
        print(f"cannot read any of the {given} {what}(s), so the detector searched nothing",
              file=sys.stderr)
        return 2
    return 0


def scan_files(argv, find, kinds):
    """Run the command-line loop of a detector that reads each file on its
    own: call `find(path, text)` for each path of `argv[1:]`, print its
    findings and the summary, and return the exit code. `find` returns the
    (line, col, kind, context) findings of the file, and `kinds` lists the kinds that it can
    return."""
    if len(argv) < 2:
        print(f"usage: {Path(argv[0]).name} <file> [<file> ...]", file=sys.stderr)
        return 2
    counts = dict.fromkeys(kinds, 0)
    files = 0
    for path in argv[1:]:
        text = read_text(path)
        if text is None:
            continue
        files += 1
        print_rows(path, find(Path(path), text), counts)
    return print_summary(files, len(argv) - 1, counts)


def scan_glossary_tables(argv, find, kinds):
    """Run the command-line loop of a detector that reads the tables of a
    glossary: read the glossary `argv[1]`, call `find(text)`, print its
    findings and the summary, and return the exit code. `find` returns a
    description of what it read, such as "12 definition(s)", and its (line,
    kind, term, context) findings, which print as

        <glossary>:<line>\\t<kind>\\t<term>\\t<context>

    The exit code is 2 for invalid arguments and for a glossary that cannot
    be read, and 0 otherwise."""
    if len(argv) != 2 or argv[1].startswith('-'):
        print(f"usage: {Path(argv[0]).name} <glossary>", file=sys.stderr)
        return 2
    text = read_text(argv[1])
    if text is None:
        return 2
    read, findings = find(text)
    counts = dict.fromkeys(kinds, 0)
    for line, kind, term, context in sorted(findings, key=lambda f: f[0]):
        counts[kind] += 1
        print(f"{argv[1]}:{line}\t{kind}\t{term}\t{context}")
    breakdown = ' '.join(f"{kind}={count}" for kind, count in counts.items())
    print(f"{argv[1]}: {read}; {sum(counts.values())} finding(s) [{breakdown}]", file=sys.stderr)
    return 0
