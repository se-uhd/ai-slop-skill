#!/usr/bin/env python3
"""split_sentences.py: the paragraphs and sentences of a text, with word counts.

The STE detectors and find_repeated_sentences.py read a text through
`read_paragraphs(path, text)`, which returns its paragraphs as `Paragraph`
objects with their sentences and word counts.

The word count leaves out what the STE rule set protects. A quotation counts as
one word, and so does an inline code span, a URL, and, in a `.tex` file, a
math span. A LaTeX command that does not carry prose (e.g., a citation, a
reference, or a label) or prose outside the sentence (a footnote, a to-do note)
counts as nothing, and any other command keeps only the text of its brace
arguments.

Skipped up front, because they are not running prose: fenced code blocks
(nesting honored), YAML front matter, Markdown headings, block quotes, and
HTML comments, and in a `.tex` file the comments, the preamble before
\\begin{document}, the sectioning commands, and the verbatim, code, and math
environments.

Tables are read cell by cell, since the STE rule set covers table cells
(`T.scope`, `T.keep-articles`). Each cell of a Markdown table body, and of a
LaTeX tabular or tabularx environment, is a paragraph of its own, so a
sentence never runs across cells, and the rows of a table are not compared
with each other for sentences of similar length. A Markdown header row and its
delimiter row are skipped, and so are the rule commands of a LaTeX table
(\\hline, \\toprule, \\midrule, ...) and the column specification after
\\begin.

Known limitations:
  - Sentence splitting is a heuristic. A period, question mark, or exclamation
    mark followed by whitespace and a capital letter or digit ends a sentence,
    unless the word before the period is a listed abbreviation such as "e.g.",
    "i.e.", "et al.", or "Fig.", or a single capital initial. "etc." ends a
    sentence, so an "etc." in mid-sentence before a capitalized word splits the
    sentence.
  - A paragraph is a run of non-blank lines, and a list item starts a new one.
    An indented code block outside a fence is read as prose.
  - A quotation is found by its marks within one paragraph, so a stray
    straight quote can pair with the wrong partner and hide words from the
    count.
  - A Markdown table is recognized by rows that start with a pipe. A LaTeX
    cell keeps the brace arguments of a command such as \\multicolumn, so its
    count can include the column number and the alignment.
"""
import bisect
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_rows import truncate  # noqa: E402
from track_fenced_code_blocks import FencedCodeBlockTracker  # noqa: E402

# ---------- sentence splitting ----------

# Sentence-final punctuation, any closing quote or bracket, then whitespace and
# the start of the next sentence. The lookahead leaves the whitespace unread.
BOUNDARY_RE = re.compile(r'[.!?]+["\')\]]*(?=\s+["\'(\[]*[A-Z0-9])')
WORD_BEFORE_RE = re.compile(r'([A-Za-z][A-Za-z.]*)$')
ABBREVIATIONS = frozenset("""
e.g i.e al vs cf fig figs sec secs eq eqs ch chap pp approx resp incl
dr mr mrs ms prof vol vols eds
""".split())
WORD_CHAR_RE = re.compile(r'[A-Za-z0-9]')

# ---------- normalization (every substitution keeps the length) ----------

QUOTE_RE = re.compile(r'"[^"]*"|\u201c[^\u201d]*\u201d')
URL_RE = re.compile(r'https?://[^\s)>\]]+')

MD_CODE_RE = re.compile(r'``[^`]+``|`[^`]+`')
MD_IMAGE_RE = re.compile(r'!\[[^\]]*\]\([^)]*\)')
MD_LINK_RE = re.compile(r'\[([^\]]*)\]\([^)]*\)')
HTML_COMMENT_RE = re.compile(r'<!--.*?-->')
HTML_TAG_RE = re.compile(r'</?[A-Za-z][^>]*>')
MD_EMPHASIS_RE = re.compile(r'\*+|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9])')

TEX_VERB_RE = re.compile(r'\\verb\*?(.)(.*?)\1')
TEX_ESCAPED_DOLLAR_RE = re.compile(r'\\\$')
TEX_MATH_RE = re.compile(r'\$\$.*?\$\$|\$[^$]*\$|\\\(.*?\\\)|\\\[.*?\\\]')
TEX_ESCAPE_RE = re.compile(r'\\[^A-Za-z]')
TEX_COMMAND_RE = re.compile(r'\\([A-Za-z]+)\*?')
TEX_BRACE_RE = re.compile(r'[{}~]')
# Commands dropped with all their arguments: no prose in them, or prose that
# is not part of the sentence (a footnote, a to-do note). Any name containing
# "cite" or ending in "ref" is dropped too (see is_dropped_command).
TEX_DROPPED = frozenset("""
label url includegraphics input include footnote footnotetext todo
bibliography bibliographystyle addbibresource vspace hspace newcommand
renewcommand setlength usepackage documentclass
""".split())

