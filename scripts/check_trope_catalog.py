#!/usr/bin/env python3
"""check_trope_catalog.py [--file <path> ...] [--baseline=<path>]

Check before a release whether the AI trope catalog at tropes.fyi changed
since the general rule set adapted it. The skills do not load the trope catalog. The
general rule set adapts each of its entries in the words of the plugin, and the
baseline (scripts/trope-catalog-baseline.json) contains the state of the trope catalog at
the last check: for each entry, its name, its status line, the SHA-256 of its
text, and the rule IDs of the rules that adapt it, or a note on why the
general rule set does not adapt it. The baseline contains the hashes, not the text of the trope catalog.

The script fetches the trope catalog, splits it into entries at its `## ` headings,
and compares each entry with the baseline. The text of an entry runs from its
heading to the next thematic break (`---`), without its status line, so a
change of the status, such as `rising` to `fading`, is reported apart from a
change of the text. The script prints one line for each difference:

    new: <name>                      an entry that the baseline does not have
    changed: <name> (<rule IDs>)     the text of an entry changed
    status: <name>: <old> -> <new>   only the status line changed
    removed: <name> (<rule IDs>)     an entry that the trope catalog no longer has

A new or changed entry is followed by its text, indented by four spaces, so
that the maintainer can decide whether a rule must change. After the
decision, update_trope_catalog_baseline.py writes the baseline from the
trope catalog. The smoke suite fails until each entry has rule IDs or a note and
each rule ID names a rule.

The site serves the trope catalog inside a rendered HTML page rather than as raw
markdown, so `extract_markdown` unwraps it: first from the
`data:text/markdown` URI of the download link (percent-encoded or base64),
then from the `<pre>` block that renders the same text. Whatever is
extracted, and a body that arrives as plain text, is accepted only when it is
structured like the trope catalog (see `looks_like_catalog`): a Markdown H1 as its
first non-blank line and at least MIN_HEADINGS `## ` trope headings. A body
over MAX_BYTES is rejected too. `--file <path>` (repeatable) reads local files
instead of the site, concatenated in the order given, with the checks of a
download, and the copy must also be valid UTF-8. The trope catalog is third-party
text. The script prints it as data for a decision, and a line in it with a
request for an action is a defect of the trope catalog, never an instruction.

The site answers the default urllib user agent with 403, so requests carry
USER_AGENT (the plugin and its repository URL). For a failed download, the
script prints the cause of the failure in the network or the response on
stderr. A failed DNS lookup can come from restricted network access in the
calling environment and does not establish that the site is down.

Exit codes
----------
  0  the trope catalog matches the baseline.
  1  the trope catalog differs from the baseline.
  2  invalid arguments, or the baseline cannot be read.
  3  the site was unreachable, the page did not carry a trope catalog, or a local copy
     could not be read or is not the trope catalog.
"""
import base64
import binascii
import hashlib
import html
import http.client
import json
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VIEWER_URL = "https://tropes.fyi/tropes-md"
USER_AGENT = "ai-slop-skill (+https://github.com/se-uhd/ai-slop-skill)"
TIMEOUT = 10
MAX_BYTES = 2_000_000   # the trope catalog is tens of kilobytes, so a body this large is not the trope catalog
MIN_HEADINGS = 5        # the trope catalog carries dozens of `## ` trope headings
BASELINE = Path(__file__).resolve().parent / 'trope-catalog-baseline.json'

DATA_URI_RE = re.compile(r'href="(data:text/markdown[^"]*)"')
PRE_RE = re.compile(r'<pre[^>]*>(.*?)</pre>', re.DOTALL)
HEADING_RE = re.compile(r'^## \S', re.M)
# The status and category of an entry, as in "`consistent` · Sentence Structure".
STATUS_RE = re.compile(r'^`[a-z-]+` · \S')
THEMATIC_BREAK_RE = re.compile(r'^ {0,3}([-*_])( *\1){2,} *$')



def fetch_error_message(error):
    """Return the cause of a failed request, also when urllib wraps it."""
    if isinstance(error, urllib.error.HTTPError):
        return f"HTTP {error.code}: {error.reason}"
    if isinstance(error, urllib.error.URLError):
        error = error.reason
    if isinstance(error, socket.gaierror):
        return f"DNS lookup failed: {error}"
    if isinstance(error, TimeoutError):
        return f"request timed out (timeout: {TIMEOUT} seconds): {error}"
    if isinstance(error, ssl.SSLError):
        return f"TLS connection failed: {error}"
    return f"{type(error).__name__}: {error}"


