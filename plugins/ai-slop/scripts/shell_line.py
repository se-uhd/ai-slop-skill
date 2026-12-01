#!/usr/bin/env python3
"""shell_line.py [--cwd <dir>] < <command>

The texts that a shell command posts, and the directories of its commits.

prose_hook.py reads a shell command before it runs. It needs the titles,
bodies, and comments that the command sends to GitHub or GitLab, so that it
can check them before they become visible, and the directories in which the
command runs `git commit`, so that it can check the new commits afterward.
This module parses the command and never runs it. On the command line, it
reads a command on stdin and prints what it finds, for a test by hand.

The parser splits the line into simple commands at `;`, `&`, `&&`, `||`, `|`,
newlines, and parentheses, and it reads the commands of a command
substitution. It removes the quotes as the shell does, keeps the escapes of
double quotes and of ANSI-C quotes (`$'...'`), and gives a command its
standard input from a heredoc, a here-string, a redirection from a file, or
the command before it in a pipeline. A command substitution of `cat`, `echo`,
or `printf '%s'` gives what that command prints, so that
`--body "$(cat <<'EOF' ... EOF)"` gives the body. A file that the line writes
before it posts, with a redirection or `tee`, holds what the line writes into
it. `cd <dir>` sets the directory of the commands after it, up to the end of
the parentheses around it. Every other expansion, such as `$BODY`, is a part
whose value the parser does not know, and the text of a word leaves it out.

`posts` finds these texts:

  - `gh pr|issue create|edit|comment|review|close|reopen`: the title of
    `--title` or `-t`, the body of `--body` or `-b`, the file of `--body-file`
    or `-F` (`-` for the standard input), and the comment of `--comment` or
    `-c`.
  - `glab mr|issue create|update|note|comment|close|reopen`: `--title` or
    `-t`, `--description` or `-d`, and `--message` or `-m`.
  - `gh api` and `glab api` with fields: the fields `title`, `body`, and
    `description` of `-f`, `-F`, `--raw-field`, and `--field`, also nested as
    in `comments[][body]` and from a file with `@`, and the same keys in the
    JSON of `--input`. The parser leaves out a call with the method GET, a
    call without fields, and a call to `graphql`.
  - `git push -o merge_request.title=...` and
    `-o merge_request.description=...`, also as `--push-option` and as
    `git -c push.pushOption=...`.

The parser unwraps `env`, `command`, `exec`, `nohup`, `time`, `timeout`,
`nice`, `stdbuf`, and `sudo`, and it parses the string of `bash -c`,
`sh -c`, `zsh -c`, and `eval` as a line of its own. It does not follow a
script file that the line runs, a function or an alias, a command on another
host, or a program in another language that posts. It leaves out release
notes (`gh release`), the message of a merge (`gh pr merge`), and `curl`. A
text that the parser cannot read, such as a body that is only an expansion
or a body file that does not exist, is reported as unreadable.
"""
import json
import os
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
ASSIGNMENT_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(\[[^]]*\])?\+?=')
EXPANSION_RE = re.compile(
    r'\$(?:[A-Za-z_][A-Za-z0-9_]*|[0-9@*#?$!-]|\{[^}]*\}|\([^)]*\))|`[^`]*`')
RESERVED = {'!', '{', '}', 'if', 'then', 'else', 'elif', 'fi', 'do', 'done', 'while',
            'until', 'in', 'esac'}
WRAPPERS = {'command', 'builtin', 'exec', 'nohup', 'noglob'}
# The options of a wrapper that take a value, so that the value is not read
# as the name of the command.
WRAPPER_VALUES = {
    'env': {'-u', '--unset', '-C', '--chdir', '-S', '--split-string'},
    'time': set(),
    'sudo': {'-u', '-g', '-C', '-D', '-h', '-p', '-U', '-r', '-t'},
    'nice': {'-n', '--adjustment'},
    'stdbuf': {'-i', '-o', '-e'},
    'timeout': {'-s', '--signal', '-k', '--kill-after'},
}
SHELLS = {'bash', 'sh', 'zsh', 'dash', 'ksh'}
TEXT_KEYS = {'title', 'body', 'description'}
MAX_FILE_BYTES = 1_000_000
OPEN, CLOSE = '(', ')'  # markers of a group in the list of pipelines

