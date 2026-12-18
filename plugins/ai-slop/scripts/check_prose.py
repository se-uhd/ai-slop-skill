#!/usr/bin/env python3
"""check_prose.py [--ste] [--glossary=<path>] <file> [<file> ...]

Checks prose with the deterministic scans of ai-slop and sorts each row of a
scan into a finding or a candidate. prose_hook.py checks the texts that an
agent writes with it, and the command line runs the same checks on a file,
such as a brief before an agent sends it. It prints one line per row:

    <file>:<line>:<col>: finding|candidate: <rule> (<key>): <detail>

A finding is a row that a script decides. The hooks return it to the agent
and refuse a post, a brief, or a report that has one. A candidate needs the
judgment that the review skills apply, so it is a note and never blocks.

The scans and their rows:

  - scan_glyphs.py: an em-dash (`G.em-dash-glyphs`) and an arrow, a curly
    quote, an ellipsis, or a non-breaking space (`G.ascii-glyphs`) are
    findings in prose. The same glyphs are candidates in a
    quotation (between straight or curly double quotes, or ``...'' in LaTeX),
    in a Markdown block quote, and in a `% GROUNDING` comment, because a quote
    keeps the glyphs of its source. A glyph in fenced code, in a code span, in
    a LaTeX verbatim environment, or in `\\verb` is no row, and neither is an
    en-dash between digits, as in a range. Any other en-dash and an ASCII dash
    are candidates for the per-mark judgment of **Reserve em-dashes for
    genuine interruptions** (`G.em-dashes`).
  - scan_reference.py: every row is a candidate for the rule of its kind, a
    **Reference** rule or, for a no-noun row, **Restate *no* + noun phrase as
    a negated clause** (`G.no-plus-noun`).
  - scan_repeats.py: every row is a candidate for **Refer back instead of
    repeating** (`G.refer-back`).
  - scan_sentences.py, with `--ste`: a sentence of more than 35 words is a
    finding, since **Keep most sentences short** (`T.short-sentences`) splits
    every such sentence. The other rows are candidates.
  - scan_glossary.py, with `--glossary`: every use of a word that the glossary
    avoids is a candidate for **Use one term for one concept** (`G.one-term`),
    since its row defines the scope of the word.

A file with a prose extension (scan_repo.PROSE_EXTS) is scanned as a whole. In
a source or configuration file that scan_repo.py reads, only the comments are
scanned, each at its own line. Exit codes: 0 without findings, 1 with at least
one finding, and 2 on a usage error or when no file could be read.
"""
import contextlib
import importlib
import io
import re
import sys
import tempfile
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
# The fix of each glyph that is a finding.
FIXES = {
    'em-dash': 'rewrite with a comma, a colon, or a period, or use `---` in LaTeX',
    'arrow': 'write a word or the ASCII `->`',
    'curly-quote': 'type a straight quote',
    'ellipsis': 'type three periods',
    'nbsp': 'type a normal space, or `~` in LaTeX',
}
FINDING_GLYPHS = set(FIXES)
MAX_WORDS = 35  # T.short-sentences splits every sentence above this count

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
    """One row of a scan: its location, its rule, and whether it is a
    finding."""

    def __init__(self, line, col, kind, detail, finding):
        self.line, self.col, self.kind = line, col, kind
        self.rule, self.key = RULES[kind]
        self.detail = detail
        self.finding = finding

    def format(self, where):
        """The row as one line, with `where` naming the text or the file."""
        label = 'finding' if self.finding else 'candidate'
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
    finding = kind in FINDING_GLYPHS and not quoted
    if finding:
        return Row(0, col, kind, f'{kind}: {FIXES[kind]}: {context}', True)
    reason = 'in a quotation' if quoted and kind in FINDING_GLYPHS else 'judge the mark'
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
            finding = bool(words) and int(words.group(1)) > MAX_WORDS
            row = Row(line_no, col, kind, f'{kind}: {context}', finding)
        else:
            row = Row(line_no, col, kind, f'{kind}: {context}', False)
        rows.append(row)
    rows.sort(key=lambda r: (not r.finding, r.line, r.col))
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


def main(argv):
    ste, glossary, paths = False, None, []
    for arg in argv[1:]:
        if arg == '--ste':
            ste = True
        elif arg.startswith('--glossary='):
            glossary = arg.split('=', 1)[1]
        elif arg.startswith('--'):
            print(f'check_prose: unknown option {arg}', file=sys.stderr)
            return 2
        else:
            paths.append(arg)
    if not paths:
        print('usage: check_prose.py [--ste] [--glossary=<path>] <file> [<file> ...]', file=sys.stderr)
        return 2
    findings = checked = 0
    for path in paths:
        rows = check_file(path, ste, glossary)
        if rows is None:
            print(f'check_prose: cannot check {path}: not a prose or source file that can be read',
                  file=sys.stderr)
            continue
        checked += 1
        for row in rows:
            print(row.format(path))
            findings += row.finding
    if not checked:
        return 2
    print(f'checked {checked} file(s); {findings} finding(s)', file=sys.stderr)
    return 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
