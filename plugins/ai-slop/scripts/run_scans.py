#!/usr/bin/env python3
"""run_scans.py: the code that the runners share.

The runners scan_files.py, scan_inserted_text.py, scan_commit_message.py,
scan_text.py, and scan_posted_texts.py run scans of a text with the
deterministic detectors of ai-slop and sort each finding into an error or a
warning. They do not depend on the agentic coding tools that call them. A
project calls them from the hooks of its agentic coding tools and from its Git
hooks, with command-line options and the text on stdin or the paths of the
files, as docs/hooks.md describes. A runner prints one line per finding on
stderr, with the errors first:

    <file>:<line>:<col>: error|warning: <rule> (<rule ID>): <detail>

An error is a finding for text that breaks its rule in every context, such as
an em-dash glyph in prose, and it sets exit code 1. For a warning, a person or
an agent must read the context to decide whether the text breaks the rule, so a
warning does not change the exit code.

The detectors and their findings:

  - find_em_dash_glyphs.py (`G.em-dash-glyphs`) and find_non_ascii_glyphs.py
    (`G.ascii-glyphs`): an em-dash, an arrow, a curly quote, an ellipsis, or a
    non-breaking space is an error in prose. The same glyphs are warnings in
    a quotation (between straight or curly double quotes, or ``...'' in
    LaTeX), in a Markdown block quote, and in a `% GROUNDING` comment, because
    a quotation must have the glyphs of its source. A glyph in fenced code, in a code
    span, in a LaTeX verbatim environment, or in `\\verb` does not give a
    finding.
  - find_em_dashes.py: an en-dash and hyphens in place of a dash are warnings
    for **Reserve em-dashes for interruptions and appositives that need
    setting off** (`G.em-dashes`), which a reader applies to each mark. An
    en-dash between digits, as in a range, does not give a finding.
  - find_sentence_initial_pronouns.py, find_quantifiers_used_as_pronouns.py,
    find_summarizing_nouns.py, find_stand_ins.py, and
    find_no_plus_noun_phrases.py: every finding is a warning for the rule of
    its detector, a **Reference** rule or **Restate *no* + noun phrase as a
    negated clause** (`G.no-plus-noun`).
  - find_repeated_sentences.py: every finding is a warning for **Refer back
    instead of repeating** (`G.refer-back`).
  - With `--ste`, find_long_sentences.py: a sentence of more than 35 words is
    an error, since **Keep most sentences short** (`T.short-sentences`)
    requires a split of every such sentence. Its other findings and the
    findings of find_consecutive_sentences_of_similar_length.py,
    find_passive_verbs.py, and find_nominalizations.py are warnings.
  - With `--glossary=<file>`, find_deprecated_terms.py: every use of a
    deprecated term of the glossary is a warning for **Use one term for one
    concept** (`G.one-term`), since a deprecated term is forbidden only in the
    scope in its entry of the glossary.

A runner scans a file with a prose extension (extract_repo_text.PROSE_EXTS) as
a whole. In a source or configuration file that extract_repo_text.py reads, it
scans only the comments, each at its own line.

The options of every runner:

  - `--ste`: also the detectors of the STE rule set.
  - `--glossary=<file>`: also the detector of the deprecated terms of the
    glossary.

Exit codes: 0 without errors, 1 with at least one error, and 2 for invalid
arguments, when the runner cannot read the text or any of the files, or when an
exception stops the runner. A hook command must block the action of its
agentic coding tool on exit code 1 and let it proceed on every other code.
"""
import fnmatch
import importlib
import re
import subprocess
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from track_fenced_code_blocks import FencedCodeBlockTracker  # noqa: E402

UNICODE = ('Type arrows, quotes, and ellipses in ASCII', 'G.ascii-glyphs')
EM_DASHES = ('Reserve em-dashes for interruptions and appositives that need setting off', 'G.em-dashes')
RULES = {
    'em-dash-glyph': ('Type dashes in their ASCII form in source', 'G.em-dash-glyphs'),
    'arrow': UNICODE,
    'curly-quote': UNICODE,
    'ellipsis': UNICODE,
    'non-breaking-space': UNICODE,
    'en-dash': EM_DASHES,
    'hyphens-as-dash': EM_DASHES,
    'sentence-initial-pronoun': ('Anchor sentence-initial pronouns', 'G.anchor-pronouns'),
    'quantifier-used-as-pronoun': ('Attach the noun to a quantifier used as a pronoun', 'G.bare-quantifiers'),
    'summarizing-noun': ('A summarizing noun must name something that the text has listed',
                         'G.summarizing-nouns'),
    'stand-in': ('Keep stand-in references clear', 'G.stand-ins'),
    'no-plus-noun-phrase': ('Restate *no* + noun phrase as a negated clause', 'G.no-plus-noun'),
    'repeated-sentence': ('Refer back instead of repeating', 'G.refer-back'),
    'long-sentence': ('Keep most sentences short', 'T.short-sentences'),
    'consecutive-sentences-of-similar-length': ('Vary sentence length', 'T.vary-length'),
    'passive-verb': ('Use active voice', 'T.active-voice'),
    'nominalization': ('Replace nominalizations with verbs', 'T.verbs-not-nouns'),
    'deprecated-term': ('Use one term for one concept', 'G.one-term'),
}
# The fix of each glyph that is an error.
FIXES = {
    'em-dash-glyph': 'rewrite with a comma, a colon, or a period, or use `---` in LaTeX',
    'arrow': 'write a word or the ASCII `->`',
    'curly-quote': 'type a straight quote',
    'ellipsis': 'type three periods',
    'non-breaking-space': 'type a normal space, or `~` in LaTeX',
}
ERROR_GLYPHS = set(FIXES)
GLYPH_DETECTORS = ('find_em_dash_glyphs', 'find_non_ascii_glyphs', 'find_em_dashes')
DETECTORS = GLYPH_DETECTORS + ('find_sentence_initial_pronouns', 'find_quantifiers_used_as_pronouns',
                       'find_summarizing_nouns', 'find_stand_ins', 'find_no_plus_noun_phrases',
                       'find_repeated_sentences')
