#!/usr/bin/env python3
"""dblp_bibtex.py [--db DB] [--dump DUMP] [--title TITLE ...] [--lean] [--drop FIELD ...]
               [--update BIB] [KEY ...]

Write the BibTeX entries that dblp.org exports for DBLP records, from the
local DBLP dump. The export at dblp.org/rec/<key>.bib is behind a bot
check that a script cannot pass, so this script builds the entries from the
same records in the monthly dump that setup_dblp.py downloads.

A record is named by its DBLP key (e.g., conf/icse/Nam24) or found by its
title in the local database. The script reads the dump once for all
requested records, which takes one to two minutes, and prints the entries in
the order of the request.

The entries follow the "standard" format of dblp.org (the export link with
param=1): the citation key DBLP:<key>, the field order and alignment of
dblp.org, a line break at the first space at or after column 65 of a value,
LaTeX for accented letters, braces around words of uppercase letters, and
the title, editors, publisher, and series of the proceedings or book that a
paper of a conference or a chapter belongs to. The output matches the
exports of dblp.org except for two fields that the dump does not contain:
`timestamp`, which records the time of the last change to the record, and
`address`, which dblp.org adds to some papers of conferences. Neither field
is written. A title with markup such as <sub> is written as plain text, and
a character without a LaTeX form in this script, such as a Greek letter, as
UTF-8, and the script reports both on stderr.

--lean writes shorter entries for a bibliography with little space. They
leave out the editors, the publisher, the ISBN, `biburl`, and `bibsource`,
and they give the URL and the arXiv number only when the record has no DOI.
The title of the proceedings ends after the acronym and year of the venue,
as in "..., VISSOFT 2026", which leaves out the location and the dates. A
title without a part such as "VISSOFT 2026" is written in full, and the
script reports it on stderr. A leading "Proceedings of the" is left out,
and so are the further events of a joint conference, as in "Fortieth AAAI
Conference on Artificial Intelligence, Thirty-Eighth Conference on ...,
AAAI 2026", which becomes "Fortieth AAAI Conference on Artificial
Intelligence, AAAI 2026".

--update BIB rewrites the entries of a BibTeX file in place. Each entry
with the key DBLP:<key> gets the entry of its record, with --lean and --drop
applied, and the rest of the file stays as it is. An entry with the field
`manualupdate` was changed by hand, for example to correct a title that
DBLP has in lowercase, and the script leaves it as it is. The value of the
field should state the change and the form in DBLP, as in
`manualupdate = {Title of the paper. DBLP has "stack overflow posts".}`.
BibTeX and biblatex do not print the field.

Locations: the database is at --db, else at $AI_SLOP_DBLP, else at
~/dblp/dblp.db, and the dump is at --dump, else beside the database as
dblp.xml.gz, where setup_dblp.py saves it.

Options:
  --db DB         the database for --title (see Locations)
  --dump DUMP     the DBLP dump (see Locations)
  --title TITLE   find the records with this title; repeat for more titles
  --lean          write the shorter entries described above
  --drop FIELD    leave out this field, e.g., --drop timestamp; repeat for
                  more fields

Exit codes: 0 when every requested record was written, 1 when a key or a
title was not found or the dump cannot be read, 2 on a usage error.
"""
import argparse
import gzip
import io
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from setup_dblp import EntityResolvingReader, db_path  # noqa: E402

# The record types that dblp.org exports, with their BibTeX entry types.
ENTRY_TYPES = {'article': 'article', 'inproceedings': 'inproceedings',
               'proceedings': 'proceedings', 'book': 'book',
               'incollection': 'incollection', 'phdthesis': 'phdthesis',
               'mastersthesis': 'mastersthesis'}
# A paper of a conference or a chapter takes these fields from the record of
# its proceedings or book, which its <crossref> names.
CONTAINER_TYPES = ('proceedings', 'book')
FROM_CONTAINER = ('editor', 'booktitle', 'series', 'volume', 'publisher')
FIELD_ORDER = ('author', 'editor', 'title', 'booktitle', 'journal', 'series',
               'volume', 'number', 'pages', 'publisher', 'school', 'year',
               'url', 'doi', 'eprinttype', 'eprint', 'isbn', 'biburl',
               'bibsource')
BIBSOURCE = 'dblp computer science bibliography, https://dblp.org'
WRAP_AT = 65     # a value breaks at the first space at or after this column
INDENT = 18      # the column of a continued value and of each further name

