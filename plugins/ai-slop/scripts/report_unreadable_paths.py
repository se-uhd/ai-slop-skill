#!/usr/bin/env python3
"""report_unreadable_paths.py: the warning for a path that cannot be read.

Each helper script that reads the paths of its command line calls
`report_unreadable_path` for a path that it cannot read. The hint about
several paths joined into one targets a common zsh mistake. An unquoted
variable is not split on whitespace, so a whole file list arrives as a single
over-long, unreadable argument, which would otherwise look like a clean
"nothing to do" run.
"""
import errno
import sys


def report_unreadable_path(path, err):
    """Print a friendly stderr warning for an unreadable path. Truncates the
    path so an over-long argument cannot fill the terminal, and adds a hint when
    the argument looks like several paths collapsed into one (in zsh, an
    unquoted variable holding a file list)."""
    shown = str(path)
    if len(shown) > 80:
        shown = shown[:77] + '...'
    print(f"warning: cannot read {shown!r}: {err.strerror or err}", file=sys.stderr)
    if getattr(err, 'errno', None) == errno.ENAMETOOLONG or '\n' in str(path):
        print(
            "  hint: this argument looks like several paths joined into one. "
            "Pass each file as a separate argument (in zsh, unquoted variables "
            "are not split on spaces; use an array or xargs).",
            file=sys.stderr,
        )