# The options of each subcommand that carry a text. `gh pr review --comment`
# is a switch, while `gh pr close --comment` takes the text of a comment.
TITLE = {'--title': 'title', '-t': 'title'}
BODY = {'--body': 'body', '-b': 'body', '--body-file': 'body-file', '-F': 'body-file'}
COMMENT = {'--comment': 'comment', '-c': 'comment'}
GH_FLAGS = {'create': {**TITLE, **BODY}, 'edit': {**TITLE, **BODY}, 'comment': BODY,
            'review': BODY, 'close': COMMENT, 'reopen': COMMENT}
DESCRIPTION = {'--description': 'description', '-d': 'description'}
MESSAGE = {'--message': 'message', '-m': 'message'}
GLAB_FLAGS = {'create': {**TITLE, **DESCRIPTION}, 'update': {**TITLE, **DESCRIPTION},
              'note': MESSAGE, 'comment': MESSAGE}
API_FLAGS = {'-f': 'raw', '--raw-field': 'raw', '-F': 'field', '--field': 'field',
             '--input': 'input', '-X': 'method', '--method': 'method'}
# The other options of `gh api` and `glab api` that take a value.
API_OTHER_VALUES = {'-H', '--header', '-q', '--jq', '-t', '--template', '--hostname',
                    '--cache', '-p', '--preview'}
GIT_GLOBAL_VALUES = {'-C', '-c', '--git-dir', '--work-tree', '--namespace', '--exec-path'}


class ParseError(ValueError):
    """The line is not shell syntax that the parser can follow."""


class Substitution:
    """A command substitution: the pipelines of `$(...)`."""

    def __init__(self, pipelines):
        self.pipelines = pipelines


class Word:
    """A shell word as a list of parts. A part is a str, None for an
    expansion whose value the parser does not know, or a Substitution."""

    def __init__(self, parts=None):
        self.parts = parts or []

    def add(self, part):
        if isinstance(part, str) and self.parts and isinstance(self.parts[-1], str):
            self.parts[-1] += part
        else:
            self.parts.append(part)

    def literal(self):
        """The text of a word without expansions, or None."""
        if all(isinstance(p, str) for p in self.parts):
            return ''.join(self.parts)
        return None


class Command:
    """A simple command with its words and redirections."""

    def __init__(self):
        self.words = []
        self.stdin = None        # Word: a heredoc or a here-string
        self.stdin_file = None   # Word: the file of `<`
        self.stdout_file = None  # Word: the file of `>` or `>>`
        self.append = False
        self.piped = False       # reads the output of the command before it