# LaTeX for letters that are not a base letter with accents.
SPECIAL_LETTERS = {'ø': r'{\o}', 'Ø': r'{\O}', 'ß': r'{\ss}', 'æ': r'{\ae}',
                   'Æ': r'{\AE}', 'å': r'{\aa}', 'Å': r'{\AA}', 'œ': r'{\oe}',
                   'Œ': r'{\OE}', 'ł': r'{\l}', 'Ł': r'{\L}', 'ı': r'{\i}'}
# The LaTeX accent command of each combining mark.
ACCENTS = {'\u0301': "'", '\u0300': '`', '\u0302': '^', '\u0308': '"',
           '\u0303': '~', '\u0327': 'c', '\u030c': 'v', '\u030a': 'r',
           '\u0304': '=', '\u0306': 'u', '\u0307': '.', '\u030b': 'H',
           '\u0328': 'k'}
# ASCII characters that LaTeX reads as commands.
ASCII_SPECIALS = {'&': r'{\&}', '%': r'{\%}', '$': r'{\$}', '#': r'{\#}',
                  '_': r'{\_}'}
HOMONYM_RE = re.compile(r' \d{4}$')
# The characters other than uppercase letters and digits that a braced word
# can contain, as in {IEEE/ACM}, {CD-ROM}, {(AI)}, and {FAIL:}.
BRACED_PUNCTUATION = set("-/:()+&'")
# The fields that --lean leaves out of every entry.
LEAN_DROP = ('editor', 'publisher', 'isbn', 'biburl', 'bibsource')
MONTH_RE = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|'
                      r'October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\b')
# The end of the part of a title of proceedings that names the venue and its
# year, as in "VISSOFT 2026", "(BPI 2013)", or "SPAA '97".
VENUE_YEAR_RE = re.compile(r"(?:\b(?:19|20)\d\d|'\d\d)\)?$")
# The field that marks an entry as changed by hand, which --update keeps.
MANUAL_FIELD = 'manualupdate'
# An event and an ordinal, which identify the further events in the title of
# a joint conference, as in "Thirty-Eighth Conference on ...".
EVENT_RE = re.compile(r'\b(?:Conference|Symposium|Workshop|Congress|Meeting|Forum)\b')
ORDINAL_RE = re.compile(r'^(?:\d+(?:st|nd|rd|th)|(?:[A-Z][a-z]+-)?(?:First|Second|Third|Fourth|'
                        r'Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth|[A-Z][a-z]+teenth|'
                        r'[A-Z][a-z]+ieth))\b')
# A DOI in a link to doi.org or to the /doi/ path of a publisher.
DOI_RE = re.compile(r'(?:doi\.org/|/doi/(?:abs/|full/|pdf/)?)(10\.\d{4,9}/\S+)$')


# ---------- reading the dump ----------

def _text(elem):
    """The text of `elem` with its markup removed and its spaces collapsed."""
    return ' '.join(''.join(elem.itertext()).split())


def _record(elem):
    return {'type': elem.tag, 'key': elem.get('key'),
            'fields': [(child.tag, _text(child)) for child in elem],
            'markup': any(len(child) for child in elem if child.tag == 'title')}


def read_records(dump, keys):
    """The records of `keys` in `dump`, by key, each with the record of the
    proceedings or book that it names in <crossref> under 'container'. The
    dump is read once. Every proceedings and book record is kept until the
    end of the dump, since a paper can come before its proceedings."""
    wanted = set(keys)
    found, containers = {}, {}
    with gzip.open(dump, 'rb') as raw:
        stream = io.BufferedReader(EntityResolvingReader(raw), 1 << 20)
        depth = 0
        for event, elem in ET.iterparse(stream, events=('start', 'end')):
            if event == 'start':
                depth += 1
                continue
            depth -= 1
            if depth != 1:
                continue
            key = elem.get('key')
            if key in wanted or elem.tag in CONTAINER_TYPES:
                record = _record(elem)
                if key in wanted:
                    found[key] = record
                if elem.tag in CONTAINER_TYPES:
                    containers[key] = record
            elem.clear()
    for record in found.values():
        crossref = first(record, 'crossref')
        record['container'] = containers.get(crossref) if crossref else None
    return found


def first(record, tag):
    return next((text for t, text in record['fields'] if t == tag), None)


