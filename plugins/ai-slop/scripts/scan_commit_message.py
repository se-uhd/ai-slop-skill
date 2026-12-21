#!/usr/bin/env python3
"""scan_commit_message.py [--ste] [--glossary=<file>] <file>

Scans a commit message file with the detectors of run_scans.py, such as the
file that Git passes to a `commit-msg` hook, and prints the findings as errors
and warnings on stderr. The runner skips the comment lines and the lines from
the scissors line on. A comment line starts with the comment
character of Git, which is `#` unless `core.commentString` or
`core.commentChar` sets another one. Git removes the comment lines from a
message that it opens in the editor and keeps them in a message of `git commit
-m`, and the runner skips them in both cases.

The options and the exit codes are those of run_scans.py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_scans import git, parse_arguments, report, run, scan_text  # noqa: E402

USAGE = 'usage: scan_commit_message.py [--ste] [--glossary=<file>] <file>'

SCISSORS = re.compile(r'(\S+) -+ >8 -+')


def comment_prefix(text):
    """Return the comment character of Git for a message: the value of
    core.commentString or core.commentChar, or, for `auto`, the prefix of
    the scissors line of the message, and `#` by default."""
    for key in ('core.commentString', 'core.commentChar'):
        value = git('.', 'config', '--get', key).stdout.rstrip('\n')
        if value and value != 'auto':
            return value
        if value == 'auto':
            for line in text.split('\n'):
                m = SCISSORS.fullmatch(line.rstrip())
                if m:
                    return m.group(1)
            break
    return '#'


def message_text(text, prefix='#'):
    """Return a commit message with blank lines in place of the comment
    lines, which start with the prefix, and without the lines from the
    scissors line on. The line numbers stay those of the file."""
    lines = []
    for line in text.split('\n'):
        m = SCISSORS.fullmatch(line.rstrip())
        if m and m.group(1) == prefix:
            break
        lines.append('' if line.startswith(prefix) else line)
    return '\n'.join(lines)


def main(argv):
    parsed = parse_arguments(argv, USAGE)
    if parsed is None:
        return 2
    options, paths = parsed
    if len(paths) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        text = Path(paths[0]).read_text(encoding='utf-8', errors='replace')
    except OSError:
        print(f'scan_commit_message: cannot scan {paths[0]}: not a commit message file that can be read',
              file=sys.stderr)
        return 2
    findings = scan_text(message_text(text, comment_prefix(text)), '.txt', options['ste'], options['glossary'])
    return report('scan_commit_message', [(paths[0], findings)], [],
                  'Fix each error in the commit message, and commit again.')


if __name__ == '__main__':
    run(main)
