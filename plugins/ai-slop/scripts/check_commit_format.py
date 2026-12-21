#!/usr/bin/env python3
"""check_commit_format.py [--config PATH] <message file>

Check a commit message against the commit format of a project, which the file
`.ai-slop/commit-format.json` at the root of its Git repository sets, or the
file that `--config` names. The Git hook `commit-msg` of the project runs the
script with the message file that Git passes. Every key of the file is
optional, and the defaults are those of ai-slop-skill:

    {
      "types": ["feat", "fix", "docs", "refactor", "test", "build", "ci",
                "chore", "perf", "revert"],
      "scopes": null,
      "maxSubjectLength": 72,
      "maxLineLength": 72,
      "bullets": {"max": 5, "maxLines": 2},
      "release": null
    }

The subject has the form `type(scope)!: description` of Conventional Commits
1.0.0, with a type of `types`, has at most `maxSubjectLength` characters, and
does not end with a period. The scope is optional, and with a list in
`scopes`, it is one of the list. With a pattern in `release`, a subject with
the scope `release` must match the pattern in full, such as
`chore\\(release\\): \\d{4}-\\d{2}(?:_rev[1-9]\\d*)?`. Each line of the body has at
most `maxLineLength` characters. With `bullets`, a blank line and 1 to `max`
bullets follow the subject. A bullet starts with `- `, and it has at most
`maxLines` lines, with each continuation line indented by two spaces. With
`"bullets": null`, the body is free text. The trailers, such as
`Co-Authored-By:`, form the last paragraph in both cases.

The script ignores comment lines and the diff that `git commit --verbose` adds
below the scissors line, since Git removes both. Exits 0 when the message
follows the format, 1 with each violation on stderr when the message breaks
it, and 2 on invalid arguments or a file that cannot be read.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

CONFIG = Path('.ai-slop') / 'commit-format.json'
DEFAULTS = {
    'types': ['feat', 'fix', 'docs', 'refactor', 'test', 'build', 'ci', 'chore', 'perf', 'revert'],
    'scopes': None,
    'maxSubjectLength': 72,
    'maxLineLength': 72,
    'bullets': {'max': 5, 'maxLines': 2},
    'release': None,
}

SUBJECT = re.compile(r'(?P<type>\w+)(?:\((?P<scope>[^()]*)\))?!?: (?P<description>\S.*)')
TRAILER = re.compile(r'[A-Za-z][A-Za-z0-9-]*: \S')
BULLET = re.compile(r'- \S')
CONTINUATION = re.compile(r'  \S')
SCISSORS = re.compile(r'# -+ >8 -+')


def load_config(path):
    """Return the settings of the file merged into the defaults."""
    return {**DEFAULTS, **json.loads(Path(path).read_text(encoding='utf-8'))}


def clean(text, strip_comments):
    """Return the lines of a message as Git stores it, without trailing
    whitespace, repeated blank lines, or blank lines at the start and end.
    With strip_comments, also drop the comment lines and everything below the
    scissors line, which Git removes from a message written in an editor."""
    lines = []
    for line in text.replace('\r\n', '\n').split('\n'):
        if strip_comments and SCISSORS.fullmatch(line):
            break
        if strip_comments and line.startswith('#'):
            continue
        line = line.rstrip()
        if line or (lines and lines[-1]):
            lines.append(line)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def check_subject(subject, config):
    errors = []
    match = SUBJECT.fullmatch(subject)
    if not match:
        errors.append(f"the subject '{subject}' does not have the form "
                      "'type(scope): description'")
    else:
        kind, scope = match.group('type', 'scope')
        if kind not in config['types']:
            errors.append(f"the type '{kind}' is not one of {', '.join(config['types'])}")
        scopes = config['scopes']
        if scope is not None and scopes is not None and scope not in scopes:
            errors.append(f"the scope '{scope}' is not one of {', '.join(sorted(scopes))}")
        if scope == 'release' and config['release'] and not re.fullmatch(config['release'], subject):
            errors.append(f"a release commit has a subject that matches '{config['release']}'")
    if len(subject) > config['maxSubjectLength']:
        errors.append(f"the subject has {len(subject)} characters, more than {config['maxSubjectLength']}")
    if subject.endswith('.'):
        errors.append('the subject ends with a period')
    return errors


def check_message(text, config, strip_comments=False):
    """Return the violations of the format in one commit message."""
    lines = clean(text, strip_comments)
    if not lines:
        return ['the message is empty']
    errors = check_subject(lines[0], config)
    bullets = config['bullets']
    if len(lines) > 1 and lines[1]:
        return errors + ['a blank line must follow the subject']
    if len(lines) < 3:
        return errors + (['a blank line and at least one bullet must follow the subject'] if bullets else [])

    # The trailers, such as Co-Authored-By, form the last paragraph.
    end = len(lines)
    if '' in lines[2:]:
        last_blank = len(lines) - 1 - lines[::-1].index('')
        if all(TRAILER.match(line) for line in lines[last_blank + 1:]):
            end = last_blank

    count = 0
    lines_of_bullet = 0
    for number, line in enumerate(lines[2:end], start=3):
        if len(line) > config['maxLineLength']:
            errors.append(f"line {number} has {len(line)} characters, more than {config['maxLineLength']}")
        if not bullets:
            continue
        if BULLET.match(line):
            count += 1
            lines_of_bullet = 1
        elif CONTINUATION.match(line) and count:
            lines_of_bullet += 1
            if lines_of_bullet == bullets['maxLines'] + 1:
                errors.append(f"bullet {count} has more than {bullets['maxLines']} lines")
        else:
            errors.append(f"line {number} is neither a bullet ('- ') nor the continuation "
                          f"of one (two spaces): '{line}'")
    if bullets and not count:
        errors.append('the body has no bullet')
    elif bullets and count > bullets['max']:
        errors.append(f"the body has {count} bullets, more than {bullets['max']}")
    return errors


def report(results, config_path):
    """Print each violation of the (label, violations) pairs on stderr and
    return the exit code."""
    failed = False
    for label, violations in results:
        for violation in violations:
            print(f'{label}: {violation}', file=sys.stderr)
            failed = True
    if failed:
        print(f'Rewrite the message in the commit format that {config_path} sets.', file=sys.stderr)
        return 1
    return 0


def default_config_path():
    result = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    root = Path(result.stdout.strip()) if result.returncode == 0 else Path.cwd()
    return root / CONFIG


def main(argv):
    args = argv[1:]
    config_path = None
    if len(args) == 3 and args[0] == '--config':
        config_path, args = Path(args[1]), args[2:]
    if len(args) != 1 or args[0].startswith('-'):
        print('usage: check_commit_format.py [--config PATH] <message file>', file=sys.stderr)
        return 2
    config_path = config_path or default_config_path()
    try:
        config = load_config(config_path)
        text = Path(args[0]).read_text(encoding='utf-8', errors='replace')
    except (OSError, ValueError) as error:
        print(f'check_commit_format.py: {error}', file=sys.stderr)
        return 2
    return report([('commit message', check_message(text, config, strip_comments=True))], config_path)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