class Parser:
    """A recursive parser of one shell line. A heredoc waits in `pending`
    for its body, which starts after the next newline."""

    def __init__(self, src):
        self.src = src
        self.i = 0
        self.pending = []

    def peek(self, k=0):
        j = self.i + k
        return self.src[j] if j < len(self.src) else ''

    def parse(self, stop=None):
        """Return the pipelines up to the end of the input, or up to the `)`
        that closes a command substitution when `stop` is ')'. The markers
        OPEN and CLOSE stand for the parentheses of a group."""
        pipelines, pipeline, command = [], [], Command()
        depth = 0

        def end_command(piped_next=False):
            nonlocal command
            if command.words or command.stdin is not None or command.stdout_file is not None:
                pipeline.append(command)
            command = Command()
            command.piped = piped_next and bool(pipeline)

        def end_pipeline():
            nonlocal pipeline
            end_command()
            if pipeline:
                pipelines.append(pipeline)
            pipeline = []

        while self.i < len(self.src):
            c = self.peek()
            two = self.src[self.i:self.i + 2]
            if c in ' \t':
                self.i += 1
            elif two == '\\\n':
                self.i += 2
            elif c == '\n':
                self.i += 1
                self.read_heredocs()
                end_pipeline()
            elif c == '#':
                while self.i < len(self.src) and self.peek() != '\n':
                    self.i += 1
            elif c == ')':
                self.i += 1
                end_pipeline()
                if stop == ')' and depth == 0:
                    return pipelines
                depth -= 1
                pipelines.append(CLOSE)
            elif c == '(':
                self.i += 1
                end_pipeline()
                depth += 1
                pipelines.append(OPEN)
            elif two in ('&&', '||', ';;'):
                self.i += 2
                end_pipeline()
            elif two == '&>':
                self.i += 2 + (self.peek(2) == '>')
                self.skip_blanks()
                self.read_word()
            elif c == '|':
                self.i += 2 if two == '|&' else 1
                end_command(piped_next=True)
            elif c in ';&':
                self.i += 1
                end_pipeline()
            elif c in '<>' or (c.isdigit() and self.redirect_after_digits()):
                self.read_redirect(command)
            else:
                word = self.read_word()
                if word.parts:
                    command.words.append(word)
        if stop == ')':
            raise ParseError('a command substitution does not close')
        end_pipeline()
        return pipelines

    def redirect_after_digits(self):
        j = self.i
        while j < len(self.src) and self.src[j].isdigit():
            j += 1
        return j < len(self.src) and self.src[j] in '<>'

    def skip_blanks(self):
        while self.peek() in (' ', '\t'):
            self.i += 1

    def read_redirect(self, command):
        fd = ''
        while self.peek().isdigit():
            fd += self.peek()
            self.i += 1
        rest = self.src[self.i:self.i + 3]
        if rest.startswith('<<<'):
            self.i += 3
            self.skip_blanks()
            command.stdin = Word(list(self.read_word().parts) + ['\n'])
        elif rest.startswith('<<'):
            self.i += 2
            strip = self.peek() == '-'
            self.i += strip
            self.skip_blanks()
            start = self.i
            delimiter = self.read_word().literal()
            if delimiter is None:
                raise ParseError('a heredoc delimiter holds an expansion')
            quoted = any(q in self.src[start:self.i] for q in '\'"\\')
            command.stdin = Word()
            self.pending.append((command.stdin, delimiter, strip, quoted))
        elif rest[:2] in ('<&', '>&'):
            self.i += 2
            self.skip_blanks()
            self.read_word()
        elif rest.startswith('<'):
            self.i += 1
            self.skip_blanks()
            command.stdin_file = self.read_word()
        else:
            append = rest.startswith('>>')
            self.i += 2 if append or rest.startswith('>|') else 1
            self.skip_blanks()
            target = self.read_word()
            if fd in ('', '1'):
                command.stdout_file, command.append = target, append

    def read_heredocs(self):
        """Read the bodies of the pending heredocs, which start after the
        newline that the parser just read."""
        pending, self.pending = self.pending, []
        for body, delimiter, strip, quoted in pending:
            lines = []
            while self.i < len(self.src):
                end = self.src.find('\n', self.i)
                end = len(self.src) if end < 0 else end
                line = self.src[self.i:end]
                self.i = min(end + 1, len(self.src))
                if strip:
                    line = line.lstrip('\t')
                if line == delimiter:
                    break
                lines.append(line)
            text = ''.join(line + '\n' for line in lines)
            for part in ([text] if quoted else expand(text)):
                body.add(part)

    def read_word(self):
        """Read one word at the current position and return it."""
        word = Word()
        while self.i < len(self.src):
            c = self.peek()
            if c in ' \t\n;&|()<>':
                break
            if c == '\\':
                nxt = self.peek(1)
                self.i += 2
                if nxt != '\n':
                    word.add(nxt)
            elif c == "'":
                end = self.src.find("'", self.i + 1)
                if end < 0:
                    raise ParseError('a single quote does not close')
                word.add(self.src[self.i + 1:end])
                self.i = end + 1
            elif c == '"':
                self.i += 1
                self.read_double_quoted(word)
            elif c == '$':
                self.read_dollar(word, quoted=False)
            elif c == '`':
                self.skip_backticks()
                word.add(None)
            else:
                word.add(c)
                self.i += 1
        return word

    def read_double_quoted(self, word):
        word.add('')
        while True:
            if self.i >= len(self.src):
                raise ParseError('a double quote does not close')
            c = self.peek()
            if c == '"':
                self.i += 1
                return
            if c == '\\':
                nxt = self.peek(1)
                if nxt in '$`"\\':
                    word.add(nxt)
                elif nxt != '\n':
                    word.add('\\' + nxt)
                self.i += 2
            elif c == '$':
                self.read_dollar(word, quoted=True)
            elif c == '`':
                self.skip_backticks()
                word.add(None)
            else:
                word.add(c)
                self.i += 1

    def read_dollar(self, word, quoted):
        nxt = self.peek(1)
        if nxt == "'" and not quoted:
            self.i += 2
            word.add(self.read_ansi_c())
        elif nxt == '(' and self.peek(2) == '(':
            self.i += 3
            self.skip_balanced('(', ')', depth=2)
            word.add(None)
        elif nxt == '(':
            self.i += 2
            word.add(Substitution(self.parse(stop=')')))
        elif nxt == '{':
            self.i += 2
            self.skip_balanced('{', '}', depth=1)
            word.add(None)
        elif nxt and (nxt.isalnum() or nxt in '_@*#?$!-'):
            self.i += 1
            m = NAME_RE.match(self.src, self.i)
            self.i = m.end() if m else self.i + 1
            word.add(None)
        else:
            word.add('$')
            self.i += 1

    def read_ansi_c(self):
        escapes = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', "'": "'", '"': '"',
                   'a': '\a', 'b': '\b', 'e': '\x1b', 'E': '\x1b', 'f': '\f', 'v': '\v'}
        out = []
        while True:
            if self.i >= len(self.src):
                raise ParseError('an ANSI-C quote does not close')
            c = self.peek()
            if c == "'":
                self.i += 1
                return ''.join(out)
            if c == '\\' and self.peek(1) in escapes:
                out.append(escapes[self.peek(1)])
                self.i += 2
            else:
                out.append(c)
                self.i += 1

    def skip_balanced(self, opener, closer, depth):
        while self.i < len(self.src) and depth:
            c = self.peek()
            if c == '\\':
                self.i += 1
            elif c == opener:
                depth += 1
            elif c == closer:
                depth -= 1
            self.i += 1
        if depth:
            raise ParseError(f'a {opener} does not close')

    def skip_backticks(self):
        self.i += 1
        while self.i < len(self.src) and self.peek() != '`':
            self.i += 2 if self.peek() == '\\' else 1
        if self.i >= len(self.src):
            raise ParseError('a backtick does not close')
        self.i += 1


