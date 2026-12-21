#!/usr/bin/env python3
"""parse_glossary.py: the tables of a glossary, for the glossary scripts.

find_terms_listed_as_deprecated.py, find_deprecated_terms.py, the detectors
of the definitions (find_leading_articles.py,
find_definitions_with_several_sentences.py, find_circular_definitions.py,
find_negative_definitions.py), and the detectors of the term check
(find_unknown_verdicts.py, find_verdicts_without_evidence.py,
find_quotes_without_the_term.py, find_coined_label_mismatches.py) read a
glossary through this module. shared/glossary-format.md defines the format.

Terms:
    The terms are the names of the list entries `- **term**: ...` and the
    Term cells of the concept tables, the tables with Term as their first header.
    Each variant in parentheses or after a slash counts as a term.

Deprecated terms:
    Every Markdown table with a first header cell for deprecated terms
    (Deprecated term, Avoid, Do not use, Retired, Retired term(s), Draft
    wording, Original wording) contributes its rows. The first cell of a row
    holds the deprecated terms, and the preferred term is the cell under a
    header that contains "preferred", "instead", "treatment", or
    "replacement", else the second cell. The other cells of the row are its
    scope. A line `Avoid: a, b, c` under a list entry `- **term**: ...`
    contributes a, b, and c with that term as the preferred term. When the
    first cell or the Avoid line holds more than the terms, such as a
    parenthetical that names a sense, its text is part of the scope too. A
    term that several entries or lines list is one deprecated term, with their
    preferred terms and scopes joined by " / ".

    The format in shared/glossary-format.md lists plain terms separated by
    commas, which the module reads exactly. Other formats are read on a best
    effort basis: emphasis and code-span markers are removed, a parenthetical
    is dropped, a cell with double-quoted parts contributes only those parts,
    so that a quotation in a parenthetical sense is not a term, the cell is
    split at commas, semicolons, slashes, and "or", and a part that opens
    with a qualifier (for, in, as, when, meaning, ...) is dropped, as in
    "conversation, for the messages of an email exchange".

    A term deprecated in lowercase matches a term in capitals only as
    written, so "system" is not "SYSTEM". `terms_listed_as_deprecated`
    returns the deprecated terms that match a term of the concept tables or a
    variant of one in full, such as "rating" for the terms "rating" and
    "ratings".

Definitions:
    The definition is the Definition cell of a concept table, or the text
    after the term of a list entry `- **term**: ...` up to a line that starts
    with API:, Code:, Avoid:, or Source:. `statement` returns the part of the
    definition before the first "Note:", without code spans, and its first
    sentence.

Term check:
    The verdict of the term check follows the label "Term check:" in the
    Source cell of a row of a concept table and ends at a comma, a period, a
    semicolon, or the end of the cell. A cell without the label counts as
    unchecked.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_repo_text  # noqa: E402
from report_unreadable_paths import report_unreadable_path  # noqa: E402

DEPRECATED_TERM_HEADERS = {
    'deprecated term', 'deprecated terms', 'avoid', 'do not use', "don't use",
    'retired', 'retired term', 'retired terms',
    'retired word', 'retired words', 'draft wording', 'original wording',
}
PREFERRED_TERM_HINTS = ('preferred', 'instead', 'treatment', 'replacement')
QUALIFIER_RE = re.compile(
    r'^(?:for|in|as|when|where|meaning|of|except|outside|unless|if|only)\b', re.IGNORECASE)
ENTRY_RE = re.compile(r'^\s*[-*+]\s+\*\*(?P<term>[^*]+)\*\*')
AVOID_LINE_RE = re.compile(r'^\s*(?:[-*+]\s+)?Avoid:\s*(?P<words>.+?)\s*$')
SEPARATOR_RE = re.compile(r'^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$')
CODE_SPAN_RE = re.compile(r'`[^`]*`')
# A scope that restricts a word to its capitals, as in "with a capital C" or
# "in lowercase".
CASE_SCOPE_RE = re.compile(
    r'\bcapital|\b(?:lower|upper)[- ]?case\b|\bcase[- ]sensitive\b', re.IGNORECASE)
QUOTED_RE = re.compile('"([^"]+)"|\u201c([^\u201d]+)\u201d')
CONTEXT_CAP = 160
PREFERRED_TERM_CAP = 80
SCOPE_CAP = 120


def split_row(line):
    """Split a Markdown table row into its cells. A `|` inside a code span or
    escaped as `\\|` does not end a cell."""
    body = line.strip()
    if body.startswith('|'):
        body = body[1:]
    if body.endswith('|') and not body.endswith('\\|'):
        body = body[:-1]
    cells, cur, in_code, i = [], [], False, 0
    while i < len(body):
        c = body[i]
        if c == '\\' and i + 1 < len(body) and body[i + 1] == '|':
            cur.append('|')
            i += 2
            continue
        if c == '`':
            in_code = not in_code
        if c == '|' and not in_code:
            cells.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    cells.append(''.join(cur).strip())
    return cells


def plain(text):
    """Remove code-span backticks (keeping their content) and emphasis markers."""
    text = text.replace('`', '').replace('**', '').replace('__', '')
    text = text.replace('*', '')
    return re.sub(r'(?<!\w)_|_(?!\w)', '', text).strip()


def split_terms(cell):
    """Return the deprecated terms that one cell lists (see the module
    docstring for the rules)."""
    text = re.sub(r'\([^)]*\)', ' ', plain(cell))
    quoted = [a or b for a, b in QUOTED_RE.findall(text)]
    if quoted:
        parts = quoted
    else:
        parts = re.split(r'[,;/]|\s+or\s+', text)
    words = []
    for part in parts:
        part = re.sub(r'^\s*(?:and|or)\s+', '', part).strip().strip('.:;').strip()
        if not quoted and QUALIFIER_RE.match(part):
            continue
        if len(part) < 2 or not re.search(r'[A-Za-z]', part) or '...' in part:
            continue
        if part not in words:
            words.append(part)
    return words


def term_variants(cell):
    """The terms that one Term cell or entry name lists: the parts separated
    by slashes or commas, and the variants in parentheses."""
    text = plain(cell)
    inner = re.findall(r'\(([^)]*)\)', text)
    outer = re.sub(r'\([^)]*\)', ' ', text)
    terms = []
    for part in re.split(r'\s/\s|,', outer) + [v for i in inner for v in i.split(',')]:
        part = ' '.join(part.split()).strip('.:;')
        if len(part) >= 2 and re.search(r'[A-Za-z]', part) and part not in terms:
            terms.append(part)
    return terms


def read_terms(text):
    """Return the terms that a glossary defines: the names of its list entries
    (`- **term**: ...`) and the first cells of its tables headed Term."""
    terms, fence_open = [], False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if extract_repo_text.FENCE_RE.match(line):
            fence_open = not fence_open
        if fence_open:
            continue
        m = ENTRY_RE.match(line)
        if m:
            terms += term_variants(m.group('term').rstrip(':'))
        elif (line.lstrip().startswith('|') and i + 1 < len(lines)
              and SEPARATOR_RE.match(lines[i + 1].strip())
              and plain(split_row(line)[0]).lower() == 'term'):
            for row in lines[i + 2:]:
                if not row.lstrip().startswith('|'):
                    break
                terms += term_variants(split_row(row)[0])
    return list(dict.fromkeys(terms))


def residue(cell, words):
    """The plain text of `cell` when it holds more than the list of `words`,
    such as a parenthetical or a qualifier that names a sense, else ''."""
    text = ' '.join(plain(cell).split()).rstrip('.').strip()
    return '' if text == ', '.join(words) else text


def read_deprecated_terms(text):
    """Return (deprecated, preferred, scope, line) tuples from the tables of
    deprecated terms and the `Avoid:` lines of a glossary, in the order of the
    glossary. `line` is the 1-based line of the row or the Avoid line."""
    entries = []
    lines = text.splitlines()
    in_fence = extract_repo_text.FENCE_RE
    fence_open = False
    i = 0
    current_term = None
    while i < len(lines):
        line = lines[i]
        if in_fence.match(line):
            fence_open = not fence_open
            i += 1
            continue
        if fence_open:
            i += 1
            continue
        m = ENTRY_RE.match(line)
        if m:
            current_term = m.group('term').strip().rstrip(':')
        m = AVOID_LINE_RE.match(line)
        if m and current_term:
            words = split_terms(m.group('words'))
            scope = residue(m.group('words'), words)
            for word in words:
                entries.append((word, current_term, scope, i + 1))
            i += 1
            continue
        if (line.lstrip().startswith('|') and i + 1 < len(lines)
                and SEPARATOR_RE.match(lines[i + 1].strip())):
            header = [plain(c).lower() for c in split_row(line)]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith('|'):
                rows.append(split_row(lines[j]))
                j += 1
            if header and header[0] in DEPRECATED_TERM_HEADERS:
                col = next((k for k, h in enumerate(header)
                            if k > 0 and any(w in h for w in PREFERRED_TERM_HINTS)), 1)
                for k_row, row in enumerate(rows):
                    if not row:
                        continue
                    use = plain(row[col]) if col < len(row) else ''
                    words = split_terms(row[0])
                    notes = [residue(row[0], words)] + [
                        plain(c) for k, c in enumerate(row) if k not in (0, col)]
                    scope = '; '.join(n for n in notes if n)
                    for word in words:
                        entries.append((word, use, scope, i + 3 + k_row))
            i = j
            continue
        i += 1
    return entries


DEFINITION_END_RE = re.compile(r'^\s*(?:[-*+]\s+)?(?:API|Code|Avoid|Source):')
NOTE_RE = re.compile(r'(?:^|(?<=[.!?])\s+)Note:')
ABBREVIATION_RE = re.compile(r'\b(?:e\.g|i\.e|etc|vs|cf)\.', re.IGNORECASE)
SENTENCE_BREAK_RE = re.compile(r'[.!?]["\')\]]?\s+(?=[A-Z0-9"\'(\[])')


def concept_cells(text, column):
    """Yield (line, Term cell, cell) for each row of a table that has Term as
    its first header, with the cell under the header `column` (in lowercase), outside
    fenced code."""
    fence_open = False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if extract_repo_text.FENCE_RE.match(line):
            fence_open = not fence_open
        if (fence_open or not line.lstrip().startswith('|') or i + 1 >= len(lines)
                or not SEPARATOR_RE.match(lines[i + 1].strip())):
            continue
        header = [plain(c).lower() for c in split_row(line)]
        if header[0] != 'term' or column not in header:
            continue
        col = header.index(column)
        for k, row in enumerate(lines[i + 2:]):
            if not row.lstrip().startswith('|'):
                break
            cells = split_row(row)
            if col < len(cells):
                yield i + 3 + k, cells[0], cells[col]


def read_definitions(text):
    """Return (line, terms, definition) for each entry of a table with a
    Definition column and for each list entry `- **term**: definition`, in the
    order of the glossary. The terms are the variants of the Term cell or the
    entry name."""
    found, fence_open = [], False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if extract_repo_text.FENCE_RE.match(line):
            fence_open = not fence_open
        if fence_open:
            continue
        m = re.match(r'^\s*[-*+]\s+\*\*(?P<term>[^*]+)\*\*:?\s*(?P<rest>.*)$', line)
        if m:
            parts = [m.group('rest')]
            for more in lines[i + 1:]:
                if (not more.strip() or ENTRY_RE.match(more) or DEFINITION_END_RE.match(more)
                        or more.lstrip().startswith('#')):
                    break
                parts.append(more.strip())
            found.append((i + 1, term_variants(m.group('term').rstrip(':')), ' '.join(parts).strip()))
    found += [(line, term_variants(term), cell) for line, term, cell in concept_cells(text, 'definition')]
    return sorted(found, key=lambda f: f[0])


def statement(definition):
    """Split a definition into its part before the first note and the first
    sentence of that part, both with code spans blanked and emphasis removed,
    so that an identifier does not match a term. A glossary without notes
    holds the definition in the first sentence and other information after
    it."""
    head = NOTE_RE.split(definition, maxsplit=1)[0]
    head = ' '.join(plain(CODE_SPAN_RE.sub(' ', head)).split())
    protected = ABBREVIATION_RE.sub(lambda m: m.group(0).replace('.', '\x00'), head)
    first_break = SENTENCE_BREAK_RE.search(protected.rstrip('.'))
    return head, head[:first_break.start() + 1] if first_break else head


def mentions(text, terms, glossary_terms):
    """True when `text` contains one of `terms` as a whole word or phrase,
    outside the longer `glossary_terms` that contain it, such as "release" in
    "release tag"."""
    patterns = [term_pattern(t) for t in terms]
    longer = [t for t in glossary_terms
              if t not in terms and any(p.search(t) for p in patterns)]
    for t in sorted(longer, key=len, reverse=True):
        text = term_pattern(t).sub(' ', text)
    return any(p.search(text) for p in patterns)


TERM_CHECK_RE = re.compile(r'\bTerm check:\s*(?P<verdict>[^,.;]*)(?P<rest>.*)$', re.IGNORECASE)
VERDICTS = ('established', 'narrower', 'broader', 'not established', 'unchecked')
EVIDENCE_VERDICTS = ('established', 'narrower', 'broader')


def term_check(cell):
    """Return the verdict of a Source cell in lowercase, 'unchecked' for a
    cell without the label "Term check:", and the text after the verdict."""
    m = TERM_CHECK_RE.search(cell)
    if not m:
        return 'unchecked', ''
    return ' '.join(plain(m.group('verdict')).lower().split()), m.group('rest')


def source_cells(text):
    """Return (line, term, verdict, rest, cell) for each Source cell of the
    concept tables: the first term of the Term cell, the verdict of the term
    check, and the text after the verdict."""
    cells = []
    for line, term_cell, cell in concept_cells(text, 'source'):
        names = term_variants(re.sub(r'\([^)]*\)', ' ', plain(term_cell)))
        verdict, rest = term_check(cell)
        cells.append((line, names, verdict, rest, cell))
    return cells


def quotes(text):
    """Return the sentences in double quotes in the text."""
    return [a or b for a, b in QUOTED_RE.findall(text)]


def is_acronym(word):
    return sum(c.isupper() for c in word) >= 2 and not any(c.islower() for c in word)


def merge_deprecated_terms(entries):
    """Merge the tuples of read_deprecated_terms that list the same term,
    ignoring case, into (deprecated, preferred, scope, ignore_case) in the
    order of first listing. The preferred terms and scopes are joined by
    " / ", and the term ignores case unless every listing spells it as an
    acronym or has a scope that mentions capitals (CASE_SCOPE_RE)."""
    merged = {}
    for word, use, scope, _ in entries:
        m = merged.setdefault(word.lower(), [word, [], [], True])
        for value, seen in ((use, m[1]), (scope, m[2])):
            if value and value not in seen:
                seen.append(value)
        m[3] = m[3] and (is_acronym(word) or bool(CASE_SCOPE_RE.search(scope)))
    return [(word, ' / '.join(uses), ' / '.join(scopes), not acronym)
            for word, uses, scopes, acronym in merged.values()]


def term_pattern(word, ignore_case=None):
    """Compile the pattern that finds one term, a word or a phrase. By
    default, an acronym matches only in capitals and any other term ignores
    case."""
    parts = [p for p in re.split(r'[\s-]+', word) if p]
    body = r'[\s-]+'.join(re.escape(p) for p in parts)
    if parts[-1][-1:].isalpha():
        body += '(?:s|es)?'
    if ignore_case is None:
        ignore_case = not is_acronym(word)
    flags = re.IGNORECASE if ignore_case else 0
    return re.compile(r'(?<![\w-])' + body + r'(?![\w-])', flags)


def terms_listed_as_deprecated(entries, terms):
    """Return (deprecated, term) for each merged entry that names a term of
    the concept tables or a variant of one, in a form that the deprecated term
    matches in full, such as "rating" for the term "rating" or "ratings". A
    term deprecated only in lowercase does not match a term in capitals."""
    conflicts = []
    for word, _, _, ignore_case in entries:
        pattern = term_pattern(word, ignore_case)
        conflicts += [(word, t) for t in terms if pattern.fullmatch(t)]
    return conflicts


def read_glossary(path):
    """Return the text of the glossary, or None after the warning for a path
    that cannot be read."""
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError as e:
        report_unreadable_path(path, e)
        return None