# ---------- paragraph structure ----------

MD_HEADING_RE = re.compile(r'^\s{0,3}#{1,6}(?:\s|$)')
MD_BREAK_RE = re.compile(r'^\s{0,3}(?:[-*_=]\s*){3,}$')
MD_TABLE_RE = re.compile(r'^\s*\|')
MD_DELIMITER_RE = re.compile(r'^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$')
MD_QUOTE_RE = re.compile(r'^\s{0,3}>')
MD_LIST_RE = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+')
MD_COMMENT_LINE_RE = re.compile(r'^\s*<!--.*-->\s*$')

TEX_COMMENT_RE = re.compile(r'(?<!\\)%.*$')
TEX_SKIP_ENVS = (
    'verbatim', 'lstlisting', 'minted', 'comment', 'equation', 'align',
    'gather', 'multline', 'displaymath', 'eqnarray',
    'tikzpicture', 'algorithm', 'algorithmic',
)
TEX_TABLE_BEGIN_RE = re.compile(r'\\begin\{(?:tabular|tabularx|tabular\*)\}')
TEX_TABLE_END_RE = re.compile(r'\\end\{(?:tabular|tabularx|tabular\*)\}')
TEX_ROW_END_RE = re.compile(r'\\\\(?:\[[^\]]*\])?|\\tabularnewline\b')
TEX_CELL_SEP_RE = re.compile(r'(?<!\\)&')
TEX_RULE_RE = re.compile(
    r'\\(?:hline|toprule|midrule|bottomrule|addlinespace|cline|cmidrule|specialrule)'
    r'(?![A-Za-z])(?:\([^)]*\))?(?:\[[^\]]*\])?(?:\{[^}]*\})*')
TEX_SKIP_BEGIN_RE = re.compile(r'\\begin\{(?:' + '|'.join(TEX_SKIP_ENVS) + r')\*?\}')
TEX_SKIP_END_RE = re.compile(r'\\end\{(?:' + '|'.join(TEX_SKIP_ENVS) + r')\*?\}')
TEX_DOC_BEGIN_RE = re.compile(r'\\begin\{document\}')
TEX_DOC_END_RE = re.compile(r'\\end\{document\}')
TEX_STRUCTURE_RE = re.compile(
    r'^\s*\\(?:part|chapter|section|subsection|subsubsection|paragraph|subparagraph'
    r'|begin|end)\*?(?![A-Za-z])')
TEX_ITEM_RE = re.compile(r'^\s*\\(?:item|caption)(?![A-Za-z])')

def blank(m):
    """Replacement that removes a match and keeps the length."""
    return ' ' * len(m.group(0))


def one_word(m):
    """Replacement that turns a match into one word and keeps the length."""
    return 'X' + ' ' * (len(m.group(0)) - 1)


def one_quote(m):
    """Turn a quotation into one word. Sentence-final punctuation inside the
    closing mark stays at its offset, so "... are." still ends a sentence."""
    s = m.group(0)
    out = ['Q'] + [' '] * (len(s) - 1)
    inner = s[1:-1].rstrip()
    if inner and inner[-1] in '.!?':
        out[len(inner)] = inner[-1]
    return ''.join(out)


def link_text(m):
    """Keep the text of a Markdown link and blank its brackets and target."""
    text = m.group(1)
    return ' ' + text + ' ' * (len(m.group(0)) - len(text) - 1)


def group_end(text, i):
    """Return the index after the bracket or brace group opening at text[i],
    or -1 when the group does not close."""
    open_ch = text[i]
    close_ch = ']' if open_ch == '[' else '}'
    depth = 0
    j = i
    while j < len(text):
        c = text[j]
        if c == '\\':
            j += 2
            continue
        if c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return -1


def is_dropped_command(name):
    low = name.lower()
    return 'cite' in low or low.endswith('ref') or name in TEX_DROPPED


def blank_tex_commands(text):
    """Blank every LaTeX command name with its optional arguments. A dropped
    command loses its brace arguments too. Any other command keeps them, and
    TEX_BRACE_RE later blanks the braces alone."""
    chars = list(text)
    i = 0
    while True:
        m = TEX_COMMAND_RE.search(text, i)
        if not m:
            break
        end = m.end()
        dropped = is_dropped_command(m.group(1))
        while end < len(text) and (text[end] == '[' or (dropped and text[end] == '{')):
            close = group_end(text, end)
            if close < 0:
                break
            end = close
        chars[m.start():end] = ' ' * (end - m.start())
        i = end
    return ''.join(chars)