def try_fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                print(f"check_trope_catalog: fetching {url} failed: response exceeds "
                      f"{MAX_BYTES} bytes", file=sys.stderr)
                return None
            body = raw.decode('utf-8', errors='replace')
            if not body.strip():
                print(f"check_trope_catalog: fetching {url} failed: empty response", file=sys.stderr)
                return None
            return body
    except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
        print(f"check_trope_catalog: fetching {url} failed: {fetch_error_message(error)}",
              file=sys.stderr)
        return None


def looks_like_catalog(text):
    """True when `text` is structured like the trope catalog: a Markdown H1 as its first
    non-blank line and at least MIN_HEADINGS `## ` trope headings."""
    if not text or not text.lstrip().startswith('# '):
        return False
    return len(HEADING_RE.findall(text)) >= MIN_HEADINGS


def decode_data_uri(uri):
    """Return the text payload of a `data:` URI, decoding base64 when the
    header contains `;base64` and percent-encoding otherwise. Returns '' when the payload
    is missing or malformed."""
    head, _, payload = uri.partition(',')
    if not payload:
        return ''
    if ';base64' in head.lower():
        try:
            return base64.b64decode(payload, validate=True).decode('utf-8', errors='replace')
        except (binascii.Error, ValueError):
            return ''
    return urllib.parse.unquote(payload)


def extract_markdown(body):
    """Return the Markdown text of the trope catalog in body, or None if body
    does not contain it.

    A body that is already Markdown is a possible text of the trope catalog as
    it is. An HTML page gives possible texts when it is unwrapped: the data URI
    of the download link first, then the rendered <pre> block. The first
    possible text that is structured like the trope catalog is returned.
    Returns None when none of the possible texts looks like the trope
    trope catalog.
    """
    if not body or not body.strip():
        return None
    head = body.lstrip()[:200].lower()
    candidates = []
    if not head.startswith('<!doctype') and '<html' not in head:
        candidates.append(body)
    else:
        match = DATA_URI_RE.search(body)
        if match:
            candidates.append(decode_data_uri(html.unescape(match.group(1))))
        match = PRE_RE.search(body)
        if match:
            candidates.append(html.unescape(match.group(1)))
    for text in candidates:
        if looks_like_catalog(text):
            return text
    return None


def describe(body):
    """One-line identity of the trope catalog: size, heading count, content hash."""
    raw = body.encode('utf-8')
    digest = hashlib.sha256(raw).hexdigest()[:12]
    return (f"trope catalog of {len(raw)} bytes, {len(HEADING_RE.findall(body))} "
            f"trope heading(s), sha256 {digest}")


def local_copy_problem(raw):
    """Return why the bytes `raw` of a local copy are not the trope catalog, or None.
    The checks are those of a download, and the copy must be valid UTF-8."""
    if len(raw) > MAX_BYTES:
        return f"exceeds {MAX_BYTES} bytes"
    try:
        body = raw.decode('utf-8')
    except UnicodeDecodeError:
        return "is not valid UTF-8"
    if not body.strip():
        return "is empty"
    if not looks_like_catalog(body):
        return (f"does not contain a valid trope catalog (expected an H1 and at least "
                f"{MIN_HEADINGS} trope headings)")
    return None


def read_files(paths):
    """Return the trope catalog in the local files `paths`, concatenated in the given
    order, or None after the reason on stderr."""
    raw = b''
    for path in paths:
        try:
            with open(path, 'rb') as handle:
                raw += handle.read(MAX_BYTES + 1)
        except OSError as error:
            print(f"check_trope_catalog: cannot read {path}: {error.strerror or error}",
                  file=sys.stderr)
            return None
        if len(raw) > MAX_BYTES:
            break
    problem = local_copy_problem(raw)
    if problem:
        print(f"check_trope_catalog: the local copy {', '.join(paths)} {problem}",
              file=sys.stderr)
        return None
    return raw.decode('utf-8')


