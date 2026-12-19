#!/usr/bin/env python3
"""check_prose.py [<options>] <file> [<file> ...]
check_prose.py [<options>] --inserted <file> < <text>
check_prose.py [<options>] --message <file>
check_prose.py [<options>] --text < <text>
check_prose.py [<options>] --shell-command < <command>

Checks prose with the deterministic scans of ai-slop and sorts each row of a
scan into an issue or a warning. The script does not depend on the agent
clients that call it. Each project calls it from the hooks of its clients and
from its Git hooks, with command-line options and the text to check on stdin
or the paths of the files, as docs/hooks.md describes. The script
prints one line per row on stderr, with the issues first:

    <file>:<line>:<col>: issue|warning: <rule> (<key>): <detail>

An issue is a row that does not need judgment, such as an em-dash in prose,
and it sets exit code 1. A warning needs the judgment that the review skills
apply, so it does not change the exit code.

The scans and their rows:

  - scan_glyphs.py: an em-dash (`G.em-dash-glyphs`) and an arrow, a curly
    quote, an ellipsis, or a non-breaking space (`G.ascii-glyphs`) are
    issues in prose. The same glyphs are warnings in a
    quotation (between straight or curly double quotes, or ``...'' in LaTeX),
    in a Markdown block quote, and in a `% GROUNDING` comment, because a quote
    keeps the glyphs of its source. A glyph in fenced code, in a code span, in
    a LaTeX verbatim environment, or in `\\verb` does not give a row, and
    neither does an en-dash between digits, as in a range. Any other en-dash and an ASCII dash
    are warnings for the per-mark judgment of **Reserve em-dashes for
    interruptions and appositives that need setting off** (`G.em-dashes`).
  - scan_reference.py: every row is a warning for the rule of its kind, a
    **Reference** rule or, for a no-noun row, **Restate *no* + noun phrase as
    a negated clause** (`G.no-plus-noun`).
  - scan_repeats.py: every row is a warning for **Refer back instead of
    repeating** (`G.refer-back`).
  - scan_sentences.py, with `--ste`: a sentence of more than 35 words is an
    issue, since **Keep most sentences short** (`T.short-sentences`)
    requires a split of every such sentence. The other rows are warnings.
  - scan_glossary.py, with `--glossary`: every use of a word that the glossary
    avoids is a warning for **Use one term for one concept** (`G.one-term`),
    since its row defines the scope of the word.

The input:

  - Files: a file with a prose extension (scan_repo.PROSE_EXTS) is scanned
    as a whole. In a source or configuration file that scan_repo.py reads,
    only the comments are scanned, each at its own line. A file of another
    kind is skipped with a note.
  - `--inserted <file>`: the text that an edit inserted into the file, on
    stdin, with a NUL character between two parts of an edit. The script
    scans the whole file, so that a fence or a comment keeps its context,
    and keeps an issue only at a position inside a part and a warning only
    on a line that a part touches. A hook after an edit can therefore check what the
    agent wrote without the older text of the file, which a person may have
    written. A part that the file does not contain, and a deletion, which
    inserts nothing, do not give a row.
  - `--message <file>`: a commit message file, such as the one that Git
    passes to a `commit-msg` hook. The comment lines are not checked, and
    neither are the lines from the scissors line on. A comment line starts
    with the comment character of Git, which is `#` unless
    `core.commentString` or `core.commentChar` sets another one. Git removes
    the comment lines from a message that it opens in the editor and keeps
    them in a message of `git commit -m`, but the script skips them in both
    cases.
  - `--text`: a text on stdin, such as a reply, the brief of a subagent, or
    its report, scanned as Markdown.
  - `--shell-command`: a shell command on stdin. The script checks the
    titles, bodies, and comments that the command posts with gh, glab, or
    `git push` (shell_line.py), without running it. A command that posts
    nothing does not give a row.

The options:

  - `--ste`: the sentence scan of the STE rule set.
  - `--glossary=<file>`: the glossary scan, which reports each use of a word
    that the glossary lists as a word to avoid.
  - `--changed`: only the rows on the lines of a file that differ from HEAD
    in Git, whoever changed them, as `git diff HEAD` shows them. Every line
    counts in a file that is not in HEAD and in a file outside Git, and no
    line counts in a file that Git ignores.
  - `--exclude=<pattern>`: skip a file if its path relative to the root of
    its repository matches the shell pattern, such as a file that quotes
    glyphs on purpose. The option can be given more than once.
  - `--`: the arguments after it are files, also when they start with `-`.

Exit codes: 0 without issues, 1 with at least one issue, and 2 on a usage
error, when no input could be read, or when the script fails. A hook command
must block the action of its client on exit code 1 and let it proceed on
every other code.
"""
import contextlib
import fnmatch
import importlib
import io
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan_io import FenceTracker  # noqa: E402

