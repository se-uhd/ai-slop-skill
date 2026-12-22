#!/usr/bin/env python3
"""check_commit_range.py <revision range>

Check the message of each commit of a revision range, such as
origin/main..HEAD, in the current repository against the format of
plugins/ai-slop/scripts/check_commit_format.py with the settings in
.ai-slop/commit-format.json. The script skips merges, commits by Dependabot, and
the commits up to the tag LAST_RELEASE_BEFORE_FORMAT, which were released
before the format applied. A scope may also name a skill in the tree of its
own commit, so a released commit keeps the scopes of its release when a later
release renames a skill. A fixup, squash, or amend subject fails, because
the author must squash the commit before a merge. The workflow
check-commit-messages.yml runs the script on the commits of a pull request
and of a push to main.

Exits 0 when every message follows the format, 1 with each violation on
stderr when a message breaks it, and 2 on invalid arguments or a failed git
command.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'plugins' / 'ai-slop' / 'scripts'))
from check_commit_format import CONFIG, check_message, load_config, report  # noqa: E402

LAST_RELEASE_BEFORE_FORMAT = '2026-11_rev9'
SKILLS_PATH = 'plugins/ai-slop/skills/'


class GitError(Exception):
    pass


def git(*args):
    result = subprocess.run(['git', *args], capture_output=True)
    if result.returncode:
        raise GitError(result.stderr.decode('utf-8', 'replace').strip())
    return result.stdout.decode('utf-8', 'replace')


def scopes_of(sha, scopes):
    """Return the scopes and the names of the skills in the tree of a commit,
    sorted."""
    listing = git('ls-tree', '--full-tree', '-r', '--name-only', sha, '--', SKILLS_PATH)
    skills = set()
    for path in listing.splitlines():
        name, _, rest = path.removeprefix(SKILLS_PATH).partition('/')
        if rest == 'SKILL.md':
            skills.add(name)
    return sorted(skills | set(scopes))


def commits(revision_range):
    """Yield the abbreviated hash and the message of each commit in the range
    that the format applies to."""
    tag = f'refs/tags/{LAST_RELEASE_BEFORE_FORMAT}'
    try:
        git('rev-parse', '-q', '--verify', tag)
    except GitError:
        raise GitError(f'the tag {LAST_RELEASE_BEFORE_FORMAT} is missing, so the commits '
                       'before the format cannot be skipped. Fetch it with git fetch --tags.') from None
    log = git('log', '-z', '--no-merges', '--format=%h%x1f%ae%x1f%B',
              revision_range, f'^{tag}', '--')
    for record in filter(None, log.split('\0')):
        sha, email, message = record.split('\x1f', 2)
        if 'dependabot' not in email:
            yield sha, message


def main(argv):
    if len(argv) != 2 or argv[1].startswith('-'):
        print('usage: check_commit_range.py <revision range>', file=sys.stderr)
        return 2
    config_path = ROOT / CONFIG
    config = load_config(config_path)
    try:
        results = [(f'commit {sha}', check_message(message, {**config, 'scopes': scopes_of(sha, config['scopes'])},
                                                   autosquash=False))
                   for sha, message in commits(argv[1])]
    except GitError as error:
        print(f'check_commit_range.py: {error}', file=sys.stderr)
        return 2
    return report(results, config_path)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
