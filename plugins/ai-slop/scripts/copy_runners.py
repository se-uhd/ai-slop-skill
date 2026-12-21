#!/usr/bin/env python3
"""copy_runners.py [<project>]

Copies the runners of ai-slop and the modules that they import (MODULES),
such as the detectors, into `.ai-slop/hooks/` of one project, so that the
hooks of the project can call them without installing ai-slop.
`/ai-slop:install-hooks` runs it. The project is the given directory, else the
root of the Git repository of the working directory, else the working
directory.

The vendored copy contains the modules with the version of the plugin in
`VERSION`. A run replaces the copy, so running the script again updates the
runners and the detectors. The script does not write a configuration of an
agentic coding tool or of Git: the project calls the runners, such as
`.ai-slop/hooks/scan_text.py`, from its own hooks, as docs/hooks.md describes.
remove_runners.py removes the copy.

When Git ignores the copy, the script names it on stderr, since another clone
then does not get it. Exit codes: 0 on success, and 2 for invalid arguments, a
project that is not a directory, or a file that the script cannot copy.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN_JSON = SCRIPTS.parent / '.claude-plugin' / 'plugin.json'
RUNNERS = ('scan_files.py', 'scan_inserted_text.py', 'scan_commit_message.py', 'scan_text.py',
           'scan_posted_texts.py')
MODULES = RUNNERS + (
    'run_scans.py', 'find_em_dash_glyphs.py', 'find_non_ascii_glyphs.py', 'find_em_dashes.py',
    'find_sentence_initial_pronouns.py', 'find_quantifiers_used_as_pronouns.py', 'find_summarizing_nouns.py',
    'find_stand_ins.py', 'find_no_plus_noun_phrases.py', 'find_repeated_sentences.py', 'find_long_sentences.py',
    'find_consecutive_sentences_of_similar_length.py', 'find_passive_verbs.py', 'find_nominalizations.py',
    'find_deprecated_terms.py', 'detect_verbs.py', 'extract_repo_text.py', 'parse_glossary.py',
    'parse_shell_command.py', 'print_rows.py', 'read_lines_outside_code.py', 'report_unreadable_paths.py',
    'split_sentences.py', 'track_fenced_code_blocks.py')
COPY = Path('.ai-slop') / 'hooks'


def version():
    return json.loads(PLUGIN_JSON.read_text(encoding='utf-8'))['version']


def project_dir(argv):
    """Return the project of the arguments, or None after the usage line."""
    name = Path(argv[0]).name
    if len(argv) > 2 or any(arg.startswith('-') for arg in argv[1:]):
        print(f'usage: {name} [<project>]', file=sys.stderr)
        return None
    if len(argv) == 2:
        root = Path(argv[1]).resolve()
    else:
        top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
        root = Path(top.stdout.strip()).resolve() if top.returncode == 0 else Path.cwd().resolve()
    if not root.is_dir():
        print(f'{Path(name).stem}: {root} is not a directory', file=sys.stderr)
        return None
    return root


def copy_runners(root):
    copy = root / COPY
    if copy.exists():
        shutil.rmtree(copy)
    copy.mkdir(parents=True)
    for name in MODULES:
        shutil.copy2(SCRIPTS / name, copy / name)
    (copy / 'VERSION').write_text(version() + '\n', encoding='utf-8')
    print(f'copied the runners and the detectors of ai-slop {version()} to {COPY.as_posix()}/', file=sys.stderr)
    ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', '--', f'{COPY.as_posix()}/scan_text.py'])
    if ignored.returncode == 0:
        print(f'note: Git ignores {COPY.as_posix()}/, so other clones do not get the runners', file=sys.stderr)


def main(argv):
    root = project_dir(argv)
    if root is None:
        return 2
    try:
        copy_runners(root)
    except OSError as e:
        print(f'copy_runners: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
