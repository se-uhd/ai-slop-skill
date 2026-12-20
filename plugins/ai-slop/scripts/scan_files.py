#!/usr/bin/env python3
"""scan_files.py [--ste] [--glossary=<file>] [--changed] [--exclude=<pattern>] [--] <file> [<file> ...]

Runs the scans of run_scans.py on files and prints their rows as issues and
warnings on stderr. A file with a prose extension is scanned as a whole. In a
source or configuration file that extract_repo_text.py reads, only the
comments are scanned, each at its own line. A file of another kind is skipped
with a note.

The options besides those of run_scans.py:

  - `--changed`: only the rows on the lines of a file that differ from HEAD
    in Git, whoever changed them, as `git diff HEAD` shows them. Every line
    counts in a file that is not in HEAD and in a file outside Git, and no
    line counts in a file that Git ignores.
  - `--exclude=<pattern>`: skip a file if its path relative to the root of
    its repository matches the shell pattern, such as a file that quotes
    glyphs on purpose. The option can be given more than once.
  - `--`: the arguments after it are files, also when they start with `-`.

The exit codes are those of run_scans.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_scans import changed_lines, excluded, parse_arguments, report, run, scan_file  # noqa: E402

USAGE = ('usage: scan_files.py [--ste] [--glossary=<file>] [--changed] [--exclude=<pattern>] '
         '[--] <file> [<file> ...]')


def main(argv):
    parsed = parse_arguments(argv, USAGE, ('--changed', '--exclude'))
    if parsed is None:
        return 2
    options, paths = parsed
    if not paths:
        print(USAGE, file=sys.stderr)
        return 2
    results, notes, scanned = [], [], 0
    for path in paths:
        if excluded(path, options['exclude']):
            scanned += 1
            continue
        rows = scan_file(path, options['ste'], options['glossary'])
        if rows is None:
            notes.append(f'scan_files: cannot scan {path}: not a prose or source file that can be read')
            continue
        scanned += 1
        if options['changed']:
            lines = changed_lines(Path(path))
            if lines is not None:
                rows = [row for row in rows if row.line in lines]
        results.append((path, rows))
    code = report('scan_files', results, notes, 'Fix each issue in the file.')
    return code if scanned else 2


if __name__ == '__main__':
    run(main)
