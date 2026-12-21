#!/usr/bin/env python3
"""remind_of_writing_rules.py <tool> <event> < <hook event>

The hook command of ai-slop in Claude Code and Codex that reminds the agent
to apply the writing rules. `<tool>` is `claude-code` or `codex`, and
`<event>` is one of:

  - `edit`: after an edit, the hook adds the prompt of hooks/reminder.json to
    the result of the edit as `additionalContext`, without blocking.
  - `command`: before a shell command that posts or commits a text, which a
    pattern of `commands` in hooks/reminder.json matches, the hook blocks the
    command with the prompt on stderr and exit code 2. The next such command
    of the session within `reminderMinutes` passes, so that the agent can send
    the command again after its check.

The prompt names the WRITING.md at the root of the project, or else the global
rules file that /ai-slop:install-global-writing-rules writes for the tool:
~/.claude/rules/writing-rules.md, or writing-rules.md in CODEX_HOME, which is
~/.codex when the variable is unset. When neither file exists, the hook does
nothing, so it is active only where the writing rules are installed.
Exit codes: 0, or 2 to block a command.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REMINDER = Path(__file__).resolve().parent.parent / 'hooks' / 'reminder.json'
TOOLS = ('claude-code', 'codex')
EVENTS = ('edit', 'command')


def project_root(cwd):
    """The root of the Git repository of the directory, or the directory."""
    result = subprocess.run(['git', '-C', cwd, 'rev-parse', '--show-toplevel'],
                            capture_output=True, text=True)
    return Path(result.stdout.strip()) if result.returncode == 0 else Path(cwd)


def global_rules(tool):
    if tool == 'codex':
        return Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex') / 'writing-rules.md'
    return Path.home() / '.claude' / 'rules' / 'writing-rules.md'


def rules_file(config, tool, cwd):
    """The installed writing rules: the WRITING.md of the project, else the
    global rules file of the tool, or None when neither exists."""
    project = project_root(cwd) / config['projectRules']
    if project.is_file():
        return project
    path = global_rules(tool)
    return path if path.is_file() else None


def posts_text(config, command):
    """True when a pattern of the configuration matches the shell command."""
    return any(re.search(pattern, command) for pattern in config['commands'])


def reminded(config, session):
    """True when the session got the reminder for a command within
    `reminderMinutes`, and forget that reminder. Otherwise note the reminder
    and return False."""
    key = hashlib.sha256(session.encode()).hexdigest()[:16]
    mark = Path(tempfile.gettempdir()) / 'ai-slop' / f'reminded-{key}'
    if mark.exists() and time.time() - mark.stat().st_mtime < config['reminderMinutes'] * 60:
        mark.unlink()
        return True
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.touch()
    return False


def main(argv):
    if len(argv) != 3 or argv[1] not in TOOLS or argv[2] not in EVENTS:
        print(f'usage: remind_of_writing_rules.py {{{"|".join(TOOLS)}}} {{{"|".join(EVENTS)}}}',
              file=sys.stderr)
        return 0
    tool, kind = argv[1], argv[2]
    config = json.loads(REMINDER.read_text(encoding='utf-8'))
    try:
        event = json.loads(sys.stdin.read() or '{}')
    except json.JSONDecodeError:
        return 0
    rules = rules_file(config, tool, event.get('cwd') or os.getcwd())
    if rules is None:
        return 0
    prompt = config['prompt'].format(rules=rules)
    if kind == 'edit':
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': prompt}}))
        return 0
    command = (event.get('tool_input') or {}).get('command') or ''
    if not posts_text(config, command) or reminded(config, str(event.get('session_id') or '')):
        return 0
    print(prompt, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
