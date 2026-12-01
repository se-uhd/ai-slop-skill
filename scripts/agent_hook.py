#!/usr/bin/env python3
"""Hook that checks the result of a tool call of an agent in this repository.

Claude Code (.claude/settings.json) and Codex (.codex/hooks.json) run the
script after a tool call (PostToolUse) and pass the event as JSON on stdin.
The pi extension .pi/extensions/ai-slop-checks.ts passes an event of the same
form. The script reads these fields:

    cwd                   the working directory of the session
    tool_name             Bash (Claude Code, Codex) or bash (pi); Edit,
                          Write, or MultiEdit (Claude Code); apply_patch
                          (Codex); edit or write (pi)
    tool_input.command    the shell command, or the patch of apply_patch
    tool_input.file_path  the edited file (Claude Code)
    tool_input.path       the edited file (pi)

When a shell command runs `git commit` in this repository or in one of its
worktrees, the script checks the commit at HEAD with check_commit_message.py.
It finds the directory of the commit with shell_line.py of the bundle, which
follows `cd <path>` and `git -C <path>` in the command. When the tool edits a
Markdown file of this repository, the script runs lint_markdown.py and
check_markdown_limits.py on the file. It skips a file in another repository,
a file that git ignores, and the upstream-owned paths that AGENTS.md lists.
These checks run with the scripts of the worktree that holds the commit or
the file. The script reads the edited files and the text that an edit wrote
with prose_hook.py of the bundle, and it checks that text with check_prose.py
of the bundle.

Exit code 2 returns the violations on stderr to the agent: Claude Code shows
them to the model, Codex replaces the tool result with them, and the pi
extension appends them to the tool result. The rows that check_prose.py finds
in the text that an edit wrote do not block. Without a violation, the script
prints them on stdout as `additionalContext` in the JSON that Claude Code and
Codex read, and exits 0. So does a note after a commit in a clone that has
not enabled the Git hook in .githooks/. Exit code 1 reports a failure of a
check itself.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'plugins' / 'ai-slop' / 'scripts'))
from prose_hook import edit_rows, edited_files  # noqa: E402
from shell_line import commit_dirs  # noqa: E402

CHECKER = 'scripts/check_commit_message.py'
LIMITS = 'scripts/check_markdown_limits.py'
LINTER = 'plugins/ai-slop/scripts/lint_markdown.py'
# The upstream-owned paths of AGENTS.md, which the pymarkdown-skill repository
# syncs into plugins/ai-slop/scripts/.
UPSTREAM_OWNED = ('plugins/ai-slop/scripts/_vendor/', 'plugins/ai-slop/scripts/bundled_licenses/',
                  'plugins/ai-slop/scripts/lint_markdown.py', 'plugins/ai-slop/scripts/check_baseline.py',
                  'plugins/ai-slop/scripts/refresh_vendor.py')
MAX_PROSE_ROWS = 10


def git(directory, *args):
    result = subprocess.run(['git', '-C', str(directory), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def common_dir(directory):
    path = git(directory, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    return Path(path).resolve() if path else None


def in_project(directory):
    """Return the root of the worktree of this repository that holds the
    directory, or None for another repository."""
    repository = common_dir(directory)
    if repository is None or repository != common_dir(PROJECT):
        return None
    return Path(git(directory, 'rev-parse', '--show-toplevel')).resolve()


def script(root, relative):
    """Return a script of the worktree, or of this checkout when the
    worktree does not have it."""
    path = root / relative
    return path if path.is_file() else PROJECT / relative


def run(root, relative, *args, cwd=None):
    return subprocess.run([sys.executable, str(script(root, relative)), *args],
                          cwd=cwd or root, capture_output=True, text=True)


def check_commit(command, cwd):
    """Return (violations, failures, notes) for each `git commit` of the
    command in a worktree of this repository. A note names the Git hook while
    the clone has not enabled it."""
    violations, failures, notes = [], [], []
    for directory in commit_dirs(command, cwd):
        if not directory.is_dir() or in_project(directory) is None:
            continue
        root = in_project(directory)
        if git(directory, 'config', 'core.hooksPath') != '.githooks' and not notes:
            notes.append('The Git hook of this repository is off in this clone. Enable it with '
                         '`git config core.hooksPath .githooks`, so that git checks each message before '
                         'the commit.')
        result = run(root, CHECKER, '--range', 'HEAD^!', cwd=directory)
        if result.returncode == 1:
            violations.append(result.stderr.rstrip() + '\nRewrite the message with git commit --amend '
                              'before the commit is pushed.')
        elif result.returncode:
            failures.append(result.stderr.rstrip())
    return violations, failures, notes


def prose_notes(path, relative, chunks):
    """Return the rows that check_prose.py finds in the text that an edit
    wrote."""
    rows = [row.format(relative) for row in edit_rows(path, chunks, {}) or []]
    if len(rows) > MAX_PROSE_ROWS:
        rows = rows[:MAX_PROSE_ROWS] + [f'{relative}: {len(rows) - MAX_PROSE_ROWS} more']
    return rows


def check_markdown(path, chunks):
    """Return (violations, failures, notes) for an edited Markdown file."""
    if path.suffix.lower() != '.md' or not path.is_file():
        return [], [], []
    root = in_project(path.parent)
    if root is None or not path.is_relative_to(root):
        return [], [], []
    relative = path.relative_to(root).as_posix()
    ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', relative]).returncode == 0
    if relative.startswith(UPSTREAM_OWNED) or ignored:
        return [], [], []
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
    return violations, failures, prose_notes(path, relative, chunks)


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = event.get('tool_input') if isinstance(event, dict) else None
    if not isinstance(tool_input, dict):
        return 0
    cwd = Path(event.get('cwd') or os.getcwd())
    command = tool_input.get('command')
    violations, failures, notes, prose = [], [], [], []
    if (event.get('tool_name') or '').lower() == 'bash' and isinstance(command, str):
        violations, failures, notes = check_commit(command, cwd)
    else:
        for path, chunks in edited_files(event, cwd).items():
            found = check_markdown(path, chunks)
            violations += found[0]
            failures += found[1]
            prose += found[2]
    if prose:
        notes += ['check_prose.py found these rows in the text that the edit wrote. They do not block. '
                  'Fix a finding in prose, and judge each candidate.'] + prose

    advice = '\n'.join(notes)
    if violations:
        sys.stderr.write('\n'.join(violations + failures + ([advice] if advice else [])) + '\n')
        return 2
    if failures:
        sys.stderr.write('\n'.join(failures) + '\n')
        return 1
    if advice:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                 'additionalContext': advice}}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