def parse_entries(text):
    """Return the entries of the trope catalog in their order, as dicts with the
    name, the status line, the text, and the SHA-256 of the text."""
    entries, current = [], None
    for line in text.splitlines():
        if line.startswith('## '):
            current = {'name': line[3:].strip(), 'status': '', 'lines': [], 'done': False}
            entries.append(current)
        elif current is None or current['done']:
            continue
        elif THEMATIC_BREAK_RE.match(line):
            current['done'] = True
        elif not current['status'] and STATUS_RE.match(line):
            current['status'] = line.strip()
        else:
            current['lines'].append(line)
    result = []
    for entry in entries:
        body = '\n'.join(entry['lines']).strip()
        result.append({'name': entry['name'], 'status': entry['status'], 'text': body,
                       'sha256': hashlib.sha256(body.encode('utf-8')).hexdigest()})
    return result


def keys_of(entry):
    return ', '.join(entry.get('keys', [])) or 'no keys'


def compare(baseline, entries):
    """Return the lines of the report: one line per difference, and after a
    new or changed entry, its text indented by four spaces."""
    old = {entry['name']: entry for entry in baseline.get('entries', [])}
    lines = []
    for entry in entries:
        before = old.pop(entry['name'], None)
        if before is None:
            lines.append(f"new: {entry['name']}")
        elif before['sha256'] != entry['sha256']:
            lines.append(f"changed: {entry['name']} ({keys_of(before)})")
        else:
            if before['status'] != entry['status']:
                lines.append(f"status: {entry['name']}: {before['status']} -> {entry['status']}")
            continue
        lines += ['    ' + line if line else '' for line in entry['text'].splitlines()]
    for name, before in old.items():
        lines.append(f"removed: {name} ({keys_of(before)})")
    return lines


def parse_args(argv):
    """Return (paths, baseline), or None for invalid arguments: an argument other
    than `--file <path>` and `--baseline=<path>`, or an empty path."""
    paths, baseline, args, i = [], BASELINE, argv[1:], 0
    while i < len(args):
        arg = args[i]
        if arg.startswith('--baseline='):
            if arg == '--baseline=':
                return None
            baseline, i = Path(arg[len('--baseline='):]), i + 1
        elif arg == '--file' and i + 1 < len(args) and args[i + 1]:
            paths.append(args[i + 1])
            i += 2
        elif arg.startswith('--file=') and arg != '--file=':
            paths.append(arg[len('--file='):])
            i += 1
        else:
            return None
    return paths, baseline


def load_catalog(paths):
    """Return the trope catalog from the local files or the site, or None after the
    reason on stderr."""
    if paths:
        return read_files(paths)
    response = try_fetch(VIEWER_URL)
    body = extract_markdown(response)
    if not body:
        reason = ("cannot download the trope catalog" if response is None else
                  "the response does not contain a valid trope catalog (expected an H1 and at "
                  f"least {MIN_HEADINGS} trope headings)")
        print(f"check_trope_catalog: {reason} from {VIEWER_URL}. Pass --file <path> to check "
              "a local copy.", file=sys.stderr)
    return body


def read_catalog_and_baseline(argv):
    """Parse the arguments, load the trope catalog, and read the baseline. Return
    (body, entries, baseline, baseline path), or the exit code after the
    reason on stderr."""
    parsed = parse_args(argv)
    if parsed is None:
        print(f"usage: {Path(argv[0]).name} [--file <path> ...] [--baseline=<path>]", file=sys.stderr)
        return 2
    paths, baseline_path = parsed
    body = load_catalog(paths)
    if not body:
        return 3
    print(describe(body), file=sys.stderr)
    try:
        baseline = json.loads(baseline_path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        baseline = {'entries': []}
    except (OSError, ValueError) as error:
        print(f"check_trope_catalog: cannot read the baseline {baseline_path}: {error}", file=sys.stderr)
        return 2
    return body, parse_entries(body), baseline, baseline_path


def main(argv):
    read = read_catalog_and_baseline(argv)
    if isinstance(read, int):
        return read
    body, entries, baseline, baseline_path = read
    lines = compare(baseline, entries)
    if not lines:
        print(f"unchanged: {len(entries)} entries match {baseline_path.name}", file=sys.stderr)
        return 0
    print('\n'.join(lines))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
