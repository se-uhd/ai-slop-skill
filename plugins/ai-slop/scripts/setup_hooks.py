#!/usr/bin/env python3
"""setup_hooks.py [<project>] [--off]

Copies the checks of ai-slop into `.ai-slop/hooks/` of one project, so that
the hooks of the project can call them without installing ai-slop.
`/ai-slop:hooks` runs it. The project is the given directory, else the root
of the Git repository of the working directory, else the working directory.

The copy contains check_prose.py and the modules that it imports
(MODULES), with the version of the plugin in `VERSION`. A run replaces the
copy, so running the script again updates the checks. The script does not
write a configuration of an agent client or of Git: the project calls
`.ai-slop/hooks/check_prose.py` from its own hooks, as docs/hooks.md
describes. With `--off`, the script removes `.ai-slop/hooks/`, and
`.ai-slop/` when nothing else is left in it.

A copy that Git ignores is named on stderr, since another clone then does
not get it. Exit codes: 0 on success, and 2 on a usage error, a project
that is not a directory, or a file that the script cannot copy or remove.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN_JSON = SCRIPTS.parent / '.claude-plugin' / 'plugin.json'
MODULES = ('check_prose.py', 'shell_line.py', 'scan_io.py', 'scan_glyphs.py', 'scan_reference.py',
           'scan_repeats.py', 'scan_sentences.py', 'scan_repo.py', 'scan_glossary.py')
COPY = Path('.ai-slop') / 'hooks'


def version():
    return json.loads(PLUGIN_JSON.read_text(encoding='utf-8'))['version']


def project_dir(argument):
    if argument:
        return Path(argument).resolve()
    top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    return Path(top.stdout.strip()).resolve() if top.returncode == 0 else Path.cwd().resolve()


def turn_on(root):
    copy = root / COPY
    if copy.exists():
        shutil.rmtree(copy)
    copy.mkdir(parents=True)
    for name in MODULES:
        shutil.copy2(SCRIPTS / name, copy / name)
    (copy / 'VERSION').write_text(version() + '\n', encoding='utf-8')
    print(f'copied the checks of ai-slop {version()} to {COPY.as_posix()}/', file=sys.stderr)
    ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', '--', f'{COPY.as_posix()}/check_prose.py'])
    if ignored.returncode == 0:
        print(f'warning: Git ignores {COPY.as_posix()}/, so other clones do not get the checks', file=sys.stderr)


def turn_off(root):
    copy = root / COPY
    if copy.exists():
        shutil.rmtree(copy)
        print(f'removed {COPY.as_posix()}/', file=sys.stderr)
    try:
        copy.parent.rmdir()
    except OSError:
        pass


def main(argv):
    off, positional = False, []
    for arg in argv[1:]:
        if arg == '--off':
            off = True
        elif arg.startswith('-'):
            print(f'setup_hooks: unknown option {arg}', file=sys.stderr)
            return 2
        else:
            positional.append(arg)
    if len(positional) > 1:
        print('usage: setup_hooks.py [<project>] [--off]', file=sys.stderr)
        return 2
    root = project_dir(positional[0] if positional else None)
    if not root.is_dir():
        print(f'setup_hooks: {root} is not a directory', file=sys.stderr)
        return 2
    try:
        if off:
            turn_off(root)
        else:
            turn_on(root)
    except OSError as e:
        print(f'setup_hooks: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