def expand(text):
    """Return the parts of the body of a heredoc with an unquoted delimiter.
    `$name`, `${...}`, `$(...)`, and backticks are expansions, and a
    backslash escapes `$`, a backtick, a backslash, and a newline."""
    parts, buf, i = [], [], 0
    while i < len(text):
        c = text[i]
        if c == '\\' and text[i + 1:i + 2] in ('$', '`', '\\'):
            buf.append(text[i + 1])
            i += 2
            continue
        if c == '\\' and text[i + 1:i + 2] == '\n':
            i += 2
            continue
        m = EXPANSION_RE.match(text, i)
        if m:
            parts += [''.join(buf), None]
            buf = []
            i = m.end()
            continue
        buf.append(c)
        i += 1
    parts.append(''.join(buf))
    return [p for p in parts if p != '']


def parse(line):
    """Return the pipelines of a shell line, each a list of Commands, with
    the markers OPEN and CLOSE around a group."""
    return Parser(line).parse()


class Value:
    """The value of a word or of an output: its text without the unknown
    parts, and whether the parser knows every part."""

    def __init__(self, text, known=True):
        self.text = text
        self.known = known

    def name(self):
        """The text of a value that serves as a name or an option, or None."""
        return self.text if self.known else None


def joined(values):
    """Join Values into one, which is known when each part is known."""
    return Value(''.join(v.text for v in values), all(v.known for v in values))


class Context:
    """The state of the evaluation of a line: the directory of the next
    command, the files that the line writes, by absolute path, with their
    Value or None when the line writes an unknown text, and the function
    that `run` calls for each simple command, also in a command
    substitution."""

    def __init__(self, cwd, visit=None):
        self.cwd = Path(cwd)
        self.written = {}
        self.visit = visit

    def path(self, name):
        return Path(os.path.normpath(self.cwd / os.path.expanduser(name)))

    def read(self, name):
        """Return the Value of a file as the line writes it or as it is on
        disk, or None."""
        path = self.path(name)
        if path in self.written:
            return self.written[path]
        try:
            if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
                return None
            return Value(path.read_text(encoding='utf-8', errors='replace'))
        except OSError:
            return None