UNICODE = ('Type arrows, quotes, and ellipses in ASCII', 'G.ascii-glyphs')
EM_DASHES = ('Reserve em-dashes for interruptions and appositives that need setting off', 'G.em-dashes')
RULES = {
    'em-dash': ('Type dashes in their ASCII form in source', 'G.em-dash-glyphs'),
    'arrow': UNICODE,
    'curly-quote': UNICODE,
    'ellipsis': UNICODE,
    'nbsp': UNICODE,
    'en-dash': EM_DASHES,
    'ascii-dash': EM_DASHES,
    'bare-demonstrative': ('Anchor sentence-initial pronouns', 'G.anchor-pronouns'),
    'bare-quantifier': ('Attach the noun to a quantifier used as a pronoun', 'G.bare-quantifiers'),
    'such-noun': ('A summarizing noun must name something that the text has listed',
                  'G.summarizing-nouns'),
    'stand-in': ('Keep stand-in references clear', 'G.stand-ins'),
    'no-noun': ('Restate *no* + noun phrase as a negated clause', 'G.no-plus-noun'),
    'repeat': ('Refer back instead of repeating', 'G.refer-back'),
    'long-sentence': ('Keep most sentences short', 'T.short-sentences'),
    'uniform-run': ('Vary sentence length', 'T.vary-length'),
    'passive': ('Use active voice', 'T.active-voice'),
    'nominalization': ('Replace nominalizations with verbs', 'T.verbs-not-nouns'),
    'glossary': ('Use one term for one concept', 'G.one-term'),
}
# The fix of each glyph that is an issue.
FIXES = {
    'em-dash': 'rewrite with a comma, a colon, or a period, or use `---` in LaTeX',
    'arrow': 'write a word or the ASCII `->`',
    'curly-quote': 'type a straight quote',
    'ellipsis': 'type three periods',
    'nbsp': 'type a normal space, or `~` in LaTeX',
}
ISSUE_GLYPHS = set(FIXES)

MAX_WORDS = 35  # T.short-sentences requires a split of every sentence above this count

ROW_RE = re.compile(r'^(?P<path>.*):(?P<line>\d+):(?P<col>\d+)\t(?P<kind>[\w-]+)\t(?P<context>.*)$')
GLOSSARY_ROW_RE = re.compile(r'^(?P<path>.*):(?P<line>\d+)\t(?P<avoided>[^\t]*)\t(?P<use>[^\t]*)\t(?P<context>.*)$')
WORDS_RE = re.compile(r'^(\d+) words')
CODE_SPAN_RE = re.compile(r'(`+).+?\1')
TEX_VERB_RE = re.compile(r'\\verb\*?(.).*?\1')
QUOTE_RE = re.compile(r'"[^"]*"|\u201c[^\u201d]*\u201d')
TEX_QUOTE_RE = re.compile(r"``.*?''|\"[^\"]*\"")
BLOCK_QUOTE_RE = re.compile(r'^\s{0,3}>')
TEX_COMMENT_RE = re.compile(r'(?<!\\)%')
GROUNDING_RE = re.compile(r'%+\s*GROUNDING\b')
TEX_SKIP_BEGIN_RE = re.compile(r'\\begin\{(?:verbatim|lstlisting|minted|comment)\*?\}')
TEX_SKIP_END_RE = re.compile(r'\\end\{(?:verbatim|lstlisting|minted|comment)\*?\}')


