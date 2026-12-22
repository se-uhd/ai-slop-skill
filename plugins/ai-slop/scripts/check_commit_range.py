#!/usr/bin/env python3
"""check_commit_range.py [--config PATH] <revision range>

Check the message of each commit of a revision range, such as
origin/main..HEAD, against the commit format of check_commit_format.py. The
settings come from `.ai-slop/commit-format.json` at the root of the Git
repository of the working directory, or from the file that `--config` names.
The CI of a project runs the script, such as on the commits of a pull
request. The script skips merges, the commits by Dependabot, and the commits
by an author with an email that ends with `[bot]@users.noreply.github.com`,
which GitHub gives its bots. A fixup, squash, or amend subject fails,
although the Git hook accepts it, because the author must squash the commit
before a merge. The script imports check_commit_format.py from its own directory,
so `/ai-slop:install-lint-hooks` copies both scripts into `.ai-slop/`.

Exits 0 when every message follows the format, 1 with each violation on
stderr when a message breaks it, and 2 on invalid arguments, settings that
cannot be read, or a failed git command.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_commit_format import check_message, default_config_path, load_config, report  # noqa: E402

# The suffix of the email of a GitHub App bot, such as
# 49699333+dependabot[bot]@users.noreply.github.com.
BOT_EMAIL = '[bot]@users.noreply.github.com'


class GitError(Exception):
    pass


def git(*args):
    result = subprocess.run(['git', *args], capture_output=True)
    if result.returncode:
        raise GitError(result.stderr.decode('utf-8', 'replace').strip())
    return result.stdout.decode('utf-8', 'replace')


def commits(*revisions):
    """Yield the abbreviated hash and the message of each commit that
    `git log` lists for the revisions, without merges and the commits by
    Dependabot or another bot."""
    log = git('log', '-z', '--no-merges', '--format=%h%x1f%ae%x1f%B', *revisions, '--')
    for record in filter(None, log.split('\0')):
        sha, email, message = record.split('\x1f', 2)
        if 'dependabot' not in email and not email.endswith(BOT_EMAIL):
            yield sha, message


def main(argv):
    args = argv[1:]
    config_path = None
    if len(args) == 3 and args[0] == '--config':
        config_path, args = Path(args[1]), args[2:]
    if len(args) != 1 or args[0].startswith('-'):
        print('usage: check_commit_range.py [--config PATH] <revision range>', file=sys.stderr)
        return 2
    config_path = config_path or default_config_path()
    try:
        config = load_config(config_path)
        results = [(f'commit {sha}', check_message(message, config, autosquash=False))
                   for sha, message in commits(args[0])]
    except (OSError, ValueError, GitError) as error:
        print(f'check_commit_range.py: {error}', file=sys.stderr)
        return 2
    return report(results, config_path)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