def every(record, tag):
    return [text for t, text in record['fields'] if t == tag]


# ---------- LaTeX ----------

def latex(text, name=False):
    """`text` with LaTeX for accented letters and for the ASCII characters
    that LaTeX reads as commands. In a name, a hyphen is braced as well."""
    out = []
    for ch in text:
        if ch in ASCII_SPECIALS:
            out.append(ASCII_SPECIALS[ch])
        elif name and ch == '-':
            out.append('{-}')
        elif ch.isascii():
            out.append(ch)
        elif ch in SPECIAL_LETTERS:
            out.append(SPECIAL_LETTERS[ch])
        else:
            out.append(_accented(ch))
    return ''.join(out)


def _accented(ch):
    decomposed = unicodedata.normalize('NFD', ch)
    base, marks = decomposed[0], decomposed[1:]
    if not base.isascii() or not marks or any(m not in ACCENTS for m in marks):
        return ch
    letter = {'i': r'\i', 'j': r'\j'}.get(base, base)
    for mark in marks:
        letter = '\\' + ACCENTS[mark] + '{' + letter + '}'
    return '{' + letter + '}'


def needs_braces(word, position):
    """Whether dblp.org braces `word` of a title or venue: a word of
    uppercase letters, digits, and the characters in BRACED_PUNCTUATION, with
    at least one letter, unless it is a single letter that starts the value.
    A word with a comma, a period, or a question mark is not braced."""
    if not any(ch.isupper() for ch in word):
        return False
    if not all(ch.isupper() or ch.isdigit() or ch in BRACED_PUNCTUATION for ch in word):
        return False
    return not (position == 0 and len(word) == 1)


def protected(text):
    """A title, venue, publisher, or series in LaTeX, with braces around the
    words that dblp.org protects from changes of case."""
    words = text.split(' ')
    return ' '.join('{' + latex(w) + '}' if needs_braces(w, i) else latex(w)
                    for i, w in enumerate(words))


def wrap(value):
    """`value` broken at the first space at or after column WRAP_AT of each
    line, with the further lines indented to column INDENT."""
    lines, line = [], ''
    for word in value.split(' '):
        if not line:
            line = word
        elif len(line) >= WRAP_AT:
            lines.append(line)
            line = word
        else:
            line += ' ' + word
    lines.append(line)
    return ('\n' + ' ' * INDENT).join(lines)


def name(value):
    """A name of an author or editor in LaTeX, without the number that DBLP
    gives to people of the same name. The apostrophes of a word that starts
    with one, such as a nickname in quotes, are braced."""
    value = HOMONYM_RE.sub('', value)
    return ' '.join(latex(w, name=True).replace("'", "{'}") if w.startswith("'")
                    else latex(w, name=True) for w in value.split(' '))


def names(values):
    return (' and\n' + ' ' * INDENT).join(name(v) for v in values)


# ---------- the entry ----------

def _is_date(part):
    return bool(MONTH_RE.search(part) or re.fullmatch(r'\(?(?:19|20)\d\d\)?', part.strip())
                or re.search(r'\d\.', part))


def short_booktitle(title):
    """`title` of proceedings cut after the comma-separated part that names
    the venue and its year, which leaves out the location and the dates that
    follow it. None when no such part comes before the dates."""
    parts = title.split(', ')
    for i, part in enumerate(parts):
        if _is_date(part):
            return None
        if VENUE_YEAR_RE.search(part):
            return ', '.join(parts[:i + 1])
    return None


def lean_booktitle(title):
    """`title` of proceedings as --lean writes it: shortened by
    short_booktitle, without a leading "Proceedings of the", and without the
    further events of a joint conference. A part between the first one and
    the venue counts as a further event when it starts with an ordinal and
    names an event, and the rule applies only when every such part does and
    the venue is an acronym and a year."""
    title = short_booktitle(title) or title
    parts = title.split(', ')
    if (len(parts) > 2 and EVENT_RE.search(parts[0])
            and re.fullmatch(r"\S+ (?:(?:19|20)\d\d|'\d\d)", parts[-1])
            and all(ORDINAL_RE.match(p) and EVENT_RE.search(p) for p in parts[1:-1])):
        title = f"{parts[0]}, {parts[-1]}"
    return re.sub(r'^Proceedings(?: of(?: the)?)? ', '', title)