def normalize(ptext, is_tex):
    """Return `ptext` with everything the word count leaves out replaced by
    blanks or a single-letter word of the same length, so offsets into the
    result are offsets into `ptext`."""
    s = ptext
    if is_tex:
        s = TEX_VERB_RE.sub(one_word, s)
        s = TEX_ESCAPED_DOLLAR_RE.sub(blank, s)
        s = TEX_MATH_RE.sub(one_word, s)
        s = TEX_ESCAPE_RE.sub(blank, s)
        s = blank_tex_commands(s)
        s = s.replace('``', '" ').replace("''", '" ')
        s = TEX_BRACE_RE.sub(blank, s)
    else:
        s = MD_CODE_RE.sub(one_word, s)
    if not is_tex:
        s = HTML_COMMENT_RE.sub(blank, s)
        s = MD_IMAGE_RE.sub(one_word, s)
        s = MD_LINK_RE.sub(link_text, s)
        s = HTML_TAG_RE.sub(blank, s)
        s = MD_EMPHASIS_RE.sub(blank, s)
    s = URL_RE.sub(one_word, s)
    s = QUOTE_RE.sub(one_quote, s)
    return s


def is_abbreviation(norm, i):
    """True when the period at norm[i] closes an abbreviation or an initial."""
    m = WORD_BEFORE_RE.search(norm[max(0, i - 20):i])
    if not m:
        return False
    word = m.group(1)
    if len(word) == 1 and word.isupper():
        return True
    return word.lower() in ABBREVIATIONS


def split_sentences(norm):
    """Yield (start, end) spans of the sentences in a normalized paragraph."""
    start = 0
    for m in BOUNDARY_RE.finditer(norm):
        if norm[m.start()] == '.' and is_abbreviation(norm, m.start()):
            continue
        yield start, m.end()
        start = m.end()
    yield start, len(norm)


def count_words(text):
    return sum(1 for token in text.split() if WORD_CHAR_RE.search(token))


def markdown_cells(line):
    """Return (col, text) for each cell of a Markdown table row, with `col`
    at the first non-blank character of the cell. A pipe inside a code span
    or escaped as `\\|` does not end a cell."""
    cells, in_code = [], False
    i = start = line.index('|') + 1
    while i < len(line):
        c = line[i]
        if c == '\\' and i + 1 < len(line):
            i += 2
            continue
        if c == '`':
            in_code = not in_code
        elif c == '|' and not in_code:
            cells.append((start, line[start:i]))
            start = i + 1
        i += 1
    if line[start:].strip():
        cells.append((start, line[start:]))
    out = []
    for col, cell in cells:
        stripped = cell.strip()
        if stripped:
            out.append((col + len(cell) - len(cell.lstrip()), stripped))
    return out


def markdown_paragraphs(text):
    """Return the paragraphs of a Markdown or plain-text file. Each paragraph
    is a list of (line_idx, col, text) segments, one per source line. Each
    cell of a table body is a paragraph of its own."""
    lines = text.splitlines()
    paragraphs, para = [], []

    def flush():
        if para:
            paragraphs.append(list(para))
            para.clear()

    start = 0
    if lines and lines[0].strip() == '---':
        for j in range(1, len(lines)):
            if lines[j].strip() in ('---', '...'):
                start = j + 1
                break
    fences = FencedCodeBlockTracker()
    in_comment = False
    for idx in range(start, len(lines)):
        line = lines[idx]
        if fences.feed(line):
            flush()
            continue
        if in_comment:
            in_comment = '-->' not in line
            continue
        stripped = line.strip()
        if MD_TABLE_RE.match(line):
            flush()
            header = idx + 1 < len(lines) and MD_DELIMITER_RE.match(lines[idx + 1])
            if not header and not MD_DELIMITER_RE.match(line):
                for col, cell in markdown_cells(line):
                    paragraphs.append([(idx, col, cell)])
            continue
        if (not stripped or MD_HEADING_RE.match(line) or MD_BREAK_RE.match(line)
                or MD_QUOTE_RE.match(line)):
            flush()
            continue
        if stripped.startswith('<!--'):
            if '-->' not in line:
                flush()
                in_comment = True
                continue
            if MD_COMMENT_LINE_RE.match(line):
                flush()
                continue
        m = MD_LIST_RE.match(line)
        if m:
            flush()
            para.append((idx, m.end(), line[m.end():]))
            continue
        para.append((idx, 0, line))
    flush()
    return paragraphs


