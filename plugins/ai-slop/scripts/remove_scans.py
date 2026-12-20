#!/usr/bin/env python3
"""remove_scans.py [<project>]

Removes the copy of the scans of ai-slop that copy_scans.py wrote into
`.ai-slop/hooks/` of one project, and `.ai-slop/` when nothing else is left
in it. `/ai-slop:remove-scans` runs it. The project is found as in
copy_scans.py. The hook commands of the project that call the copy stay, and
they let every action proceed, since a runner that does not exist cannot exit
with 1.

Exit codes: 0 on success, also when there is no copy, and 2 on a usage
error, a project that is not a directory, or a file that the script cannot
remove.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_scans import COPY, project_dir  # noqa: E402


def remove_scans(root):
    copy = root / COPY
    if copy.exists():
        shutil.rmtree(copy)
        print(f'removed {COPY.as_posix()}/', file=sys.stderr)
    try:
        copy.parent.rmdir()
    except OSError:
        pass


def main(argv):
    root = project_dir(argv)
    if root is None:
        return 2
    try:
        remove_scans(root)
    except OSError as e:
        print(f'remove_scans: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