def fields_of(record, lean=False):
    """The BibTeX fields of `record` as (name, value) pairs in dblp.org order,
    or the shorter fields of --lean."""
    kind = record['type']
    container = record.get('container')
    source = {}
    if kind in ('inproceedings', 'incollection') and container:
        source = {f: container for f in FROM_CONTAINER}
    take = lambda f: source.get(f, record)  # noqa: E731
    fields = {}
    authors = every(record, 'author')
    if authors:
        fields['author'] = names(authors)
    editors = every(take('editor'), 'editor')
    if editors:
        fields['editor'] = names(editors)
    title = (first(record, 'title') or '').removesuffix('.')
    fields['title'] = wrap(protected(title))
    if kind in ('inproceedings', 'incollection'):
        booktitle = first(container, 'title') if container else first(record, 'booktitle')
        if booktitle:
            booktitle = booktitle.removesuffix('.')
            if lean:
                booktitle = lean_booktitle(booktitle)
            fields['booktitle'] = wrap(protected(booktitle))
    for name in ('journal', 'series', 'publisher', 'school', 'volume', 'number'):
        value = first(take(name), name)
        if value:
            fields[name] = wrap(protected(value))
    year = first(record, 'year')
    if year:
        fields['year'] = year
    pages = first(record, 'pages')
    if pages:
        fields['pages'] = pages.replace('-', '--')
    ees = every(record, 'ee')
    if ees:
        fields['url'] = ees[0].replace('_', r'\_')
    doi = next((m.group(1) for m in map(DOI_RE.search, ees) if m), None)
    if doi:
        fields['doi'] = doi.upper().replace('_', r'\_')
    volume = first(record, 'volume') or ''
    if first(record, 'journal') == 'CoRR' and volume.startswith('abs/'):
        fields['eprinttype'] = 'arXiv'
        fields['eprint'] = volume[4:]
    if kind in CONTAINER_TYPES:
        isbn = first(record, 'isbn')
        if isbn:
            fields['isbn'] = isbn
    fields['biburl'] = f"https://dblp.org/rec/{record['key']}.bib"
    fields['bibsource'] = BIBSOURCE
    if lean:
        for name in LEAN_DROP + (('url', 'eprinttype', 'eprint') if doi else ()):
            fields.pop(name, None)
    return [(name, fields[name]) for name in FIELD_ORDER if name in fields]


def bibtex(record, drop=(), lean=False):
    """The BibTeX entry of `record` in the layout of dblp.org, with the
    shorter fields of --lean if `lean` is true."""
    lines = []
    for name, value in fields_of(record, lean):
        if name in drop:
            continue
        lines.append(f"  {name:<13}= {{{value}}}")
    return f"@{ENTRY_TYPES[record['type']]}{{DBLP:{record['key']},\n" + ',\n'.join(lines) + '\n}\n'


# ---------- command line ----------

def unusable(key, record):
    """Why `record` of `key` cannot be written, or None if it can."""
    if record is None:
        return f"key {key}"
    if record['type'] not in ENTRY_TYPES:
        return f"key {key} (a {record['type']} record, which dblp.org does not export)"
    return None


def render(key, record, drop=(), lean=False):
    """The entry of `record`, after the notes about it on stderr: a title
    with markup, a lean title of proceedings that could not be shortened, and
    characters written as UTF-8."""
    if record['markup']:
        print(f"{key}: the title contains markup such as <sub> or <i>, which is written "
              f"as plain text and may differ from the export of dblp.org", file=sys.stderr)
    entry = bibtex(record, drop=drop, lean=lean)
    container = record.get('container')
    if (lean and record['type'] in ('inproceedings', 'incollection') and container
            and first(container, 'title')
            and short_booktitle(first(container, 'title').removesuffix('.')) is None):
        print(f"{key}: the title of the proceedings has no part such as \"VISSOFT 2026\" "
              f"before its location and dates, so it is written in full", file=sys.stderr)
    other = sorted({ch for ch in entry if not ch.isascii()})
    if other:
        print(f"{key}: {' '.join(other)} written as UTF-8, because this script has no "
              f"LaTeX form for them; the export of dblp.org may differ", file=sys.stderr)
    return entry


