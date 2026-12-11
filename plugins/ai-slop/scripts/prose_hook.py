#!/usr/bin/env python3
"""prose_hook.py: the hook that checks the prose that an agent writes.

`/ai-slop:hooks` runs setup_hooks.py, which copies this script and the
modules that it imports into `.ai-slop/hooks/` of a project and registers it
in the hook configuration of Claude Code (`.claude/settings.json`), Codex
(`.codex/hooks.json`), and pi (`.pi/extensions/ai-slop-hooks.ts`). The client
passes one event as JSON on stdin. The hook finds the project as the nearest
directory above the script with `.ai-slop/hooks.toml`, whose `[texts]` table
turns each kind of text on or off, and does nothing without one.

The hook applies only the deterministic scans of check_prose.py. A finding
goes back to the agent with its rule and its line, and a candidate that needs
judgment is a note that never blocks. The kinds of text and their events:

  - edit: after an edit of a prose file or of the comments of a source file
    of the project (PostToolUse of Edit, Write, MultiEdit, apply_patch, edit,
    and write), the rows on the text that the edit wrote. A finding gives
    exit code 2 with the rows on stderr, which Claude Code shows to the model,
    Codex puts in place of the tool result, and the pi extension appends to
    the tool result. A candidate alone gives `additionalContext`.
  - commit: before a shell command that runs `git commit` (PreToolUse), the
    hook records HEAD of each directory of a commit. Afterward (PostToolUse
    and PostToolUseFailure), it checks the message of each new commit of the
    repository of the project in the same way as an edit. The hook does
    not check a command that commits nothing or commits in another
    repository.
  - post: before a shell command that posts a title, a body, or a comment
    with `gh`, `glab`, or `git push` (shell_line.py), and before a call of a
    tool that a `[[post-tools]]` table defines, such as the tool of an MCP server that
    posts to a chat.
  - brief: before a call that hands a brief to a subagent: `prompt` of
    `Agent` and `Task`, `message` of `SendMessage` and `steer_subagent`, and
    `task` of `subagent`.
  - report: before `SubagentHandback` hands back the report of a subagent,
    and at SubagentStop with the `last_assistant_message` of the subagent.
  - reply: at Stop, the hook records the findings in the last reply, and at
    the next UserPromptSubmit it gives them to the agent as
    `additionalContext`. A reply never blocks.

A post, a brief, or a report with a finding is refused once: PreToolUse
answers `permissionDecision: "deny"` with the rows, and SubagentStop answers
`decision: "block"`, which makes the subagent rewrite its report. The
identical text again goes through with the rows as a note for the agent and
as a `systemMessage` for the user, since a finding can be wrong, such as a
glyph in a quotation. After MAX_REFUSALS refusals of one kind since the last
prompt, every text of that kind goes through in the same way. The record of
a session in `.ai-slop/state/` keeps the hashes of the refused texts, the
refusals of the turn, the HEAD of each commit directory until the command
ends, and the findings of the last reply with their rules and lines. It does
not keep a post, a brief, or a report. A prompt deletes the records that
nobody changed for 30 days.

Exit codes: 0 with the output on stdout as JSON, 2 with the findings of an
edit or a commit on stderr, and 1 when the hook itself failed, which the
clients show without a block.
"""
import bisect
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CONFIG = Path('.ai-slop') / 'hooks.toml'
STATE = Path('.ai-slop') / 'state'
KINDS = ('edits', 'commits', 'posts', 'briefs', 'reports', 'replies')
NOUNS = {'edits': 'edit', 'commits': 'commit', 'posts': 'post', 'briefs': 'brief',
         'reports': 'report', 'replies': 'reply'}
