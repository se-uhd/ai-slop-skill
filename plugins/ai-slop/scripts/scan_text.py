#!/usr/bin/env python3
"""scan_text.py [--ste] [--glossary=<file>] < <text>

Scans a text on stdin as Markdown with the detectors of run_scans.py, such as
a reply, the brief of a subagent, or the report of a subagent, and prints the
findings as errors and warnings on stderr, with `text` as the name of the
file. The options and the exit codes are the same as in run_scans.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_scans import parse_arguments, report, run, scan_text  # noqa: E402

USAGE = 'usage: scan_text.py [--ste] [--glossary=<file>] < <text>'


def main(argv):
    parsed = parse_arguments(argv, USAGE)
    if parsed is None:
        return 2
    options, paths = parsed
    if paths:
        print(USAGE, file=sys.stderr)
        return 2
    text = sys.stdin.read()
    results = [('text', scan_text(text, '.md', options['ste'], options['glossary']))] if text.strip() else []
    return report('scan_text', results, [], 'Fix each error, and send the text again.')


if __name__ == '__main__':
    run(main)
