#!/usr/bin/env python3
"""mark_quotes_unverified.py <quotes.json> [--sources-dir DIR]

Check each grounding quote of a quotes JSON against its source as
check_quotes.py does, print the same lines, and rewrite each `not-in-source`
key in place as {"todo": "unverified", "source": "<the same source>"}, so
insert_grounding.py writes a TODO stub for it instead of the quote. The other
keys stay as they are. `/ai-slop:ground-citations` runs the script before it
writes the grounding comments.

A one-line summary with the count of the rewritten keys is printed to
stderr. Exits 0 after a run, whatever the verdicts, and 2 when the quotes JSON
cannot be read or is not an object. The script never adds or edits a quote.
It only removes a quote that it could not find in the source.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_quotes import check_quotes, parse_args, read_quotes, summary  # noqa: E402


def main(argv):
    args = parse_args(argv, "Replace each grounding quote that is not in its source with a TODO.")
    quotes = read_quotes(args.quotes)
    if quotes is None:
        return 2
    verdicts, counts = check_quotes(quotes, args.sources_dir)
    unverified = [key for key, verdict in verdicts if verdict == 'not-in-source']
    for key in unverified:
        quotes[key] = {'todo': 'unverified', 'source': quotes[key].get('source')}
    if unverified:
        Path(args.quotes).write_text(json.dumps(quotes, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{summary(counts)}; {len(unverified)} downgraded to TODO verify -- unverified", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
