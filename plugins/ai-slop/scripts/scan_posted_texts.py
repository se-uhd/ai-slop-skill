#!/usr/bin/env python3
"""scan_posted_texts.py [--ste] [--glossary=<file>] < <command>

Scans the titles, bodies, and comments that a shell command on stdin posts
with gh, glab, or `git push` (parse_shell_command.py) with the detectors of
run_scans.py, without running the command, and prints the findings as errors
and warnings on stderr, with the label of each text as the name of the file. A
command that posts nothing does not give a finding. When the command reads a
text from a file that the runner cannot read, a note names the file. The
options and the exit codes are those of run_scans.py.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_shell_command import posts  # noqa: E402
from run_scans import parse_arguments, report, run, scan_text  # noqa: E402

USAGE = 'usage: scan_posted_texts.py [--ste] [--glossary=<file>] < <command>'


def main(argv):
    parsed = parse_arguments(argv, USAGE)
    if parsed is None:
        return 2
    options, paths = parsed
    if paths:
        print(USAGE, file=sys.stderr)
        return 2
    found = posts(sys.stdin.read(), os.getcwd())
    results = [(label, scan_text(text, '.md', options['ste'], options['glossary'])) for label, text in found.texts]
    notes = [f'scan_posted_texts: not scanned: {reason}' for reason in found.unreadable]
    return report('scan_posted_texts', results, notes,
                  'Fix each error in the texts that the command posts, and run the command again.')


if __name__ == '__main__':
    run(main)