def value(word, ctx):
    """Return the Value of a word in the context."""
    out, known = [], True
    for part in word.parts:
        if isinstance(part, str):
            out.append(part)
        elif isinstance(part, Substitution):
            printed_value = output_of(part.pipelines, ctx)
            if printed_value is None:
                known = False
            else:
                out.append(printed_value.text.rstrip('\n'))
                known = known and printed_value.known
        else:
            known = False
    return Value(''.join(out), known)


def unwrap(values):
    """Return the values of the command that runs after the assignments,
    reserved words, and wrappers at the start of `values`."""
    def name():
        return values[0].name() if values else None

    while name() is not None and (ASSIGNMENT_RE.match(name()) or name() in RESERVED):
        values = values[1:]
    while name() is not None:
        tool = os.path.basename(name())
        if tool in WRAPPERS:
            values = values[1:]
        elif tool in WRAPPER_VALUES:
            takes_value = WRAPPER_VALUES[tool]
            values = values[1:]
            while name() is not None and (name().startswith('-') or (
                    tool == 'env' and ASSIGNMENT_RE.match(name()))):
                if name() == '--':
                    values = values[1:]
                    break
                values = values[2:] if name() in takes_value else values[1:]
            if tool == 'timeout' and values:
                values = values[1:]
        else:
            break
        while name() is not None and ASSIGNMENT_RE.match(name()):
            values = values[1:]
    return values


def printed(values, stdin, ctx):
    """Return the Value that `cat`, `echo`, `printf '%s'`, or `tee` prints,
    or None for any other command."""
    if not values or values[0].name() is None:
        return None
    tool = os.path.basename(values[0].name())
    args = values[1:]
    if tool == 'cat':
        if any(a.name() is None for a in args):
            return None
        files = [a.text for a in args if a.text == '-' or not a.text.startswith('-')]
        if not files:
            return stdin
        texts = [stdin if f == '-' else ctx.read(f) for f in files]
        return None if any(t is None for t in texts) else joined(texts)
    if tool == 'echo':
        newline = True
        while args and args[0].name() in ('-n', '-e', '-E', '-ne', '-en'):
            newline = newline and 'n' not in args[0].text
            args = args[1:]
        return Value(' '.join(a.text for a in args) + ('\n' if newline else ''),
                     all(a.known for a in args))
    if tool == 'printf' and args and args[0].name() in ('%s', '%s\\n', '%s\n'):
        end = '' if args[0].text == '%s' else '\n'
        return Value(''.join(a.text + end for a in args[1:]), all(a.known for a in args[1:]))
    if tool == 'tee':
        for f in args:
            if f.name() is not None and not f.text.startswith('-'):
                ctx.written[ctx.path(f.text)] = stdin
        return stdin
    return None


def stdin_of(command, ctx, previous):
    """Return the Value of the standard input of a command: a heredoc, a
    here-string, a file, or the output of the command before it in the
    pipeline."""
    if command.stdin is not None:
        return value(command.stdin, ctx)
    if command.stdin_file is not None:
        name = value(command.stdin_file, ctx).name()
        return ctx.read(name) if name else None
    return previous if command.piped else None


def run(pipelines, ctx):
    """Evaluate the pipelines in order and call ctx.visit(values, stdin,
    ctx) for each simple command. Return the output of the last command."""
    saved, result = [], None
    for pipeline in pipelines:
        if pipeline == OPEN:
            saved.append(ctx.cwd)
        elif pipeline == CLOSE:
            if saved:
                ctx.cwd = saved.pop()
        else:
            result = run_pipeline(pipeline, ctx)
    return result


def run_pipeline(pipeline, ctx):
    previous = None
    for command in pipeline:
        values = unwrap([value(w, ctx) for w in command.words])
        stdin = stdin_of(command, ctx, previous)
        tool = os.path.basename(values[0].name() or '') if values else ''
        if tool in SHELLS or tool == 'eval':
            visit_string(values, ctx)
        if ctx.visit is not None:
            ctx.visit(values, stdin, ctx)
        if tool == 'cd' and len(values) > 1 and values[1].name() is not None:
            ctx.cwd = ctx.path(values[1].text)
        out = printed(values, stdin, ctx)
        if command.stdout_file is not None:
            name = value(command.stdout_file, ctx).name()
            if name and name != '/dev/null':
                path = ctx.path(name)
                old = ctx.read(name) if command.append else Value('')
                ctx.written[path] = None if old is None or out is None else joined([old, out])
            out = None
        previous = out
    return previous