class Row:
    """One row of a scan: its location, its rule, and whether it is an
    issue."""

    def __init__(self, line, col, kind, detail, issue):
        self.line, self.col, self.kind = line, col, kind
        self.rule, self.key = RULES[kind]
        self.detail = detail
        self.issue = issue

    def format(self, where):
        """The row as one line, with `where` naming the text or the file."""
        label = 'issue' if self.issue else 'warning'
        return f'{where}:{self.line}:{self.col}: {label}: {self.rule} ({self.key}): {self.detail}'


def run_scan(name, *args):
    """Run the main function of a scan module in this process and return
    its stdout lines."""
    module = importlib.import_module(name)
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        module.main([f'{name}.py', *map(str, args)])
    return out.getvalue().splitlines()


def spans(pattern, line):
    return [m.span() for m in pattern.finditer(line)]


def inside(col, found):
    """True when the 0-based column lies strictly inside one of the spans."""
    return any(a < col < b - 1 for a, b in found)


def line_contexts(text, is_tex):
    """Return, for each line, 'code' for a line of fenced code or of a
    verbatim environment, 'quote' for a Markdown block quote, or None."""
    out = []
    if is_tex:
        in_env = False
        for line in text.splitlines():
            code = line[:m.start()] if (m := TEX_COMMENT_RE.search(line)) else line
            if in_env:
                in_env = not TEX_SKIP_END_RE.search(code)
                out.append('code')
            elif TEX_SKIP_BEGIN_RE.search(code):
                in_env = not TEX_SKIP_END_RE.search(code)
                out.append('code')
            else:
                out.append(None)
        return out
    fences = FenceTracker()
    for line in text.splitlines():
        if fences.feed(line):
            out.append('code')
        else:
            out.append('quote' if BLOCK_QUOTE_RE.match(line) else None)
    return out


def glyph_row(kind, line, col, context, where, is_tex):
    """Return the Row of a glyph at the 1-based column, or None when the
    glyph is code or an en-dash in a range."""
    i = col - 1
    if where == 'code' or inside(i, spans(TEX_VERB_RE if is_tex else CODE_SPAN_RE, line)):
        return None
    if kind == 'en-dash' and i > 0 and line[i - 1:i].isdigit() and line[i + 1:i + 2].isdigit():
        return None
    comment = TEX_COMMENT_RE.search(line) if is_tex else None
    quoted = (where == 'quote' or inside(i, spans(TEX_QUOTE_RE if is_tex else QUOTE_RE, line))
              or bool(comment and i > comment.start() and GROUNDING_RE.match(line[comment.start():])))
    issue = kind in ISSUE_GLYPHS and not quoted
    if issue:
        return Row(0, col, kind, f'{kind}: {FIXES[kind]}: {context}', True)
    reason = 'in a quotation' if quoted and kind in ISSUE_GLYPHS else 'judge the mark'
    return Row(0, col, kind, f'{kind} ({reason}): {context}', False)


def classify(scan_rows, text, is_tex):
    """Sort the rows of the scans of one file into Rows."""
    lines = text.splitlines()
    contexts = line_contexts(text, is_tex)
    rows = []
    for scan, raw in scan_rows:
        if scan == 'glossary':
            m = GLOSSARY_ROW_RE.match(raw)
            if m:
                row = Row(int(m.group('line')), 1, 'glossary',
                          f'"{m.group("avoided")}", use instead: {m.group("use")}: {m.group("context")}', False)
                rows.append(row)
            continue
        m = ROW_RE.match(raw)
        if not m:
            continue
        line_no, col, kind, context = int(m.group('line')), int(m.group('col')), m.group('kind'), m.group('context')
        if kind not in RULES:
            continue
        if scan == 'glyphs':
            k = line_no - 1
            line = lines[k] if k < len(lines) else ''
            row = glyph_row(kind, line, col, context, contexts[k] if k < len(contexts) else None, is_tex)
            if row is None:
                continue
            row.line = line_no
        elif kind == 'long-sentence':
            words = WORDS_RE.match(context)
            issue = bool(words) and int(words.group(1)) > MAX_WORDS
            row = Row(line_no, col, kind, f'{kind}: {context}', issue)
        else:
            row = Row(line_no, col, kind, f'{kind}: {context}', False)
        rows.append(row)
    rows.sort(key=lambda r: (not r.issue, r.line, r.col))
    return rows