STE_DETECTORS = ('find_long_sentences', 'find_consecutive_sentences_of_similar_length', 'find_passive_verbs',
             'find_nominalizations')

MAX_WORDS = 35  # T.short-sentences requires a split of every sentence above this count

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


class Finding:
    """One finding of a detector: its location, its rule, and whether it is an
    error."""

    def __init__(self, line, col, kind, detail, error):
        self.line, self.col, self.kind = line, col, kind
        self.rule, self.rule_id = RULES[kind]
        self.detail = detail
        self.error = error

    def format(self, where):
        """Return the finding as one line, with `where` naming the text or the
        file."""
        label = 'error' if self.error else 'warning'
        return f'{where}:{self.line}:{self.col}: {label}: {self.rule} ({self.rule_id}): {self.detail}'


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
    fences = FencedCodeBlockTracker()
    for line in text.splitlines():
        if fences.feed(line):
            out.append('code')
        else:
            out.append('quote' if BLOCK_QUOTE_RE.match(line) else None)
    return out


def glyph_finding(kind, line, col, context, where, is_tex):
    """Return the Finding of a glyph at the 1-based column, or None when the
    glyph is code or an en-dash in a range."""
    i = col - 1
    if where == 'code' or inside(i, spans(TEX_VERB_RE if is_tex else CODE_SPAN_RE, line)):
        return None
    if kind == 'en-dash' and i > 0 and line[i - 1:i].isdigit() and line[i + 1:i + 2].isdigit():
        return None
    comment = TEX_COMMENT_RE.search(line) if is_tex else None
    quoted = (where == 'quote' or inside(i, spans(TEX_QUOTE_RE if is_tex else QUOTE_RE, line))
              or bool(comment and i > comment.start() and GROUNDING_RE.match(line[comment.start():])))
    if kind in ERROR_GLYPHS and not quoted:
        return Finding(0, col, kind, f'{kind}: {FIXES[kind]}: {context}', True)
    reason = 'in a quotation' if quoted and kind in ERROR_GLYPHS else 'decide from the context'
    return Finding(0, col, kind, f'{kind} ({reason}): {context}', False)


def classify(found, text, is_tex):
    """Sort the (detector, line, col, kind, context) findings of the detectors
    for one text into Findings."""
    lines = text.splitlines()
    contexts = line_contexts(text, is_tex)
    findings = []
    for detector, line_no, col, kind, context in found:
        if detector in GLYPH_DETECTORS:
            k = line_no - 1
            line = lines[k] if k < len(lines) else ''
            finding = glyph_finding(kind, line, col, context, contexts[k] if k < len(contexts) else None, is_tex)
            if finding is None:
                continue
            finding.line = line_no
        elif kind == 'long-sentence':
            words = WORDS_RE.match(context)
            finding = Finding(line_no, col, kind, f'{kind}: {context}',
                              bool(words) and int(words.group(1)) > MAX_WORDS)
        else:
            finding = Finding(line_no, col, kind, f'{kind}: {context}', False)
        findings.append(finding)
    findings.sort(key=lambda f: (not f.error, f.line, f.col))
    return findings


def run_detectors(path, text, ste=False, glossary=None):
    """Run the detectors on the text of a file and return their findings as
    (detector, line, col, kind, context) tuples."""
    found = []
    for detector in DETECTORS + (STE_DETECTORS if ste else ()):
        found += [(detector, *match) for match in importlib.import_module(detector).find(path, text)]
    if glossary:
        import find_deprecated_terms
        found += [('find_deprecated_terms', line, 1, 'deprecated-term',
                   f'"{term}", preferred term: {use}: {context}')
                  for line, term, use, context in find_deprecated_terms.find(path, text, glossary)]
    return found


