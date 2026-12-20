#!/usr/bin/env python3
"""scan_inserted_text.py [--ste] [--glossary=<file>] [--exclude=<pattern>] <file> < <text>

Runs the scans of run_scans.py on the text that an edit inserted into a file
and prints their rows as issues and warnings on stderr. The text comes on
stdin, with a NUL character between two parts of an edit. The script scans
the whole file, so that a fence or a comment keeps its context, and keeps an
issue only at a position inside a part and a warning only on a line that a
part touches. A hook after an edit can therefore scan what the agent wrote
without the older text of the file, which a person may have written. A part
that the file does not contain, and a deletion, which inserts nothing, do not
give a row.

`--exclude=<pattern>` skips the file if its path relative to the root of its
repository matches the shell pattern, such as a file that quotes glyphs on
purpose. The option can be given more than once. The other options and the
exit codes are those of run_scans.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_scans import excluded, inserted_rows, parse_arguments, report, run, scan_file  # noqa: E402

USAGE = 'usage: scan_inserted_text.py [--ste] [--glossary=<file>] [--exclude=<pattern>] <file> < <text>'


def main(argv):
    parsed = parse_arguments(argv, USAGE, ('--exclude',))
    if parsed is None:
        return 2
    options, paths = parsed
    if len(paths) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    path = paths[0]
    parts = sys.stdin.read().split('\0')
    if not any(part.strip() for part in parts) or excluded(path, options['exclude']):
        return 0
    rows = scan_file(path, options['ste'], options['glossary'])
    if rows is None:
        print(f'scan_inserted_text: cannot scan {path}: not a prose or source file that can be read',
              file=sys.stderr)
        return 2
    return report('scan_inserted_text', [(path, inserted_rows(path, parts, rows))], [],
                  'The edit is in the file. Fix each issue in the text that it inserted.')


if __name__ == '__main__':
    run(main)