def scan_path(path, ste=False, glossary=None):
    """Run the scans on a file of prose and return their raw rows as
    (scan, row) pairs."""
    rows = [('glyphs', r) for r in run_scan('scan_glyphs', path)]
    rows += [('reference', r) for r in run_scan('scan_reference', path)]
    rows += [('repeats', r) for r in run_scan('scan_repeats', path)]
    if ste:
        rows += [('sentences', r) for r in run_scan('scan_sentences', path)]
    if glossary:
        rows += [('glossary', r) for r in run_scan('scan_glossary', glossary, path)]
    return rows


def comment_text(name, text):
    """Return the comments of a source file at their own lines, with blank
    lines elsewhere, and the column of each comment in its source line, or
    None for a file that scan_repo.py does not read as a source file."""
    import scan_repo
    kind, spec = scan_repo.classify(name)
    if kind != 'comment':
        return None
    source = text.split('\n')
    lines, offsets = [''] * len(source), {}
    for lineno, line, _ in scan_repo.extract_file(name, text, strings=False, kind=kind, spec=spec):
        if 0 < lineno <= len(lines):
            lines[lineno - 1] = line
            offsets[lineno] = max(source[lineno - 1].find(line), 0)
    return '\n'.join(lines) + '\n', offsets


def is_prose(name):
    import scan_repo
    return '.' in name and name.rsplit('.', 1)[-1].lower() in scan_repo.PROSE_EXTS