def update(path, dump, drop=(), lean=False):
    """Rewrite the entries with a DBLP key in the BibTeX file `path` in place,
    except the entries with the field manualupdate, and report the result on
    stderr. Returns 1 if a record is not in the dump, else 0."""
    from bib_parse import SKIP_TYPES, entry_spans, parse_entry
    text = path.read_text(encoding='utf-8')
    targets, manual = [], []
    for start, end, etype, body in entry_spans(text):
        if etype in SKIP_TYPES:
            continue
        key, fields = parse_entry(body)
        if not key.startswith('DBLP:'):
            continue
        if MANUAL_FIELD in fields:
            manual.append(key)
        else:
            targets.append((start, end, key.removeprefix('DBLP:')))
    records = read_records(dump, [key for _, _, key in targets]) if targets else {}
    parts, pos, written, changed, missing = [], 0, 0, 0, []
    for start, end, key in targets:
        problem = unusable(key, records.get(key))
        if problem:
            missing.append(problem)
            continue
        entry = render(key, records[key], drop, lean).removesuffix('\n')
        written += 1
        changed += entry != text[start:end]
        parts += [text[pos:start], entry]
        pos = end
    new = ''.join(parts) + text[pos:]
    if new != text:
        path.write_text(new, encoding='utf-8')
    print(f"{path}: {written} entries written from DBLP, {changed} of them changed", file=sys.stderr)
    if manual:
        print(f"kept, because the field {MANUAL_FIELD} marks them as changed by hand: "
              f"{', '.join(manual)}", file=sys.stderr)
    for item in missing:
        print(f"not in the DBLP dump: {item}; the entry stays as it is", file=sys.stderr)
    return 1 if missing else 0

def keys_for_title(dblp, title):
    """The DBLP keys of the records that match `title`, best first. LaTeX in
    the title, such as {J}ava, is read as in a BibTeX entry."""
    from bib_parse import clean_value
    return [r['key'] for r in dblp.by_title(clean_value(title))]


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[1],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('keys', nargs='*', metavar='KEY', help='DBLP keys, e.g., conf/icse/Nam24')
    p.add_argument('--db', help='the database for --title (default: $AI_SLOP_DBLP, else ~/dblp/dblp.db)')
    p.add_argument('--dump', help='the DBLP dump (default: dblp.xml.gz beside the database)')
    p.add_argument('--title', action='append', default=[], help='find the records with this title')
    p.add_argument('--lean', action='store_true',
                   help='leave out editors, publisher, ISBN, a URL or arXiv number beside a DOI, '
                        'and the location, dates, "Proceedings of the", and joint events in the '
                        'title of the proceedings')
    p.add_argument('--drop', action='append', default=[], metavar='FIELD',
                   help='leave out this field; repeat for more fields')
    p.add_argument('--update', metavar='BIB',
                   help=f'rewrite the entries with a DBLP key in this BibTeX file, except the '
                        f'entries with the field {MANUAL_FIELD}')
    a = p.parse_args(argv)
    if a.update and (a.keys or a.title):
        p.error('--update takes no DBLP key or --title')
    if not a.update and not a.keys and not a.title:
        p.error('name at least one DBLP key, --title, or --update')
    db = db_path(a.db)
    dump = Path(a.dump).expanduser() if a.dump else db.parent / 'dblp.xml.gz'
    if not dump.is_file():
        print(f"no DBLP dump at {dump}. Download it with: python3 "
              f"{Path(__file__).resolve().parent / 'setup_dblp.py'} --out {db}", file=sys.stderr)
        return 1
    if a.update:
        bib = Path(a.update).expanduser()
        if not bib.is_file():
            print(f"no BibTeX file at {bib}", file=sys.stderr)
            return 1
        return update(bib, dump, set(a.drop), a.lean)
    keys, missing = list(a.keys), []
    if a.title:
        from verify_references import LocalDblp
        dblp = LocalDblp(db)
        if dblp.error:
            print(f"--title needs the local DBLP database: {dblp.error}", file=sys.stderr)
            return 1
        for title in a.title:
            found = keys_for_title(dblp, title)
            if not found:
                missing.append(f"title {title!r}")
            elif len(found) > 1:
                print(f"{len(found)} records match {title!r}: {', '.join(found)}", file=sys.stderr)
            keys += [k for k in found if k not in keys]
    records = read_records(dump, keys)
    entries = []
    for key in keys:
        problem = unusable(key, records.get(key))
        if problem:
            missing.append(problem)
            continue
        entries.append(render(key, records[key], set(a.drop), a.lean))
    print('\n'.join(entries), end='')
    for item in missing:
        print(f"not in the DBLP dump: {item}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