MAX_REFUSALS = 3     # refusals of one kind between two prompts of the user
MAX_ROWS = 15        # rows of one kind in one message
MAX_COMMITS = 10     # new commits that one command checks
MAX_HASHES = 200     # hashes of refused texts in the record of a session
STALE_DAYS = 30
LOCK_SECONDS = 10    # age of a lock that its owner left behind
EDIT_TOOLS = {'edit', 'write', 'multiedit', 'apply_patch'}
SHELL_TOOLS = {'bash', 'powershell'}
POST_HINT_RE = re.compile(r'(?<![\w.-])(gh|glab)(?![\w-])|merge_request\.|pushoption', re.I)
PATCH_FILE_RE = re.compile(r'^\*\*\* (Add File|Update File|Delete File|Move to): (.+?)\s*$')
SAFE_RE = re.compile(r'[^A-Za-z0-9_-]')
# The rows about a sentence, whose column is the start of the sentence.
SENTENCE_KINDS = {'repeat', 'long-sentence', 'uniform-run'}


class HookError(Exception):
    """A failure of the hook itself, such as a configuration it cannot read."""


def project_root():
    """Return the nearest directory above this script with the hooks
    configuration, or None."""
    here = Path(__file__).absolute().parent
    for directory in (here, *here.parents):
        if (directory / CONFIG).is_file():
            return directory
    return None


class Config:
    """The configuration in `.ai-slop/hooks.toml`."""

    def __init__(self, root):
        try:
            import tomllib
        except ImportError as e:
            raise HookError('the hooks of ai-slop need Python 3.11 or later') from e
        try:
            with open(root / CONFIG, 'rb') as f:
                data = tomllib.load(f)
        except (OSError, ValueError) as e:
            raise HookError(f'cannot read {CONFIG}: {e}') from e
        texts = data.get('texts', {})
        self.on = {kind: texts.get(kind, True) is True for kind in KINDS}
        scans = data.get('scans', {})
        ste = scans.get('ste', False)
        self.ste = set(KINDS) if ste is True else set(ste) if isinstance(ste, list) else set()
        name = scans.get('glossary', 'GLOSSARY.md')
        self.glossary = root / name if isinstance(name, str) and name and (root / name).is_file() else None
        self.exclude = [p for p in scans.get('exclude', []) if isinstance(p, str)]
        self.post_tools = []
        for entry in data.get('post-tools', []):
            if isinstance(entry, dict) and isinstance(entry.get('name'), str):
                fields = entry.get('fields', ['text'])
                try:
                    self.post_tools.append((re.compile(entry['name'], re.I), list(fields)))
                except re.error as e:
                    raise HookError(f'{CONFIG}: post-tools name {entry["name"]!r}: {e}') from e

    def options(self, kind):
        return {'ste': kind in self.ste, 'glossary': self.glossary}