def check_text(text, suffix='.md', ste=False, glossary=None):
    """Check a text as a file with the suffix and return its Rows."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / f'text{suffix}'
        path.write_text(text, encoding='utf-8')
        return classify(scan_path(path, ste, glossary), text, suffix == '.tex')


SCISSORS = re.compile(r'(\S+) -+ >8 -+')


def comment_prefix(text):
    """Return the comment character of Git for a message: the value of
    core.commentString or core.commentChar, or, for `auto`, the prefix of
    the scissors line of the message, and `#` by default."""
    for key in ('core.commentString', 'core.commentChar'):
        value = git('.', 'config', '--get', key).stdout.rstrip('\n')
        if value and value != 'auto':
            return value
        if value == 'auto':
            for line in text.split('\n'):
                m = SCISSORS.fullmatch(line.rstrip())
                if m:
                    return m.group(1)
            break
    return '#'


def message_text(text, prefix='#'):
    """Return a commit message with blank lines in place of the comment
    lines, which start with the prefix, and without the lines from the
    scissors line on. The line numbers stay those of the file."""
    lines = []
    for line in text.split('\n'):
        m = SCISSORS.fullmatch(line.rstrip())
        if m and m.group(1) == prefix:
            break
        lines.append('' if line.startswith(prefix) else line)
    return '\n'.join(lines)


def check_message(path, ste=False, glossary=None):
    """Check a commit message file and return its Rows, or None for a file
    that cannot be read."""
    try:
        text = Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    return check_text(message_text(text, comment_prefix(text)), '.txt', ste, glossary)


def check_file(path, ste=False, glossary=None):
    """Check a file and return its Rows: the whole text of a prose file, or
    the comments of a source file. Return None for a file of another kind
    and for a file that cannot be read."""
    path = Path(path)
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    if is_prose(path.name):
        return classify(scan_path(path, ste, glossary), text, path.suffix.lower() == '.tex')
    comments = comment_text(path.name, text)
    if comments is None:
        return None
    rows = check_text(comments[0], '.txt', ste, glossary)
    for row in rows:
        row.col += comments[1].get(row.line, 0)
    return rows


HUNK_RE = re.compile(r'^@@ -\S+ \+(\d+)(?:,(\d+))? @@', re.M)


def git(directory, *args):
    """Run git in the directory. Without git, the result has exit code 127."""
    try:
        return subprocess.run(['git', '-C', str(directory), *args],
                              capture_output=True, text=True, errors='replace')
    except OSError:
        return subprocess.CompletedProcess(args, 127, '', '')


def changed_lines(path):
    """Return the numbers of the lines of a file that differ from HEAD, or
    None when every line counts: for a file outside Git and for a file that
    is not in HEAD. Return an empty set for a file that Git ignores."""
    path = path.resolve()
    directory, name = path.parent, path.name
    if git(directory, 'rev-parse', '--show-toplevel').returncode:
        return None
    if git(directory, 'check-ignore', '-q', '--', name).returncode == 0:
        return set()
    if git(directory, 'cat-file', '-e', f'HEAD:./{name}').returncode:
        return None
    diff = git(directory, '--literal-pathspecs', 'diff', '--no-color', '--no-ext-diff', '--no-textconv', '-U0',
               '--inter-hunk-context=0', 'HEAD', '--', name)
    lines = set()
    for m in HUNK_RE.finditer(diff.stdout):
        start = int(m.group(1))
        lines.update(range(start, start + int(m.group(2) or 1)))
    return lines


def inserted_rows(path, parts, rows):
    """Keep the rows inside the parts that an edit inserted into a file, at
    each place where the file contains a part: an issue at a position inside
    a part, and a warning on a line that a part touches. A short part, such
    as one word, thus leaves out an older glyph elsewhere on its line."""
    try:
        text = Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return []
    starts = [0]
    for line in text.split('\n'):
        starts.append(starts[-1] + len(line) + 1)
    spans = []
    for part in parts:
        part = part.strip('\r\n')
        if not part.strip():
            continue
        for variant in {part, part.replace('\n', '\r\n')}:
            start = text.find(variant)
            while start != -1:
                spans.append((start, start + len(variant)))
                start = text.find(variant, start + 1)
    lines = {n for a, b in spans for n in range(text.count('\n', 0, a) + 1, text.count('\n', 0, b) + 2)}

    def inside(row):
        if row.line > len(starts) - 1:
            return False
        offset = starts[row.line - 1] + row.col - 1
        return any(a <= offset < b for a, b in spans)

    return [row for row in rows if (inside(row) if row.issue else row.line in lines)]


def excluded(path, patterns):
    """True when the path of the file relative to the root of its
    repository, or the path as given outside Git, matches a pattern."""
    if not patterns:
        return False
    name = Path(path).as_posix()
    top = git(Path(path).resolve().parent, 'rev-parse', '--show-toplevel')
    if top.returncode == 0:
        try:
            name = Path(path).resolve().relative_to(Path(top.stdout.strip()).resolve()).as_posix()
        except ValueError:
            pass
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def shell_texts(command):
    """Return the (label, text) pairs that a shell command posts, and the
    reasons why some of them cannot be read."""
    from shell_line import posts
    found = posts(command, os.getcwd())
    return found.texts, found.unreadable


NEXT_STEP = {
    'files': 'Fix each issue in the file.',
    'inserted': 'The edit is in the file. Fix each issue in the text that it inserted.',
    'message': 'Fix each issue in the commit message, and commit again.',
    'text': 'Fix each issue, and send the text again.',
    'shell-command': 'Fix each issue in the texts that the command posts, and run the command again.',
}


def report(results, notes, mode):
    """Print the rows of (where, rows) pairs and the notes on stderr, the
    issues first, and return the exit code. The summary names the next
    step for the input of the mode."""
    lines = [row.format(where) for where, rows in results for row in rows if row.issue]
    issues = len(lines)
    lines += [row.format(where) for where, rows in results for row in rows if not row.issue]
    for line in lines + notes:
        print(line, file=sys.stderr)
    warnings = len(lines) - issues
    if issues:
        print(f'check_prose: {issues} issue(s) and {warnings} warning(s). {NEXT_STEP[mode]} A glyph may '
              'stay only in a quotation or in code. Judge each warning, and change the text only where its '
              'rule applies.', file=sys.stderr)
    elif warnings:
        print(f'check_prose: {warnings} warning(s), which need judgment and do not block.', file=sys.stderr)
    return 1 if issues else 0


def main(argv):
    options = {'ste': False, 'glossary': None}
    mode, changed, exclude, paths = 'files', False, [], []
    args = argv[1:]
    for index, arg in enumerate(args):
        if arg == '--':
            paths += args[index + 1:]
            break
        if arg == '--ste':
            options['ste'] = True
        elif arg.startswith('--glossary='):
            options['glossary'] = arg.split('=', 1)[1]
        elif arg in ('--inserted', '--message', '--text', '--shell-command'):
            if mode != 'files':
                print('check_prose: give only one of --inserted, --message, --text, and --shell-command',
                      file=sys.stderr)
                return 2
            mode = arg[2:]
        elif arg == '--changed':
            changed = True
        elif arg.startswith('--exclude='):
            exclude.append(arg.split('=', 1)[1])
        elif arg.startswith('--'):
            print(f'check_prose: unknown option {arg}', file=sys.stderr)
            return 2
        else:
            paths.append(arg)
    usage = ('usage: check_prose.py [--ste] [--glossary=<file>] [--changed] [--exclude=<pattern>] '
             '[--] <file> [<file> ...]\n       check_prose.py [--ste] [--glossary=<file>] '
             '[--exclude=<pattern>] --inserted <file> < <text>\n       check_prose.py [--ste] '
             '[--glossary=<file>] (--message <file> | --text | --shell-command)')
    if ((mode in ('text', 'shell-command')) == bool(paths) or (mode in ('inserted', 'message') and len(paths) != 1)
            or (changed and mode != 'files')):
        print(usage, file=sys.stderr)
        return 2
    if options['glossary'] is not None and not Path(options['glossary']).is_file():
        print(f'check_prose: the glossary {options["glossary"]} does not exist', file=sys.stderr)
        return 2
    results, notes = [], []
    if mode == 'text':
        text = sys.stdin.read()
        if text.strip():
            results.append(('text', check_text(text, '.md', **options)))
        return report(results, notes, mode)
    if mode == 'shell-command':
        texts, unreadable = shell_texts(sys.stdin.read())
        for label, text in texts:
            results.append((label, check_text(text, '.md', **options)))
        notes += [f'check_prose: not checked: {reason}' for reason in unreadable]
        return report(results, notes, mode)
    parts = sys.stdin.read().split('\0') if mode == 'inserted' else []
    if mode == 'inserted' and not any(part.strip() for part in parts):
        return 0
    checked = 0
    for path in paths:
        if mode in ('files', 'inserted') and excluded(path, exclude):
            checked += 1
            continue
        rows = (check_message if mode == 'message' else check_file)(path, **options)
        if rows is None:
            what = 'a commit message file' if mode == 'message' else 'a prose or source file'
            notes.append(f'check_prose: cannot check {path}: not {what} that can be read')
            continue
        checked += 1
        if changed:
            lines = changed_lines(Path(path))
            if lines is not None:
                rows = [row for row in rows if row.line in lines]
        if mode == 'inserted':
            rows = inserted_rows(path, parts, rows)
        results.append((path, rows))
    code = report(results, notes, mode)
    return code if checked else 2


if __name__ == '__main__':
    try:
        code = main(sys.argv)
    except Exception:  # exit code 2, so that a hook command lets the action proceed
        traceback.print_exc()
        print('check_prose: the check failed and did not check the input', file=sys.stderr)
        code = 2
    sys.exit(code)
