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
      "bullets": {"max": 5, "maxLines": 2, "maxWords": null},
      "summary": null,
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
`maxLines` lines, with each continuation line indented by two spaces. With a
number in `maxWords`, a bullet also has at most that many words. With
`"bullets": null`, the body is free text. The trailers form the last
paragraph in both cases. A trailer starts with a token or `BREAKING CHANGE`,
followed by `: ` or ` #`, such as `Co-Authored-By: ...` or `Refs #12`. A
message passes as a whole when Git wrote its subject for a revert, such as
`Revert "feat: add a cache"`. In the Git hook, a subject for
`git rebase --autosquash`, such as `fixup! feat: add a cache`, passes as well.
A range check rejects this kind of subject, because the author must squash
the commit before a merge.

With `bullets` and an object in `summary`, a commit summary may open the
body. The commit summary is one sentence that ends with a period, has at most
`maxLines` lines and `maxWords` words, and has a blank line after it. The
keys of `summary` default to `{"maxWords": 25, "maxLines": 2}`. A paragraph
is the commit summary when its first line starts with a character other than
whitespace, `-`, `*`, or `+`. With `"summary": null`, the bullets follow the
blank line after the subject. Each key of `bullets` is optional as well, and
a key of `bullets` or `summary` that is null does not set a limit. The script
splits a bullet or a commit summary at whitespace to count its words, and the
`- ` that starts a bullet is not a word. The script counts the sentences by the rules of
split_sentences.py. An abbreviation such as `e.g.`, a version such as 1.6.0,
or a period in a code span does not end a sentence.