def comment_text(name, text):
    """Return the comments of a source file at their own lines, with blank
    lines elsewhere, and the column of each comment in its source line, or
    None for a file that extract_repo_text.py does not read as a source file."""
    import extract_repo_text
    kind, spec = extract_repo_text.classify(name)
    if kind != 'comment':
        return None
    source = text.split('\n')
    lines, offsets = [''] * len(source), {}
    for lineno, line, _ in extract_repo_text.extract_file(name, text, strings=False, kind=kind, spec=spec):
        if 0 < lineno <= len(lines):
            lines[lineno - 1] = line
            offsets[lineno] = max(source[lineno - 1].find(line), 0)
    return '\n'.join(lines) + '\n', offsets


def is_prose(name):
    import extract_repo_text
    return '.' in name and name.rsplit('.', 1)[-1].lower() in extract_repo_text.PROSE_EXTS


def scan_text(text, suffix='.md', ste=False, glossary=None):
    """Scan a text as a file with the suffix and return its Findings."""
    return classify(run_detectors(Path(f'text{suffix}'), text, ste, glossary), text, suffix == '.tex')


def scan_file(path, ste=False, glossary=None):
    """Scan a file and return its Findings: for the whole text of a prose
    file, or for the comments of a source file. Return None for a file of
    another kind and for a file that cannot be read."""
    path = Path(path)
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    if is_prose(path.name):
        return classify(run_detectors(path, text, ste, glossary), text, path.suffix.lower() == '.tex')
    comments = comment_text(path.name, text)
    if comments is None:
        return None
    findings = scan_text(comments[0], '.txt', ste, glossary)
    for finding in findings:
        finding.col += comments[1].get(finding.line, 0)
    return findings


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


def inserted_findings(path, parts, findings):
    """Keep the findings inside the parts that an edit inserted into a file,
    at each place where the file contains a part: an error at a position
    inside a part, and a warning on a line that a part touches. A short part,
    such as one word, thus leaves out an older glyph elsewhere on its line."""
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

    def inside(finding):
        if finding.line > len(starts) - 1:
            return False
        offset = starts[finding.line - 1] + finding.col - 1
        return any(a <= offset < b for a, b in spans)

    return [f for f in findings if (inside(f) if f.error else f.line in lines)]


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


def parse_arguments(argv, usage, extra=()):
    """Parse the options of a runner: `--ste`, `--glossary=<file>`, and the
    options in `extra` (`--changed`, `--exclude=<pattern>`), with `--` before
    the paths that start with `-`. Return (options, paths), or None after a
    message on invalid arguments."""
    name = Path(argv[0]).stem
    options = {'ste': False, 'glossary': None, 'changed': False, 'exclude': []}
    paths = []
    args = argv[1:]
    for index, arg in enumerate(args):
        if arg == '--':
            paths += args[index + 1:]
            break
        if arg == '--ste':
            options['ste'] = True
        elif arg.startswith('--glossary='):
            options['glossary'] = arg.split('=', 1)[1]
        elif arg == '--changed' and '--changed' in extra:
            options['changed'] = True
        elif arg.startswith('--exclude=') and '--exclude' in extra:
            options['exclude'].append(arg.split('=', 1)[1])
        elif arg.startswith('--'):
            print(f'{name}: unknown option {arg}', file=sys.stderr)
            print(usage, file=sys.stderr)
            return None
        else:
            paths.append(arg)
    if options['glossary'] is not None and not Path(options['glossary']).is_file():
        print(f'{name}: the glossary {options["glossary"]} does not exist', file=sys.stderr)
        return None
    return options, paths


def report(name, results, notes, next_step):
    """Print the findings of (where, findings) pairs and the notes on stderr,
    the errors first, and return the exit code. The summary names the next
    step for the text or the files of the runner."""
    lines = [f.format(where) for where, findings in results for f in findings if f.error]
    errors = len(lines)
    lines += [f.format(where) for where, findings in results for f in findings if not f.error]
    for line in lines + notes:
        print(line, file=sys.stderr)
    warnings = len(lines) - errors
    if errors:
        print(f'{name}: {errors} error(s) and {warnings} warning(s). {next_step} A glyph may stay only '
              'in a quotation or in code. Read the context of each warning, and change the text only '
              'where its rule applies.', file=sys.stderr)
    elif warnings:
        print(f'{name}: {warnings} warning(s), which leave the exit code at 0. Read the context of each '
              'warning, and change the text only where its rule applies.', file=sys.stderr)
    return 1 if errors else 0


def run(main):
    """Run the main function of a runner and exit with its code, or with 2
    when an exception stops it, so that a hook command lets the action
    proceed."""
    try:
        code = main(sys.argv)
    except Exception:
        traceback.print_exc()
        print(f'{Path(sys.argv[0]).stem}: an exception stopped the runner before it scanned the text',
              file=sys.stderr)
        code = 2
    sys.exit(code)
