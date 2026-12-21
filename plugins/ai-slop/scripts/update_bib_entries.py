#!/usr/bin/env python3
"""update_bib_entries.py [--db DB] [--dump DUMP] [--lean] [--drop FIELD ...] BIB

Rewrite the entries of a BibTeX file in place with the entries that
export_dblp_records.py writes for their DBLP records. Each entry with the
key DBLP:<key> gets the entry of its record, with --lean and --drop applied,
and the rest of the file stays as it is. An entry with the field
`manualupdate` was changed by hand, for example to correct a title that DBLP
has in lowercase, and the script leaves it as it is. The value of the field
should state the change and the form in DBLP, as in `manualupdate = {Title
of the paper. DBLP has "stack overflow posts".}`. BibTeX and biblatex do not
print the field.

The entries, the locations of the database and the dump, --lean, and --drop
are those of export_dblp_records.py. The script reads the dump once, which
takes one to two minutes.

Exit codes: 0 when every entry with a DBLP key was written or kept, 1 when a
record is not in the dump or the dump or the BibTeX file cannot be read, 2
on invalid arguments.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_dblp_database import db_path  # noqa: E402
from export_dblp_records import find_dump, read_records, render, unusable  # noqa: E402

# The field that marks an entry as changed by hand, which the script keeps.
MANUAL_FIELD = 'manualupdate'


def update_entries(path, dump, drop=(), lean=False):
    """Rewrite the entries with a DBLP key in the BibTeX file `path` in place,
    except the entries with the field manualupdate, and report the result on
    stderr. Returns 1 if a record is not in the dump, else 0."""
    from parse_bib_entries import SKIP_TYPES, entry_spans, parse_entry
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

def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[1],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('bib', metavar='BIB', help='the BibTeX file to rewrite in place')
    p.add_argument('--db', help='the database (default: $AI_SLOP_DBLP, else ~/dblp/dblp.db)')
    p.add_argument('--dump', help='the DBLP dump (default: dblp.xml.gz beside the database)')
    p.add_argument('--lean', action='store_true', help='write the shorter entries of export_dblp_records.py')
    p.add_argument('--drop', action='append', default=[], metavar='FIELD',
                   help='leave out this field; repeat for more fields')
    a = p.parse_args(argv)
    dump = find_dump(db_path(a.db), a.dump)
    if dump is None:
        return 1
    bib = Path(a.bib).expanduser()
    if not bib.is_file():
        print(f"no BibTeX file at {bib}", file=sys.stderr)
        return 1
    return update_entries(bib, dump, set(a.drop), a.lean)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