The script ignores comment lines and the diff that `git commit --verbose` adds
below the scissors line, since Git removes both. Exits 0 when the message
follows the format, 1 with each violation on stderr when the message breaks
it, and 2 on invalid arguments or a file that cannot be read. The script also
exits 2 when `bullets` or `summary` is neither an object nor null.
"""
import json
import re
import subprocess
import sys
from itertools import takewhile
from pathlib import Path

CONFIG = Path('.ai-slop') / 'commit-format.json'
DEFAULTS = {
    'types': ['feat', 'fix', 'docs', 'refactor', 'test', 'build', 'ci', 'chore', 'perf', 'revert'],
    'scopes': None,
    'maxSubjectLength': 72,
    'maxLineLength': 72,
    'bullets': {'max': 5, 'maxLines': 2, 'maxWords': None},
    'summary': None,
    'release': None,
}
SUMMARY_DEFAULTS = {'maxWords': 25, 'maxLines': 2}

SUBJECT = re.compile(r'(?P<type>\w+)(?:\((?P<scope>[^()]*)\))?!?: (?P<description>\S.*)')
# The subjects that git revert and git commit --fixup or --squash write, which
# start with the subject of another commit (git-commit(1), git-revert(1)).
# git rebase --autosquash squashes the commits with an AUTOSQUASH subject.
REVERT = 'Revert "'
AUTOSQUASH = ('fixup! ', 'squash! ', 'amend! ')
# A token, or BREAKING CHANGE, and then ': ' or ' #', as in the footers of
# Conventional Commits 1.0.0 and in git-interpret-trailers(1).
TRAILER = re.compile(r'(?:BREAKING CHANGE|[A-Za-z][A-Za-z0-9-]*)(?:: | #)\S')
BULLET = re.compile(r'- \S')
CONTINUATION = re.compile(r'  \S')
SCISSORS = re.compile(r'# -+ >8 -+')
LIST_MARKER_OR_SPACE = re.compile(r'[\s*+-]')

# The sentence rules of split_sentences.py, which the copy of
# check_commit_format.py in .ai-slop/ cannot import. A period, question mark,
# or exclamation mark ends a sentence when whitespace and a capital letter or
# a digit follow it, after any closing quote or bracket. A period after a
# listed abbreviation or a capital initial does not end a sentence. A code
# span counts as one word, so a period in it does not end a sentence either.
# The smoke suite compares these rules with those of split_sentences.py.
SENTENCE_END = re.compile(r'[.!?]+["\')\]]*(?=\s+["\'(\[]*[A-Z0-9])')
WORD_BEFORE = re.compile(r'([A-Za-z][A-Za-z.]*)$')
ABBREVIATIONS = frozenset("""
e.g i.e al vs cf fig figs sec secs eq eqs ch chap pp approx resp incl
dr mr mrs ms prof vol vols eds
""".split())
CODE_SPAN = re.compile(r'``[^`]+``|`[^`]+`')


def load_config(path):
    """Return the settings of the file merged into the defaults, with the keys
    of `bullets` and `summary` merged into their own defaults."""
    config = {**DEFAULTS, **json.loads(Path(path).read_text(encoding='utf-8'))}
    for key, defaults in (('bullets', DEFAULTS['bullets']), ('summary', SUMMARY_DEFAULTS)):
        if config[key] is not None:
            if not isinstance(config[key], dict):
                raise ValueError(f"the setting '{key}' in {path} is neither an object nor null")
            config[key] = {**defaults, **config[key]}
    return config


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


def check_message(text, config, strip_comments=False, autosquash=True):
    """Return the violations of the format in one commit message. With
    autosquash, a fixup, squash, or amend subject passes, as in the Git hook.
    A range check passes False, because the author must squash such a commit
    before a merge."""
    lines = clean(text, strip_comments)
    if not lines:
        return ['the message is empty']
    if lines[0].startswith(AUTOSQUASH):
        return [] if autosquash else [f"squash the commit '{lines[0]}' into the commit that it changes "
                                      'before the merge']
    if lines[0].startswith(REVERT):
        return []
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

    # The commit summary ends at a blank line or at a bullet, and the bullets
    # start after the blank line.
    body = lines[2:end]
    summary = summary_of(body, config)
    first_bullet = len(summary)
    if summary:
        errors += check_summary(summary, config['summary'])
        if first_bullet < len(body) and body[first_bullet]:
            errors.append('a blank line must separate the commit summary from the bullets')
        elif first_bullet < len(body):
            first_bullet += 1

    words = []
    lines_of_bullet = 0
    for index, line in enumerate(body):
        number = index + 3
        if len(line) > config['maxLineLength']:
            errors.append(f"line {number} has {len(line)} characters, more than {config['maxLineLength']}")
        if not bullets or index < first_bullet:
            continue
        if BULLET.match(line):
            words.append(len(line[2:].split()))
            lines_of_bullet = 1
        elif CONTINUATION.match(line) and words:
            words[-1] += len(line.split())
            lines_of_bullet += 1
            if bullets['maxLines'] is not None and lines_of_bullet == bullets['maxLines'] + 1:
                errors.append(f"bullet {len(words)} has more than {bullets['maxLines']} lines")
        else:
            errors.append(f"line {number} is neither a bullet ('- ') nor the continuation "
                          f"of one (two spaces): '{line}'")
    if not bullets:
        return errors
    if not words:
        errors.append('a blank line and at least one bullet must follow the commit summary' if summary
                      else 'the body has no bullet')
    elif bullets['max'] is not None and len(words) > bullets['max']:
        errors.append(f"the body has {len(words)} bullets, more than {bullets['max']}")
    if bullets['maxWords'] is not None:
        errors += [f"bullet {count} has {total} words, more than {bullets['maxWords']}"
                   for count, total in enumerate(words, start=1) if total > bullets['maxWords']]
    return errors


def summary_of(body, config):
    """Return the lines of the commit summary that opens a body of bullets.
    Return an empty list when the format does not allow a commit summary or
    the body does not open with one."""
    if not config['bullets'] or config['summary'] is None or not body or LIST_MARKER_OR_SPACE.match(body[0]):
        return []
    return list(takewhile(lambda line: line and not BULLET.match(line), body))


def check_summary(summary, limits):
    errors = []
    if limits['maxLines'] is not None and len(summary) > limits['maxLines']:
        errors.append(f"the commit summary has {len(summary)} lines, more than {limits['maxLines']}")
    text = ' '.join(summary)
    words = len(text.split())
    if limits['maxWords'] is not None and words > limits['maxWords']:
        errors.append(f"the commit summary has {words} words, more than {limits['maxWords']}")
    sentences = count_sentences(text)
    if sentences > 1:
        errors.append(f'the commit summary has {sentences} sentences, more than 1')
    if not text.endswith('.'):
        errors.append('the commit summary does not end with a period')
    return errors


def count_sentences(text):
    """Return the number of sentences in a text by the sentence rules of
    split_sentences.py."""
    # As in split_sentences.py, the code span keeps its length, so that the X
    # does not read as a capital initial before a period.
    text = CODE_SPAN.sub(lambda span: 'X' + ' ' * (len(span[0]) - 1), text)
    count = 1
    for end in SENTENCE_END.finditer(text):
        word = WORD_BEFORE.search(text[max(0, end.start() - 20):end.start()])
        initial_or_abbreviation = word and (len(word[1]) == 1 and word[1].isupper()
                                            or word[1].lower() in ABBREVIATIONS)
        if text[end.start()] != '.' or not initial_or_abbreviation:
            count += 1
    return count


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