def tex_cells(pieces):
    """Split the (line_idx, col, text) pieces of one tabular row at each
    unescaped `&` and return the cells, each a list of pieces."""
    cells, cur = [], []
    for idx, col, text in pieces:
        start = 0
        for m in TEX_CELL_SEP_RE.finditer(text):
            if text[start:m.start()].strip():
                cur.append((idx, col + start, text[start:m.start()]))
            cells.append(cur)
            cur = []
            start = m.end()
        if text[start:].strip():
            cur.append((idx, col + start, text[start:]))
    cells.append(cur)
    return [cell for cell in cells if cell]


def tex_paragraphs(text):
    """Return the paragraphs of a LaTeX file in the same format as
    markdown_paragraphs. Each cell of a tabular or tabularx environment is a
    paragraph of its own."""
    lines = text.splitlines()
    paragraphs, para = [], []

    def flush():
        if para:
            paragraphs.append(list(para))
            para.clear()

    start = 0
    for i, line in enumerate(lines):
        if TEX_DOC_BEGIN_RE.search(TEX_COMMENT_RE.sub('', line)):
            start = i + 1
            break
    in_env = False
    in_table, row = False, []
    for idx in range(start, len(lines)):
        line = lines[idx]
        cm = TEX_COMMENT_RE.search(line)
        prose = line[:cm.start()] if cm else line
        if not in_table:
            tb = TEX_TABLE_BEGIN_RE.search(prose)
            if tb:
                flush()
                in_table, row = True, []
                rest = tb.end()
                while rest < len(prose) and prose[rest] in '[{':
                    close = group_end(prose, rest)
                    if close < 0:
                        rest = len(prose)
                        break
                    rest = close
                prose = ' ' * rest + prose[rest:]
        if in_table:
            te = TEX_TABLE_END_RE.search(prose)
            body = prose[:te.start()] if te else prose
            body = TEX_RULE_RE.sub(lambda m: ' ' * len(m.group(0)), body)
            pos = 0
            for m in TEX_ROW_END_RE.finditer(body):
                if body[pos:m.start()].strip():
                    row.append((idx, pos, body[pos:m.start()]))
                paragraphs.extend(tex_cells(row))
                row = []
                pos = m.end()
            if body[pos:].strip():
                row.append((idx, pos, body[pos:]))
            if te:
                paragraphs.extend(tex_cells(row))
                in_table, row = False, []
            continue
        if in_env:
            in_env = not TEX_SKIP_END_RE.search(prose)
            continue
        if TEX_SKIP_BEGIN_RE.search(prose):
            flush()
            in_env = not TEX_SKIP_END_RE.search(prose)
            continue
        if TEX_DOC_END_RE.search(prose):
            flush()
            break
        if not prose.strip():
            if not line.strip():
                flush()
            continue
        sm = TEX_STRUCTURE_RE.match(prose)
        if sm:
            flush()
            rest = sm.end()
            while rest < len(prose) and prose[rest] in '[{':
                close = group_end(prose, rest)
                if close < 0:
                    break
                rest = close
            if prose[rest:].strip():
                para.append((idx, rest, prose[rest:]))
        else:
            if TEX_ITEM_RE.match(prose):
                flush()
            para.append((idx, 0, prose))
    flush()
    return paragraphs


class Paragraph:
    """One paragraph of a text: its segments, its text, the normalized text,
    and the (start, end, words) spans of its sentences. Offsets into the
    normalized text are offsets into the text."""

    def __init__(self, segments, is_tex):
        self.segments = segments
        self.starts, pos = [], 0
        for _, _, seg in segments:
            self.starts.append(pos)
            pos += len(seg) + 1
        self.text = ' '.join(seg for _, _, seg in segments)
        self.norm = normalize(self.text, is_tex)
        self.sentences = []
        for s, e in split_sentences(self.norm):
            chunk = self.norm[s:e]
            s2 = s + len(chunk) - len(chunk.lstrip())
            e2 = s + len(chunk.rstrip())
            words = count_words(self.norm[s2:e2])
            if words:
                self.sentences.append((s2, e2, words))

    def locate(self, offset):
        """Return the 1-based (line, col) of an offset into the text."""
        i = bisect.bisect_right(self.starts, offset) - 1
        line_idx, col, _ = self.segments[i]
        return line_idx + 1, col + offset - self.starts[i] + 1

    def context(self, label, s, e):
        """Return the context of a finding: the label, ` | `, and the sentence."""
        return truncate(f"{label} | {self.text[s:e]}")


def read_paragraphs(path, text):
    """Return the paragraphs of a text, read as LaTeX for a `.tex` path and as
    Markdown otherwise."""
    is_tex = Path(path).suffix.lower() == '.tex'
    found = tex_paragraphs(text) if is_tex else markdown_paragraphs(text)
    return [Paragraph(segments, is_tex) for segments in found]
