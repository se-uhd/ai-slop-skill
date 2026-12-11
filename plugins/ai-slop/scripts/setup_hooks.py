#!/usr/bin/env python3
"""setup_hooks.py [<project>] [--clients=claude,codex,pi] [--off]

Turns the hooks of ai-slop on or off in one project. `/ai-slop:hooks` runs
it, and nothing goes into the global configuration of a client. The project
is the given directory, else the root of the Git repository of the working
directory, else the working directory.

Without `--off`, the script writes these files into the project:

  - `.ai-slop/hooks/`: a copy of prose_hook.py and of the modules that it
    imports (MODULES), with the version of the bundle in `VERSION`. A run
    replaces the copy, so running the script again updates the hooks.
  - `.ai-slop/hooks.toml`: the configuration (CONFIG_TEMPLATE), only when the
    file does not exist, so that a run keeps the changes of the user.
  - `.claude/settings.json` for Claude Code and `.codex/hooks.json` for
    Codex: the hook groups that run the copy (CLAUDE_HOOKS, CODEX_HOOKS),
    merged into an existing file. A run replaces the groups of an earlier
    run and keeps every other key and group.
  - `.pi/extensions/ai-slop-hooks.ts` for pi: a copy of
    `hooks/pi-extension.ts` of the bundle.

`--clients` names the clients to configure (default: all three). With
`--off`, the script removes its groups from both JSON files, removes a JSON
file that holds nothing else and a directory that is then empty, and deletes
the pi extension and `.ai-slop/` with the configuration. A file that Git ignores in the project is named on
stderr, since the hooks then do not reach another clone. Exit codes: 0 on
success and 2 on a usage error or a JSON file that cannot be read.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN = SCRIPTS.parent
PLUGIN_JSON = PLUGIN / '.claude-plugin' / 'plugin.json'
PI_TEMPLATE = PLUGIN / 'hooks' / 'pi-extension.ts'
HOOK = '.ai-slop/hooks/prose_hook.py'
MODULES = ('prose_hook.py', 'check_prose.py', 'shell_line.py', 'scan_io.py', 'scan_glyphs.py',
           'scan_reference.py', 'scan_repeats.py', 'scan_sentences.py', 'scan_repo.py',
           'scan_glossary.py')
CLIENTS = ('claude', 'codex', 'pi')
PI_EXTENSION = Path('.pi') / 'extensions' / 'ai-slop-hooks.ts'

CLAUDE_COMMAND = f'f="$CLAUDE_PROJECT_DIR/{HOOK}"; [ -f "$f" ] || exit 0; exec python3 "$f"'
# Codex runs a hook in the working directory of the session, so the command
# looks for the copy in that directory and the directories above it.
CODEX_COMMAND = (f'd=$PWD; while [ "$d" != / ] && [ ! -f "$d/{HOOK}" ]; do d=$(dirname "$d"); done; '
                 f'[ -f "$d/{HOOK}" ] || exit 0; exec python3 "$d/{HOOK}"')
CLAUDE_HOOKS = {
    'UserPromptSubmit': None,
    'PreToolUse': 'Bash|Agent|Task|SendMessage|SubagentHandback|mcp__.*',
    'PostToolUse': 'Bash|Edit|Write|MultiEdit',
    'PostToolUseFailure': 'Bash',
    'SubagentStop': None,
    'Stop': None,
}
CODEX_HOOKS = {
    'UserPromptSubmit': (None, None),
    'PreToolUse': ('Bash|mcp__.*', 'Checking the text that the call posts'),
    'PostToolUse': ('Bash|apply_patch', 'Checking the edited file or the new commit'),
    'SubagentStop': (None, 'Checking the report of the subagent'),
    'Stop': (None, None),
}

CONFIG_TEMPLATE = '''\
# The hooks of ai-slop check the prose that an agent writes in this project
# with the deterministic scans of ai-slop. A finding goes back to the agent
# with its rule and its line, and a candidate that needs judgment is a note.
# /ai-slop:hooks wrote this file, and `/ai-slop:hooks --off` removes the hooks
# from the project. A change applies to the next event.

# The kinds of text to check. Set a kind to false to turn its check off.
[texts]
edits = true    # prose files and the comments of source files, after an edit
commits = true  # the message of each new commit, after `git commit`
posts = true    # titles, bodies, and comments of gh, glab, and git push, before the call
briefs = true   # the brief to a subagent, before the call
reports = true  # the report of a subagent, before it returns
replies = true  # the findings in the last reply, as a note at the next prompt

[scans]
# The sentence scan of the STE layer: true for all kinds, or a list of kinds,
# such as ["briefs", "reports"].
ste = false
# The glossary whose vocabulary to avoid gives candidates. "" turns it off.
glossary = "GLOSSARY.md"
# The files that the check of an edit skips, as shell patterns relative to the
# root of the repository, such as a file that documents glyphs.
exclude = []

# Each [[post-tools]] table names a tool that posts a text, such as the tool
# of an MCP server that posts to a chat. `name` is a regular expression for
# the whole name of the tool, and `fields` names the fields of its input that
# hold the text (default ["text"]).
# [[post-tools]]
# name = "mcp__slack__slack_post_message"
# fields = ["text"]
'''


def version():
    return json.loads(PLUGIN_JSON.read_text(encoding='utf-8'))['version']


def project_dir(argument):
    if argument:
        return Path(argument).resolve()
    top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    return Path(top.stdout.strip()).resolve() if top.returncode == 0 else Path.cwd().resolve()


def ours(group):
    return any(HOOK in str(hook.get('command', '')) for hook in group.get('hooks', [])
               if isinstance(hook, dict))


def read_json(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('the file does not hold a JSON object')
    return data


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def without_ours(data):
    """Remove the groups of this script from the hooks of a configuration,
    and the events and the `hooks` key that are left empty."""
    hooks = data.get('hooks')
    if not isinstance(hooks, dict):
        return data
    for event in list(hooks):
        groups = [g for g in hooks[event] if not (isinstance(g, dict) and ours(g))]
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if not hooks:
        del data['hooks']
    return data


def claude_groups():
    groups = {}
    for event, matcher in CLAUDE_HOOKS.items():
        group = {'hooks': [{'type': 'command', 'command': CLAUDE_COMMAND, 'timeout': 120}]}
        if matcher:
            group = {'matcher': matcher, **group}
        groups[event] = group
    return groups


def codex_groups():
    groups = {}
    for event, (matcher, status) in CODEX_HOOKS.items():
        hook = {'type': 'command', 'command': CODEX_COMMAND, 'timeout': 120}
        if status:
            hook['statusMessage'] = status
        group = {'hooks': [hook]}
        if matcher:
            group = {'matcher': matcher, **group}
        groups[event] = group
    return groups


def merge(path, groups):
    """Replace the groups of this script in a JSON configuration."""
    data = without_ours(read_json(path))
    hooks = data.setdefault('hooks', {})
    for event, group in groups.items():
        hooks.setdefault(event, []).append(group)
    write_json(path, data)


def remove(path):
    """Remove the groups of this script from a JSON configuration, and the
    file when nothing else is left in it."""
    if not path.exists():
        return False
    data = read_json(path)
    before = json.dumps(data, sort_keys=True)
    data = without_ours(data)
    if json.dumps(data, sort_keys=True) == before:
        return False
    if data:
        write_json(path, data)
    else:
        path.unlink()
        prune(path.parent)
    return True


def prune(directory):
    """Remove a directory that the script left empty, such as `.codex/`."""
    try:
        directory.rmdir()
    except OSError:
        pass


def ignored(root, paths):
    """Return the paths that Git ignores in the project."""
    names = [str(p.relative_to(root)) for p in paths if p.exists()]
    if not names:
        return []
    result = subprocess.run(['git', '-C', str(root), 'check-ignore', '--', *names],
                            capture_output=True, text=True)
    return result.stdout.split() if result.returncode == 0 else []


def turn_on(root, clients):
    target = root / '.ai-slop'
    hooks = target / 'hooks'
    if hooks.exists():
        shutil.rmtree(hooks)
    hooks.mkdir(parents=True)
    for name in MODULES:
        shutil.copy2(SCRIPTS / name, hooks / name)
    (hooks / 'VERSION').write_text(version() + '\n', encoding='utf-8')
    written = [hooks]
    config = target / 'hooks.toml'
    if config.exists():
        print(f'kept {config.relative_to(root)}', file=sys.stderr)
    else:
        config.write_text(CONFIG_TEMPLATE, encoding='utf-8')
        print(f'wrote {config.relative_to(root)}', file=sys.stderr)
    written.append(config)
    print(f'copied the hook of ai-slop {version()} to {hooks.relative_to(root)}', file=sys.stderr)
    if 'claude' in clients:
        merge(root / '.claude' / 'settings.json', claude_groups())
        written.append(root / '.claude' / 'settings.json')
    if 'codex' in clients:
        merge(root / '.codex' / 'hooks.json', codex_groups())
        written.append(root / '.codex' / 'hooks.json')
    if 'pi' in clients:
        extension = root / PI_EXTENSION
        extension.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PI_TEMPLATE, extension)
        written.append(extension)
    for path in written[2:]:
        print(f'wrote {path.relative_to(root)}', file=sys.stderr)
    for name in ignored(root, written):
        print(f'warning: Git ignores {name}, so the hooks do not reach other clones', file=sys.stderr)


def turn_off(root):
    for path in (root / '.claude' / 'settings.json', root / '.codex' / 'hooks.json'):
        if remove(path):
            print(f'removed the hooks of ai-slop from {path.relative_to(root)}', file=sys.stderr)
    extension = root / PI_EXTENSION
    if extension.exists():
        extension.unlink()
        prune(extension.parent)
        prune(extension.parent.parent)
        print(f'removed {PI_EXTENSION}', file=sys.stderr)
    if (root / '.ai-slop').exists():
        shutil.rmtree(root / '.ai-slop')
        print('removed .ai-slop/', file=sys.stderr)


def main(argv):
    off, clients, positional = False, list(CLIENTS), []
    for arg in argv[1:]:
        if arg == '--off':
            off = True
        elif arg.startswith('--clients='):
            clients = [c for c in arg.split('=', 1)[1].split(',') if c]
            unknown = set(clients) - set(CLIENTS)
            if unknown or not clients:
                print(f'setup_hooks: unknown clients {sorted(unknown)}; use {",".join(CLIENTS)}',
                      file=sys.stderr)
                return 2
        elif arg.startswith('-'):
            print(f'setup_hooks: unknown option {arg}', file=sys.stderr)
            return 2
        else:
            positional.append(arg)
    if len(positional) > 1:
        print('usage: setup_hooks.py [<project>] [--clients=claude,codex,pi] [--off]', file=sys.stderr)
        return 2
    root = project_dir(positional[0] if positional else None)
    if not root.is_dir():
        print(f'setup_hooks: {root} is not a directory', file=sys.stderr)
        return 2
    try:
        if off:
            turn_off(root)
        else:
            turn_on(root, clients)
    except (ValueError, OSError) as e:
        print(f'setup_hooks: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