def output_of(pipelines, ctx):
    """Return the Value that a command substitution prints, or None. The
    parser knows the output of `cat`, `echo`, and `printf '%s'` as the last
    command."""
    return run(pipelines, ctx) if pipelines else Value('')


def visit_string(values, ctx):
    """Parse the string of `bash -c` or `eval` as a line of its own."""
    args = [v.name() for v in values[1:]]
    if os.path.basename(values[0].name()) == 'eval':
        if any(a is None for a in args):
            return
        source = ' '.join(args)
    else:
        if '-c' not in args:
            return
        k = args.index('-c')
        if k + 1 >= len(args) or args[k + 1] is None:
            return
        source = args[k + 1]
    try:
        pipelines = parse(source)
    except ParseError:
        return
    run(pipelines, ctx)


def flags(args, value_flags):
    """Read the options in `args` (Values) as pflag reads them. Return
    (name, Value) for each option in `value_flags`, a dict from a spelling
    such as '--body' or '-b' to its name."""
    out, i = [], 0
    while i < len(args):
        arg = args[i].name()
        i += 1
        if arg is None:
            continue
        if arg == '--':
            break
        if arg.startswith('--') and '=' in arg:
            name, text = arg.split('=', 1)
            if name in value_flags:
                out.append((value_flags[name], Value(text, True)))
        elif arg in value_flags:
            if i < len(args):
                out.append((value_flags[arg], args[i]))
                i += 1
        elif len(arg) > 2 and arg[0] == '-' and arg[1] != '-' and arg[:2] in value_flags:
            out.append((value_flags[arg[:2]], Value(arg[2:], True)))
    return out


def git_parts(args):
    """Split the arguments of `git` (Values) into the directories of `-C`,
    the values of `-c`, the subcommand, and the arguments after it."""
    dirs, configs, i = [], [], 0
    while i < len(args):
        arg = args[i].name()
        if arg is None:
            return dirs, configs, None, []
        if arg in GIT_GLOBAL_VALUES:
            if i + 1 < len(args):
                if arg == '-C':
                    dirs.append(args[i + 1].name())
                elif arg == '-c':
                    configs.append(args[i + 1].name())
            i += 2
        elif arg.startswith('-'):
            i += 1
        else:
            return dirs, configs, arg, args[i + 1:]
    return dirs, configs, None, []


def commit_dirs(line, cwd):
    """Return the directories in which a shell line runs `git commit`, or
    an empty list for a line that the parser cannot follow."""
    dirs = []

    def visit(values, stdin, ctx):
        if not values or os.path.basename(values[0].name() or '') != 'git':
            return
        extra, _, sub, _ = git_parts(values[1:])
        if sub != 'commit' or any(d is None for d in extra):
            return
        directory = ctx.cwd
        for d in extra:
            directory = Path(os.path.normpath(directory / os.path.expanduser(d)))
        if directory not in dirs:
            dirs.append(directory)

    try:
        run(parse(line), Context(cwd, visit))
    except ParseError:
        return []
    return dirs


class Posts:
    """The texts that a line posts, as (label, text) pairs, and the reasons
    why the parser cannot read some of them."""

    def __init__(self):
        self.texts = []
        self.unreadable = []

    def add(self, label, v):
        """Add the text of a Value. A text with unknown parts keeps its known
        parts, and a text of only unknown parts is unreadable."""
        if v is None or (not v.known and not v.text.strip()):
            self.unreadable.append(f'{label}: the text comes from an expansion that the hook cannot read')
        elif v.text.strip():
            self.texts.append((label, v.text))

    def add_file(self, label, name, stdin, ctx):
        """Add the text of a file, or of the standard input for `-`."""
        if name is None:
            self.add(label, None)
        elif name == '-':
            if stdin is None:
                self.unreadable.append(f'{label}: the hook cannot read the standard input')
            else:
                self.add(label, stdin)
        else:
            text = ctx.read(name)
            if text is None:
                self.unreadable.append(f'{label}: the file {name} does not exist before the call')
            else:
                self.add(label, text)


