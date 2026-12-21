#!/usr/bin/env python3
r"""insert_grounding.py <extract.json> <quotes.json> [--dry-run]

Write grounding comments back into a LaTeX source at the citation sites that
extract_cites.py collected. This script takes the extract JSON (citation sites)
and a quotes JSON (one result per cited key, produced by a grounding workflow)
and inserts, after the line of each groundable citation, a comment of the form

    % GROUNDING: <key> -- "<verbatim supporting quote>"

when a quote was retrieved, or

    % GROUNDING: <key> -- TODO verify -- <reason>

when it was not. The workflow gives reasons such as paywalled, not-found, or
source-does-not-support, and check_quotes.py writes unverified when a returned
quote could not be found in its source. The TODO form is the anti-fabrication
guarantee. A quote appears ONLY when the workflow actually retrieved the source
text. Otherwise the comment records why the source could not be retrieved, for
a human to resolve. This script never invents a quote. It writes exactly what the quotes JSON carries.

The quotes JSON holds one entry per cited key, each with EITHER a quote OR a todo:

    {
      "smith2020": {"quote": "the exact sentence retrieved from the source"},
      "jones2019": {"todo": "paywalled"}
    }

A key absent from the quotes JSON is left unchanged, so a run can ground a
subset and later runs can fill the rest (resumable over the still-TODO keys).

Behavior:
  - Only `groundable` sites (the citation macros find_ungrounded_citations.py
    lists) are annotated, and style-only \citeauthor / \citeyear sites are
    skipped.
  - Idempotent: a (line, key) that already has a quote-backed `% GROUNDING:`
    comment naming that key is left alone, so re-running is safe.
  - A quote-less `TODO verify` stub naming the key, left by `/ai-slop:apply-review-report`
    (`% GROUNDING: TODO verify <key>`) or by an earlier run of this script,
    does NOT count as grounded. The run replaces the stub line in place with
    the new comment. Replacing a stub with identical content is a no-op. A
    stub on the same line as the citation is never edited, because an edit in the
    middle of a line could damage the LaTeX before the `%`. The new comment is
    inserted below, and the author removes the inline stub.
  - Each comment matches the indentation of the line the call starts on and is
    inserted on its own line directly after the line the call ends on
    (`end_line` in the extract, the same line as `line` unless the key list
    spans lines). The trailing newline of a `%` comment is consumed by LaTeX, so the
    surrounding markup still renders unchanged.
  - The lines of each citation are re-checked against the file before editing.
    If the source changed since extraction (the lines no longer hold a call
    with that key), the site is skipped with a warning and not edited.
  - --dry-run prints what would change without writing.

A one-line summary is printed to stderr. When the run has TODOs, a second line
breaks them down by reason, and a note follows for source-does-not-support,
because that reason flags a likely miscitation, not merely an ungrounded claim.
Exits 0 on success, and 2 if an input JSON cannot be read, cannot be parsed,
or is not a JSON object.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_citations import (  # noqa: E402
    CITE_PATTERN, is_grounding_comment, is_quote_grounding, iter_comment_block,
    parse_keys, split_code_and_comment,
)

# Characters that may appear inside a BibTeX key, used to bound the key when
# testing whether a comment already grounds it (so "smith2020" does not match
# inside "smith2020a").
KEYCHARS = r'A-Za-z0-9_:.\-+/'


def load_json(path, label):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except OSError as e:
        print(f"insert_grounding: cannot read {label} {path!r}: {e.strerror or e}", file=sys.stderr)
        raise SystemExit(2)
    except ValueError as e:
        print(f"insert_grounding: {label} {path!r} is not valid JSON: {e}", file=sys.stderr)
        raise SystemExit(2)


def comment_for(key, result):
    """Build the GROUNDING comment body (without indentation) for one key.
    Returns (text, kind) where kind is 'quote' or a TODO reason. A non-string or
    whitespace-only quote is treated as no quote and routed to a TODO, so an
    empty or malformed quote never becomes a `% GROUNDING: <key> -- ""`
    comment that falsely asserts a retrieved quote."""
    raw = result.get('quote')
    quote = ' '.join(raw.split()) if isinstance(raw, str) else ''  # one line, collapsed
    if quote:
        return f'% GROUNDING: {key} -- "{quote}"', 'quote'
    todo = result.get('todo')
    reason = ' '.join(todo.split()) if isinstance(todo, str) and todo.strip() else 'not-found'
    return f'% GROUNDING: {key} -- TODO verify -- {reason}', reason


def grounds_key(text, key):
    """True if `text` is a GROUNDING comment with `key` as its key field.
    Recognizes both `% GROUNDING: <key> -- "<quote>"` (the form this script
    writes) and `% GROUNDING <key>: "<quote>"` (the per-key form authors use when
    one sentence has several cited keys, each grounded on its own line). Only the
    header (before the quote, the ` -- ` TODO separator, and a trailing
    key/quote-delimiter colon) is examined, so a key appearing inside a quote
    body does not count as already grounding that key, which preserves resumability
    over still-ungrounded keys."""
    if not is_grounding_comment(text):
        return False
    header = text.split(' -- ', 1)[0].split('"', 1)[0].rstrip().rstrip(':')
    return re.search(rf'(?<![{KEYCHARS}]){re.escape(key)}(?![{KEYCHARS}])', header) is not None


def already_grounded(lines, idx, key):
    """True if the citation on line `idx` already has a quote-backed GROUNDING
    comment for `key`, either inline or in the attached comment block. A
    quote-less `TODO verify` stub for the key does NOT count. Stubs are
    placeholders that this script upgrades in place (see find_todo_stub), so
    treating them as grounded would keep their quotes from ever being filled."""
    _, same_comment = split_code_and_comment(lines[idx])
    return any(grounds_key(text, key) and is_quote_grounding(text)
               for _, text in iter_comment_block(lines, idx, same_comment))


def find_todo_stub(lines, idx, key):
    """Return the index of the first quote-less GROUNDING comment line for
    `key` attached to the citation on line `idx`, or None. The citation
    line itself is excluded, since an inline stub is never edited and the replacement
    logic only rewrites whole comment lines."""
    _, same_comment = split_code_and_comment(lines[idx])
    for j, text in iter_comment_block(lines, idx, same_comment):
        if j == idx:
            continue
        if grounds_key(text, key) and not is_quote_grounding(text):
            return j
    return None


def lines_have_key(window, key):
    """True if a call to a citation macro within the lines of `window` (code
    portions, joined so a call spanning lines is seen whole) lists `key`."""
    code = '\n'.join(split_code_and_comment(line)[0] for line in window)
    for m in CITE_PATTERN.finditer(code):
        if key in parse_keys(m.group(2)):
            return True
    return False


def leading_ws(line):
    return line[:len(line) - len(line.lstrip())]


def plan_file(lines, sites, quotes, stats):
    """Return (inserts, replacements) for one file, updating `stats` in place:
    {line_index: [comment lines]} of new comments to insert after the line a
    citation ends on,
    and {line_index: new line} of TODO-stub lines to rewrite in place.
    Each site is a dict with line/end_line/keys/groundable/file."""
    inserts = {}
    replacements = {}
    for site in sites:
        if not site.get('groundable'):
            continue
        line_no = site.get('line')
        end_no = site.get('end_line', line_no)
        fpath = site.get('file', '?')
        if not isinstance(line_no, int) or not isinstance(end_no, int) or end_no < line_no:
            stats['skipped_moved'] += 1
            continue
        idx, end = line_no - 1, end_no - 1
        if not (0 <= idx <= end < len(lines)):
            stats['skipped_moved'] += 1
            print(f"warning: {fpath}:{line_no} is past end of file; skipped",
                  file=sys.stderr)
            continue
        indent = leading_ws(lines[idx])
        for key in dict.fromkeys(site.get('keys') or []):  # de-dupe, keep order
            result = quotes.get(key)
            if not isinstance(result, dict):
                stats['no_quote'] += 1  # absent key or malformed (non-object) value
                continue
            if not lines_have_key(lines[idx:end + 1], key):
                stats['skipped_moved'] += 1
                print(f"warning: {fpath}:{line_no} no longer cites "
                      f"{key!r}; skipped (source changed since extraction)",
                      file=sys.stderr)
                continue
            if already_grounded(lines, end, key):
                stats['skipped_existing'] += 1
                continue
            body, kind = comment_for(key, result)
            stub_idx = find_todo_stub(lines, end, key)
            if stub_idx is not None:
                new_line = leading_ws(lines[stub_idx]) + body
                if lines[stub_idx] == new_line:
                    stats['skipped_existing'] += 1  # stub already has exactly this text
                    continue
                replacements[stub_idx] = new_line
                stats['replaced'] += 1
            else:
                inserts.setdefault(end, []).append(indent + body)
            stats['inserted'] += 1
            if kind == 'quote':
                stats['quotes'] += 1
            else:
                stats['todos'] += 1
                stats['reasons'][kind] = stats['reasons'].get(kind, 0) + 1
    return inserts, replacements


def apply_changes(lines, inserts, replacements):
    """Apply replacements (index-stable) first, then insertions bottom-up so
    earlier insertions do not shift later indices."""
    for j, new_line in replacements.items():
        lines[j] = new_line
    for idx in sorted(inserts, reverse=True):
        for comment in reversed(inserts[idx]):
            lines.insert(idx + 1, comment)


def main(argv):
    p = argparse.ArgumentParser(description="Insert % GROUNDING comments from the quotes of a grounding workflow.")
    p.add_argument('extract', help="JSON from extract_cites.py")
    p.add_argument('quotes', help="JSON mapping each key to {quote: ...} or {todo: <reason>}")
    p.add_argument('--dry-run', action='store_true',
                   help="print what would change without writing")
    args = p.parse_args(argv[1:])

    extract = load_json(args.extract, 'extract JSON')
    quotes = load_json(args.quotes, 'quotes JSON')
    if not isinstance(extract, dict):
        print(f"insert_grounding: extract JSON {args.extract!r} is not a JSON object", file=sys.stderr)
        return 2
    if not isinstance(quotes, dict):
        print(f"insert_grounding: quotes JSON {args.quotes!r} is not a JSON object", file=sys.stderr)
        return 2
    sites = extract.get('sites', [])

    by_file = {}
    for site in sites:
        fpath = site.get('file')
        if fpath is None:
            continue
        by_file.setdefault(fpath, []).append(site)

    stats = {'inserted': 0, 'quotes': 0, 'todos': 0, 'replaced': 0,
             'skipped_existing': 0, 'skipped_moved': 0, 'no_quote': 0,
             'files_changed': 0, 'reasons': {}}

    for fpath, fsites in by_file.items():
        try:
            # newline='' disables universal-newline translation so the original
            # line terminator survives the round-trip (a CRLF .tex is not rewritten
            # to LF, keeping the diff to the inserted comments only).
            with open(fpath, encoding='utf-8', errors='replace', newline='') as fh:
                text = fh.read()
        except OSError as e:
            print(f"warning: cannot read {fpath!r}: {e.strerror or e}; skipped", file=sys.stderr)
            continue
        newline = '\r\n' if '\r\n' in text else ('\r' if '\r' in text else '\n')
        had_final_newline = text.endswith(('\n', '\r'))
        lines = text.split(newline)
        if had_final_newline and lines and lines[-1] == '':
            lines.pop()  # trailing terminator yields an empty final element
        inserts, replacements = plan_file(lines, fsites, quotes, stats)
        if not inserts and not replacements:
            continue
        if args.dry_run:
            for idx in sorted(inserts):
                for comment in inserts[idx]:
                    print(f"{fpath}:{idx + 1}\t+{comment.strip()}")
            for j in sorted(replacements):
                print(f"{fpath}:{j + 1}\t~{replacements[j].strip()}")
            continue
        apply_changes(lines, inserts, replacements)
        out = newline.join(lines) + (newline if had_final_newline else '')
        with open(fpath, 'w', encoding='utf-8', newline='') as fh:
            fh.write(out)
        stats['files_changed'] += 1

    verb = 'would insert' if args.dry_run else 'inserted'
    summary = (
        f"{verb} {stats['inserted']} grounding comment(s) "
        f"({stats['quotes']} quote(s), {stats['todos']} TODO(s)); "
        f"{stats['skipped_existing']} already grounded, "
        f"{stats['skipped_moved']} skipped (moved/missing), "
        f"{stats['no_quote']} key(s) with no result"
    )
    if stats['replaced']:
        summary += f"; {stats['replaced']} TODO stub(s) replaced"
    if not args.dry_run:
        summary += f"; {stats['files_changed']} file(s) changed"
    print(summary, file=sys.stderr)
    if stats['reasons']:
        breakdown = ', '.join(f"{r}: {n}" for r, n in sorted(stats['reasons'].items()))
        print(f"TODO reasons -- {breakdown}", file=sys.stderr)
        if 'source-does-not-support' in stats['reasons']:
            print("note: 'source-does-not-support' TODOs flag likely miscitations; "
                  "review these keys before grounding them.", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
