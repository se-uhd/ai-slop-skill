#!/usr/bin/env python3
"""remove_runners.py [<project>]

Removes the vendored copy of the runners and the detectors of ai-slop that
copy_runners.py wrote into `.ai-slop/hooks/` of one project, and `.ai-slop/`
when nothing else is left in it. `/ai-slop:remove-hooks` runs it. The project is found as in
copy_runners.py. The hook commands of the project that call the copy stay,
and they let every action proceed, since a runner that does not exist cannot
exit with 1.

Exit codes: 0 on success, also when the project does not have a copy, and 2
for invalid arguments, a project that is not a directory, or a file that the
script cannot remove.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_runners import COPY, project_dir  # noqa: E402


def remove_runners(root):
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
        remove_runners(root)
    except OSError as e:
        print(f'remove_runners: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