def gh_posts(tool, args, stdin, ctx, found):
    """Add the texts of `gh pr|issue <verb>` or `glab mr|issue <verb>`."""
    names = [a.name() for a in args[:2]]
    verbs = GH_FLAGS if tool == 'gh' else GLAB_FLAGS
    objects = ('pr', 'issue') if tool == 'gh' else ('mr', 'issue')
    if len(names) < 2 or names[0] not in objects or names[1] not in verbs:
        return
    label = f'{tool} {names[0]} {names[1]}'
    for name, v in flags(args[2:], verbs[names[1]]):
        if name == 'body-file':
            found.add_file(f'{label} --body-file', v.name(), stdin, ctx)
        else:
            found.add(f'{label} --{name}', v)


def json_texts(data, label, found):
    if isinstance(data, dict):
        for key, item in data.items():
            if key in TEXT_KEYS and isinstance(item, str):
                found.add(f'{label} {key}', Value(item, True))
            else:
                json_texts(item, label, found)
    elif isinstance(data, list):
        for item in data:
            json_texts(item, label, found)


def api_posts(tool, args, stdin, ctx, found):
    """Add the text fields of a call of `gh api` or `glab api`."""
    rest = args[1:]
    options = flags(rest, API_FLAGS)
    methods = [v.name() for n, v in options if n == 'method']
    method = (methods[-1] or '').upper() if methods else None
    fields = [(n, v) for n, v in options if n in ('raw', 'field', 'input')]
    positional, i = [], 0
    while i < len(rest):
        arg = rest[i].name()
        i += 1
        if arg is None:
            continue
        if arg in API_FLAGS or arg in API_OTHER_VALUES:
            i += 1
        elif not arg.startswith('-'):
            positional.append(arg)
    endpoint = positional[0] if positional else ''
    if endpoint == 'graphql' or method == 'GET' or not fields:
        return
    label = f'{tool} api {endpoint}'
    for name, v in fields:
        if name == 'input':
            source = v.name()
            text = stdin if source == '-' else (ctx.read(source) if source else None)
            if text is None or not text.known:
                found.unreadable.append(f'{label} --input: the hook cannot read the input')
                continue
            try:
                json_texts(json.loads(text.text), label, found)
            except ValueError:
                found.unreadable.append(f'{label} --input: the input is not JSON')
            continue
        key, sep, text = v.text.partition('=')
        words = re.findall(r'[A-Za-z_]+', key)
        if not sep or not words or words[-1] not in TEXT_KEYS:
            continue
        if name == 'field' and text.startswith('@') and v.known:
            found.add_file(f'{label} {key}', text[1:], stdin, ctx)
        else:
            found.add(f'{label} {key}', Value(text, v.known))


def push_posts(configs, rest, found):
    """Add the title and the description of a merge request that `git push`
    sets with push options."""
    options = [c[len('push.pushOption='):] for c in configs
               if c is not None and c.lower().startswith('push.pushoption=')]
    options += [v.text for _, v in flags(rest, {'-o': 'o', '--push-option': 'o'})]
    for option in options:
        for key in ('title', 'description'):
            prefix = f'merge_request.{key}='
            if option.startswith(prefix):
                found.add(f'git push -o merge_request.{key}', Value(option[len(prefix):], True))


def posts(line, cwd):
    """Return the Posts of a shell line."""
    found = Posts()

    def visit(values, stdin, ctx):
        if not values or values[0].name() is None:
            return
        tool = os.path.basename(values[0].name())
        args = values[1:]
        if tool in ('gh', 'glab'):
            if args and args[0].name() == 'api':
                api_posts(tool, args, stdin, ctx, found)
            else:
                gh_posts(tool, args, stdin, ctx, found)
        elif tool == 'git':
            _, configs, sub, rest = git_parts(args)
            if sub == 'push':
                push_posts(configs, rest, found)

    try:
        run(parse(line), Context(cwd, visit))
    except ParseError as e:
        if re.search(r'(?<![\w.-])(gh|glab)(?![\w-])|merge_request\.', line):
            found.unreadable.append(f'the hook cannot parse the command line ({e})')
    return found


def main(argv):
    cwd = argv[argv.index('--cwd') + 1] if '--cwd' in argv else os.getcwd()
    line = sys.stdin.read()
    found = posts(line, cwd)
    for label, text in found.texts:
        print(f'{label}:\n{text}')
    for reason in found.unreadable:
        print(f'unreadable: {reason}')
    for directory in commit_dirs(line, cwd):
        print(f'git commit in {directory}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
