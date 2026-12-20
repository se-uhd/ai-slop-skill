#!/usr/bin/env python3
"""update_trope_catalog_baseline.py [--file <path> ...] [--baseline=<path>]

Write the baseline of the AI trope catalog at tropes.fyi
(scripts/trope-catalog-baseline.json) from the catalog, after the maintainer
has decided on each difference that check_trope_catalog.py reports. The
script reads the catalog and the options as check_trope_catalog.py does,
keeps the keys and notes of the entries that remain, and gives a new entry an
empty list of keys, which the maintainer then fills with the keys of the rules
that adapt it or with a note.

Exit codes
----------
  0  the script wrote the baseline.
  2  usage error, or the baseline cannot be read or written.
  3  the site was unreachable, the page did not carry a catalog, or a local copy
     could not be read or is not the catalog.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_trope_catalog import VIEWER_URL, read_catalog_and_baseline  # noqa: E402


def updated(baseline, entries, body):
    """The baseline for the catalog `body`: the keys and notes of the entries
    that remain, and an empty list of keys for a new entry."""
    old = {entry['name']: entry for entry in baseline.get('entries', [])}
    rows = []
    for entry in entries:
        before = old.get(entry['name'], {})
        row = {'name': entry['name'], 'status': entry['status'],
               'sha256': entry['sha256'], 'keys': before.get('keys', [])}
        if before.get('note'):
            row['note'] = before['note']
        rows.append(row)
    # The catalog has one home, and a local copy is the file of its download
    # link, so the source is the URL either way.
    return {'source': VIEWER_URL,
            'sha256': hashlib.sha256(body.encode('utf-8')).hexdigest(),
            'entries': rows}


def main(argv):
    read = read_catalog_and_baseline(argv)
    if isinstance(read, int):
        return read
    body, entries, baseline, baseline_path = read
    text = json.dumps(updated(baseline, entries, body), indent=2, ensure_ascii=False)
    try:
        baseline_path.write_text(text + '\n', encoding='utf-8')
    except OSError as error:
        print(f"error: cannot write the baseline {baseline_path}: {error}", file=sys.stderr)
        return 2
    print(f"wrote {baseline_path}: {len(entries)} entries", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
