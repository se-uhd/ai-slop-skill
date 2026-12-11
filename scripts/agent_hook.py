#!/usr/bin/env python3
"""Hook that checks the work of an agent in this repository.

Claude Code (.claude/settings.json) and Codex (.codex/hooks.json) run the
script for the events and tools of the hook groups that setup_hooks.py writes
into a project (CLAUDE_HOOKS, CODEX_HOOKS), and pass the event as JSON on
stdin. The pi extension .pi/extensions/ai-slop-checks.ts passes the events of
pi in the same form.

The script runs prose_hook.py of the bundle in this checkout, not a copy in
.ai-slop/hooks/, so that a change of the hook applies at once. prose_hook.py
reads .ai-slop/hooks.toml of this repository and checks the edits, the commit
messages, the posts, the briefs, the reports, and the replies of the agent.
The script passes the answer of prose_hook.py on unchanged, except at
PostToolUse, when it adds the checks of this repository:

  - When a shell command runs `git commit` in this repository or in one of
    its worktrees, the script checks the commit at HEAD with
    check_commit_message.py. It finds the directory of the commit with
    shell_line.py of the bundle, which follows `cd <path>` and `git -C <path>`
    in the command, and it names the Git hook in .githooks/ while the clone
    has not enabled it.
  - When the tool edits a Markdown file of this repository, the script runs
    lint_markdown.py and check_markdown_limits.py on the file. It reads the
    edited files with prose_hook.py and skips a file in another repository, a
    file that git ignores, and the upstream-owned paths that AGENTS.md lists.

These checks run with the scripts of the worktree that holds the commit or
the file. The script returns their violations and the findings of
prose_hook.py in one answer, so that each comes back once. Exit code 2 returns
them on stderr to the agent: Claude Code shows them to the model, Codex
replaces the tool result with them, and the pi extension appends them to the
tool result. Without a violation or a finding, the script prints the notes of
both on stdout as `additionalContext` in the JSON that the clients read, and
exits 0. Exit code 1 reports a failure of a check itself.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
BUNDLE = PROJECT / 'plugins' / 'ai-slop' / 'scripts'
sys.path.insert(0, str(BUNDLE))
from prose_hook import edited_files  # noqa: E402
from shell_line import commit_dirs  # noqa: E402

PROSE_HOOK = BUNDLE / 'prose_hook.py'
CHECKER = 'scripts/check_commit_message.py'
LIMITS = 'scripts/check_markdown_limits.py'
LINTER = 'plugins/ai-slop/scripts/lint_markdown.py'
# The upstream-owned paths of AGENTS.md, which the pymarkdown-skill repository
# syncs into plugins/ai-slop/scripts/.
UPSTREAM_OWNED = ('plugins/ai-slop/scripts/_vendor/', 'plugins/ai-slop/scripts/bundled_licenses/',
                  'plugins/ai-slop/scripts/lint_markdown.py', 'plugins/ai-slop/scripts/check_baseline.py',
                  'plugins/ai-slop/scripts/refresh_vendor.py')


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
    command in a worktree of this repository. A note with the name of the Git hook
    is added while the clone has not enabled it."""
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


def check_markdown(path):
    """Return (violations, failures) for an edited Markdown file."""
    if path.suffix.lower() != '.md' or not path.is_file():
        return [], []
    root = in_project(path.parent)
    if root is None or not path.is_relative_to(root):
        return [], []
    relative = path.relative_to(root).as_posix()
    ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', relative]).returncode == 0
    if relative.startswith(UPSTREAM_OWNED) or ignored:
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


def prose_answer(result):
    """Return (violations, failures, notes) for the answer of prose_hook.py
    to a tool call: its findings on stderr with exit code 2, or its notes as
    `additionalContext` with exit code 0."""
    if result.returncode == 2:
        return [result.stderr.rstrip()], [], []
    if result.returncode:
        return [], [result.stderr.rstrip() or f'prose_hook.py failed with exit code {result.returncode}'], []
    if not result.stdout.strip():
        return [], [], []
    try:
        note = json.loads(result.stdout)['hookSpecificOutput']['additionalContext']
    except (ValueError, KeyError, TypeError):
        return [], [f'prose_hook.py printed an answer that is not JSON: {result.stdout.strip()}'], []
    return [], [], [note]


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(event, dict):
        return 0
    prose = subprocess.run([sys.executable, str(PROSE_HOOK)], input=json.dumps(event),
                           capture_output=True, text=True)
    tool_input = event.get('tool_input')
    if event.get('hook_event_name') != 'PostToolUse' or not isinstance(tool_input, dict):
        sys.stdout.write(prose.stdout)
        sys.stderr.write(prose.stderr)
        return prose.returncode
    cwd = Path(event.get('cwd') or os.getcwd())
    command = tool_input.get('command')
    violations, failures, notes = [], [], []
    if (event.get('tool_name') or '').lower() == 'bash' and isinstance(command, str):
        violations, failures, notes = check_commit(command, cwd)
    else:
        for path in edited_files(event, cwd):
            found = check_markdown(path)
            violations += found[0]
            failures += found[1]
    found = prose_answer(prose)
    violations += found[0]
    failures += found[1]
    notes += found[2]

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
