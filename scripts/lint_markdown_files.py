#!/usr/bin/env python3
"""lint_markdown_files.py <file> [<file> ...]

Runs the Markdown checks of this repository on the files that an agent
edited: lint_markdown.py and check_markdown_limits.py on each Markdown file
of a worktree of this repository. The hook commands in .claude/settings.json
and .codex/hooks.json and the pi extension .pi/extensions/lint-markdown-files.ts
pass the paths of the edited files. The script skips a file of another repository, a file that Git
ignores, a file that is not Markdown, and the upstream-owned paths that
AGENTS.md lists. Each check runs with the scripts and the limits of the
worktree that contains the file.

The script prints the violations on stderr. Exit codes: 0 without a
violation, 1 with at least one, and 2 without a file, when a check could not
run, or when the script fails.
"""
import subprocess
import sys
import traceback
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
LIMITS = 'scripts/check_markdown_limits.py'
LINTER = 'plugins/ai-slop/scripts/lint_markdown.py'
# The upstream-owned paths of AGENTS.md, which the pymarkdown-skill repository
# syncs into plugins/ai-slop/scripts/.
UPSTREAM_OWNED = ('plugins/ai-slop/scripts/_vendor/', 'plugins/ai-slop/scripts/bundled_licenses/',
                  'plugins/ai-slop/scripts/lint_markdown.py', 'plugins/ai-slop/scripts/check_baseline.py',
                  'plugins/ai-slop/scripts/refresh_vendored_code.py')


def git(directory, *args):
    """Return the output of git in the directory, or None when git fails or
    is missing."""
    try:
        result = subprocess.run(['git', '-C', str(directory), *args], capture_output=True, text=True)
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def common_dir(directory):
    path = git(directory, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    return Path(path).resolve() if path else None


def worktree(path):
    """Return the root of the worktree of this repository that contains the
    file, or None for a file of another repository and for a file in the
    directory of Git, which does not have a worktree."""
    if not path.parent.is_dir():
        return None
    repository = common_dir(path.parent)
    if repository is None or repository != common_dir(PROJECT):
        return None
    top = git(path.parent, 'rev-parse', '--show-toplevel')
    return Path(top).resolve() if top else None


def run(root, relative, *args):
    """Run a script of the worktree, or of this repository when the worktree
    does not have it."""
    script = root / relative if (root / relative).is_file() else PROJECT / relative
    return subprocess.run([sys.executable, str(script), *args], cwd=root, capture_output=True, text=True)


def check(path):
    """Return (violations, failures) for one file."""
    path = path.resolve()
    if path.suffix.lower() != '.md' or not path.is_file():
        return [], []
    root = worktree(path)
    if root is None or not path.is_relative_to(root):
        return [], []
    relative = path.relative_to(root).as_posix()
    if relative.startswith(UPSTREAM_OWNED) or git(root, 'check-ignore', '-q', relative) is not None:
        return [], []
    violations, failures = [], []
    lint = run(root, LINTER, relative)
    if lint.returncode == 1:
        violations.append(lint.stdout.rstrip())
    elif lint.returncode:
        failures.append(f'lint_markdown.py could not check {relative}: {lint.stderr.strip()}')
    limits = run(root, LIMITS, '--root', str(root), relative)
    if limits.returncode == 1:
        violations.append(limits.stderr.rstrip())
    elif limits.returncode:
        failures.append(limits.stderr.rstrip())
    return violations, failures


def main(argv):
    if len(argv) < 2:
        print('usage: lint_markdown_files.py <file> [<file> ...]', file=sys.stderr)
        return 2
    violations, failures = [], []
    for name in argv[1:]:
        found = check(Path(name))
        violations += found[0]
        failures += found[1]
    if violations or failures:
        print('\n'.join(violations + failures), file=sys.stderr)
    if violations:
        print('lint_markdown_files: The edit is in the file. Fix each violation.', file=sys.stderr)
    return 1 if violations else 2 if failures else 0


if __name__ == '__main__':
    try:
        code = main(sys.argv)
    except Exception:  # exit code 2, so that a hook command lets the action proceed
        traceback.print_exc()
        code = 2
    sys.exit(code)
