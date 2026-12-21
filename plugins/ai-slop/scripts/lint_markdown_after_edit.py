#!/usr/bin/env python3
"""lint_markdown_after_edit.py <tool> < <hook event>

The hook command of ai-slop in Claude Code and Codex that lints each Markdown
file of an edit with lint_markdown.py. `<tool>` is `claude-code`, whose event
names the file in `tool_input.file_path`, or `codex`, whose `apply_patch`
event names the files in the patch. A project turns the hook on with the file
`.ai-slop/markdown-lint.json` at its root, which is the configuration of
PyMarkdown for lint_markdown.py, such as `{}` for its defaults. In a project
without the file, the hook does nothing.

Exit codes: 0, or 2 with the findings on stderr, which the tool shows to the
agent after the edit.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

LINTER = Path(__file__).resolve().parent / 'lint_markdown.py'
CONFIG = Path('.ai-slop') / 'markdown-lint.json'
PATCH_PATH_RE = re.compile(r'^\s*\*\*\* (?:Add File|Update File|Move to): (.+?)\s*$', re.M)
MARKDOWN = ('.md', '.markdown')


def edited_files(tool, event):
    """The paths of the files of the edit, absolute against the `cwd` of the event."""
    tool_input = event.get('tool_input') or {}
    if tool == 'claude-code':
        paths = [tool_input.get('file_path') or '']
    else:
        paths = PATCH_PATH_RE.findall(tool_input.get('command') or '')
    cwd = Path(event.get('cwd') or '.')
    return [cwd / path for path in paths if path]


def project_root(path):
    result = subprocess.run(['git', '-C', str(path.parent), 'rev-parse', '--show-toplevel'],
                            capture_output=True, text=True)
    return Path(result.stdout.strip()) if result.returncode == 0 else None


def main(argv):
    if len(argv) != 2 or argv[1] not in ('claude-code', 'codex'):
        print('usage: lint_markdown_after_edit.py {claude-code|codex}', file=sys.stderr)
        return 0
    try:
        event = json.loads(sys.stdin.read() or '{}')
    except json.JSONDecodeError:
        return 0
    findings = []
    for path in edited_files(argv[1], event):
        root = project_root(path) if path.suffix.lower() in MARKDOWN and path.is_file() else None
        if root is None or not (root / CONFIG).is_file():
            continue
        result = subprocess.run([sys.executable, str(LINTER), '--config', str(root / CONFIG), str(path)],
                                capture_output=True, text=True)
        if result.returncode == 1:
            findings.append(result.stdout.strip())
    if not findings:
        return 0
    print('\n'.join(findings + ['Fix each finding of the Markdown linter in the file.']), file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