class State:
    """The record of a session, read and written under a lock."""

    def __init__(self, root, session):
        self.dir = root / STATE
        name = SAFE_RE.sub('_', str(session or 'default'))[:80]
        self.path = self.dir / f'session-{name}.json'
        self.lock = self.dir / f'session-{name}.lock'
        self.data = {}

    def __enter__(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        ignore = self.dir / '.gitignore'
        if not ignore.exists():
            ignore.write_text('*\n', encoding='utf-8')
        deadline = time.monotonic() + LOCK_SECONDS
        while True:
            try:
                os.close(os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except FileExistsError:
                try:
                    if time.time() - self.lock.stat().st_mtime > LOCK_SECONDS:
                        self.lock.unlink()
                        continue
                except OSError:
                    continue
                if time.monotonic() > deadline:
                    raise HookError(f'the record {self.path} stays locked')
                time.sleep(0.05)
        try:
            self.data = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.data = {}
        return self

    def __exit__(self, *exc):
        try:
            if exc[0] is None:
                temp = self.path.with_suffix('.tmp')
                temp.write_text(json.dumps(self.data), encoding='utf-8')
                os.replace(temp, self.path)
        finally:
            self.lock.unlink(missing_ok=True)

    def prune(self):
        cutoff = time.time() - STALE_DAYS * 86400
        for path in self.dir.glob('session-*.json'):
            try:
                if path != self.path and path.stat().st_mtime < cutoff:
                    path.unlink()
            except OSError:
                pass


def git(directory, *args):
    result = subprocess.run(['git', '-C', str(directory), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def common_dir(directory):
    path = git(directory, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    return Path(path).resolve() if path else None


# ---------- the texts of a check ----------

def count(n, noun):
    return f'{n} {noun}' if n == 1 else f'{n} {noun}s'


def format_rows(rows, where, limit=MAX_ROWS):
    lines = [row.format(where) for row in rows[:limit]]
    if len(rows) > limit:
        lines.append(f'({len(rows) - limit} more rows of {where})')
    return lines


class Result:
    """The findings and the candidates of the texts of one event, as lines."""

    def __init__(self):
        self.findings, self.candidates, self.unreadable = [], [], []

    def add(self, rows, where):
        self.findings += format_rows([r for r in rows if r.finding], where)
        self.candidates += format_rows([r for r in rows if not r.finding], where)

    def notes(self):
        """The text of the candidates and of the texts that the hook could
        not read."""
        parts = []
        if self.candidates:
            parts.append('ai-slop: these candidates of the writing rules need judgment and do not block. '
                         'Keep the text where it is right:\n' + '\n'.join(self.candidates))
        if self.unreadable:
            parts.append('ai-slop could not read these texts, so it did not check them:\n'
                         + '\n'.join(self.unreadable)
                         + '\nTo get a check, put the text in the command line or in a file that exists '
                           'before the call, such as `gh pr comment <n> --body-file <file>`.')
        return '\n'.join(parts)


def check_texts(texts, kind, config):
    """Check (where, text) pairs of one kind and return a Result."""
    from check_prose import check_text
    result = Result()
    for where, text in texts:
        result.add(check_text(text, '.md', **config.options(kind)), where)
    return result


# ---------- posts, briefs, and reports ----------

def text_hash(kind, texts):
    digest = hashlib.sha256(kind.encode())
    for where, text in texts:
        digest.update(b'\0' + where.encode() + b'\0' + text.encode())
    return digest.hexdigest()[:32]


def decide(kind, texts, unreadable, config, state):
    """Decide on the texts of one call. Return ('deny', reason),
    ('allow', note, user message), or None for a call without rows."""
    result = check_texts(texts, kind, config)
    result.unreadable += unreadable
    noun = NOUNS[kind]
    if not result.findings:
        note = result.notes()
        return ('allow', note, None) if note else None
    digest = text_hash(kind, texts)
    with state:
        refused = state.data.setdefault('refused', [])
        refusals = state.data.setdefault('refusals', {})
        if digest in refused or refusals.get(kind, 0) >= MAX_REFUSALS:
            why = ('it refused the identical text before' if digest in refused
                   else f'it refused {MAX_REFUSALS} texts of this kind since the last prompt')
            rows = '\n'.join(result.findings)
            note = (f'ai-slop let this {noun} through, because {why}. These findings remain:\n{rows}')
            if result.candidates or result.unreadable:
                note += '\n' + result.notes()
            user = f'ai-slop: a {noun} of the agent went through with {count(len(result.findings), "finding")}:\n{rows}'
            return 'allow', note, user
        refused.append(digest)
        del refused[:-MAX_HASHES]
        refusals[kind] = refusals.get(kind, 0) + 1
    reason = (f'ai-slop refused this {noun}. The deterministic scans of the writing rules found '
              f'{count(len(result.findings), "finding")} in it:\n' + '\n'.join(result.findings)
              + f'\nRewrite the {noun} and send it again. If a finding is wrong, such as a glyph in '
                f'a quotation, send the identical {noun} again. The hook then lets it through with a note.')
    if result.candidates or result.unreadable:
        reason += '\n' + result.notes()
    return 'deny', reason


def brief_texts(tool, tool_input):
    """Return the brief of a call that hands one to a subagent, or None."""
    name = tool.lower()
    if name in ('agent', 'task'):
        text = tool_input.get('prompt')
    elif name in ('sendmessage', 'steer_subagent'):
        text = tool_input.get('message') or tool_input.get('content')
    elif name == 'subagent':
        items = [tool_input.get('task')]
        for key in ('tasks', 'chain'):
            items += [item.get('task') for item in tool_input.get(key) or [] if isinstance(item, dict)]
        text = '\n\n'.join(t for t in items if isinstance(t, str))
    else:
        return None
    return text if isinstance(text, str) and text.strip() else None


def tool_texts(tool, tool_input, config):
    """Return the texts of a call of a tool of [[post-tools]]."""
    for pattern, fields in config.post_tools:
        if pattern.fullmatch(tool):
            return [(f'{tool} {field}', tool_input[field]) for field in fields
                    if isinstance(tool_input.get(field), str) and tool_input[field].strip()]
    return []


def pre_tool_output(decision):
    if decision is None:
        return 0
    specific = {'hookEventName': 'PreToolUse'}
    output = {}
    if decision[0] == 'deny':
        specific.update(permissionDecision='deny', permissionDecisionReason=decision[1])
    else:
        specific['additionalContext'] = decision[1]
        if decision[2]:
            output['systemMessage'] = decision[2]
    print(json.dumps({'hookSpecificOutput': specific, **output}))
    return 0


def names_commit(command):
    """True for a command that may run `git commit`, which shell_line.py
    then parses."""
    return bool(re.search(r'(?<![\w.-])git(?![\w-])', command)) and 'commit' in command


def command_key(cwd, command):
    return hashlib.sha256(f'{cwd}\0{command}'.encode()).hexdigest()[:32]


def record_heads(command, cwd, root, state):
    """Record HEAD of each directory in which the command commits."""
    from shell_line import commit_dirs
    project = common_dir(root)
    if project is None:
        return
    heads = {}
    for directory in commit_dirs(command, cwd):
        if directory.is_dir() and common_dir(directory) == project:
            heads[str(directory)] = git(directory, 'rev-parse', '--verify', '-q', 'HEAD') or ''
    if heads:
        with state:
            state.data.setdefault('commits', {})[command_key(cwd, command)] = heads


def before_tool(event, root, config, state):
    tool = event.get('tool_name') or ''
    tool_input = event.get('tool_input') if isinstance(event.get('tool_input'), dict) else {}
    cwd = Path(event.get('cwd') or os.getcwd())
    if tool.lower() in SHELL_TOOLS:
        command = tool_input.get('command')
        if not isinstance(command, str):
            return 0
        if config.on['commits'] and names_commit(command):
            record_heads(command, cwd, root, state)
        if config.on['posts'] and POST_HINT_RE.search(command):
            from shell_line import posts
            found = posts(command, cwd)
            if found.texts or found.unreadable:
                return pre_tool_output(decide('posts', found.texts, found.unreadable, config, state))
        return 0
    brief = brief_texts(tool, tool_input)
    if brief is not None:
        if config.on['briefs']:
            return pre_tool_output(decide('briefs', [('brief', brief)], [], config, state))
        return 0
    if tool.lower() == 'subagenthandback':
        report = tool_input.get('message')
        if config.on['reports'] and isinstance(report, str) and report.strip():
            return pre_tool_output(decide('reports', [('report', report)], [], config, state))
        return 0
    if config.on['posts']:
        texts = tool_texts(tool, tool_input, config)
        if texts:
            return pre_tool_output(decide('posts', texts, [], config, state))
    return 0


# ---------- edits and commits ----------

def patch_edits(patch, cwd):
    """Return {path: [inserted chunks]} for the files that an apply_patch
    patch adds, updates, or moves to. A chunk is a run of added lines."""
    edits, current, chunk = {}, None, []

    def flush():
        if current is not None and chunk:
            edits[current].append('\n'.join(chunk))
        chunk.clear()

    for line in patch.split('\n'):
        match = PATCH_FILE_RE.match(line)
        if match:
            flush()
            kind, name = match.groups()
            path = (cwd / os.path.expanduser(name)).resolve()
            if kind == 'Delete File':
                edits.pop(path, None)
                current = None
            elif kind == 'Move to' and current is not None:
                edits[path] = edits.pop(current, [])
                current = path
            else:
                current = path
                edits.setdefault(current, [])
        elif current is not None and line.startswith('+'):
            chunk.append(line[1:])
        else:
            flush()
    flush()
    return edits


def edited_files(event, cwd):
    """Return {path: [inserted chunks]} for the files that the tool call
    edited. A chunk of None stands for the whole file."""
    tool = (event.get('tool_name') or '').lower()
    tool_input = event.get('tool_input') or {}
    if tool == 'apply_patch':
        return patch_edits(tool_input.get('command') or tool_input.get('patch') or '', cwd)
    name = tool_input.get('file_path') or tool_input.get('path')
    if tool not in EDIT_TOOLS or not isinstance(name, str):
        return {}
    name = name[1:] if name.startswith('@') else name
    path = (cwd / os.path.expanduser(name)).resolve()
    if tool == 'write':
        return {path: [None]}
    edits = [e for e in tool_input.get('edits') or [] if isinstance(e, dict)]
    chunks = [tool_input.get('new_string'), tool_input.get('newText')]
    chunks += [e.get('new_string') or e.get('newText') for e in edits]
    return {path: [c for c in chunks if isinstance(c, str)]}


def inserted_spans(text, chunks):
    """Return {line: [(first, last)]} with the 1-based line numbers and
    columns of the text that the chunks wrote, or None for the whole text.
    A chunk that the text does not hold, such as after a later change of the
    file, marks each whole line that equals one of its lines."""
    if any(c is None for c in chunks):
        return None
    lines = text.split('\n')
    starts, pos = [], 0
    for line in lines:
        starts.append(pos)
        pos += len(line) + 1
    spans = {}

    def mark(begin, end):
        first = bisect.bisect_right(starts, begin) - 1
        last = bisect.bisect_right(starts, max(begin, end - 1)) - 1
        for k in range(first, last + 1):
            a = begin - starts[k] if k == first else 0
            b = end - starts[k] if k == last else len(lines[k])
            spans.setdefault(k + 1, []).append((a + 1, max(a + 1, b)))

    for chunk in chunks:
        chunk = chunk.strip('\n')
        if not chunk.strip():
            continue
        k, found = text.find(chunk), False
        while k >= 0:
            found = True
            mark(k, k + len(chunk))
            k = text.find(chunk, k + len(chunk))
        if not found:
            wanted = {p.strip() for p in chunk.split('\n') if len(p.strip()) >= 3}
            for n, line in enumerate(lines):
                if line.strip() in wanted:
                    mark(starts[n], starts[n] + len(line))
    return spans


def covered(spans, row):
    """True when an edit wrote the text of a row: the column of the row lies
    in a span of its line, or, for a row about a sentence, the line has a
    span."""
    if spans is None:
        return True
    ranges = spans.get(row.line)
    if not ranges:
        return False
    return row.kind in SENTENCE_KINDS or any(a <= row.col <= b for a, b in ranges)


def edit_rows(path, chunks, options):
    """Return the Rows of check_prose.py for the text that an edit wrote
    into a file, or None for a file that check_prose.py does not read."""
    from check_prose import check_file
    rows = check_file(path, **options)
    if rows is None:
        return None
    spans = inserted_spans(path.read_text(encoding='utf-8', errors='replace'), chunks)
    return [r for r in rows if covered(spans, r)]


def in_project(path, root, project):
    """True for a file of the project: in a worktree of its repository and
    not ignored there, or under the root of a project outside Git."""
    if project is None:
        return path.is_relative_to(root.resolve())
    if not path.parent.is_dir() or common_dir(path.parent) != project:
        return False
    return subprocess.run(['git', '-C', str(path.parent), 'check-ignore', '-q', path.name]).returncode != 0


def excluded(path, root, config):
    import fnmatch
    top = git(path.parent, 'rev-parse', '--show-toplevel')
    base = Path(top).resolve() if top else root
    try:
        relative = path.resolve().relative_to(base).as_posix()
    except ValueError:
        return False
    return relative.startswith('.ai-slop/') or any(fnmatch.fnmatch(relative, p) for p in config.exclude)


def check_edits(event, root, config, cwd):
    result = Result()
    project = common_dir(root)
    for path, chunks in edited_files(event, cwd).items():
        if not path.is_file() or not in_project(path, root, project) or excluded(path, root, config):
            continue
        rows = edit_rows(path, chunks, config.options('edits'))
        if not rows:
            continue
        try:
            where = path.relative_to(cwd.resolve()).as_posix()
        except ValueError:
            where = str(path)
        result.add(rows, where)
    return result


def commit_message(directory, sha):
    """Return the message of a commit without its trailer lines."""
    from scan_repo import TRAILER_RE
    message = git(directory, 'log', '-1', '--format=%B', sha) or ''
    return '\n'.join('' if TRAILER_RE.match(line) else line for line in message.split('\n'))


def check_commits(command, cwd, config, state):
    from check_prose import check_text
    with state:
        heads = state.data.setdefault('commits', {}).pop(command_key(cwd, command), None)
    result = Result()
    for directory, old in (heads or {}).items():
        new = git(directory, 'rev-parse', '--verify', '-q', 'HEAD')
        if not new or new == old:
            continue
        span = f'{old}..{new}' if old else new
        shas = (git(directory, 'rev-list', '--no-merges', f'--max-count={MAX_COMMITS}', span) or '').split()
        for sha in shas:
            rows = check_text(commit_message(directory, sha), '.txt', **config.options('commits'))
            result.add(rows, f'commit {sha[:12]}')
    return result


def after_tool(event, root, config, state):
    tool = (event.get('tool_name') or '').lower()
    tool_input = event.get('tool_input') if isinstance(event.get('tool_input'), dict) else {}
    cwd = Path(event.get('cwd') or os.getcwd())
    if tool in SHELL_TOOLS:
        command = tool_input.get('command')
        if not config.on['commits'] or not isinstance(command, str) or not names_commit(command):
            return 0
        result = check_commits(command, cwd, config, state)
        advice = ('Rewrite the message before you push the commit, for example with '
                  '`git commit --amend` for the last commit.')
    elif tool in EDIT_TOOLS:
        if not config.on['edits']:
            return 0
        result = check_edits(event, root, config, cwd)
        advice = ('Fix them in the file. A glyph stays only in a quotation or in code, and '
                  '`.ai-slop/hooks.toml` can exclude a file that documents glyphs.')
    else:
        return 0
    if result.findings:
        text = ('ai-slop found these problems in the text that the tool call wrote:\n'
                + '\n'.join(result.findings) + '\n' + advice)
        notes = result.notes()
        sys.stderr.write(text + ('\n' + notes if notes else '') + '\n')
        return 2
    notes = result.notes()
    if notes:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': event.get('hook_event_name') or 'PostToolUse',
                                                 'additionalContext': notes}}))
    return 0


# ---------- the end of a turn and the next prompt ----------

def on_stop(event, root, config, state):
    reply = event.get('last_assistant_message')
    if not config.on['replies'] or not isinstance(reply, str) or not reply.strip():
        return 0
    result = check_texts([('reply', reply)], 'replies', config)
    with state:
        state.data['reply'] = result.findings
    return 0


def on_subagent_stop(event, root, config, state):
    report = event.get('last_assistant_message')
    if not config.on['reports'] or not isinstance(report, str) or not report.strip():
        return 0
    decision = decide('reports', [('report', report)], [], config, state)
    if decision is None:
        return 0
    if decision[0] == 'deny':
        print(json.dumps({'decision': 'block', 'reason': decision[1]}))
    elif decision[2]:
        print(json.dumps({'systemMessage': decision[2]}))
    return 0


def on_prompt(event, root, config, state):
    with state:
        state.data['refusals'] = {}
        findings = state.data.pop('reply', None) or []
        state.data.pop('commits', None)
        state.prune()
    if findings and config.on['replies']:
        note = (f'ai-slop: The previous reply has {count(len(findings), "finding")} of the deterministic '
                'scans of the writing rules. Avoid them in the next replies:\n' + '\n'.join(findings))
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit',
                                                 'additionalContext': note}}))
    return 0


HANDLERS = {
    'UserPromptSubmit': on_prompt,
    'PreToolUse': before_tool,
    'PostToolUse': after_tool,
    'PostToolUseFailure': after_tool,
    'SubagentStop': on_subagent_stop,
    'Stop': on_stop,
}


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(event, dict) or event.get('hook_event_name') not in HANDLERS:
        return 0
    root = project_root()
    if root is None:
        return 0
    try:
        config = Config(root)
        state = State(root, event.get('session_id'))
        return HANDLERS[event['hook_event_name']](event, root, config, state)
    except HookError as e:
        sys.stderr.write(f'ai-slop hook: {e}\n')
        return 1


if __name__ == '__main__':
    sys.exit(main())
