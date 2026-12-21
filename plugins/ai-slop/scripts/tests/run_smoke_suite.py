#!/usr/bin/env python3
"""Smoke tests for the ai-slop scripts.

Runs each script against fixtures and asserts exit codes + stdout/stderr.
Exits 0 if all tests pass, or 1 if any fails, with the failure count printed at
the end.
"""
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

LATEX_BODY = '\\documentclass{article}\n\\begin{document}\nhi\n\\end{document}\n'
COMMENTED = '% \\documentclass{article}\n% \\begin{document}\n'


def run(script, *args):
    cmd = [PYTHON, str(SCRIPTS / script)] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


def write(p, content):
    Path(p).write_text(content, encoding='utf-8')


# ---------- portable skill commands ----------

def test_skills_serve_the_slash_commands():
    """The plugin does not ship commands/ wrappers. Claude Code serves
    `/ai-slop:<name>` from the skill itself and tells the model where its
    SKILL.md is. A command with the same name would take its place and leave
    the model to search for the file. test_skills_portable_for_pi checks that
    each skill declares the name of its directory."""
    plugin = SCRIPTS.parent
    assert list((plugin / 'skills').glob('*/SKILL.md')), "no skills found"
    assert not (plugin / 'commands').exists(), \
        "commands/ wrappers take the place of the skills in Claude Code"


def test_skill_commands_from_another_project():
    """Installed helper scripts find their plugin without an environment
    variable of an agentic coding tool,
    and document discovery stays in the user's project, even with spaces."""
    with tempfile.TemporaryDirectory() as d:
        bundle = Path(d) / 'installed plugin'
        shutil.copytree(SCRIPTS.parent, bundle)
        project = Path(d) / 'user project'
        project.mkdir()
        write(project / 'main.tex', LATEX_BODY)
        write(bundle / 'main.tex', LATEX_BODY)
        env = os.environ.copy()
        env.pop('CLAUDE_SKILL_DIR', None)
        env.pop('CLAUDE_PLUGIN_ROOT', None)
        helpers = set()
        for skill in sorted((bundle / 'skills').glob('*/SKILL.md')):
            for page in [skill, *sorted(skill.parent.glob('references/*.md'))]:
                content = page.read_text(encoding='utf-8')
                for path in re.findall(r'"(<skill-dir>/../../scripts/[\w.-]+)"', content):
                    resolved = Path(path.replace('<skill-dir>', str(skill.parent)))
                    assert resolved.is_file(), f'{page}: missing helper {resolved}'
                    helpers.add(resolved.name)
        assert 'find_latex_root.py' in helpers and 'write_global_writing_rules.py' in helpers
        review = bundle / 'skills' / 'review-document' / 'SKILL.md'
        command = re.search(r'`(python3 "<skill-dir>/../../scripts/find_latex_root.py")`',
                            review.read_text(encoding='utf-8')).group(1)
        command = command.replace('<skill-dir>', str(review.parent))
        command = shlex.quote(PYTHON) + command[len('python3'):]
        result = subprocess.run(command, shell=True, cwd=project, env=env,
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        found = Path(result.stdout.strip())
        assert (project / found).resolve() == (project / 'main.tex').resolve(), result.stdout
        init = bundle / 'skills' / 'install-global-writing-rules' / 'SKILL.md'
        command = re.search(r'`(python3 "<skill-dir>/../../scripts/write_global_writing_rules.py")',
                            init.read_text(encoding='utf-8')).group(1)
        command = command.replace('<skill-dir>', str(init.parent))
        command = shlex.quote(PYTHON) + command[len('python3'):]
        output = project / 'exported rules.md'
        result = subprocess.run(command + ' ' + shlex.quote(str(output)), shell=True,
                                cwd=project, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        exported = output.read_text(encoding='utf-8')
        assert 'General rules' in exported and str(bundle / 'shared' / 'rules-general.md') in exported
        command += ' ' + shlex.quote(str(output)) + ' --full'
        result = subprocess.run(command, shell=True, cwd=project, env=env,
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        exported = output.read_text(encoding='utf-8')
        assert 'General rules' in exported and 'Full rules and review skills' not in exported


# ---------- find_latex_root.py ----------

def test_find_latex_root_empty():
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 1, f"empty dir: rc={rc} out={out!r}"
        assert out == '', f"empty dir: out={out!r}"


def test_find_latex_root_single():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'paper.tex', LATEX_BODY)
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 0, f"single root: rc={rc} err={err!r}"
        assert out.strip().endswith('paper.tex'), f"single root: out={out!r}"


def test_find_latex_root_prefer_main():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex', LATEX_BODY)
        write(Path(d) / 'other.tex', LATEX_BODY)
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 0, f"prefer main: rc={rc}"
        assert out.strip().endswith('main.tex'), f"prefer main: out={out!r}"


def test_find_latex_root_prefer_paper():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'paper.tex', LATEX_BODY)
        write(Path(d) / 'other.tex', LATEX_BODY)
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 0, f"prefer paper: rc={rc}"
        assert out.strip().endswith('paper.tex'), f"prefer paper: out={out!r}"


def test_find_latex_root_ambiguous():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'a.tex', LATEX_BODY)
        write(Path(d) / 'b.tex', LATEX_BODY)
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 2, f"ambiguous: rc={rc}"
        lines = [line for line in out.strip().split('\n') if line]
        assert len(lines) == 2, f"ambiguous: lines={lines}"


def test_find_latex_root_commented_only():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'paper.tex', COMMENTED)
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 1, f"commented only: rc={rc} out={out!r}"


def test_find_latex_root_subdir():
    with tempfile.TemporaryDirectory() as d:
        sub = Path(d) / 'paper'
        sub.mkdir()
        write(sub / 'main.tex', LATEX_BODY)
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 0, f"subdir: rc={rc} out={out!r}"
        assert out.strip().endswith('main.tex'), f"subdir: out={out!r}"


def test_find_latex_root_root_with_includes():
    """Multi-file paper: the root has \\documentclass, and the fragments pulled
    in with \\input do not."""
    with tempfile.TemporaryDirectory() as d:
        sections = Path(d) / 'sections'
        sections.mkdir()
        write(Path(d) / 'main.tex',
              '\\documentclass{article}\n\\begin{document}\n\\input{sections/intro}\n\\end{document}\n')
        write(sections / 'intro.tex', 'Some intro text.\n')
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 0, f"includes: rc={rc} out={out!r}"
        assert out.strip().endswith('main.tex'), f"includes: out={out!r}"


# ---------- check_trope_catalog.py, update_trope_catalog_baseline.py ----------

# A body structured like the trope catalog: an H1 first, then enough `## ` trope
# headings for check_trope_catalog.looks_like_catalog. Each trope carries an
# apostrophe so the HTML unwrapping is exercised.
CATALOG = '# AI Writing Tropes to Avoid\n\nintro\n\n' + ''.join(
    f"## Trope {i}\n\n`new` · Cat\n\nOne's trope {i}.\n\n---\n\n" for i in range(6))
RENDERED_PAGE = (
    '<!DOCTYPE html><html><body>'
    '<a href="data:text/markdown;charset=utf-8,'
    + __import__('urllib.parse').parse.quote(CATALOG) + '">Download</a>'
    '<pre class="font-mono">' + CATALOG.replace("'", '&#x27;') + '</pre>'
    '</body></html>'
)
TROPES_CHECKER = SCRIPTS.parent.parent.parent / 'scripts' / 'check_trope_catalog.py'


def _import_root_script(name='check_trope_catalog'):
    """Import scripts/check_trope_catalog.py of the repository, which is not
    part of the plugin, or another script of scripts/ by its module name."""
    import importlib
    path = str(TROPES_CHECKER.parent)
    if path not in sys.path:
        sys.path.insert(0, path)
    return importlib.import_module(name)


def _run_check(argv, fetched):
    """Call the main function of the script that argv[0] names, such as
    check_trope_catalog.py, with argv and capture both streams. The network
    answers with the text fetched, or fails when fetched is None, so that the
    test never touches the network."""
    import contextlib
    import io
    import urllib.error
    from unittest.mock import patch
    catalog = _import_root_script()
    script = _import_root_script(Path(argv[0]).stem)

    def urlopen(request, timeout=None):
        if fetched is None:
            raise urllib.error.URLError('offline')
        return FakeResponse(fetched.encode('utf-8'))
    out, err = io.StringIO(), io.StringIO()
    with patch.object(catalog.urllib.request, 'urlopen', urlopen):
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = script.main(argv)
    return rc, out.getvalue(), err.getvalue()


def test_check_trope_catalog_reports_the_changes_of_the_catalog():
    """update_trope_catalog_baseline.py writes a baseline of hashes without
    the text of the trope catalog. A trope catalog that matches it exits 0. A
    new, a changed, and a removed entry and a changed status line are reported
    with exit 1, the text of a new or changed entry follows its line, and the
    update keeps the rule IDs of the entries that remain."""
    import json
    with tempfile.TemporaryDirectory() as d:
        baseline = Path(d) / 'baseline.json'
        rc, out, err = _run_check(['update_trope_catalog_baseline.py', f'--baseline={baseline}'], CATALOG)
        assert rc == 0 and out == '' and 'wrote' in err, f"update: rc={rc} err={err!r}"
        data = json.loads(baseline.read_text(encoding='utf-8'))
        assert [e['name'] for e in data['entries']] == [f'Trope {i}' for i in range(6)], data
        assert "One's trope" not in baseline.read_text(encoding='utf-8'), "the baseline contains text of the trope catalog"
        assert all(e['status'] == '`new` · Cat' and e['keys'] == [] for e in data['entries']), data
        data['entries'][1]['keys'] = ['G.one-term']
        data['entries'][3]['keys'] = ['G.refer-back']
        data['entries'][4]['note'] = 'not adapted'
        baseline.write_text(json.dumps(data), encoding='utf-8')
        rc, out, err = _run_check(['check_trope_catalog.py', f'--baseline={baseline}'], CATALOG)
        assert rc == 0 and out == '' and 'unchanged: 6 entries' in err, f"same: rc={rc} err={err!r}"
        changed = (CATALOG.replace("One's trope 1.", "One's changed trope.")
                   .replace('## Trope 2\n\n`new`', '## Trope 2\n\n`fading`')
                   .replace("## Trope 3\n\n`new` · Cat\n\nOne's trope 3.\n\n---\n\n", '')
                   + "## Trope 9\n\n`new` · Cat\n\nA new trope.\n")
        rc, out, err = _run_check(['check_trope_catalog.py', f'--baseline={baseline}'], changed)
        assert rc == 1, f"changed: rc={rc} err={err!r}"
        assert out.splitlines() == [
            'changed: Trope 1 (G.one-term)', "    One's changed trope.",
            'status: Trope 2: `new` · Cat -> `fading` · Cat',
            'new: Trope 9', '    A new trope.',
            'removed: Trope 3 (G.refer-back)'], out
        rc, _, err = _run_check(['update_trope_catalog_baseline.py', f'--baseline={baseline}'], changed)
        data = json.loads(baseline.read_text(encoding='utf-8'))
        rows = {e['name']: e for e in data['entries']}
        assert rc == 0 and rows['Trope 1']['keys'] == ['G.one-term'], rows
        assert rows['Trope 4']['note'] == 'not adapted' and rows['Trope 9']['keys'] == [], rows
        assert 'Trope 3' not in rows and rows['Trope 2']['status'] == '`fading` · Cat', rows
        baseline.write_text('{not json', encoding='utf-8')
        rc, out, err = _run_check(['check_trope_catalog.py', f'--baseline={baseline}'], CATALOG)
        assert rc == 2 and 'cannot read the baseline' in err, f"bad baseline: rc={rc} err={err!r}"


def test_tropes_baseline_maps_every_entry_to_rules():
    """Each entry of scripts/trope-catalog-baseline.json has the rule IDs of
    the rules that adapt it, or a note on why the general rule set does not
    adapt it, and each rule ID belongs to a rule of the general rule set. The
    baseline contains the name, the status line, and the hash of each entry,
    and no other text of the trope catalog."""
    import json
    data = json.loads((TROPES_CHECKER.parent / 'trope-catalog-baseline.json').read_text(encoding='utf-8'))
    text = (SCRIPTS.parent / 'shared' / 'rules-general.md').read_text(encoding='utf-8')
    keys = {m.group('key') for m in KEY_DEF_RE.finditer(text)}
    assert data['entries'], "empty baseline"
    for entry in data['entries']:
        assert set(entry) <= {'name', 'status', 'sha256', 'keys', 'note'}, entry
        assert entry['keys'] or entry.get('note'), f"{entry['name']}: no keys and no note"
        unknown = [key for key in entry['keys'] if key not in keys]
        assert not unknown, f"{entry['name']}: no rule for {unknown}"


def test_trope_catalog_scripts_usage_errors():
    for script in ('check_trope_catalog.py', 'update_trope_catalog_baseline.py'):
        for argv in (['snapshot.md'], ['--file'], ['--file='], ['--file', ''], ['--tropes=x.md'],
                     ['--baseline='], ['--update']):
            rc, out, err = _run_check([script, *argv], CATALOG)
            assert rc == 2 and out == '' and f'usage: {script}' in err, f"{script} {argv}: rc={rc} err={err!r}"


def _run_check_response(response=None, error=None, read_error=None):
    """Exercise the downloader without making a network request."""
    import contextlib
    import io
    from unittest.mock import MagicMock, patch
    catalog = _import_root_script()
    source = MagicMock()
    source.__enter__.return_value = source
    source.read.return_value = response
    source.read.side_effect = read_error
    out, err = io.StringIO(), io.StringIO()
    with tempfile.TemporaryDirectory() as d:
        with patch.object(catalog.urllib.request, 'urlopen',
                          return_value=source, side_effect=error) as opened:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = catalog.main(['check_trope_catalog.py', f'--baseline={Path(d) / "b.json"}'])
    return rc, out.getvalue(), err.getvalue(), opened, source


def test_check_trope_catalog_preserves_network_error_details():
    import socket
    import ssl
    import urllib.error
    catalog = _import_root_script()
    cases = [
        (urllib.error.URLError(socket.gaierror(-2, 'name not known')), 'DNS lookup failed'),
        (socket.gaierror(-2, 'name not known'), 'DNS lookup failed'),
        (urllib.error.HTTPError(catalog.VIEWER_URL, 403, 'Forbidden', {}, None),
         'HTTP 403: Forbidden'),
        (urllib.error.URLError(ssl.SSLCertVerificationError('certificate verify failed')),
         'TLS connection failed'),
        (socket.timeout('timed out'), 'request timed out'),
        (urllib.error.URLError(socket.timeout('timed out')), 'request timed out'),
        (urllib.error.URLError(ConnectionRefusedError('connection refused')),
         'ConnectionRefusedError: connection refused'),
    ]
    for error, expected in cases:
        rc, out, err, _, _ = _run_check_response(error=error)
        assert rc == 3 and out == '', f'{expected}: rc={rc}, stdout={out!r}'
        assert expected in err, f'{expected}: diagnostic lost: {err!r}'
        assert '--file <path>' in err, f'{expected}: local copy option missing'
        assert 'does not contain a valid trope catalog' not in err, f'{expected}: transport failure called invalid content'


def test_check_trope_catalog_reports_response_failures():
    import http.client
    catalog = _import_root_script()
    for body, expected in [
        (b' \n\t', 'empty response'),
        (b'x' * (catalog.MAX_BYTES + 1), 'response exceeds'),
        (b'<!doctype html><html>Not the catalog</html>', 'the response does not contain a valid trope catalog'),
    ]:
        rc, out, err, _, _ = _run_check_response(response=body)
        assert rc == 3 and out == '', f'{expected}: rc={rc}, stdout={out!r}'
        assert expected in err and '--file <path>' in err, err
    for error in (ConnectionResetError('connection reset'),
                  http.client.IncompleteRead(b'partial catalog', 100)):
        rc, out, err, _, _ = _run_check_response(read_error=error)
        assert rc == 3 and out == '', f'read error: rc={rc}, stdout={out!r}'
        assert type(error).__name__ in err and '--file <path>' in err, err


def test_check_trope_catalog_downloader_keeps_the_request_contract():
    """The script requests the trope catalog from tropes.fyi with a timeout and
    with a User-Agent that names the plugin, since the site answers the
    default agent of urllib with HTTP 403."""
    rc, out, err, opened, _ = _run_check_response(response=RENDERED_PAGE.encode())
    assert rc == 1 and out.startswith('new: Trope 0\n'), f'download: rc={rc}, stdout={out!r}'
    assert 'sha256' in err and 'failed' not in err, err
    request = opened.call_args.args[0]
    assert request.full_url == 'https://tropes.fyi/tropes-md', request.full_url
    agent = request.get_header('User-agent') or ''
    assert 'ai-slop' in agent and not agent.startswith('Python-urllib'), agent
    timeout = opened.call_args.kwargs.get('timeout')
    assert isinstance(timeout, (int, float)) and timeout > 0, timeout


def test_check_trope_catalog_extracts_the_catalog():
    """The site serves the trope catalog inside an HTML page. The download
    link of the page has the same bytes as its <pre> block in a
    percent-encoded or base64 data URI, and a page without the link still has
    the trope catalog in <pre>. Each form gives the same output as the plain
    trope catalog."""
    import base64
    with tempfile.TemporaryDirectory() as d:
        base = f'--baseline={Path(d) / "b.json"}'
        expected = _run_check(['check_trope_catalog.py', base], CATALOG)
        assert expected[0] == 1 and expected[1].startswith('new: Trope 0\n'), expected
        pages = {
            'data URI': RENDERED_PAGE,
            'pre block': RENDERED_PAGE.replace('data:text/markdown', 'data:text/plain'),
            'base64 data URI': ('<!DOCTYPE html><html><a href="data:text/markdown;base64,'
                                + base64.b64encode(CATALOG.encode('utf-8')).decode('ascii') + '">dl</a></html>'),
        }
        for name, page in pages.items():
            assert _run_check(['check_trope_catalog.py', base], page) == expected, name


def test_check_trope_catalog_rejects_bodies_without_the_catalog_structure():
    # An HTML page of an HTTP failure, a plain-text 503, a JSON failure body,
    # and a failure page with a <pre> block must all be rejected. Only a body
    # with an H1 and the trope headings is the trope catalog.
    bodies = {
        'error page': '<!DOCTYPE html><html><body><h1>502 Bad Gateway</h1></body></html>',
        'plain-text 503': 'Service Unavailable\n',
        'json error': '{"error": "rate limited"}',
        'error page with <pre>': ('<!DOCTYPE html><html><body><h1>Application error</h1>'
                                  '<pre>TypeError: x\n    at page.tsx:12</pre></body></html>'),
        'H1 without tropes': '# AI Writing Tropes to Avoid\n\nBody.\n',
    }
    with tempfile.TemporaryDirectory() as d:
        for name, body in bodies.items():
            rc, out, err = _run_check(['check_trope_catalog.py', f'--baseline={Path(d) / "b.json"}'], body)
            assert rc == 3 and out == '' and 'does not contain a valid trope catalog' in err, (name, rc, err)


def test_check_trope_catalog_reads_a_local_copy_like_the_download():
    """--file reads local files, concatenated in the given order, and reports
    the same identity line and differences as a download of the same text."""
    import hashlib
    with tempfile.TemporaryDirectory() as d:
        base = f'--baseline={Path(d) / "b.json"}'
        download = _run_check(['check_trope_catalog.py', base], CATALOG)
        assert hashlib.sha256(CATALOG.encode('utf-8')).hexdigest()[:12] in download[2], download
        cut = CATALOG.index('## Trope 3')
        whole, head, tail = (Path(d) / name for name in ('whole.md', 'head.md', 'tail.md'))
        whole.write_bytes(CATALOG.encode('utf-8'))
        head.write_bytes(CATALOG[:cut].encode('utf-8'))
        tail.write_bytes(CATALOG[cut:].encode('utf-8'))
        got = _run_check(['check_trope_catalog.py', base, '--file', str(whole)], None)
        assert got == download, f"one file: {got!r}"
        got = _run_check(['check_trope_catalog.py', base, '--file', str(head), f'--file={tail}'], None)
        assert got == download, f"two files: {got!r}"
        rc, out, err = _run_check(['check_trope_catalog.py', base, '--file', str(tail), '--file', str(head)], None)
        assert rc == 3 and out == '' and 'does not contain a valid trope catalog' in err, f"reversed order: rc={rc} err={err!r}"
        result = subprocess.run([PYTHON, str(TROPES_CHECKER), base, '--file', str(whole)],
                                capture_output=True, text=True)
        got = (result.returncode, result.stdout, result.stderr)
        assert got == download, f"subprocess: {got!r}"


def test_check_trope_catalog_rejects_malformed_local_copies():
    """A local copy without trope headings, an empty or missing file, and the
    other bodies that a download would not pass fail with exit 3 and an empty
    stdout, and the script does not fall back to the download."""
    catalog = _import_root_script()
    bodies = {
        'no trope headings': b'# AI Writing Tropes to Avoid\n\nBody.\n',
        'empty': b'',
        'blank': b' \n\t\n',
        'no H1 first': CATALOG.replace('# AI', 'AI', 1).encode('utf-8'),
        'not UTF-8': CATALOG.encode('utf-8') + b'\xed\xa0\x80',
        'too large': CATALOG.encode('utf-8') + b'x' * catalog.MAX_BYTES,
    }
    with tempfile.TemporaryDirectory() as d:
        base = f'--baseline={Path(d) / "b.json"}'
        for i, (name, body) in enumerate(bodies.items()):
            path = Path(d) / f'copy{i}.md'
            path.write_bytes(body)
            rc, out, err = _run_check(['check_trope_catalog.py', base, '--file', str(path)], CATALOG)
            assert rc == 3 and out == '', f"{name}: rc={rc} out={out[:40]!r}"
            assert f'the local copy {path}' in err and 'sha256' not in err, f"{name}: {err!r}"
        for path in (Path(d) / 'missing.md', Path(d)):
            rc, out, err = _run_check(['check_trope_catalog.py', base, '--file', str(path)], CATALOG)
            assert rc == 3 and out == '' and f'cannot read {path}' in err, f"{path}: rc={rc} err={err!r}"


def test_skills_do_not_load_the_catalog():
    """The general rule set adapts the trope catalog, so no skill and no helper
    script of the plugin fetches it or takes a --tropes option."""
    plugin = SCRIPTS.parent
    assert not (SCRIPTS / 'fetch_tropes.py').exists(), "fetch_tropes.py is back in the plugin"
    for path in sorted(plugin.rglob('*')):
        if path.suffix not in ('.md', '.py') or '_vendor' in path.parts or path.name == 'run_smoke_suite.py':
            continue
        text = path.read_text(encoding='utf-8')
        for marker in ('fetch_tropes', '--tropes', 'tropes.fyi/tropes-md', 'AI Writing Tropes to Avoid'):
            assert marker not in text, f"{path.relative_to(plugin)}: loads the trope catalog ({marker})"


# ---------- check_bib_fields.py ----------

BIB_FIXTURE = """
@string{ JCS = "Journal of Computer Science" }

@article{good2024,
  author = {Smith, J.},
  title = {Hello},
  journal = JCS,
  year = {2024}
}

@article{bad-article,
  author = {Doe, A.},
  title = {No Journal},
  year = {2024}
}

@inproceedings{bad-inproc,
  author = {Doe, A.},
  title = {No Booktitle},
  year = {2024}
}

@misc{some-misc,
  howpublished = {blog}
}

@book{good-book-with-editor,
  editor = {Knuth, D.},
  title = {The Art},
  publisher = {AW},
  year = {1968}
}

@online{biblatex-only,
  author = {X},
  title = {Y},
  url = {http://example.org}
}
"""


def test_check_bib_fields_flags_only_missing():
    with tempfile.TemporaryDirectory() as d:
        bib = Path(d) / 'refs.bib'
        write(bib, BIB_FIXTURE)
        rc, out, err = run('check_bib_fields.py', str(bib))
        assert rc == 0, f"bib: rc={rc} err={err!r}"
        lines = [line for line in out.strip().split('\n') if line]
        assert len(lines) == 2, f"bib: expected 2 missing-field lines, got {len(lines)}: {lines!r}"
        joined = '\n'.join(lines)
        assert 'bad-article' in joined and 'journal' in joined, f"bib: bad-article missing journal not flagged: {lines!r}"
        assert 'bad-inproc' in joined and 'booktitle' in joined, f"bib: bad-inproc missing booktitle not flagged: {lines!r}"
        # @misc has no required fields -> must NOT be flagged
        assert 'some-misc' not in joined, f"bib: @misc was flagged but has no required fields: {lines!r}"
        # @book with editor satisfies author requirement -> must NOT be flagged
        assert 'good-book-with-editor' not in joined, f"bib: @book with editor was flagged: {lines!r}"
        # @online is BibLaTeX, unknown to standard BibTeX -> must be silently skipped
        assert 'biblatex-only' not in joined, f"bib: unknown @online was flagged: {lines!r}"
        # Fixture has 5 standard-BibTeX entries (article good/bad, inproceedings bad,
        # misc, book), and @online and @string are skipped. Of the 5, 2 are flagged.
        assert 'checked 5 entries across 1 file(s), 2 with missing fields' in err, \
            f"bib: stderr summary missing or wrong: {err!r}"


def test_check_bib_fields_summary_on_clean_input():
    with tempfile.TemporaryDirectory() as d:
        bib = Path(d) / 'refs.bib'
        write(bib, """
@article{ok,
  author = {Smith, J.},
  title = {Hello},
  journal = {J},
  year = {2024}
}
""")
        rc, out, err = run('check_bib_fields.py', str(bib))
        assert rc == 0, f"clean bib: rc={rc} err={err!r}"
        assert out == '', f"clean bib: expected empty stdout, got {out!r}"
        assert 'checked 1 entries across 1 file(s), 0 with missing fields' in err, \
            f"clean bib: stderr summary missing or wrong: {err!r}"


def test_check_bib_fields_all_unreadable_exits_2():
    # No path can be read -> the detector searched nothing and must fail loudly (rc 2),
    # not report a clean "0 with missing fields" with rc 0.
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('check_bib_fields.py', str(Path(d) / 'missing.bib'))
        assert rc == 2, f"unreadable bib: rc={rc} err={err!r}"
        assert 'cannot read any of the 1 path(s)' in err, f"unreadable bib: message on the unreadable path missing: {err!r}"


def test_check_bib_fields_partial_read_exits_0():
    # One readable + one missing file is partial success: exit 0, file count 1.
    # Guards against a regression that counts given paths instead of files read.
    with tempfile.TemporaryDirectory() as d:
        bib = Path(d) / 'refs.bib'
        write(bib, '@article{ok,\n  author = {A},\n  title = {T},\n  journal = {J},\n  year = {2024}\n}\n')
        rc, out, err = run('check_bib_fields.py', str(bib), str(Path(d) / 'gone.bib'))
        assert rc == 0, f"partial bib: rc={rc} err={err!r}"
        assert 'across 1 file(s)' in err, f"partial bib: wrong file count: {err!r}"


# ---------- find_citations_of_three_or_more_works.py, find_ungrounded_citations.py ----------

CITE_FIXTURE = """\
Single grounded cite~\\cite{ok2024}. % GROUNDING: "ok2024 says yes"

Two-key, not a cluster~\\cite{a, b}.

Three-key cluster with no grounding~\\cite{x, y, z}.

A grounded follow-line cite~\\cite{follow2025}.
% GROUNDING: "follow2025 says foo"

A commented-out cite must not flag: % see \\cite{ghost,phantom,wraith}

\\citet{textcite-cluster, more, three} should also be a cluster.

\\citeauthor{styleonly} \\cite{styleonly} % GROUNDING: "styleonly says hi"

\\nocite{ignore} should not be scanned at all.

A biblatex \\textcite{bib1, bib2, bib3} cluster.

\\fullcite{biblatex-grounded}. % GROUNDING: "biblatex-grounded says hi"

A capitalized sentence-starter \\Citet{cap1, cap2, cap3} cluster.

A starred natbib form~\\citet*{star1, star2, star3} should also be a cluster.

\\Citeauthor{capskip} is a capitalized style-only helper and must be skipped.

A non-cite command \\textbf{not, a, cite} must not flag.
"""


def citation_rows(*args):
    """Run both citation detectors and return their stdout lines and
    stderr."""
    lines, errs = [], []
    for script in ('find_citations_of_three_or_more_works.py', 'find_ungrounded_citations.py'):
        rc, out, err = run(script, *args)
        assert rc == 0, f"{script}: rc={rc} err={err!r}"
        lines += [line for line in out.strip().split('\n') if line]
        errs.append(err)
    return lines, errs


def test_citation_detectors_basic():
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, CITE_FIXTURE)
        lines, (err, missing_err) = citation_rows(str(tex))

        clusters = [l for l in lines if '\tcitation-of-three-or-more-works\t' in l]
        missing = [l for l in lines if '\tungrounded-citation\t' in l]

        # Five clusters: \cite{x,y,z}, \citet{textcite-cluster,...},
        # \textcite{bib1,bib2,bib3}, \Citet{cap1,cap2,cap3}, \citet*{star1,star2,star3}.
        assert len(clusters) == 5, f"cite: expected 5 clusters, got {len(clusters)}: {clusters!r}"
        for expected in ('x,y,z', 'textcite-cluster,more,three', 'bib1,bib2,bib3',
                         'cap1,cap2,cap3', 'star1,star2,star3'):
            assert any(expected in c for c in clusters), \
                f"cite: cluster {expected} missing: {clusters!r}"

        # Grounded (must NOT appear in missing): ok2024, follow2025, styleonly, biblatex-grounded.
        # Ignored entirely (must NOT appear anywhere): ghost, phantom, wraith, ignore, capskip (\Citeauthor), \textbf args.
        for grounded_key in ('ok2024', 'follow2025', 'styleonly', 'biblatex-grounded'):
            assert not any(grounded_key in m for m in missing), \
                f"cite: {grounded_key} should be grounded, found in missing: {missing!r}"
        for ghost_key in ('ghost', 'phantom', 'wraith', 'ignore', 'not,a,cite', 'capskip'):
            assert not any(ghost_key in l for l in lines), \
                f"cite: {ghost_key} should not be detected, found in output: {lines!r}"
        for missing_key in ('a,b', 'x,y,z', 'bib1,bib2,bib3', 'cap1,cap2,cap3', 'star1,star2,star3'):
            assert any(missing_key in m for m in missing), \
                f"cite: ungrounded citation {missing_key} not flagged: {missing!r}"

        # Considered: every call to a GROUNDED_COMMANDS macro that resolved to >=1 key.
        # ok2024, (a,b), (x,y,z), follow2025, (textcite-cluster,more,three), styleonly,
        # (bib1,bib2,bib3), biblatex-grounded, (cap1,cap2,cap3), (star1,star2,star3) = 10.
        # Missing-grounding: every considered citation without a grounding comment.
        # (a,b), (x,y,z), (textcite-cluster,more,three), (bib1,bib2,bib3),
        # (cap1,cap2,cap3), (star1,star2,star3) = 6.
        assert ('considered 10 cite call(s) across 1 file(s); 5 finding(s) '
                '[citation-of-three-or-more-works=5]') in err, f"cite: stderr summary missing or wrong: {err!r}"
        assert ('considered 10 cite call(s) across 1 file(s); 6 finding(s) '
                '[ungrounded-citation=6]') in missing_err, f"cite: stderr summary missing or wrong: {missing_err!r}"


def test_citation_detectors_clean_file():
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'clean.tex'
        write(tex, 'A clean cite~\\cite{ok}. % GROUNDING: "ok says hi"\n')
        lines, errs = citation_rows(str(tex))
        assert lines == [], f"clean cite: expected empty stdout, got {lines!r}"
        assert all('considered 1 cite call(s) across 1 file(s); 0 finding(s)' in err for err in errs), \
            f"clean cite: stderr summary missing or wrong: {errs!r}"


def test_find_ungrounded_citations_per_key_grounding_not_flagged():
    """The per-key `% GROUNDING <key>: "..."` convention (key before the colon,
    incl. DBLP keys with internal colons) must count as grounded, on the same
    line and the next line, not reported as an ungrounded citation."""
    fixture = (
        'Same-line per-key~\\cite{alpha}. % GROUNDING alpha: "alpha says yes"\n'
        '\n'
        'Next-line per-key~\\cite{beta}.\n'
        '% GROUNDING beta: "beta says foo"\n'
        '\n'
        'DBLP-style key~\\cite{DBLP:conf/icse/BanoGH25}.\n'
        '% GROUNDING DBLP:conf/icse/BanoGH25: "internal colons in the key"\n'
        '\n'
        'Multi-key sentence~\\cite{one, two}.\n'
        '% GROUNDING one: "one says a"\n'
        '% GROUNDING two: "two says b"\n'
    )
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, fixture)
        rc, out, err = run('find_ungrounded_citations.py', str(tex))
        assert rc == 0, f"per-key grounding: rc={rc} err={err!r}"
        assert out == '', f"per-key grounding falsely flagged missing: {out!r}"
        assert '0 finding(s) [ungrounded-citation=0]' in err, f"per-key grounding: stderr summary: {err!r}"


def test_find_citations_of_three_or_more_works_optional_args():
    """\\citep[see, e.g.,][p.~3]{a, b, c} parses correctly."""
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, '\\citep[see, e.g.,][p.~3]{a, b, c}\n')
        rc, out, err = run('find_citations_of_three_or_more_works.py', str(tex))
        assert rc == 0, f"optargs: rc={rc} err={err!r}"
        lines = [line for line in out.strip().split('\n') if line]
        # Must detect the cluster of 3 keys. The comma-bearing optional arg
        # must not be parsed as part of the key list.
        assert any('citation-of-three-or-more-works' in l and 'a,b,c' in l for l in lines), \
            f"optargs: cluster not detected: {lines!r}"


def test_citation_detectors_truncate_respects_120_chars():
    long_line = 'A long line with text ' * 20 + '\\cite{a, b, c}'
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, long_line + '\n')
        lines, _ = citation_rows(str(tex))
        assert len(lines) == 2, f"truncate: expected a finding of each detector: {lines!r}"
        for line in lines:
            parts = line.split('\t')
            assert len(parts) == 4, f"truncate: bad TSV ({len(parts)} cols): {line!r}"
            context = parts[3]
            assert len(context) <= 120, \
                f"truncate: context exceeds 120 chars ({len(context)}): {context!r}"
            assert context.endswith('...'), \
                f"truncate: long line should end with ...: {context!r}"


def test_citation_detectors_all_unreadable_exits_2():
    # The original failure mode: a whole file list collapsed into one over-long,
    # unreadable argument. Nothing gets scanned, so the run must exit 2 (with a
    # shell-quoting hint), not exit 0 with a misleading "0 finding(s)" summary.
    joined = ' '.join(f'file{i}.tex' for i in range(60))
    for script in ('find_citations_of_three_or_more_works.py', 'find_ungrounded_citations.py'):
        rc, out, err = run(script, joined)
        assert rc == 2, f"unreadable cite arg: {script}: rc={rc} err={err!r}"
        assert 'cannot read any of the 1 path(s)' in err, f"unreadable cite arg: {script}: message on the unreadable path missing: {err!r}"
        assert 'hint:' in err, f"unreadable cite arg: {script}: missing shell-quoting hint: {err!r}"
        rc, out, err = run(script)
        assert rc == 2 and f'usage: {script}' in err, f"no arguments: {script}: rc={rc} err={err!r}"


def test_citation_detectors_partial_read_exits_0():
    # One readable file plus one missing file is a partial success: the missing
    # path is warned about, but the run still exits 0 because something was read.
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, 'A clean cite~\\cite{ok}. % GROUNDING: "ok"\n')
        lines, errs = citation_rows(str(tex), str(Path(d) / 'gone.tex'))
        assert all('across 1 file(s)' in err for err in errs), f"partial read: wrong file count: {errs!r}"


# ---------- lint_markdown.py ----------

def _write_md(d, name, content_bytes):
    p = Path(d) / name
    p.write_bytes(content_bytes)
    return p


def test_lint_markdown_clean_file():
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# Title\n\nbody\n")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 0, f"clean: rc={rc} out={out!r} err={err!r}"
        assert out == '', f"clean: stdout should be empty, got {out!r}"


def test_lint_markdown_trailing_whitespace():
    # PyMarkdown MD009 default allows 0 or 2 trailing spaces (markdown
    # hard-break syntax), so use 3 to provoke the rule.
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# Title\n\nbody   \n")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"trail: rc={rc} out={out!r}"
        assert 'md009' in out, f"trail: md009 missing: {out!r}"


def test_lint_markdown_eof_newline_missing():
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# Title\n\nbody")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"eof missing: rc={rc}"
        assert 'md047' in out, f"eof missing: md047 missing: {out!r}"


def test_lint_markdown_multiple_blank_lines():
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# Title\n\n\n\nbody\n")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"blanks: rc={rc}"
        assert 'md012' in out, f"blanks: md012 missing: {out!r}"


def test_lint_markdown_heading_level_jump():
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# Title\n\n### Subsection\n\nbody\n")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"jump: rc={rc}"
        assert 'md001' in out, f"jump: md001 missing: {out!r}"


def test_lint_markdown_multiple_h1():
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# One\n\nbody\n\n# Two\n\nmore\n")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"h1: rc={rc}"
        assert 'md025' in out, f"h1: md025 missing: {out!r}"


def test_check_baseline_passes_on_bundled_yaml():
    # check_baseline.py comes from the pymarkdown-skill repository, as
    # lint_markdown.py and refresh_vendored_code.py do, and checks that
    # lint_markdown.yaml still contains the lint configuration of that
    # repository. The suite runs it, so that an edit of the YAML file that
    # removes part of that configuration fails the suite.
    rc, out, err = run('check_baseline.py')
    assert rc == 0, f"check_baseline: rc={rc} out={out!r} err={err!r}"
    assert 'baseline ok' in err, f"check_baseline: unexpected output: {err!r}"


def test_lint_markdown_blanks_around_headings():
    # MD022 is the rule that flags headings without blank lines around them.
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', b"# Title\nimmediately after H1\n")
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"md022: rc={rc}"
        assert 'md022' in out, f"md022: missing: {out!r}"


def test_lint_markdown_violation_block_missing_label():
    """A violation block of a review report without one of the four labels
    gives a finding, under the headings of this release and under the
    headings `## Issues by section`, `## Issues by file`, and `#### Issue N`
    of the review reports up to 2026-12_rev16."""
    for section, block in (('Violations by section', 'Violation'), ('Violations by file', 'Violation'),
                           ('Issues by section', 'Issue'), ('Issues by file', 'Issue')):
        content = (f"# AI Slop Review\n\n## {section}\n\n"
                   f"### Abstract\n\n#### {block} 1\n"
                   "- **Rule:** test\n- **Location:** foo.tex:1\n"
                   "- **Quote:** bar\n").encode()
        with tempfile.TemporaryDirectory() as d:
            p = _write_md(d, 'ai-slop-report.md', content)
            rc, out, err = run('lint_markdown.py', str(p))
            assert rc == 1, f"{block}: rc={rc}"
            assert 'violation-block-without-label' in out, \
                f"{block}: rule missing: {out!r}"
            assert 'Suggested change' in out, \
                f"{block}: missing label name not mentioned: {out!r}"


def test_lint_markdown_violation_block_clean_passes():
    """A violation block with the four labels passes, under the new and the
    old headings."""
    # Heading-to-list spacing satisfies MD022/MD032 (blank lines around
    # headings and lists), so only the schema check is under test here.
    for section, block in (('Violations by section', 'Violation'), ('Violations by file', 'Violation'),
                           ('Issues by section', 'Issue'), ('Issues by file', 'Issue')):
        content = (f"# AI Slop Review\n\n## {section}\n\n"
                   f"### Abstract\n\n#### {block} 1\n\n"
                   "- **Rule:** test\n- **Location:** foo.tex:1\n"
                   "- **Quote:** bar\n- **Suggested change:** baz\n").encode()
        with tempfile.TemporaryDirectory() as d:
            p = _write_md(d, 'ai-slop-report.md', content)
            rc, out, err = run('lint_markdown.py', str(p))
            assert rc == 0, f"clean {block}: rc={rc} out={out!r}"


def test_lint_markdown_writing_md_second_h1():
    content = (b"# Writing rules for this project\n\n"
               b"## Language\n\nrules\n\n"
               b"# Spurious\n\nbody\n")
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'WRITING.md', content)
        rc, out, err = run('lint_markdown.py', str(p))
        assert rc == 1, f"writing second H1: rc={rc}"
        assert 'top-level-heading-after-title' in out and 'a level-1 heading after the title' in out, \
            f"writing second H1: rule missing: {out!r}"


def test_lint_markdown_writing_md_without_a_second_title():
    """A WRITING.md with one level-1 heading lints clean, whatever its
    sections are."""
    for content in (b"# Writing rules for this project\n\n## Language\n\nrules\n",
                    b"# Writing rules for this project\n\n## Language\n\nrules\n\n"
                    b"## AI writing tropes to avoid\n\n### Negative parallelism\n\ntext\n"):
        with tempfile.TemporaryDirectory() as d:
            p = _write_md(d, 'WRITING.md', content)
            rc, out, err = run('lint_markdown.py', str(p))
            assert rc == 0, f"writing: rc={rc} out={out!r}"


def test_fix_markdown_normalizes():
    # Run of 4 blank lines, missing trailing newline. PyMarkdown's `fix`
    # collapses md012 (multiple blanks) and inserts the trailing newline
    # for md047. Lines with trailing whitespace under MD009's 2-space
    # hard-break allowance are normalized to 0 or 2.
    content = b"# Title\n\n\n\n\nbody   \nmore"
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', content)
        rc, out, err = run('fix_markdown.py', str(p))
        assert rc == 0, f"fix: rc={rc} out={out!r} err={err!r}"
        fixed = p.read_bytes()
        assert fixed.endswith(b'\n'), f"fix: missing trailing newline: {fixed!r}"
        import re as _re
        assert not _re.search(rb'\n{4,}', fixed), \
            f"fix: still has >2 consecutive blank lines: {fixed!r}"


def test_fix_markdown_keeps_structural_findings():
    # MD025 (multiple top-level headings) is not auto-fixable, so it
    # survives the fix and is still reported by the lint after it.
    content = b"# One\n\nbody\n\n# Two\n\nmore\n"
    with tempfile.TemporaryDirectory() as d:
        p = _write_md(d, 'doc.md', content)
        rc, out, err = run('fix_markdown.py', str(p))
        assert rc == 1, f"fix-structural: rc={rc}"
        assert 'md025' in out, \
            f"fix-structural: structural finding lost: {out!r}"


def test_lint_markdown_unreadable_exits_2():
    # A missing path must fail with the documented exit code 2 ("could not read
    # or run the linter"), not a silent pass. Locks in the existing contract.
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('lint_markdown.py', str(Path(d) / 'missing.md'))
        assert rc == 2, f"missing md: rc={rc} err={err!r}"
        assert 'cannot read' in err, f"missing md: message on the unreadable path missing: {err!r}"


# ---------- version-string consistency ----------

def test_version_strings_in_sync():
    """All version references must equal the canonical version in
    plugins/ai-slop/.claude-plugin/plugin.json: both manifests, every SKILL.md
    frontmatter, and the `**Skill version:**` line in the report template
    review-document/references/report-template.md. write_global_writing_rules.py
    and write_project_writing_rules.py read the version from plugin.json.

    Guards against a release in which the SKILL.md files got the new version
    string but the two manifests did not. Rule 4 of the release protocol in AGENTS.md
    lists the files that this test enforces.
    """
    import json
    import re

    plugin_root = SCRIPTS.parent           # plugins/ai-slop
    repo_root = plugin_root.parent.parent  # repo root

    canonical = json.loads(
        (plugin_root / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8')
    )['version']

    mismatches = []
    def check(label, value):
        if value != canonical:
            mismatches.append(f"{label}: {value!r} != canonical {canonical!r}")

    mp = json.loads(
        (repo_root / '.claude-plugin' / 'marketplace.json').read_text(encoding='utf-8')
    )
    ai_slop_entries = [e for e in mp.get('plugins', []) if e.get('name') == 'ai-slop']
    assert ai_slop_entries, "marketplace.json: no plugins[] entry named 'ai-slop'"
    for entry in ai_slop_entries:
        check("marketplace.json plugins[ai-slop].version", entry.get('version'))

    skills_dir = plugin_root / 'skills'
    skill_files = sorted(skills_dir.glob('*/SKILL.md'))
    assert skill_files, f"no SKILL.md files found under {skills_dir}"
    for skill_md in skill_files:
        text = skill_md.read_text(encoding='utf-8')
        m = re.search(r'^\s*version:\s*"([^"]+)"', text, re.MULTILINE)
        rel = skill_md.relative_to(repo_root)
        check(f"{rel} frontmatter version", m.group(1) if m else None)

    template = skills_dir / 'review-document' / 'references' / 'report-template.md'
    m = re.search(r'\*\*Skill version:\*\*\s*(\S+)', template.read_text(encoding='utf-8'))
    check("review-document/references/report-template.md **Skill version:** line",
          m.group(1) if m else None)

    assert not mismatches, (
        "The version strings differ (see rule 4 of the release protocol in AGENTS.md):\n  "
        + "\n  ".join(mismatches)
    )


def test_pi_package_manifest():
    """The root package.json is the pi package manifest. It names the skills
    directory under `pi.skills`, does not declare extensions or prompts, and
    does not carry a version, because pi pins a git install to a release tag,
    so the version strings stay at the 19 of rule 4 in AGENTS.md."""
    import json

    plugin_root = SCRIPTS.parent           # plugins/ai-slop
    repo_root = plugin_root.parent.parent  # repo root
    manifest = json.loads((repo_root / 'package.json').read_text(encoding='utf-8'))
    plugin = json.loads(
        (plugin_root / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8')
    )

    assert manifest.get('name') == 'ai-slop', manifest.get('name')
    assert manifest.get('private') is True, "package.json must set private: true"
    assert 'pi-package' in manifest.get('keywords', []), manifest.get('keywords')
    assert 'version' not in manifest, (
        "package.json must not carry a version: pi pins installs by git tag"
    )
    assert manifest.get('license') == plugin.get('license'), (
        f"license {manifest.get('license')!r} != plugin.json {plugin.get('license')!r}"
    )

    pi = manifest.get('pi')
    assert isinstance(pi, dict), "package.json has no pi manifest"
    assert pi.get('skills') == ['./plugins/ai-slop/skills'], pi.get('skills')
    for key in ('extensions', 'prompts'):
        assert key not in pi, f"package.json pi manifest must not declare {key!r}"

    skills_dir = (repo_root / pi['skills'][0]).resolve()
    assert skills_dir == (plugin_root / 'skills').resolve(), skills_dir


def test_skills_portable_for_pi():
    """Every skill keeps the frontmatter that pi and the Agent Skills
    specification accept: a name equal to its directory, lowercase with single
    hyphens and at most 64 characters, and a description of at most 1024
    characters. Its body names the pi invocation `/skill:<name>`."""
    name_re = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
    problems = []
    for skill_md in sorted((SCRIPTS.parent / 'skills').glob('*/SKILL.md')):
        text = skill_md.read_text(encoding='utf-8')
        directory = skill_md.parent.name
        fm = re.match(r'^---\n(.*?)\n---\n', text, re.DOTALL)
        if not fm:
            problems.append(f"{directory}: no frontmatter")
            continue
        name = re.search(r'^name:\s*(.+?)\s*$', fm.group(1), re.MULTILINE)
        name = name.group(1) if name else None
        if name != directory:
            problems.append(f"{directory}: name {name!r} differs from its directory")
        elif not name_re.match(name) or len(name) > 64:
            problems.append(f"{directory}: name {name!r} is not a valid skill name")
        desc = re.search(r'^description:\s*(.+?)\s*$', fm.group(1), re.MULTILINE)
        if not desc:
            problems.append(f"{directory}: no description")
        elif len(desc.group(1)) > 1024:
            problems.append(f"{directory}: description has {len(desc.group(1))} characters")
        if f'`/skill:{directory}`' not in text[fm.end():]:
            problems.append(f"{directory}: body does not name `/skill:{directory}`")
    assert not problems, "\n  ".join(problems)


# ---------- detect_scope.py ----------

def test_detect_scope_file_tex():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'paper.tex'
        write(p, LATEX_BODY)
        rc, out, err = run('detect_scope.py', str(p))
        assert rc == 0 and out.strip() == 'latex', f"tex file: rc={rc} out={out!r}"


def test_detect_scope_file_pdf():
    # A PDF is not LaTeX source, so it detects as general. The --scientific flag
    # adds the research article rules for a non-LaTeX paper.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'paper.pdf'
        write(p, 'pdf')
        rc, out, err = run('detect_scope.py', str(p))
        assert rc == 0 and out.strip() == 'general', f"pdf file: out={out!r}"


def test_detect_scope_file_markdown():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'notes.md'
        write(p, '# hi\n')
        rc, out, err = run('detect_scope.py', str(p))
        assert rc == 0 and out.strip() == 'general', f"md file: out={out!r}"


def test_detect_scope_dir_latex():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex', LATEX_BODY)
        rc, out, err = run('detect_scope.py', d)
        assert rc == 0 and out.strip() == 'latex', f"latex dir: out={out!r}"


def test_detect_scope_dir_pdf():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'draft.pdf', 'pdf')
        rc, out, err = run('detect_scope.py', d)
        assert rc == 0 and out.strip() == 'general', f"pdf dir: out={out!r}"


def test_detect_scope_dir_general():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'README.md', '# hi\n')
        rc, out, err = run('detect_scope.py', d)
        assert rc == 0 and out.strip() == 'general', f"general dir: out={out!r}"


def test_detect_scope_dir_empty_defaults_general():
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('detect_scope.py', d)
        assert rc == 0 and out.strip() == 'general', f"empty dir: out={out!r}"


def test_detect_scope_commented_tex_is_not_latex():
    # find_latex_root ignores commented-out \documentclass, so a dir with a
    # single, fully commented-out .tex is not LaTeX and resolves to general.
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'stub.tex', COMMENTED)
        rc, out, err = run('detect_scope.py', d)
        assert rc == 0 and out.strip() == 'general', f"commented tex: out={out!r}"


def test_detect_scope_ambiguous_roots_are_latex():
    # Two possible roots are still LaTeX source, so the scope is latex.
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'a.tex', LATEX_BODY)
        write(Path(d) / 'b.tex', LATEX_BODY)
        rc, out, err = run('detect_scope.py', d)
        assert rc == 0 and out.strip() == 'latex', f"ambiguous roots: rc={rc} out={out!r}"


# ---------- extract_repo_text.py ----------

def _scan_lines(out):
    return [line for line in out.split('\n') if line]


def _scan_text(out):
    # join just the <text> field of each `relpath:line:text` output line
    return '\n'.join(line.split(':', 2)[2] for line in _scan_lines(out))


def _scan_paths(out):
    return {line.split(':', 1)[0] for line in _scan_lines(out)}


def test_extract_repo_text_prose_markdown_skips_code_fences():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'doc.md',
              '# Title\n\nReal prose line.\n\n```\ncode_in_fence();\n```\n\nMore prose.\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"md: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'Real prose line.' in text and 'More prose.' in text, f"md prose missing: {out!r}"
        assert '# Title' in text, f"md heading missing: {out!r}"
        assert 'code_in_fence' not in text, f"md fenced code not skipped: {out!r}"


def test_extract_repo_text_markdown_prose_fences_are_scanned():
    # A ````markdown fence quotes a template, and its prose is content. A bare
    # code fence nested inside it is still skipped, and a ```python fence
    # stays skipped entirely.
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'doc.md',
              'Intro prose.\n\n````markdown\nTemplate prose line.\n\n```\nnested_code();\n```\n\nTemplate tail.\n````\n\n```python\npy_code()\n```\n\nOutro.\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"prose-fence: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'Template prose line.' in text and 'Template tail.' in text, f"prose-fence: template missing: {out!r}"
        assert 'nested_code' not in text and 'py_code' not in text, f"prose-fence: code not skipped: {out!r}"
        assert 'Intro prose.' in text and 'Outro.' in text, f"prose-fence: outer prose missing: {out!r}"


def test_extract_repo_text_extracts_only_comments_from_source():
    src = ('package x\n'
           '/** A KDoc comment about coffee. */\n'
           'fun brew() {\n'
           '  // a line comment here\n'
           '  val url = "https://example.com/not-a-comment"\n'
           '  println(url)\n'
           '}\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'A.kt', src)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"kt: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'A KDoc comment about coffee.' in text, f"kt KDoc missing: {out!r}"
        assert 'a line comment here' in text, f"kt line comment missing: {out!r}"
        assert 'fun brew' not in text and 'println' not in text, f"kt code leaked: {out!r}"
        # the // inside the URL string literal must NOT be read as a comment
        assert 'example.com' not in text, f"kt string-// leaked as a comment: {out!r}"


def test_extract_repo_text_hash_comments_not_values():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'config.yml', '# a config comment\nkey: value  # trailing note\nother: 3\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"yaml: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'a config comment' in text, f"yaml comment missing: {out!r}"
        assert 'trailing note' in text, f"yaml trailing comment missing: {out!r}"
        assert 'value' not in text, f"yaml value leaked as prose: {out!r}"


def test_extract_repo_text_skips_generated_file():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'gen.ts',
              '/* eslint-disable */\n/**\n * Do not edit the class manually.\n */\n'
              'export const x = 1; // a real comment\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"generated: rc={rc} err={err!r}"
        assert 'a real comment' not in out and 'Do not edit' not in out, \
            f"generated file not skipped: {out!r}"


def test_extract_repo_text_skips_lockfile_and_binary():
    # A lockfile with a comment and a Markdown file with NUL bytes would be
    # scanned by their extensions, so only the lockfile name and the binary
    # check skip them.
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'pnpm-lock.yaml', '# lock comment prose\nlockfileVersion: 9\n')
        (Path(d) / 'blob.md').write_bytes(b'prose\x00\x01 more prose\n')
        write(Path(d) / 'ok.md', 'real prose\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"skip: rc={rc} err={err!r}"
        paths = _scan_paths(out)
        assert 'ok.md' in paths, f"prose missing: {paths!r}"
        assert 'pnpm-lock.yaml' not in paths, f"lockfile scanned: {paths!r}"
        assert 'blob.md' not in paths, f"binary scanned: {paths!r}"


def test_extract_repo_text_walk_prunes_denylisted_dirs():
    # A plain temp dir is not a git working tree, so list_files falls back to os.walk
    # and must prune build/ and node_modules/.
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'keep.md', 'kept prose\n')
        (Path(d) / 'build').mkdir()
        write(Path(d) / 'build' / 'skip.md', 'build artifact prose\n')
        (Path(d) / 'node_modules').mkdir()
        write(Path(d) / 'node_modules' / 'dep.md', 'dependency prose\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"walk: rc={rc} err={err!r}"
        paths = _scan_paths(out)
        assert 'keep.md' in paths, f"keep.md missing: {paths!r}"
        assert not any('build' in p or 'node_modules' in p for p in paths), \
            f"denylisted dir scanned: {paths!r}"


def test_extract_repo_text_respects_gitignore():
    import subprocess as sp
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'tracked.md', 'tracked prose\n')
        write(Path(d) / 'ignored.md', 'ignored prose\n')
        write(Path(d) / '.gitignore', 'ignored.md\n')
        sp.run(['git', 'init', '-q'], cwd=d, check=True)
        sp.run(['git', 'add', '-A'], cwd=d, check=True)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"gitignore: rc={rc} err={err!r}"
        paths = _scan_paths(out)
        assert 'tracked.md' in paths, f"tracked file missing: {paths!r}"
        assert 'ignored.md' not in paths, f"gitignored file scanned: {paths!r}"


def test_extract_repo_text_excludes_committed_vendor_dir():
    # A vendored/third-party directory that is committed (so `git ls-files` lists
    # it) must still be excluded, because it is not the prose of the repository itself.
    import subprocess as sp
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'own.md', 'first-party prose\n')
        (Path(d) / '_vendor').mkdir()
        write(Path(d) / '_vendor' / 'lib.py', '# vendored upstream comment\n')
        (Path(d) / '.ai-slop' / 'hooks').mkdir(parents=True)
        write(Path(d) / '.ai-slop' / 'hooks' / 'scan_text.py', '# copied scan comment\n')
        sp.run(['git', 'init', '-q'], cwd=d, check=True)
        sp.run(['git', 'add', '-A'], cwd=d, check=True)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"vendor: rc={rc} err={err!r}"
        paths = _scan_paths(out)
        assert 'own.md' in paths, f"first-party file missing: {paths!r}"
        assert not any('_vendor' in p for p in paths), f"committed vendor dir scanned: {paths!r}"
        assert not any('.ai-slop' in p for p in paths), f"copy of the hooks scanned: {paths!r}"


def test_extract_repo_text_not_a_directory_exits_2():
    rc, out, err = run('extract_repo_text.py', '/nonexistent/path/xyzzy')
    assert rc == 2, f"missing dir: rc={rc} err={err!r}"
    assert 'not a directory' in err, f"missing dir: err={err!r}"


def test_extract_repo_text_summary_on_stderr():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'a.md', 'one\ntwo\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"summary: rc={rc} err={err!r}"
        assert 'scanned 1 file(s) with text (1 prose, 0 with comments or strings)' in err \
            and '2 line(s).' in err, f"summary wrong: {err!r}"


def test_extract_repo_text_python_docstring_and_hash():
    src = ('def f():\n'
           '    """A module docstring about brewing."""\n'
           '    label = "value # not a comment"\n'
           '    # a real comment\n'
           '    return label\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'm.py', src)
        rc, out, err = run('extract_repo_text.py', d, '--no-strings')
        assert rc == 0, f"py: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'A module docstring about brewing.' in text, f"py docstring missing: {out!r}"
        assert 'a real comment' in text, f"py hash comment missing: {out!r}"
        assert 'not a comment' not in text, f"py string-# leaked: {out!r}"
        assert 'return label' not in text, f"py code leaked: {out!r}"


def test_extract_repo_text_shell_comments_skip_shebang():
    src = '#!/usr/bin/env bash\n# a real shell comment\necho "# not a comment"\n'
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 's.sh', src)
        rc, out, err = run('extract_repo_text.py', d, '--no-strings')
        assert rc == 0, f"sh: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'a real shell comment' in text, f"sh comment missing: {out!r}"
        assert 'usr/bin/env' not in text, f"sh shebang not skipped: {out!r}"
        assert 'not a comment' not in text, f"sh string-# leaked: {out!r}"


def test_extract_repo_text_java_javadoc_and_line():
    src = ('/**\n'
           ' * A Javadoc paragraph about beans.\n'
           ' */\n'
           'public class A { // a trailing note\n'
           '}\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'A.java', src)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"java: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'A Javadoc paragraph about beans.' in text, f"java javadoc missing: {out!r}"
        assert 'a trailing note' in text, f"java line comment missing: {out!r}"
        assert 'public class A' not in text, f"java code leaked: {out!r}"


def test_extract_repo_text_js_ts_block_and_line():
    ts = ('// a TS line comment\n'
          '/* a TS\n'
          '   block comment */\n'
          'const x: number = 1;\n')
    js = ('function g() {} // a JS line comment\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 't.ts', ts)
        write(Path(d) / 'j.js', js)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"jsts: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'a TS line comment' in text, f"ts line missing: {out!r}"
        assert 'block comment' in text, f"ts block (multiline) missing: {out!r}"
        assert 'a JS line comment' in text, f"js line missing: {out!r}"
        assert 'const x' not in text and 'function g' not in text, f"js/ts code leaked: {out!r}"


def test_extract_repo_text_latex_body_and_comments():
    # `/ai-slop:review-repo` reviews .tex as prose: the document body AND its % comments
    # (comments are content too, just as in source files).
    src = ('\\documentclass{article}\n'
           '\\begin{document}\n'
           'The results are seamless and robust.  % TODO fix this wording\n'
           '% a standalone note about the phrasing\n'
           '\\end{document}\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'paper.tex', src)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"tex: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'The results are seamless and robust.' in text, f"tex body missing: {out!r}"
        assert 'TODO fix this wording' in text, f"tex inline comment dropped: {out!r}"
        assert 'a standalone note about the phrasing' in text, f"tex standalone comment dropped: {out!r}"


def _git_repo_with_commit(d, subject, body):
    import subprocess as sp
    env = {**os.environ, 'GIT_AUTHOR_NAME': 'T', 'GIT_AUTHOR_EMAIL': 't@e.x',
           'GIT_COMMITTER_NAME': 'T', 'GIT_COMMITTER_EMAIL': 't@e.x'}
    write(Path(d) / 'f.txt', 'tracked file prose\n')
    sp.run(['git', 'init', '-q'], cwd=d, check=True, env=env)
    sp.run(['git', 'add', '-A'], cwd=d, check=True, env=env)
    sp.run(['git', 'commit', '-q', '-m', subject, '-m', body],
           cwd=d, check=True, env=env)


def test_extract_repo_text_commit_messages_scanned():
    # The subject and body of a commit are reviewed under a `commit <sha>` pseudo-
    # path. The trailer line is metadata and must be dropped.
    body = ('This delivers a comprehensive solution.\n\n'
            'Co-authored-by: Someone <s@e.x>')
    with tempfile.TemporaryDirectory() as d:
        _git_repo_with_commit(d, 'Add a robust and seamless feature', body)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"commit: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'Add a robust and seamless feature' in text, f"commit subject missing: {out!r}"
        assert 'This delivers a comprehensive solution.' in text, f"commit body missing: {out!r}"
        assert 'Co-authored-by' not in text, f"trailer line leaked: {out!r}"
        assert any(p.startswith('commit ') for p in _scan_paths(out)), \
            f"commit pseudo-path missing: {out!r}"
        assert 'commit message(s)' in err, f"commit count missing from summary: {err!r}"


def test_extract_repo_text_no_commits_flag_suppresses():
    with tempfile.TemporaryDirectory() as d:
        _git_repo_with_commit(d, 'A slop-laden subject', 'body text here')
        rc, out, err = run('extract_repo_text.py', d, '--no-commits')
        assert rc == 0, f"no-commits: rc={rc} err={err!r}"
        assert not any(p.startswith('commit ') for p in _scan_paths(out)), \
            f"--no-commits still scanned commits: {out!r}"
        assert 'tracked file prose' in _scan_text(out), f"file prose dropped: {out!r}"
        assert 'and 0 commit message(s)' in err, f"summary count not zero: {err!r}"


def test_extract_repo_text_commits_count_selector():
    # --commits=N lists the subjects of the last N commits only.
    with tempfile.TemporaryDirectory() as d:
        _git(d, 'init', '-q')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'Older subject')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'Newer subject')
        result = subprocess.run([PYTHON, str(SCRIPTS / 'extract_repo_text.py'), d, '--commits=1'],
                                capture_output=True, text=True, env=HOOK_ENV)
        assert result.returncode == 0, result.stderr
        assert 'Newer subject' in result.stdout and 'Older subject' not in result.stdout, result.stdout
        assert '1 commit message(s)' in result.stderr, result.stderr


def test_extract_repo_text_bad_commits_value_is_usage_error():
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('extract_repo_text.py', d, '--commits=')
        assert rc == 2 and 'usage' in err, f"empty --commits: rc={rc} err={err!r}"


def test_extract_repo_text_extracts_prose_string_literals():
    # A message that users read is extracted with its quotes. A short
    # string, an SQL statement, and a `#` inside a string are not prose or
    # comments, and the summary counts the extracted string.
    src = ('def load(path):\n'
           '    key = "id"\n'
           '    query = "SELECT id FROM users WHERE name = ?"\n'
           '    raise ValueError("Could not open the session folder.")  # a note\n'
           '    log("value # not a comment")\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'app.py', src)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"strings: rc={rc} err={err!r}"
        lines = _scan_lines(out)
        assert 'app.py:4:"Could not open the session folder."' in lines, f"strings: message missing: {out!r}"
        assert 'app.py:4:a note' in lines, f"strings: comment after the string missing: {out!r}"
        assert 'app.py:5:"value # not a comment"' in lines, f"strings: prose string missing: {out!r}"
        assert not any(line.endswith(':not a comment"') for line in lines), f"strings: # read as a comment: {out!r}"
        assert 'SELECT' not in out and ':"id"' not in out, f"strings: non-prose string extracted: {out!r}"
        assert '2 string literal(s)' in err, f"strings: summary count wrong: {err!r}"


def test_extract_repo_text_skips_strings_in_tests_and_markup():
    # Test strings are inputs and expected output, and the quotes of a markup
    # attribute other than a text attribute delimit a value such as a class
    # list. Their comments are still read.
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'tests').mkdir()
        write(Path(d) / 'tests' / 'test_app.py',
              '# a comment in a test\nassert f() == "the data show that it works"\n')
        write(Path(d) / 'page.html', '<div class="one two three four">Text</div>\n<!-- a markup comment -->\n')
        write(Path(d) / 'cli.ts', 'console.log("Writing the report to the working directory.");\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"test strings: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'a comment in a test' in text and 'a markup comment' in text, f"test strings: comments missing: {out!r}"
        assert 'the data show' not in text, f"test strings: test string extracted: {out!r}"
        assert 'one two three' not in text, f"test strings: HTML attribute extracted: {out!r}"
        assert '"Writing the report to the working directory."' in text, f"test strings: source string missing: {out!r}"


def test_extract_repo_text_reads_markup_and_template_text():
    page = ('<!doctype html>\n'
            '<html><head><title>Coffee &amp; beans</title><style>.a { color: red; }</style></head>\n'
            '<body>\n'
            '  <p class="muted cc-x">Signed in as <strong>{{ name }}</strong></p>\n'
            '  <button aria-label="Remove a coffee" (click)="undo()"><mat-icon>undo</mat-icon> Undo last cup</button>\n'
            '  <!-- a markup comment -->\n'
            '  @if (isOwn(selectedId())) {\n'
            '  <span [attr.title]="busy() ? \'Saving the expense\' : \'Save\'">'
            '{{ done ? \'Done editing\' : \'d MMMM y\' }}</span>\n'
            '  }\n'
            '  <script>var x = "not text for users";</script>\n'
            '</body></html>\n')
    component = ('@Component({\n'
                 '  selector: \'cc-x\',\n'
                 '  template: `\n'
                 '    <h2>Kitty history</h2>\n'
                 '    <p>Only an admin can record a kitty-funded expense.</p>\n'
                 '    <cc-toggle toggleAriaLabel="Toggle the kitty form"></cc-toggle>\n'
                 '    <!-- a template comment -->\n'
                 '  `,\n'
                 '  styles: [\n'
                 '    `\n'
                 '      /* the card keeps its height */\n'
                 '      .card { display: flex; }\n'
                 '    `,\n'
                 '  ],\n'
                 '})\n'
                 'export class X {\n'
                 '  // a code comment\n'
                 '  readonly hint = `The kitty would go negative\n'
                 '    if this expense were recorded.`;\n'
                 '  readonly url = `${base}/api\n'
                 '    // ${id}/x`;\n'
                 '}\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'page.html', page)
        write(Path(d) / 'x.component.ts', component)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"markup: rc={rc} err={err!r}"
        lines = {tuple(line.split(':', 2)) for line in out.splitlines()}
        expected = {
            ('page.html', '2', '>Coffee & beans<'), ('page.html', '4', '>Signed in as<'),
            ('page.html', '5', '"Remove a coffee"'), ('page.html', '5', '>Undo last cup<'),
            ('page.html', '6', 'a markup comment'), ('page.html', '8', "'Saving the expense'"),
            ('page.html', '8', "'Save'"), ('page.html', '8', "'Done editing'"),
            ('x.component.ts', '4', '>Kitty history<'),
            ('x.component.ts', '5', '>Only an admin can record a kitty-funded expense.<'),
            ('x.component.ts', '6', '"Toggle the kitty form"'),
            ('x.component.ts', '7', 'a template comment'),
            ('x.component.ts', '11', 'the card keeps its height'),
            ('x.component.ts', '17', 'a code comment'),
            ('x.component.ts', '18', '`The kitty would go negative`'),
            ('x.component.ts', '19', '`if this expense were recorded.`'),
        }
        assert lines == expected, (f"markup: missing {sorted(expected - lines)!r}, "
                                   f"unexpected {sorted(lines - expected)!r}")
        rc, out, err = run('extract_repo_text.py', d, '--no-strings')
        assert rc == 0, f"markup no-strings: rc={rc} err={err!r}"
        texts = {line.split(':', 2)[2] for line in out.splitlines()}
        assert texts == {'a markup comment', 'a template comment', 'the card keeps its height',
                         'a code comment'}, f"markup no-strings: wrong lines: {out!r}"


def test_extract_repo_text_reads_jsx_text():
    tsx = ("import React from 'react';\n"
           '\n'
           'const f = <T,>(x: T): T => x;\n'
           "const [q, setQ] = useState<string>('');\n"
           '\n'
           'export function Dialog({ open, n }: Props) {\n'
           '  // a code comment\n'
           '  if (n < 3 && open) {\n'
           '    return (\n'
           '      <>\n'
           '        <h2 className="Big Thing">Don\'t close the kitty</h2>\n'
           '        <button aria-label="Close the dialog" title={\'Close\'}'
           ' onClick={() => alert(\'Saved the expense to the kitty.\')}>\n'
           '          {/* a JSX comment */}\n'
           '          Close\n'
           '        </button>\n'
           '        {open && <p>Nested text for users</p>}\n'
           "        <span>{n}{' changed '}</span>\n"
           '        <input placeholder={`Search ${n} beans`} />\n'
           '        <code>npm run build</code>\n'
           '      </>\n'
           '    );\n'
           '  }\n'
           '  return null;\n'
           '}\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'dialog.tsx', tsx)
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"jsx: rc={rc} err={err!r}"
        lines = {tuple(line.split(':', 2)[1:]) for line in out.splitlines()}
        expected = {
            ('7', 'a code comment'), ('11', ">Don't close the kitty<"),
            ('12', '"Close the dialog"'), ('12', "'Close'"), ('12', "'Saved the expense to the kitty.'"),
            ('13', 'a JSX comment'), ('14', '>Close<'), ('16', '>Nested text for users<'),
            ('17', "' changed '"), ('18', '`Search ${n} beans`'),
        }
        assert lines == expected, (f"jsx: missing {sorted(expected - lines)!r}, "
                                   f"unexpected {sorted(lines - expected)!r}")
        rc, out, err = run('extract_repo_text.py', d, '--no-strings')
        texts = {line.split(':', 2)[2] for line in out.splitlines()}
        assert texts == {'a code comment', 'a JSX comment'}, f"jsx no-strings: wrong lines: {out!r}"


def test_extract_repo_text_reads_text_keys_catalogs_and_features():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'menu.ts', "const items = [{ path: '/users', label: 'Manage users', icon: 'group' }];\n"
                                   "if (item.label === 'Users') { go(); }\n")
        write(Path(d) / 'Api.kt', '@Operation(summary = "Delete a user.", operationId = "deleteUserById")\n')
        (Path(d) / 'src' / 'i18n').mkdir(parents=True)
        write(Path(d) / 'src' / 'i18n' / 'en.json', '{\n  "login.button": "Sign in",\n  "count": "{{n}}"\n}\n')
        write(Path(d) / 'package.json', '{\n  "description": "A tool that reads the whole repository."\n}\n')
        write(Path(d) / 'site.webmanifest', '{\n  "name": "Campus Coffee",\n  "theme_color": "#ffffff",\n'
                                            '  "start_url": "index.html"\n}\n')
        write(Path(d) / 'counting.feature', 'Feature: Counting coffees\n  A user adds a coffee.\n')
        write(Path(d) / 'eslint.config.js', '// ESLint config, generated by `ng add` and then tuned by hand.\n'
                                            'module.exports = {};\n')
        rc, out, err = run('extract_repo_text.py', d)
        assert rc == 0, f"text keys: rc={rc} err={err!r}"
        lines = {tuple(line.split(':', 2)) for line in out.splitlines()}
        expected = {
            ('menu.ts', '1', "'Manage users'"), ('Api.kt', '1', '"Delete a user."'),
            ('src/i18n/en.json', '2', '"Sign in"'), ('site.webmanifest', '2', '"Campus Coffee"'),
            ('counting.feature', '1', 'Feature: Counting coffees'), ('counting.feature', '2', '  A user adds a coffee.'),
            ('eslint.config.js', '1', 'ESLint config, generated by `ng add` and then tuned by hand.'),
        }
        assert lines == expected, (f"text keys: missing {sorted(expected - lines)!r}, "
                                   f"unexpected {sorted(lines - expected)!r}")
        assert 'generated' not in err, f"text keys: a hand-tuned file was skipped as generated: {err!r}"


def test_extract_repo_text_no_strings_flag():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'app.py', 'print("Could not open the session folder.")  # a note\n')
        rc, out, err = run('extract_repo_text.py', d, '--no-strings')
        assert rc == 0, f"no-strings: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'a note' in text, f"no-strings: comment missing: {out!r}"
        assert 'session folder' not in text, f"no-strings: string extracted: {out!r}"
        assert '0 string literal(s)' in err, f"no-strings: summary count wrong: {err!r}"


def test_extract_repo_text_exclude_patterns():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'README.md', 'project prose\n')
        write(Path(d) / 'CHANGELOG.md', 'record prose\n')
        (Path(d) / 'data').mkdir()
        write(Path(d) / 'data' / 'collected.md', 'collected prose\n')
        rc, out, err = run('extract_repo_text.py', d, '--exclude=data/*', '--exclude=CHANGELOG.md')
        assert rc == 0, f"exclude: rc={rc} err={err!r}"
        assert _scan_paths(out) == {'README.md'}, f"exclude: wrong files: {out!r}"
        rc, out, err = run('extract_repo_text.py', d, '--exclude=')
        assert rc == 2 and 'usage' in err, f"exclude: empty pattern accepted: rc={rc} err={err!r}"


# ---------- the glossary scripts ----------

GLOSSARY_SKILLS = ('write-glossary', 'check-glossary', 'convert-glossary', 'write-repo-glossary', 'check-repo-glossary', 'convert-repo-glossary')

GLOSSARY_FORMAT = (
    '# Glossary\n\n'
    'This glossary covers `docs/`. A source that starts with "Proposed" marks an inferred definition.\n\n'
    '## Builds\n\n'
    '| Term | Definition | Code | Source |\n'
    '|---|---|---|---|\n'
    '| bundle | The archive that the server installs. | `Bundle` | `README.md:4`, "the archive" |\n\n'
    '## Deprecated terms\n\n'
    '| Deprecated term | Preferred term | Scope and reason |\n'
    '|---|---|---|\n'
    '| artifact, package | bundle | For the archive. |\n'
    '| dev build | test build | One name for the build. |\n'
    '| VM | production server | The machine. |\n'
)


def _run_stdin(script, text, *args):
    cmd = [PYTHON, str(SCRIPTS / script)] + list(args)
    result = subprocess.run(cmd, input=text, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


def _glossary_rows(out):
    return [line.split('\t') for line in out.split('\n') if line]


def test_find_deprecated_terms_matches_the_table_of_deprecated_terms():
    doc = ('We build one artifact per plugin.\n'
           'Two artifacts are built.\n'
           'The key `artifact` names it in code.\n'
           'The dev\n'
           'build runs nightly.\n'
           'The vm stays lowercase, and the packaged file is fine.\n'
           'The VM is down.\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', GLOSSARY_FORMAT)
        write(Path(d) / 'doc.md', doc)
        rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'GLOSSARY.md'),
                           str(Path(d) / 'doc.md'), str(Path(d) / 'GLOSSARY.md'))
        assert rc == 0, f"glossary: rc={rc} err={err!r}"
        found = {(row[0].rsplit(':', 1)[1], row[1], row[2]) for row in _glossary_rows(out)}
        assert found == {('1', 'artifact', 'bundle'), ('2', 'artifact', 'bundle'),
                         ('4', 'dev build', 'test build'), ('7', 'VM', 'production server')}, \
            f"glossary: wrong warnings: {sorted(found)!r}"
        assert 'GLOSSARY.md:' not in out, f"glossary: the glossary itself was listed: {out!r}"
        assert '4 finding(s) in 1 file(s)' in err, f"glossary: summary wrong: {err!r}"


def test_find_deprecated_terms_reads_other_formats():
    old = ('# Glossary\n\n'
           '- **user**: A person who drinks coffee.\n'
           '  Avoid: member, drinker.\n\n'
           '| Do not use | Use instead | Why |\n|---|---|---|\n'
           '| **scaffold**, **framework** | harness | One name. |\n\n'
           '| Retired | Write instead | Why |\n|---|---|---|\n'
           '| "ledger" for the capture bookkeeping | "the tracking files" | Plain words. |\n\n'
           '| Avoid | Use instead | Scope and reason |\n|---|---|---|\n'
           '| conversation, for the messages of an email exchange | thread | Another sense. |\n'
           '| setting, level (for the value of a degree of freedom) | value | One word. |\n\n'
           '| Draft wording | Assessment | Treatment |\n|---|---|---|\n'
           '| Trust--productivity paradox | Undefined. | Removed from the title. |\n\n'
           '- **sign in**: To open a session with a password.\n'
           '  Avoid: log in, login (for the act).\n\n'
           '| Retired | Use instead |\n|---|---|\n'
           '| member | all users |\n'
           '| 2fa | two-factor authentication |\n\n'
           '- **two-factor authentication**: A second factor.\n'
           '  Avoid: 2FA.\n')
    scan = ('doc.md:1:the trust-productivity paradoxes\n'
            'doc.md:2:the ai-slop skill\n'
            'doc.md:3:A member uses 2fa.\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', old + '\n| Avoid | Use instead |\n|---|---|\n| ai | AI |\n')
        rc, out, err = _run_stdin('find_deprecated_terms.py', scan, str(Path(d) / 'GLOSSARY.md'), f'--root={d}', '--counts')
        assert rc == 0 and '13 deprecated term(s)' in err, f"older formats: rc={rc} err={err!r}"
        assert _glossary_rows(out) == [
            ['1', '1', '2fa', 'two-factor authentication', ''],
            ['1', '1', 'member', 'user / all users', ''],
            ['1', '1', 'Trust--productivity paradox', 'Removed from the title.', 'Undefined.'],
            ['0', '0', 'drinker', 'user', ''],
            ['0', '0', 'scaffold', 'harness', 'One name.'],
            ['0', '0', 'framework', 'harness', 'One name.'],
            ['0', '0', 'ledger', '"the tracking files"', '"ledger" for the capture bookkeeping; Plain words.'],
            ['0', '0', 'conversation', 'thread',
             'conversation, for the messages of an email exchange; Another sense.'],
            ['0', '0', 'setting', 'value', 'setting, level (for the value of a degree of freedom); One word.'],
            ['0', '0', 'level', 'value', 'setting, level (for the value of a degree of freedom); One word.'],
            ['0', '0', 'log in', 'sign in', 'log in, login (for the act)'],
            ['0', '0', 'login', 'sign in', 'log in, login (for the act)'],
            ['0', '0', 'ai', 'AI', '']], f"older formats: wrong findings: {out!r}"


def test_find_deprecated_terms_reads_extract_repo_text_output_from_stdin():
    scan = ('GLOSSARY.md:12:| artifact, package | bundle | For the archive. |\n'
            'CHANGELOG.md:3:Renamed the artifact.\n'
            'docs/build.md:8:Each package is signed.\n'
            'src/app.py:20:"Uploading the artifact."\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', GLOSSARY_FORMAT)
        rc, out, err = _run_stdin('find_deprecated_terms.py', scan, str(Path(d) / 'GLOSSARY.md'),
                                  f'--root={d}', '--exclude=CHANGELOG.md')
        assert rc == 0, f"stdin: rc={rc} err={err!r}"
        paths = [row[0] for row in _glossary_rows(out)]
        assert paths == ['docs/build.md:8', 'src/app.py:20'], f"stdin: wrong findings: {out!r}"
        rc, out, err = _run_stdin('find_deprecated_terms.py', scan, str(Path(d) / 'GLOSSARY.md'),
                                  f'--root={d}', '--counts')
        assert rc == 0, f"counts: rc={rc} err={err!r}"
        assert _glossary_rows(out) == [['2', '2', 'artifact', 'bundle', 'For the archive.'],
                                       ['1', '1', 'package', 'bundle', 'For the archive.'],
                                       ['0', '0', 'dev build', 'test build', 'One name for the build.'],
                                       ['0', '0', 'VM', 'production server', 'The machine.']], \
            f"counts: wrong findings: {out!r}"


def test_find_deprecated_terms_skips_terms_and_identifier_references():
    glossary = ('# Glossary\n\n'
                '| Term | Definition | Code | Source |\n|---|---|---|---|\n'
                '| login name | The name that an admin signs in with. | `login` | Proposed, `a.kt:2` |\n'
                '| bean purchase (purchase of beans) | An expense for beans. | | Proposed, `a.kt:4` |\n\n'
                '## Deprecated terms\n\n'
                '| Deprecated term | Preferred term | Scope and reason |\n|---|---|---|\n'
                '| login | sign-in | For the act. |\n'
                '| purchase | expense | Except for a bean purchase. |\n'
                '| value | score | For the number. |\n')
    kotlin = ('/**\n'
              ' * Checks the login name and the [value].\n'
              ' * Each login is logged.\n'
              ' * A bean purchase is fine.\n'
              ' * A purchase is not.\n'
              ' */\n')
    typescript = ('/** Reads the {@link Score.value} once. */\n'
                  'const m = `Your login failed`;\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', glossary)
        write(Path(d) / 'a.kt', kotlin)
        write(Path(d) / 'b.ts', typescript)
        rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'GLOSSARY.md'),
                           str(Path(d) / 'a.kt'), str(Path(d) / 'b.ts'))
        assert rc == 0, f"terms: rc={rc} err={err!r}"
        found = {(Path(row[0].rsplit(':', 1)[0]).name, row[0].rsplit(':', 1)[1], row[1])
                 for row in _glossary_rows(out)}
        assert found == {('a.kt', '3', 'login'), ('a.kt', '5', 'purchase'), ('b.ts', '2', 'login')}, \
            f"terms: wrong warnings: {sorted(found)!r}"
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', '# G\n\n| Deprecated term | Preferred term | Scope and reason |\n'
                                      '|---|---|---|\n'
                                      '| My Coffee | landing page | My Coffee (with a capital C) |\n')
        rc, out, err = _run_stdin('find_deprecated_terms.py', 'doc.md:1:Open My Coffee.\ndoc.md:2:Open My coffee.\n',
                                  str(Path(d) / 'GLOSSARY.md'), f'--root={d}')
        assert [row[0] for row in _glossary_rows(out)] == ['doc.md:1'], \
            f"glossary: a term deprecated in its capitals matched another spelling: {out!r}"


def test_find_terms_listed_as_deprecated():
    """A glossary term is never also a deprecated term, in the format and in
    the older list format: find_terms_listed_as_deprecated.py lists the line
    that lists it, find_deprecated_terms.py leaves the term out and names it,
    and every glossary skill runs find_terms_listed_as_deprecated.py."""
    table = ('# Glossary\n\n'
             '| Term | Definition | Code | Source |\n|---|---|---|---|\n'
             '| rating | One score of a bean. | `Rating` | Proposed, `doc.md:1` |\n'
             '| score | The number of a rating. | `value` | Proposed, `doc.md:1` |\n'
             '| SYSTEM | The reserved actor. | | Proposed, `doc.md:2` |\n\n'
             '## Deprecated terms\n\n'
             '| Deprecated term | Preferred term | Scope and reason |\n|---|---|---|\n'
             '| rating | score | For the number. |\n'
             '| system | SYSTEM | In lowercase, as the actor. |\n'
             '| value | score | In prose. |\n')
    entries = ('# Glossary\n\n'
               '- **ratings**: The summary of the ratings of each bean.\n'
               '- **score**: The number of a rating.\n'
               '  Avoid: value (in prose), rating (for the number).\n')
    doc = 'A rating of 5 is the best value.\nThe system wrote it, and SYSTEM is the actor.\n'
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'doc.md', doc)
        for name, glossary, line in (('table', table, '13'), ('entries', entries, '5')):
            write(Path(d) / 'GLOSSARY.md', glossary)
            rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'GLOSSARY.md'), str(Path(d) / 'doc.md'))
            words = {row[1] for row in _glossary_rows(out)}
            assert rc == 0 and 'the term "rating" as deprecated' in err, \
                f"{name}: term listed as deprecated not named: rc={rc} err={err!r}"
            assert 'rating' not in words and 'value' in words, f"{name}: wrong warnings: {out!r}"
            rc, out, err = run('find_terms_listed_as_deprecated.py', str(Path(d) / 'GLOSSARY.md'))
            rows = [(row[0].rsplit(':', 1)[1], row[1], row[2]) for row in _glossary_rows(out)]
            assert rc == 0 and rows == [(line, 'term-listed-as-deprecated', 'rating')] \
                and '1 finding(s) [term-listed-as-deprecated=1]' in err, f"{name}: rc={rc} out={out!r} err={err!r}"
        write(Path(d) / 'GLOSSARY.md', table)
        rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'GLOSSARY.md'), str(Path(d) / 'doc.md'))
        system = [row[0] for row in _glossary_rows(out) if row[1] == 'system']
        assert len(system) == 1 and system[0].endswith(':2') and '"system"' not in err, \
            f"lowercase: system matched SYSTEM or conflicted with it: {out!r} {err!r}"
        write(Path(d) / 'GLOSSARY.md', GLOSSARY_FORMAT)
        rc, out, err = run('find_terms_listed_as_deprecated.py', str(Path(d) / 'GLOSSARY.md'))
        assert rc == 0 and not out and '0 finding(s)' in err, f"format example: rc={rc} err={err!r}"
        rc, out, err = run('find_terms_listed_as_deprecated.py', str(Path(d) / 'GLOSSARY.md'), '--counts')
        assert rc == 2 and 'usage: find_terms_listed_as_deprecated.py' in err, f"usage: rc={rc} err={err!r}"
    for name in GLOSSARY_SKILLS:
        text = (SCRIPTS.parent / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        assert 'find_terms_listed_as_deprecated.py" <glossary>' in text, \
            f"{name}: does not scan the glossary for terms listed as deprecated"
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', '# G\n\n| Deprecated term | Preferred term | Scope and reason |\n'
                                      '|---|---|---|\n'
                                      '| fund, the fund (as nouns, not the verb in "fund the kitty") | budget | x |\n')
        rc, out, err = _run_stdin('find_deprecated_terms.py', 'doc.md:1:We fund the kitty from the fund.\n',
                                  str(Path(d) / 'GLOSSARY.md'), f'--root={d}')
        words = sorted(row[1] for row in _glossary_rows(out))
        assert words == ['fund', 'the fund'] and '2 deprecated term(s)' in err, \
            f"a quotation in a parenthetical sense was read as a term: {out!r} {err!r}"


def definition_rows(glossary, scripts):
    """Return the (term, kind) pairs of the findings of the scripts for a
    glossary, and the stderr of the first script."""
    found, first = set(), None
    for script in scripts:
        rc, out, err = run(script, str(glossary))
        assert rc == 0, f"{script}: rc={rc} err={err!r}"
        found |= {(row[2], row[1]) for row in _glossary_rows(out)}
        first = err if first is None else first
    return found, first


DEFINITION_DETECTORS = ('find_leading_articles.py', 'find_definitions_with_several_sentences.py',
                    'find_circular_definitions.py', 'find_negative_definitions.py')
TERM_CHECK_DETECTORS = ('find_unknown_verdicts.py', 'find_verdicts_without_evidence.py',
                    'find_quotes_without_the_term.py', 'find_coined_label_mismatches.py')


def test_definition_detectors_list_deficient_definitions():
    """The definition detectors list the definitions that a pattern marks as
    deficient under ISO 704, in the format and in the older list format,
    ignore a term inside a longer term and the text after "Note:", and pass the
    example of the format. The glossary skills that write or convert a
    glossary run them."""
    table = ('# Glossary\n\n'
             '| Term | Definition | Code | Source |\n|---|---|---|---|\n'
             '| bundle | archive that the server installs. | | Proposed, `a.md:1` |\n'
             '| release tag | signed git tag of a release. Note: Write the tag. | | Proposed, `a.md:2` |\n'
             '| release | published version, made up of its release tag and its bundle. | | Proposed, `a.md:3` |\n'
             '| undo | reversal of a coffee that the user did not undo. | | Proposed, `a.md:4` |\n'
             '| deciduous tree | tree other than an evergreen tree. | | Proposed, `a.md:5` |\n'
             '| test build | A bundle built from changes. It cannot be released. | | Proposed, `a.md:6` |\n'
             '| guest | a non-member of the kitty. | | Proposed, `a.md:7` |\n')
    entries = ('# Glossary\n\n'
               '- **undo**: The reversal of a coffee that the user did not undo.\n'
               '  Avoid: cancel.\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', table)
        found, err = definition_rows(Path(d) / 'GLOSSARY.md', DEFINITION_DETECTORS)
        assert found == {
            ('release tag / release', 'circular-definition'), ('undo', 'circular-definition'),
            ('deciduous tree', 'negative-definition'),
            ('test build', 'leading-article'), ('test build', 'definition-with-several-sentences'),
            ('guest', 'leading-article'), ('guest', 'negative-definition')}, f"table: {found!r} {err!r}"
        assert '7 definition(s); 2 finding(s) [leading-article=2]' in err, f"table: summary: {err!r}"
        write(Path(d) / 'GLOSSARY.md', entries)
        found, err = definition_rows(Path(d) / 'GLOSSARY.md', DEFINITION_DETECTORS)
        assert found == {('undo', 'leading-article'), ('undo', 'circular-definition')}, f"entries: {found!r} {err!r}"
        fmt = (SCRIPTS.parent / 'shared' / 'glossary-format.md').read_text(encoding='utf-8')
        example = fmt[fmt.index('## Example'):]
        write(Path(d) / 'GLOSSARY.md', example[example.index('```markdown\n') + len('```markdown\n'):example.rindex('```')])
        found, err = definition_rows(Path(d) / 'GLOSSARY.md', DEFINITION_DETECTORS)
        assert not found, f"format example: {found!r}"
    for name in GLOSSARY_SKILLS:
        text = (SCRIPTS.parent / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        assert all(s.removesuffix('.py') in text for s in DEFINITION_DETECTORS) and 'G.definition-form' in text, \
            f"{name}: does not check the definitions"


def _format_example():
    fmt = (SCRIPTS.parent / 'shared' / 'glossary-format.md').read_text(encoding='utf-8')
    example = fmt[fmt.index('## Example'):]
    return example[example.index('```markdown\n') + len('```markdown\n'):example.rindex('```')]


def test_term_check_detectors_check_the_source_cells():
    """The term check detectors read the verdict after "Term check:" in the
    Source cell of each entry, count a cell without the label as
    unchecked, and list each cell that does not have the form of its verdict.
    The example of the format passes, and every glossary skill runs the
    detectors."""
    link = '[Guide, section 2](https://example.org/guide#s2)'
    rows = [
        ('bundle', f'`a.md:1`, "the archive". Term check: established, {link}, "Two bundles are archives."'),
        ('release', 'Proposed, `a.md:2`'),
        ('release tag', 'Proposed, `a.md:3`. Term check: unchecked.'),
        ('test build', 'Coined: The guide names only builds of a commit. Defined in `a.md:4`, "a test build". '
                       'Term check: not established.'),
        ('snapshot', '`a.md:5`. Term check: established, "A snapshot is a build."'),
        ('dev bundle', f'`a.md:6`. Term check: narrower, {link}, "A bundle for developers."'),
        ('Global South (GS)', f'`a.md:7`. Term check: broader, {link}, "The GS countries."'),
        ('nightly', '`a.md:8`. Term check: maybe.'),
        ('hotfix', '`a.md:9`. Term check: not established.'),
        ('patch', f'Coined: No guide uses it. Term check: established, {link}, "A patch is a change."'),
        ('preview', 'Proposed, `a.md:11`. Coined: No guide uses it. Term check: not established.'),
    ]
    table = ('# Glossary\n\n'
             '| Term | Definition | Source |\n|---|---|---|\n'
             + ''.join(f'| {term} | build of a kind. | {source} |\n' for term, source in rows))
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', table)
        rows = set()
        for script in TERM_CHECK_DETECTORS:
            rc, out, err = run(script, str(Path(d) / 'GLOSSARY.md'))
            assert rc == 0, f"{script}: rc={rc} err={err!r}"
            rows |= {(row[2], row[1], row[0].rsplit(':', 1)[1]) for row in _glossary_rows(out)}
        assert rows == {
            ('snapshot', 'verdict-without-evidence', '9'), ('dev bundle', 'quote-without-the-term', '10'),
            ('Global South', 'quote-without-the-term', '11'), ('nightly', 'unknown-verdict', '12'),
            ('hotfix', 'coined-label-mismatch', '13'), ('patch', 'coined-label-mismatch', '14'),
            ('preview', 'coined-label-mismatch', '15')}, f"table: {sorted(rows)!r}"
        rc, out, err = run('find_unknown_verdicts.py', str(Path(d) / 'GLOSSARY.md'))
        assert ('11 term(s) with a Source cell (established 3, narrower 1, broader 1, '
                'not established 3, unchecked 2); 1 finding(s) [unknown-verdict=1]' in err), f"table: summary: {err!r}"
        write(Path(d) / 'GLOSSARY.md', _format_example())
        rc, out, err = run('find_unknown_verdicts.py', str(Path(d) / 'GLOSSARY.md'))
        assert rc == 0 and not out and ('6 term(s) with a Source cell (established 3, narrower 0, '
                                        'broader 1, not established 0, unchecked 2)' in err), \
            f"format example: rc={rc} {out!r} {err!r}"
        for script in TERM_CHECK_DETECTORS[1:]:
            rc, out, err = run(script, str(Path(d) / 'GLOSSARY.md'))
            assert rc == 0 and not out, f"format example: {script}: rc={rc} {out!r} {err!r}"
        assert 'example.org' not in _format_example(), "format example: cites a made-up source"
        write(Path(d) / 'GLOSSARY.md', '# Glossary\n\n- **bundle**: The archive.\n  Source: `a.md:1`\n')
        rc, out, err = run('find_unknown_verdicts.py', str(Path(d) / 'GLOSSARY.md'))
        assert rc == 0 and not out and '0 term(s) with a Source cell' in err, f"list format: rc={rc} {err!r}"
    fmt = (SCRIPTS.parent / 'shared' / 'glossary-format.md').read_text(encoding='utf-8')
    assert '\n## Term check\n' in fmt and '`Term check:`' in fmt, "glossary-format.md: no section Term check"
    for name in GLOSSARY_SKILLS:
        text = (SCRIPTS.parent / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        assert all(s.removesuffix('.py') in text for s in TERM_CHECK_DETECTORS), \
            f"{name}: does not run the term check"


def test_glossary_scripts_exit_codes():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', '# Glossary\n\nNo table of deprecated terms.\n')
        write(Path(d) / 'doc.md', 'An artifact.\n')
        rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'GLOSSARY.md'), str(Path(d) / 'doc.md'))
        assert rc == 0 and not out and 'does not list deprecated terms' in err, f"no table: rc={rc} err={err!r}"
        rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'missing.md'))
        assert rc == 2, f"missing glossary: rc={rc} err={err!r}"
        write(Path(d) / 'GLOSSARY.md', GLOSSARY_FORMAT)
        rc, out, err = run('find_deprecated_terms.py', str(Path(d) / 'GLOSSARY.md'), str(Path(d) / 'missing.md'))
        assert rc == 2 and 'cannot read any of the 1 file(s)' in err, f"unreadable files: rc={rc} err={err!r}"
        rc, out, err = run('find_deprecated_terms.py')
        assert rc == 2 and 'usage' in err, f"no arguments: rc={rc} err={err!r}"
        for script in ('find_terms_listed_as_deprecated.py',) + DEFINITION_DETECTORS + TERM_CHECK_DETECTORS:
            rc, out, err = run(script)
            assert rc == 2 and f'usage: {script}' in err, f"{script}: no arguments: rc={rc} err={err!r}"
            rc, out, err = run(script, str(Path(d) / 'missing.md'))
            assert rc == 2 and 'cannot read' in err, f"{script}: missing glossary: rc={rc} err={err!r}"


def test_glossary_format_example_parses():
    """The example in shared/glossary-format.md is the reference for the
    column Deprecated term, so find_deprecated_terms.py reads it exactly, and
    the glossary skills point to the format instead of repeating it."""
    fmt = (SCRIPTS.parent / 'shared' / 'glossary-format.md').read_text(encoding='utf-8')
    example = fmt[fmt.index('## Example'):]
    example = example[example.index('```markdown\n') + len('```markdown\n'):example.rindex('```')]
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'GLOSSARY.md', example)
        rc, out, err = _run_stdin('find_deprecated_terms.py', '', str(Path(d) / 'GLOSSARY.md'), f'--root={d}', '--counts')
        assert rc == 0, f"format example: rc={rc} err={err!r}"
        rows = [row[2:] for row in _glossary_rows(out)]
    assert [(word, use) for word, use, _ in rows] == [
        ('artifact', 'bundle'), ('package', 'bundle'), ('ship', 'publish'), ('shipping', 'publish')], rows
    assert rows[0][2] == 'For the archive. "Package" remains correct for a Go package.', rows
    for name in GLOSSARY_SKILLS:
        text = (SCRIPTS.parent / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        assert '../../shared/glossary-format.md' in text, f"{name}: does not point to the format"
        assert '| Deprecated term | Preferred term |' not in text, f"{name}: repeats the format"
    rc, out, err = run('lint_markdown.py', str(SCRIPTS.parent / 'shared' / 'glossary-format.md'))
    assert rc == 0, f"glossary-format.md: lint rc={rc} out={out!r} err={err!r}"


# ---------- verify_references.py ----------

sys.path.insert(0, str(SCRIPTS))
import verify_references as vref  # noqa: E402


class FakeScholarlyWeb:
    """CrossRef and doi.org for verify_references.py: the CrossRef works by
    DOI, the CSL JSON records of doi.org by DOI, and the works that a CrossRef
    search returns, as a list or as a function of the query. A DOI that
    neither holds answers 404, and with `down`, no request reaches a server.
    `requests` holds each request in its order."""

    def __init__(self, works=(), csl=None, search=(), down=False):
        self.works = {work['DOI'].lower(): work for work in works}
        self.csl = {doi.lower(): record for doi, record in (csl or {}).items()}
        self.search, self.down, self.requests = search, down, []

    def __call__(self, req):
        import json
        import urllib.error
        import urllib.parse
        self.requests.append(req)
        if self.down:
            raise urllib.error.URLError('network unreachable')
        url = urllib.parse.urlsplit(req.full_url)
        if url.netloc == 'api.crossref.org' and url.path.startswith('/works/'):
            work = self.works.get(urllib.parse.unquote(url.path[len('/works/'):]).lower())
            if work is not None:
                return FakeResponse(json.dumps({'message': work}).encode())
        elif url.netloc == 'api.crossref.org':
            query = urllib.parse.parse_qs(url.query)['query.bibliographic'][0]
            items = self.search(query) if callable(self.search) else list(self.search)
            return FakeResponse(json.dumps({'message': {'items': items}}).encode())
        elif url.netloc == 'doi.org' and req.get_header('Accept') == 'application/vnd.citationstyles.csl+json':
            record = self.csl.get(urllib.parse.unquote(url.path[1:]).lower())
            if record is not None:
                return FakeResponse(json.dumps(record).encode())
        raise urllib.error.HTTPError(req.full_url, 404, 'Not Found', {}, None)

    def hosts(self):
        return [req.full_url.split('/')[2] for req in self.requests]


def _work(doi, title, venue, *years):
    """A CrossRef work. The first year is its issue date, and a second year
    is its print date."""
    work = {'DOI': doi, 'title': [title], 'container-title': [venue]}
    for field, year in zip(('issued', 'published-print'), years):
        work[field] = {'date-parts': [[year]]}
    return work


def _verify(bib, web, *args, dblp=None, sleeps=None):
    """Run verify_references.py in this process on the BibTeX text `bib`,
    with `web` in place of the network and without a wait, and with the DBLP
    database `dblp` or none. Return the exit code, the verdict and the detail
    of each flagged entry by its key, and stderr. `sleeps` receives each wait
    in seconds."""
    import contextlib
    import io
    out, err = io.StringIO(), io.StringIO()
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'refs.bib'
        write(path, bib)
        saved = vref.urllib.request.urlopen, vref.time.sleep
        vref.urllib.request.urlopen = lambda req, timeout=None: web(req)
        vref.time.sleep = sleeps.append if sleeps is not None else (lambda seconds: None)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = vref.main(['verify_references.py', str(path), '--dblp',
                                str(dblp or Path(d) / 'no-dblp.db'), *args])
        finally:
            vref.urllib.request.urlopen, vref.time.sleep = saved
    verdicts = {}
    for line in out.getvalue().splitlines():
        key, verdict, detail = line.split('\t', 2)
        verdicts[key] = (verdict, detail)
    return rc, verdicts, err.getvalue()


def test_verify_references_compares_an_entry_with_the_record_of_its_doi():
    # An entry with a DOI that resolves is compared with the record: its title, its
    # year, and its venue, where ICSE matches the name of the conference. An
    # entry that matches is not printed. A DOI that neither CrossRef nor
    # doi.org resolves is reported.
    bib = ('@inproceedings{same,\n  title = {A Study of Code Review},\n  author = {Smith, Jane},\n'
           '  booktitle = {ICSE},\n  year = {2020},\n  doi = {10.1/same}\n}\n'
           '@inproceedings{title, title = {Totally Different Work}, year = 2020, doi = {10.1/title}}\n'
           '@article{year, title = "A Study of Code Review", year = 2019, doi = {10.1/year}}\n'
           '@inproceedings{venue, title = {A Study of Code Review}, booktitle = {NeurIPS},\n'
           '  year = {2020}, doi = {10.1/venue}}\n'
           '@misc{gone, title = {A Study of Code Review}, doi = {10.1/gone}}\n')
    web = FakeScholarlyWeb(works=[
        _work(f'10.1/{key}', 'A Study of Code Review',
              'Proceedings of the 42nd International Conference on Software Engineering', 2020)
        for key in ('same', 'title', 'year', 'venue')])
    rc, verdicts, err = _verify(bib, web)
    assert rc == 0, (rc, err)
    assert {key: v[0] for key, v in verdicts.items()} == {
        'title': 'title-mismatch', 'year': 'year-mismatch', 'venue': 'venue-mismatch',
        'gone': 'doi-not-found'}, verdicts
    assert 'checked 5 reference(s), 4 flagged' in err, err


def test_verify_references_accepts_any_recorded_year_and_venue_abbreviations():
    # A year matches either year that CrossRef records. An abbreviation of a
    # venue matches its long form, the initialism of its words, and an
    # abbreviated form with periods, in either direction. Each entry gets its
    # own verdict, also when an earlier entry has the same DOI, and each DOI
    # is requested once.
    tosem = 'ACM Transactions on Software Engineering and Methodology'
    web = FakeScholarlyWeb(works=[
        _work('10.1/emse', 'A Study of Code Review', 'Empirical Software Engineering', 2021, 2022),
        _work('10.1/tosem', 'A Study of Code Review', tosem, 2021),
        _work('10.1/short', 'A Study of Code Review', 'Empir. Softw. Eng.', 2021),
        _work('10.1/neurips', 'A Study of Code Review', 'NeurIPS', 2024)])
    bib = ''.join(f'@article{{{key}, title = {{A Study of Code Review}}, journal = {{{venue}}},\n'
                  f'  year = {{{year}}}, doi = {{{doi}}}}}\n' for key, venue, year, doi in (
                      ('online', 'EMSE', 2021, '10.1/emse'), ('print', 'EMSE', 2022, '10.1/emse'),
                      ('earlier', 'EMSE', 2019, '10.1/emse'), ('initialism', 'TOSEM', 2021, '10.1/tosem'),
                      ('periods', 'Empirical Software Engineering', 2021, '10.1/short'),
                      ('long', 'Advances in Neural Information Processing Systems', 2024, '10.1/neurips'),
                      ('other', 'NeurIPS', 2021, '10.1/tosem')))
    rc, verdicts, err = _verify(bib, web)
    assert rc == 0 and {key: v[0] for key, v in verdicts.items()} == {
        'earlier': 'year-mismatch', 'other': 'venue-mismatch'}, (verdicts, err)
    assert web.hosts() == ['api.crossref.org'] * 4, web.hosts()


def test_verify_references_looks_up_a_title_without_a_doi():
    # An entry without a DOI is compared with the CrossRef work of its title.
    # A title that CrossRef does not hold is `not-found` when the local DBLP
    # database does not hold it either, and `unchecked` without a database,
    # since DBLP was not searched. An entry without a DOI and a title is not
    # looked up.
    bib = ('@inproceedings{known, title = {A Study of Code Review}, year = {2020}}\n'
           '@misc{unknown, title = {An Unmatched Unique Title}}\n@misc{empty, note = {x}}\n')
    web = FakeScholarlyWeb(search=[_work('10.1/x', 'A Study of Code Review', 'ICSE', 2020)])
    rc, verdicts, err = _verify(bib, web)
    assert rc == 0 and set(verdicts) == {'unknown', 'empty'}, (verdicts, err)
    assert verdicts['unknown'][0] == 'unchecked' and 'DBLP was not checked' in verdicts['unknown'][1], verdicts
    assert verdicts['empty'] == ('unchecked', 'no doi or title'), verdicts
    with tempfile.TemporaryDirectory() as d:
        rc, verdicts, err = _verify(bib, web, dblp=build_dblp_fixture(d))
    assert rc == 0 and verdicts['unknown'][0] == 'not-found' and 'known' not in verdicts, (verdicts, err)


def test_verify_references_reports_a_failed_lookup_as_unchecked_offline():
    # Without a network, an entry with a DOI and an entry with a title are
    # `unchecked-offline`, and the run exits 0. So is a CrossRef search that
    # answers without a list of results.
    bib = ('@article{doi, title = {A Study}, doi = {10.1/x}}\n'
           '@article{title, title = {A Study of Code Review}}\n')
    rc, verdicts, err = _verify(bib, FakeScholarlyWeb(down=True))
    assert rc == 0 and {key: v[0] for key, v in verdicts.items()} == {
        'doi': 'unchecked-offline', 'title': 'unchecked-offline'}, (verdicts, err)

    def no_list(req):
        return FakeResponse(b'{"message": {}}')
    rc, verdicts, err = _verify('@article{title, title = {A Study}}\n', no_list)
    assert rc == 0 and verdicts['title'][0] == 'unchecked-offline', (verdicts, err)


def test_verify_references_subprocess_unchecked_no_network():
    # An entry with neither DOI nor title is not looked up, so the script runs
    # fully offline and reports `unchecked`.
    with tempfile.TemporaryDirectory() as d:
        bib = Path(d) / 'refs.bib'
        write(bib, '@misc{nodata,\n  note = {placeholder}\n}\n')
        rc, out, err = run('verify_references.py', str(bib))
        assert rc == 0, f"rc={rc} err={err!r}"
        assert 'nodata\tunchecked' in out, f"out={out!r}"
        assert 'checked 1 reference' in err, f"err={err!r}"


def test_verify_references_all_unreadable_exits_2():
    # An unreadable bib file is distinct from "offline". There is nothing to
    # verify, so the run exits 2 rather than the offline-tolerant 0.
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('verify_references.py', str(Path(d) / 'missing.bib'))
        assert rc == 2, f"unreadable refs: rc={rc} err={err!r}"
        assert 'cannot read any of the 1 bib file(s)' in err, f"unreadable refs: message on the unreadable path missing: {err!r}"


def test_verify_references_partial_read_exits_0():
    # One readable bib (no DOI/title -> no network needed) plus one missing file
    # is partial success: exit 0. Guards against counting the paths given instead of the files read.
    with tempfile.TemporaryDirectory() as d:
        bib = Path(d) / 'refs.bib'
        write(bib, '@misc{nodata,\n  note = {placeholder}\n}\n')
        rc, out, err = run('verify_references.py', str(bib), str(Path(d) / 'gone.bib'))
        assert rc == 0, f"partial refs: rc={rc} err={err!r}"
        assert 'checked 1 reference' in err, f"partial refs: wrong count: {err!r}"


# ---------- structure of the rule sets ----------

RULE_SETS = ('rules-general.md', 'rules-scientific.md', 'rules-latex.md',
               'rules-economist.md', 'rules-ste.md')


def test_rule_sets_exist():
    """The rules ship as five rule sets plus a rationale doc. The old
    monolithic rules.md must be gone so nothing loads a stale path."""
    shared = SCRIPTS.parent / 'shared'
    for name in RULE_SETS + ('rules-rationale.md',):
        assert (shared / name).is_file(), f"missing rule set: {name}"
    assert not (shared / 'rules.md').exists(), \
        "rules.md still present; it was split into the files of the rule sets"


def test_rule_sets_lint_clean():
    """Each rule set and the rationale doc must pass the Markdown linter."""
    shared = SCRIPTS.parent / 'shared'
    for name in RULE_SETS + ('rules-rationale.md',):
        rc, out, err = run('lint_markdown.py', str(shared / name))
        assert rc == 0, f"{name}: lint rc={rc} out={out!r} err={err!r}"


def test_no_dangling_rules_md_references():
    """No first-party Markdown file except the changelog may reference the
    removed monolithic rules.md. The test matches the name only where no
    letter, digit, or hyphen comes before it, so that the names of the rule sets
    (rules-general.md) and of the core (writing-rules.md) do not match."""
    repo_root = SCRIPTS.parent.parent.parent
    stale = re.compile(r'(?<![\w-])rules\.md')
    offenders = [str(d.relative_to(repo_root)) for d in sorted(repo_root.rglob('*.md'))
                 if not {'_vendor', '.git', 'node_modules'} & set(d.parts) and d.name != 'CHANGELOG.md'
                 and stale.search(d.read_text(encoding='utf-8', errors='replace'))]
    assert not offenders, f"stale 'rules.md' references in: {offenders}"


# ---------- shared helper modules (parse_citations.py, parse_bib_entries.py) ----------

def test_parse_citations_iter_cite_calls():
    import parse_citations
    lines = [
        'A~\\cite{x}. % GROUNDING: "x"',
        'Cluster~\\cite{a, b, c}.',
        '% \\cite{ghost}',
        '\\citeauthor{styleonly} text',
        '\\nocite{ignore}',
    ]
    calls = [(c.command, c.keys) for c in parse_citations.iter_cite_calls(lines)]
    assert ('cite', ['x']) in calls, f"iter: x missing: {calls!r}"
    assert ('cite', ['a', 'b', 'c']) in calls, f"iter: cluster missing: {calls!r}"
    assert all('ghost' not in keys for _, keys in calls), f"iter: commented cite leaked: {calls!r}"
    assert not any(cmd == 'citeauthor' for cmd, _ in calls), f"iter: style-only leaked: {calls!r}"
    assert not any('ignore' in keys for _, keys in calls), f"iter: nocite leaked: {calls!r}"


def test_parse_citations_recognizes_plural_forms():
    import parse_citations
    calls = list(parse_citations.iter_cite_calls([
        r'See \textcites{aa}{bb} and \parencites{cc}{dd}.',
        r'Also \cites{ee} and \autocites{ff}{gg}.',
    ]))
    cmds = {c.command for c in calls}
    for plural in ('textcites', 'parencites', 'cites', 'autocites'):
        assert plural in cmds, f"plural form {plural} not recognized: {cmds!r}"
    keys = [k for c in calls for k in c.keys]
    assert {'aa', 'cc', 'ee', 'ff'} <= set(keys), f"plural first-group keys missing: {keys!r}"


def test_parse_citations_recognizes_grounding_comment_forms():
    import parse_citations
    grounded = [
        '% GROUNDING: "marker then quote"',
        '% GROUNDING: smith2020 -- "the form insert_grounding writes"',
        '% GROUNDING smith2020: "key before the colon"',
        '% GROUNDING DBLP:conf/icse/BanoGH25: "key with internal colons"',
        '%% GROUNDING foo: "double-percent still counts"',
    ]
    for c in grounded:
        assert parse_citations.is_grounding_comment(c), f"should be grounding: {c!r}"
    not_grounded = [
        '',
        '% a prose comment that merely mentions grounding the claim',
        '% TODO: add a grounding quote here',
        '% GROUNDINGS are plural and not the marker',
    ]
    for c in not_grounded:
        assert not parse_citations.is_grounding_comment(c), f"should NOT be grounding: {c!r}"
    # has_grounding credits the per-key form on the same line and the next line.
    assert parse_citations.has_grounding(
        ['A~\\cite{k}. % GROUNDING k: "x"'], 0, '% GROUNDING k: "x"'), "per-key same-line not credited"
    assert parse_citations.has_grounding(
        ['A~\\cite{k}.', '% GROUNDING k: "x"'], 0, ''), "per-key next-line not credited"


def test_insert_grounding_grounds_key_recognizes_per_key_form():
    # A comment in the per-key form (key before the colon), also with a DBLP
    # key that contains colons, grounds its key, so the script inserts a
    # comment only for the other key of the cluster.
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, '\\documentclass{article}\n\\begin{document}\n'
                   'Both agree~\\cite{alpha, DBLP:conf/icse/BanoGH25, beta}.\n'
                   '% GROUNDING alpha: "alpha quote"\n'
                   '% GROUNDING DBLP:conf/icse/BanoGH25: "dblp quote"\n'
                   '\\end{document}\n')
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        quotes = Path(d) / 'q.json'
        write(quotes, json.dumps({key: {'quote': f'{key} quote'}
                                  for key in ('alpha', 'DBLP:conf/icse/BanoGH25', 'beta')}))
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 0 and '2 already grounded' in err, f"per-key: rc={rc} err={err!r}"
        body = tex.read_text(encoding='utf-8')
        assert body.count('GROUNDING') == 3 and '% GROUNDING: beta -- "beta quote"' in body, body


def test_parse_bib_entries_iter_entries():
    import parse_bib_entries
    text = ('@string{ J = "Journal" }\n'
            '@article{k1, title={T}, author={A}, journal=J, year={2020}, doi={10.1/x}}\n')
    entries = list(parse_bib_entries.iter_entries(text))
    assert len(entries) == 1, f"iter_entries: @string not skipped: {entries!r}"
    key, etype, fields = entries[0]
    assert key == 'k1' and etype == 'article', f"iter_entries: head: {entries!r}"
    assert fields['title'] == 'T' and fields['doi'] == '10.1/x', f"iter_entries: fields: {fields!r}"


# ---------- extract_cites.py ----------

EXTRACT_TEX = (
    "\\documentclass{article}\n"
    "\\bibliography{refs}\n"
    "\\begin{document}\n"
    "Code review reduces defects~\\cite{smith2020}.\n"
    "As shown by \\citet{jones2019}, adoption is slow.\n"
    "A cluster of tools~\\cite{a, b, c}.\n"
    "% commented: \\cite{ghost}\n"
    "Per \\citeauthor{smith2020}, the effect holds.\n"
    "Already noted~\\cite{done2021}. % GROUNDING: done2021 -- \"x\"\n"
    "\\end{document}\n"
)
EXTRACT_BIB = (
    "@inproceedings{smith2020,\n"
    "  title = {A Study of Code Review},\n"
    "  author = {Smith, Jane},\n"
    "  booktitle = {ICSE},\n"
    "  year = {2020},\n"
    "  doi = {10.1145/1234.5678}\n}\n"
)


def test_extract_cites_basic():
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex', EXTRACT_TEX)
        write(Path(d) / 'refs.bib', EXTRACT_BIB)
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"extract: rc={rc} err={err!r}"
        data = json.loads(out)
        sites = data['sites']
        # 5 sites: smith \cite, jones \citet, a/b/c cluster, \citeauthor, done2021. ghost excluded.
        assert len(sites) == 5, f"extract: expected 5 sites, got {len(sites)}: {sites!r}"
        assert not any('ghost' in s['keys'] for s in sites), f"extract: commented cite leaked: {sites!r}"
        cluster = [s for s in sites if s['keys'] == ['a', 'b', 'c']]
        assert cluster and cluster[0]['groundable'], f"extract: cluster missing/not groundable: {sites!r}"
        author = [s for s in sites if s['command'] == 'citeauthor']
        assert author and author[0]['groundable'] is False, \
            f"extract: citeauthor should be non-groundable: {sites!r}"
        done = [s for s in sites if s['keys'] == ['done2021']]
        assert done and done[0]['grounded'] is True, f"extract: existing grounding not detected: {sites!r}"
        # by_key aggregates smith2020 across its \cite and \citeauthor sites
        assert len(data['by_key']['smith2020']['sites']) == 2, \
            f"extract: smith2020 should have 2 sites: {data['by_key']['smith2020']!r}"
        # metadata pulled from the .bib for used keys
        assert data['meta']['smith2020']['doi'] == '10.1145/1234.5678', f"extract: meta doi: {data['meta']!r}"
        assert 'Code Review' in data['meta']['smith2020']['title'], f"extract: meta title: {data['meta']!r}"
        assert 'extracted 5 cite site(s)' in err, f"extract: summary: {err!r}"


def test_extract_cites_follows_input():
    import json
    with tempfile.TemporaryDirectory() as d:
        sub = Path(d) / 'sections'
        sub.mkdir()
        write(Path(d) / 'main.tex',
              "\\documentclass{article}\n\\begin{document}\n\\input{sections/intro}\n\\end{document}\n")
        write(sub / 'intro.tex', "A claim~\\cite{deep2023}.\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"extract input: rc={rc} err={err!r}"
        data = json.loads(out)
        assert 'deep2023' in data['by_key'], f"extract input: \\input not followed: {data['by_key']!r}"
        site = data['sites'][0]
        assert site['file'].endswith('intro.tex') and site['line'] == 1, \
            f"extract input: wrong file/line for \\input-ed cite: {site!r}"


def test_extract_cites_no_root_exits_2():
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('extract_cites.py', d)
        assert rc == 2, f"extract no-root: rc={rc} out={out!r}"
        assert 'no LaTeX root' in err, f"extract no-root: err={err!r}"


def test_extract_cites_sentence_split_abbrev_aware():
    # "Fig." and "et al." do not end the claim of a citation, and the next
    # sentence is not part of it.
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex', '\\documentclass{article}\n\\begin{document}\n'
              'As Fig. 3 shows, Smith et al. (2020) found gains~\\cite{k}. The next claim follows.\n'
              '\\end{document}\n')
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"sentence split: rc={rc} err={err!r}"
        claims = [site['claim'] for site in json.loads(out)['sites']]
        assert claims == ['As Fig. 3 shows, Smith et al. (2020) found gains.'], claims


def test_extract_cites_claim_excludes_preamble_and_structure():
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex',
              "\\documentclass{article}\n\\usepackage{natbib}\n\\title{My Paper}\n\\author{Me}\n"
              "\\begin{document}\n\\maketitle\n\\section{Related Work}\n\\label{sec:related}\n"
              "Recent advances in deep learning have transformed the field~\\citep{lecun2015}.\n"
              "\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"claim: rc={rc} err={err!r}"
        claim = json.loads(out)['sites'][0]['claim']
        # The first citation of the section must NOT include the preamble or heading.
        assert claim == 'Recent advances in deep learning have transformed the field.', \
            f"claim leaked preamble/structural markup: {claim!r}"


def test_extract_cites_claim_stops_at_paragraph_break():
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex',
              "\\documentclass{a}\n\\begin{document}\nFirst paragraph ends here.\n\n"
              "Second paragraph cites work~\\cite{p}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"para: rc={rc} err={err!r}"
        claim = json.loads(out)['sites'][0]['claim']
        assert claim == 'Second paragraph cites work.', f"claim crossed paragraph break: {claim!r}"


def test_extract_cites_multiline_cite():
    # A \cite with keys spanning lines is caught by the joined-text parser
    # that extract_cites shares with find_ungrounded_citations. The reported
    # line is the line the macro starts on.
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex',
              "\\documentclass{a}\n\\begin{document}\nText here~\\cite{m1,\n m2}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"multiline: rc={rc} err={err!r}"
        sites = json.loads(out)['sites']
        assert len(sites) == 1 and sites[0]['keys'] == ['m1', 'm2'], f"multiline: {sites!r}"
        assert sites[0]['line'] == 3, f"multiline: line should be the macro's line: {sites!r}"


def test_extract_cites_addbibresource_and_missing_key_meta():
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex',
              "\\documentclass{a}\n\\addbibresource{one.bib}\n\\begin{document}\n"
              "Has meta~\\cite{inbib}. No meta~\\cite{notinbib}.\n\\end{document}\n")
        write(Path(d) / 'one.bib',
              "@article{inbib, title={T}, author={A}, journal={J}, year={2020}}\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"addbib: rc={rc} err={err!r}"
        data = json.loads(out)
        assert 'inbib' in data['meta'], f"addbib: \\addbibresource not resolved: {data['meta']!r}"
        assert 'notinbib' not in data['meta'], f"addbib: phantom meta for missing key: {data['meta']!r}"
        assert 'metadata for 1/2 key(s)' in err, f"addbib: summary: {err!r}"


def test_extract_cites_commented_input_skipped():
    # A commented-out \input must not be followed. ghost.tex exists, so following
    # the directive would raise the file count from 1 to 2.
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex',
              "\\documentclass{a}\n\\begin{document}\n% \\input{ghost}\nReal claim~\\cite{k}.\n\\end{document}\n")
        write(Path(d) / 'ghost.tex', "Ghost text.\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"commented input: rc={rc} err={err!r}"
        assert 'scanned 1 file(s)' in err, f"commented input: ghost followed: {err!r}"
        assert 'k' in json.loads(out)['by_key'], "commented input: real cite missing"


def test_extract_cites_ambiguous_roots_exits_2():
    with tempfile.TemporaryDirectory() as d:
        body = "\\documentclass{a}\n\\begin{document}\nx\n\\end{document}\n"
        write(Path(d) / 'aa.tex', body)
        write(Path(d) / 'bb.tex', body)
        rc, out, err = run('extract_cites.py', d)
        assert rc == 2, f"ambiguous: rc={rc} out={out!r}"
        assert 'several possible roots' in err, f"ambiguous: err={err!r}"


# ---------- insert_grounding.py ----------

INSERT_TEX = (
    "\\documentclass{article}\n"
    "\\begin{document}\n"
    "Claim one~\\cite{alpha}.\n"
    "Claim two~\\cite{beta}.\n"
    "\\end{document}\n"
)


def test_insert_grounding_inserts_quote_and_todo_idempotently():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, INSERT_TEX)
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"insert/extract: rc={rc} err={err!r}"
        extract = Path(d) / 'extract.json'
        write(extract, out)
        quotes = Path(d) / 'quotes.json'
        write(quotes, json.dumps({
            'alpha': {'quote': 'Alpha reduces defects by half.'},
            'beta': {'todo': 'paywalled'},
        }))
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 0, f"insert: rc={rc} err={err!r}"
        body = tex.read_text(encoding='utf-8')
        assert '% GROUNDING: alpha -- "Alpha reduces defects by half."' in body, \
            f"insert: quote not inserted: {body!r}"
        assert '% GROUNDING: beta -- TODO verify -- paywalled' in body, \
            f"insert: TODO not inserted: {body!r}"
        # Anti-fabrication: the unretrieved key gets a TODO, never a quote.
        beta_line = [ln for ln in body.splitlines() if 'GROUNDING: beta' in ln][0]
        assert '"' not in beta_line, f"insert: beta got a fabricated quote: {beta_line!r}"
        assert 'inserted 2 grounding comment(s) (1 quote(s), 1 TODO(s))' in err, f"insert: summary: {err!r}"
        # Re-extract over the now-grounded file and re-insert -> nothing changes.
        rc, out, err = run('extract_cites.py', d)
        write(extract, out)
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 0, f"insert idem: rc={rc} err={err!r}"
        assert 'inserted 0 grounding comment(s)' in err, f"insert idem: re-run changed something: {err!r}"


def test_insert_grounding_dry_run_does_not_write():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, INSERT_TEX)
        before = tex.read_text(encoding='utf-8')
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'extract.json'
        write(extract, out)
        quotes = Path(d) / 'quotes.json'
        write(quotes, json.dumps({'alpha': {'quote': 'x'}, 'beta': {'todo': 'source-does-not-support'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes), '--dry-run')
        assert rc == 0, f"dry: rc={rc} err={err!r}"
        assert tex.read_text(encoding='utf-8') == before, "dry-run must not modify the file"
        assert 'would insert 2 grounding comment(s)' in err, f"dry: summary: {err!r}"
        assert 'GROUNDING: alpha' in out, f"dry: stdout preview missing: {out!r}"
        # source-does-not-support is reported as a likely miscitation.
        assert 'source-does-not-support' in err, f"dry: reason breakdown missing: {err!r}"


def test_insert_grounding_bad_json_exits_2():
    with tempfile.TemporaryDirectory() as d:
        extract = Path(d) / 'extract.json'
        write(extract, '{not valid json')
        quotes = Path(d) / 'quotes.json'
        write(quotes, '{}')
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 2, f"bad json: rc={rc} err={err!r}"
        assert 'not valid JSON' in err, f"bad json: err={err!r}"


def test_insert_grounding_non_dict_extract_exits_2():
    # Well-formed JSON of the wrong type (a list) must exit 2, not crash with 1.
    with tempfile.TemporaryDirectory() as d:
        extract = Path(d) / 'e.json'
        write(extract, '[]')
        quotes = Path(d) / 'q.json'
        write(quotes, '{}')
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 2, f"non-dict extract: rc={rc} err={err!r}"
        assert 'not a JSON object' in err, f"non-dict extract: err={err!r}"


def test_insert_grounding_blank_quote_becomes_todo():
    # Anti-fabrication: a whitespace-only quote must not produce an empty quoted
    # comment and is routed to a TODO instead (a non-string quote is tested separately).
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{article}\n\\begin{document}\nA claim~\\cite{wk}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        quotes = Path(d) / 'q.json'
        write(quotes, json.dumps({'wk': {'quote': '   \t  '}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 0, f"blank quote: rc={rc} err={err!r}"
        body = tex.read_text(encoding='utf-8')
        assert '% GROUNDING: wk -- TODO verify' in body, f"blank quote: not routed to TODO: {body!r}"
        assert 'wk -- ""' not in body, f"blank quote: emitted an empty quoted comment: {body!r}"
        assert '0 quote(s), 1 TODO(s)' in err, f"blank quote: miscounted as a quote: {err!r}"


def test_insert_grounding_key_match_ignores_quote_body():
    # grounds_key must look only at the comment header, not the quote body. A key
    # named inside the quote of another key must still be groundable on a later run.
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{article}\n\\begin{document}\n"
                   "Both works agree~\\citep{bar2021, foo2020}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        # Ground only bar2021, with a quote that names foo2020.
        write(Path(d) / 'q1.json', json.dumps({'bar2021': {'quote': 'Following foo2020 we extend it.'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q1.json'))
        assert rc == 0, f"key-body/1: rc={rc} err={err!r}"
        # Re-extract, then ground foo2020. It must NOT be treated as already grounded.
        rc, out, err = run('extract_cites.py', d)
        write(extract, out)
        write(Path(d) / 'q2.json', json.dumps({'foo2020': {'quote': 'foo2020 reports a gain.'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q2.json'))
        assert rc == 0, f"key-body/2: rc={rc} err={err!r}"
        body = tex.read_text(encoding='utf-8')
        assert '% GROUNDING: foo2020 -- "foo2020 reports a gain."' in body, \
            f"key-body: foo2020 wrongly skipped (matched inside bar2021's quote): {body!r}"


def test_insert_grounding_preserves_crlf():
    # A CRLF source must stay CRLF after insertion (minimal diff, no LF rewrite).
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        crlf = ("\\documentclass{article}\r\n\\begin{document}\r\n"
                "A claim~\\cite{wk}.\r\n\\end{document}\r\n")
        Path(tex).write_bytes(crlf.encode('utf-8'))
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        quotes = Path(d) / 'q.json'
        write(quotes, json.dumps({'wk': {'quote': 'Supporting evidence.'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(quotes))
        assert rc == 0, f"crlf: rc={rc} err={err!r}"
        raw = Path(tex).read_bytes()
        assert b'% GROUNDING: wk -- "Supporting evidence."\r\n' in raw, \
            f"crlf: inserted comment not CRLF-terminated: {raw!r}"
        # Every newline is part of a CRLF, so no bare LF was introduced.
        assert raw.replace(b'\r\n', b'').count(b'\n') == 0, f"crlf: stray LF introduced: {raw!r}"


def test_insert_grounding_cluster_one_comment_per_key_preserves_indent():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{a}\n\\begin{document}\n    Indented~\\cite{a, b, c}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json',
              json.dumps({'a': {'quote': 'qa'}, 'b': {'todo': 'paywalled'}, 'c': {'quote': 'qc'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0, f"cluster: rc={rc} err={err!r}"
        comments = [ln for ln in tex.read_text(encoding='utf-8').splitlines() if 'GROUNDING:' in ln]
        assert len(comments) == 3, f"cluster: expected one comment per key: {comments!r}"
        assert all(ln.startswith('    %') for ln in comments), \
            f"cluster: indentation not preserved: {comments!r}"
        for frag in ('a -- "qa"', 'b -- TODO verify -- paywalled', 'c -- "qc"'):
            assert any(frag in ln for ln in comments), f"cluster: missing {frag}: {comments!r}"


def test_insert_grounding_resumable_over_absent_keys():
    # A key absent from quotes is left unchanged (counted as 'no result'), so a
    # later run fills it, i.e., the documented resumability over still-ungrounded sites.
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{a}\n\\begin{document}\nClaim~\\cite{r1}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'empty.json', '{}')
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'empty.json'))
        assert rc == 0 and 'inserted 0' in err and '1 key(s) with no result' in err, f"resume/1: {err!r}"
        assert 'GROUNDING' not in tex.read_text(encoding='utf-8'), "resume/1: file should be unchanged"
        rc, out, err = run('extract_cites.py', d)
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({'r1': {'quote': 'later'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0 and 'inserted 1' in err, f"resume/2: {err!r}"
        assert '% GROUNDING: r1 -- "later"' in tex.read_text(encoding='utf-8'), "resume/2: not filled"


def test_insert_grounding_preserves_missing_final_newline():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        Path(tex).write_bytes(b"\\documentclass{a}\n\\begin{document}\nClaim~\\cite{k}.\n\\end{document}")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({'k': {'quote': 'q'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0, f"eofnl: rc={rc} err={err!r}"
        assert not Path(tex).read_bytes().endswith(b'\n'), "eofnl: a trailing newline was added"


def test_insert_grounding_same_line_comment_idempotent():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{a}\n\\begin{document}\n"
                   "Claim~\\cite{k}. % GROUNDING: k -- \"x\"\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({'k': {'quote': 'new'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0 and 'inserted 0' in err and '1 already grounded' in err, f"same-line: {err!r}"
        assert tex.read_text(encoding='utf-8').count('GROUNDING:') == 1, "same-line: grounding duplicated"


def test_insert_grounding_non_string_quote_becomes_todo():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{a}\n\\begin{document}\nClaim~\\cite{k}.\n\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({'k': {'quote': ['x', 'y']}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0, f"non-str: rc={rc} err={err!r}"
        body = tex.read_text(encoding='utf-8')
        assert '% GROUNDING: k -- TODO verify' in body, f"non-str: not routed to TODO: {body!r}"
        assert "['x', 'y']" not in body, f"non-str: a repr leaked as a quote: {body!r}"


def test_insert_grounding_replaces_todo_stubs():
    # A quote-less TODO stub, whether the form of `/ai-slop:apply-review-report` (`% GROUNDING: TODO
    # verify <key>`) or the reasoned form an earlier run wrote, must not keep the
    # quote from being filled. extract_cites reports the site ungrounded, and
    # insert_grounding replaces the stub line in place with the retrieved quote.
    # Re-running with the same quotes is then a no-op.
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, "\\documentclass{a}\n\\begin{document}\n"
                   "Claim one~\\cite{rk}.\n"
                   "% GROUNDING: TODO verify rk\n"
                   "Claim two~\\cite{pk}.\n"
                   "% GROUNDING: pk -- TODO verify -- paywalled\n"
                   "\\end{document}\n")
        rc, out, err = run('extract_cites.py', d)
        assert rc == 0, f"stub/extract: rc={rc} err={err!r}"
        sites = json.loads(out)['sites']
        assert all(s['grounded'] is False for s in sites), \
            f"stub/extract: TODO stubs must count as ungrounded: {sites!r}"
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({
            'rk': {'quote': 'rk evidence.'},
            'pk': {'quote': 'pk evidence from the local PDF.'},
        }))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0, f"stub/insert: rc={rc} err={err!r}"
        assert '2 TODO stub(s) replaced' in err, f"stub/insert: summary: {err!r}"
        body = tex.read_text(encoding='utf-8')
        assert '% GROUNDING: rk -- "rk evidence."' in body, f"stub/insert: rk: {body!r}"
        assert '% GROUNDING: pk -- "pk evidence from the local PDF."' in body, \
            f"stub/insert: pk: {body!r}"
        assert 'TODO verify' not in body, f"stub/insert: a stub survived: {body!r}"
        assert body.count('GROUNDING') == 2, f"stub/insert: comment duplicated: {body!r}"
        # Idempotent: re-extract over the now-grounded file, re-insert -> no-op.
        rc, out, err = run('extract_cites.py', d)
        write(extract, out)
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0 and 'inserted 0 grounding comment(s)' in err, f"stub/idem: {err!r}"


def test_grounding_comment_block_read_write_agree():
    # The read side (find_ungrounded_citations / extract_cites) and the write side
    # (insert_grounding) share one definition of the comment block attached to
    # the citation. An unrelated % comment between the citation and its grounding comment
    # does not hide the grounding. A TODO stub marks the citation as not-missing
    # but still fillable. A comment beyond intervening code is not credited.
    import json
    fixture = (
        'Stubbed~\\cite{sk}.\n'
        '% GROUNDING: TODO verify sk\n'
        '\n'
        'Interleaved~\\cite{ik}.\n'
        '% see also the appendix\n'
        '% GROUNDING: ik -- "ik says yes"\n'
        '\n'
        'Truly missing~\\cite{mk}.\n'
        'Another sentence of prose.\n'
        '% GROUNDING: mk -- "beyond code, not attached"\n'
    )
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, fixture)
        rc, out, err = run('find_ungrounded_citations.py', str(tex))
        assert rc == 0, f"block/findings: rc={rc} err={err!r}"
        missing = [l for l in out.strip().split('\n') if l and '\tungrounded-citation\t' in l]
        assert len(missing) == 1 and '\tmk\t' in missing[0], \
            f"block/findings: expected exactly mk missing: {missing!r}"
        rc, out, err = run('extract_cites.py', str(tex))
        assert rc == 0, f"block/extract: rc={rc} err={err!r}"
        grounded = {s['keys'][0]: s['grounded'] for s in json.loads(out)['sites']}
        assert grounded == {'sk': False, 'ik': True, 'mk': False}, f"block/extract: {grounded!r}"
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({
            'sk': {'quote': 'sk quote'},
            'ik': {'quote': 'new ik quote'},
            'mk': {'quote': 'mk quote'},
        }))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0, f"block/insert: rc={rc} err={err!r}"
        assert '1 already grounded' in err, f"block/insert: ik should be left alone: {err!r}"
        assert '1 TODO stub(s) replaced' in err, f"block/insert: sk stub not replaced: {err!r}"
        body = tex.read_text(encoding='utf-8')
        assert '% GROUNDING: sk -- "sk quote"' in body, f"block/insert: sk: {body!r}"
        assert 'new ik quote' not in body, f"block/insert: ik wrongly rewritten: {body!r}"
        assert '% GROUNDING: mk -- "mk quote"' in body, f"block/insert: mk: {body!r}"


# ---------- find_em_dash_glyphs.py, find_non_ascii_glyphs.py, find_em_dashes.py ----------

GLYPH_FIXTURE = (
    'Plain line, no tells.\n'
    'An em-dash here \u2014 and another \u2014 on one line.\n'    # two em-dashes
    '// a code comment with an em-dash \u2014\n'                  # em-dash in a comment
    'An arrow \u2192 and a heavy \u21d2 arrow.\n'                 # two arrows
    'Curly \u2018single\u2019 and \u201cdouble\u201d quotes.\n'   # four curly quotes
    'A range pp. 12\u201318 and an ellipsis\u2026\n'             # en-dash + ellipsis
    'A non\u00a0breaking space.\n'                               # non-breaking space
)


def test_glyph_detectors_count_every_occurrence():
    # The LLM review pass undercounts em-dashes, so this detector recounts
    # them. All three (two on a prose line, one in a code comment) must be
    # reported.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, GLYPH_FIXTURE)
        rc, out, err = run('find_em_dash_glyphs.py', str(p))
        assert rc == 0, f"glyphs: rc={rc} err={err!r}"
        em = [l for l in out.split('\n') if '\tem-dash-glyph\t' in l]
        assert len(em) == 3, f"glyphs: expected 3 em-dash findings, got {len(em)}: {em!r}"
        assert any('code comment' in l for l in em), f"glyphs: comment em-dash missed: {em!r}"
        assert '3 finding(s) [em-dash-glyph=3]' in err, f"glyphs: summary wrong: {err!r}"
        rc, out, err = run('find_non_ascii_glyphs.py', str(p))
        assert rc == 0, f"glyphs: rc={rc} err={err!r}"
        assert '8 finding(s) [arrow=2 curly-quote=4 ellipsis=1 non-breaking-space=1]' in err, \
            f"glyphs: summary wrong: {err!r}"
        rc, out, err = run('find_em_dashes.py', str(p))
        assert rc == 0, f"glyphs: rc={rc} err={err!r}"
        assert '1 finding(s) [en-dash=1 hyphens-as-dash=0]' in err, f"glyphs: summary wrong: {err!r}"


def test_find_em_dash_glyphs_two_on_one_line_distinct_columns():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'a \u2014 b \u2014 c\n')
        rc, out, err = run('find_em_dash_glyphs.py', str(p))
        assert rc == 0, f"cols: rc={rc} err={err!r}"
        locs = [l.split('\t')[0] for l in out.split('\n') if '\tem-dash-glyph\t' in l]
        assert locs == [f'{p}:1:3', f'{p}:1:7'], f"cols: wrong locations: {locs!r}"


def test_glyph_detectors_clean_ascii_file():
    # `->` is not a tell, and neither is a hyphen on its own.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'clean.md'
        write(p, 'Plain ASCII prose with hyphens and -> arrows.\n')
        for script in ('find_em_dash_glyphs.py', 'find_non_ascii_glyphs.py', 'find_em_dashes.py'):
            rc, out, err = run(script, str(p))
            assert rc == 0, f"clean: {script}: rc={rc} err={err!r}"
            assert out == '', f"clean: {script}: expected empty stdout, got {out!r}"
            assert '0 finding(s)' in err, f"clean: {script}: summary wrong: {err!r}"


def test_find_em_dashes_counts_hyphens_as_a_dash():
    # `--` and `---` in place of a dash count toward the same density as a
    # literal em-dash.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'Spaced -- dash here.\nA LaTeX dash---like this---counts.\n')
        rc, out, err = run('find_em_dashes.py', str(p))
        assert rc == 0, f"hyphens: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if '\thyphens-as-dash\t' in l]
        assert len(rows) == 3, f"hyphens: expected 3 findings, got {rows!r}"
        assert 'hyphens-as-dash=3' in err, f"hyphens: summary wrong: {err!r}"


def test_find_em_dashes_skips_options_ranges_and_code():
    # A command-line option, a numeric range, a table separator, a fenced block,
    # and an inline code span are all ordinary `--` syntax, not dashes.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, ('Run --fix and `git diff --stat` on pp. 12--18.\n\n'
                  'Run `a -- b` here.\n\n'
                  '| a | b |\n|---|---|\n\n```\nsome --code -- here\n```\n'))
        rc, out, err = run('find_em_dashes.py', str(p))
        assert rc == 0, f"skips: rc={rc} err={err!r}"
        assert out == '', f"skips: expected empty stdout, got {out!r}"


def test_glyph_detectors_all_unreadable_exits_2():
    with tempfile.TemporaryDirectory() as d:
        for script in ('find_em_dash_glyphs.py', 'find_non_ascii_glyphs.py', 'find_em_dashes.py'):
            rc, out, err = run(script, str(Path(d) / 'missing.md'))
            assert rc == 2, f"unreadable: {script}: rc={rc} err={err!r}"
            assert 'cannot read any of the 1 path(s)' in err, f"unreadable: {script}: message on the unreadable path missing: {err!r}"
        rc, out, err = run('find_em_dash_glyphs.py')
        assert rc == 2 and 'usage: find_em_dash_glyphs.py' in err, f"usage: rc={rc} err={err!r}"


def test_glyph_detectors_partial_read_exits_0():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'an em-dash \u2014 here\n')
        rc, out, err = run('find_em_dash_glyphs.py', str(p), str(Path(d) / 'gone.md'))
        assert rc == 0, f"partial: rc={rc} err={err!r}"
        assert 'scanned 1 file(s)' in err, f"partial: file count wrong: {err!r}"


# ---------- the detectors of the Reference rules and of G.no-plus-noun
# ----------

REFERENCE_FIXTURE = (
    'The parser accepts unterminated strings. This causes silent data loss.\n'   # bare This
    'The compiler warns when the cache is stale. It is disabled by default.\n'   # bare It
    'These tests were flaky. These results show the effect. This also shows more.\n'  # anchored x2, bare x1
    'It is possible that the cache is stale. It turns out it was. It follows that X.\n'  # dummy it x3
    'That is, the cache is stale. That said, we proceed. That works well.\n'     # connectives x2, bare x1
    'LLMs can triage bug reports. Such tools are in use, such as X, such that Y.\n'  # summarizing noun x1
)


def test_find_sentence_initial_pronouns_lists_unanchored_pronouns_only():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, REFERENCE_FIXTURE)
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p))
        assert rc == 0, f"reference: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if '\tsentence-initial-pronoun\t' in l]
        assert len(rows) == 4, f"reference: expected 4 bare findings, got {len(rows)}: {rows!r}"
        lines = sorted(int(r.split('\t')[0].split(':')[-2]) for r in rows)
        assert lines == [1, 2, 3, 5], f"reference: findings on wrong lines: {lines!r}"
        # anchored demonstratives ("These tests", "These results") are not listed
        assert not any(':3:1\t' in r or ':3:25\t' in r for r in rows), f"reference: anchored listed: {rows!r}"
        assert '4 finding(s) [sentence-initial-pronoun=4]' in err, f"reference: summary wrong: {err!r}"
        rc, out, err = run('find_summarizing_nouns.py', str(p))
        such = [l for l in out.split('\n') if '\tsummarizing-noun\t' in l]
        assert len(such) == 1, f"reference: expected 1 summarizing-noun finding, got {such!r}"
        assert '1 finding(s) [summarizing-noun=1]' in err, f"reference: summary wrong: {err!r}"


def test_find_sentence_initial_pronouns_skips_dummy_it_and_connectives():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'It is unclear whether X holds. It is also worth noting Y. It remains to be seen.\n'
                 'That is to say, X. That said, Y.\n')
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p))
        assert rc == 0, f"dummy: rc={rc} err={err!r}"
        assert out == '', f"dummy: expected empty stdout, got {out!r}"


def test_find_sentence_initial_pronouns_skips_latex_comments_and_verbatim():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.tex'
        write(p, '% This shows a comment line.\n'
                 'Prose. This shows prose. % This shows a trailing comment\n'
                 '\\begin{verbatim}\nThis shows code.\n\\end{verbatim}\n'
                 '\\item This holds for all cases.\n')
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p))
        assert rc == 0, f"tex: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if l]
        assert len(rows) == 2, f"tex: expected 2 findings, got {rows!r}"
        assert rows[0].startswith(f"{p}:2:") and rows[1].startswith(f"{p}:6:"), f"tex: wrong findings: {rows!r}"


def test_find_sentence_initial_pronouns_reads_any_s_verb_after_a_singular_demonstrative():
    # After This, That, or It, a word in -s that is not on the verb lists is
    # read as a verb ("produces"), also after "always". A noun or adjective in
    # -ss, -us, -is, -ics, or a listed noun such as "series" is not, and after
    # These the lists stay closed ("These tests").
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'A. This produces loss. B. It specifies the loop. C. This always mirrors it.\n'
                 'D. This process is slow. E. This previous step ran. F. This analysis holds.\n'
                 'G. This semantics is odd. H. This series of tests ran. I. These tests ran.\n')
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p))
        assert rc == 0, (rc, err)
        rows = [l.split('\t')[0].rsplit(':', 2)[1:] for l in out.splitlines()]
        assert rows == [['1', '4'], ['1', '27'], ['1', '53']], out


REFERENCE_DETECTORS = ('find_sentence_initial_pronouns.py', 'find_quantifiers_used_as_pronouns.py',
                   'find_summarizing_nouns.py', 'find_stand_ins.py', 'find_no_plus_noun_phrases.py')


def test_reference_detectors_clean_file():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'clean.md'
        write(p, 'The warning is disabled by default. These tests were flaky.\n')
        for script in REFERENCE_DETECTORS:
            rc, out, err = run(script, str(p))
            assert rc == 0, f"clean: {script}: rc={rc} err={err!r}"
            assert out == '', f"clean: {script}: expected empty stdout, got {out!r}"
            assert '0 finding(s)' in err, f"clean: {script}: summary wrong: {err!r}"


def test_reference_detectors_all_unreadable_exits_2():
    with tempfile.TemporaryDirectory() as d:
        for script in REFERENCE_DETECTORS:
            rc, out, err = run(script, str(Path(d) / 'missing.md'))
            assert rc == 2, f"unreadable: {script}: rc={rc} err={err!r}"
            assert 'cannot read any of the 1 path(s)' in err, f"unreadable: {script}: message on the unreadable path missing: {err!r}"


def test_reference_detectors_partial_read_exits_0():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'This shows X.\n')
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p), str(Path(d) / 'gone.md'))
        assert rc == 0, f"partial: rc={rc} err={err!r}"
        assert 'scanned 1 file(s)' in err, f"partial: file count wrong: {err!r}"


def test_find_stand_ins_lists_stand_ins():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'It detects flaky tests among the generated ones. The former is faster; the latter is smaller.\n'
                 'Precision and recall were 0.81 and 0.64, respectively. Those with experience did so. One test ran.\n'
                 'Phones and one\'s own tests do something else.\n')
        rc, out, err = run('find_stand_ins.py', str(p))
        assert rc == 0, f"stand-in: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if '\tstand-in\t' in l]
        assert len(rows) == 6, f"stand-in: expected 6 findings, got {len(rows)}: {rows!r}"
        assert not any(l.startswith(f"{p}:3:") for l in rows), f"stand-in: false positive on line 3: {rows!r}"
        assert 'stand-in=6' in err, f"stand-in: summary wrong: {err!r}"


def test_find_quantifiers_used_as_pronouns_lists_sentence_initial_quantifiers():
    # A sentence-initial quantifier used as a pronoun before a verb is listed
    # as quantifier-used-as-pronoun. A quantifier followed by its noun, by "of", or by a
    # word that is not a verb is anchored and is not listed, and a lowercase
    # quantifier after a colon is mid-sentence.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'They are separate files: both are small. Neither is a symbolic link. Both are 5 lines.\n'
                 'Each has five lines. Each requires a header. Some are flaky. None passes.\n'
                 'Neither file is a link. Both of them pass. None of the tests ran. Each process is slow. All tests pass. Either way, X.\n')
        rc, out, err = run('find_quantifiers_used_as_pronouns.py', str(p))
        assert rc == 0, f"quantifier: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if '\tquantifier-used-as-pronoun\t' in l]
        lines = sorted(int(r.split('\t')[0].split(':')[-2]) for r in rows)
        assert lines == [1, 1, 2, 2, 2, 2], f"quantifier: findings on wrong lines: {rows!r}"
        assert 'quantifier-used-as-pronoun=6' in err, f"quantifier: summary wrong: {err!r}"
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p))
        assert rc == 0 and out == '', f"quantifier: pronoun finding: {out!r}"


def test_find_quantifiers_used_as_pronouns_lists_clause_final_quantifiers():
    # each, both, either, or neither at the end of a clause is a
    # quantifier-used-as-pronoun finding at the column of the quantifier. Either and neither after a word that
    # is not a preposition are adverbs, a quantifier after a conjunction is not
    # listed, and a quantifier before its noun is anchored.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'Identify three defects in the listings and write a comment for each. We checked both.\n'
                 'Explain each, then stop. Run the scan, the review, or both. It does not pass either.\n'
                 'Pick one of either. Write a comment for each defect. Both files pass.\n')
        rc, out, err = run('find_quantifiers_used_as_pronouns.py', str(p))
        assert rc == 0, f"clause-final quantifier: rc={rc} err={err!r}"
        rows = [l.split('\t')[0] for l in out.split('\n') if '\tquantifier-used-as-pronoun\t' in l]
        cols = [tuple(int(x) for x in r.split(':')[-2:]) for r in rows]
        assert cols == [(1, 64), (1, 81), (2, 9), (3, 13)], f"clause-final quantifier: findings wrong: {rows!r}"
        assert 'quantifier-used-as-pronoun=4' in err, f"clause-final quantifier: summary wrong: {err!r}"
        rc, _, out = run('scan_files.py', str(p))
        assert out.count('warning: Attach the noun to a quantifier used as a pronoun (G.bare-quantifiers)') == 4, \
            f"clause-final quantifier: scan_files findings wrong: {out!r}"


def test_find_no_plus_noun_phrases_lists_no_before_a_noun_phrase():
    # "no" + noun after have, need, require, a light verb, "there" and a form
    # of be, or "with" is a no-plus-noun-phrase finding at the column of "no". A
    # word that is not a noun after "no", the forms that G.no-plus-noun keeps,
    # and a sentence-initial "No" are not listed. A listed "no such" is not a
    # summarizing-noun finding as well, and scan_files.py gives each finding as
    # a warning.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'The fix has no effect on the results. The repository needs no change.\n'
                 "There is no way to verify it. There will be no release. There's no reason to wait.\n"
                 'It compresses the index with no loss. Markdown has no such mechanism.\n'
                 'No key appears twice. It is no longer slow. There is no evidence that it helps.\n'
                 'We found no significant difference. The test had no one to ask. It is no different.\n'
                 'In the form with no is the claim. It has no or few tests.\n'
                 '```\ncode has no effect here\n```\n')
        rc, out, err = run('find_no_plus_noun_phrases.py', str(p))
        assert rc == 0, f"no-noun: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if '\tno-plus-noun-phrase\t' in l]
        where = [tuple(int(x) for x in r.split('\t')[0].split(':')[-2:]) for r in rows]
        assert where == [(1, 13), (1, 60), (2, 10), (2, 45), (2, 65), (3, 30), (3, 52)], f"no-noun: {rows!r}"
        assert 'no-plus-noun-phrase=7' in err, f"no-noun: summary wrong: {err!r}"
        rc, out, err = run('find_summarizing_nouns.py', str(p))
        assert rc == 0 and out == '' and 'summarizing-noun=0' in err, f"no-noun: summarizing noun listed: {out!r}"
        write(p, 'The tool needs no change.\n')
        rc, out, err = run('scan_files.py', str(p))
        assert rc == 0 and 'warning: Restate *no* + noun phrase as a negated clause (G.no-plus-noun)' in err, err


def test_find_no_plus_noun_phrases_lists_no_on_the_object_of_a_verb():
    # "no" + noun after any verb is a no-plus-noun-phrase finding, since G.no-plus-noun
    # negates the verb on the object. "no" after a form of be, a modal, a
    # preposition other than "with", or a word that starts a clause (the
    # subject of a claim about a set) is not listed.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, 'The messages break no rule. The review found no issue.\n'
                 'It passes because no key appears twice. A count is no signal.\n'
                 "It will no doubt pass. It is in no file. It's no secret. A file that no entry names.\n")
        rc, out, err = run('find_no_plus_noun_phrases.py', str(p))
        assert rc == 0, f"object no-noun: rc={rc} err={err!r}"
        rows = [l for l in out.split('\n') if '\tno-plus-noun-phrase\t' in l]
        where = [tuple(int(x) for x in r.split('\t')[0].split(':')[-2:]) for r in rows]
        assert where == [(1, 20), (1, 46)], f"object no-noun: {rows!r}"


# ---------- the detectors of the STE rule set ----------

SENTENCE_LENGTH_FIXTURE = (
    'The reviewer reads each changed paragraph in the new file and checks every sentence '
    'against the rules before it writes the report to the working directory today.\n'   # 27 words
    '\n'
    'The scanner reads one file first. It then splits the text into sentences. '
    'Each sentence gets a count of its words.\n'                                        # 6/7/8, a run
    '\n'
    'It works well. The second sentence is much longer because it has to carry the reason '
    'and the example that the reader needs. Then it stops.\n'                           # 3/20/3, varied
    '\n'
    'The rule says "keep every sentence short, give each one main idea, and put the subject '
    'and the verb near the start of it" today.\n'                                      # the quote is one word
    '\n'
    'See e.g. Smith et al. (2020) and Fig. 2 for the method, which the authors describe in the '
    'appendix of the original article and in the replication package online.\n'       # 29 words, one sentence
)


STE_DETECTORS = ('find_long_sentences.py', 'find_consecutive_sentences_of_similar_length.py',
             'find_passive_verbs.py', 'find_nominalizations.py')


def ste_rows(path):
    """Return the (location, kind) pairs of the findings of the four STE
    detectors on a file, sorted by line and column."""
    rows = []
    for script in STE_DETECTORS:
        rc, out, err = run(script, str(path))
        assert rc == 0, f"{script}: rc={rc} err={err!r}"
        rows += [tuple(l.split('\t')[:2]) for l in out.split('\n') if l]
    return sorted(rows, key=lambda r: tuple(int(x) for x in r[0].rsplit(':', 2)[1:]))


def test_sentence_detectors_count_long_sentences_and_similar_lengths():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, SENTENCE_LENGTH_FIXTURE)
        rc, out, err = run('find_long_sentences.py', str(p))
        assert rc == 0, f"sentences: rc={rc} err={err!r}"
        rows = [l.split('\t') for l in out.split('\n') if l]
        long_rows = [(r[0], r[2].split(' | ')[0]) for r in rows if r[1] == 'long-sentence']
        assert long_rows == [(f"{p}:1:1", '27 words'), (f"{p}:9:1", '29 words')], \
            f"sentences: long-sentence findings (an abbreviation must not split the last sentence): {long_rows!r}"
        assert '2 finding(s) [long-sentence=2]' in err, f"sentences: summary wrong: {err!r}"
        rc, out, err = run('find_consecutive_sentences_of_similar_length.py', str(p))
        assert rc == 0, f"sentences: rc={rc} err={err!r}"
        rows = [l.split('\t') for l in out.split('\n') if l]
        stretches = [(r[0], r[2].split(' | ')[0]) for r in rows
                     if r[1] == 'consecutive-sentences-of-similar-length']
        assert stretches == [(f"{p}:3:1", '6/7/8 words')], f"sentences: similar lengths {stretches!r}"
        assert '1 finding(s) [consecutive-sentences-of-similar-length=1]' in err, f"sentences: summary wrong: {err!r}"


def test_find_passive_verbs_and_find_nominalizations_list_their_patterns():
    fixture = (
        'The report is generated by the script. The file was not found. The draft is being reviewed.\n'
        '\n'
        'We make a decision after the review. The team performed an analysis of the logs.\n'
        '\n'
        'The build is ready. We need more tests. This makes the configuration easier. '
        'The system provides an environment for tests. Do the tests pass? It is indeed true.\n'
    )
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'doc.md'
        write(p, fixture)
        rows = []
        for script in ('find_passive_verbs.py', 'find_nominalizations.py'):
            rc, out, err = run(script, str(p))
            assert rc == 0, f"patterns: {script}: rc={rc} err={err!r}"
            rows += [l.split('\t') for l in out.split('\n') if l]
        passive = [r[2].split(' | ')[0] for r in rows if r[1] == 'passive-verb']
        assert passive == ['is generated', 'was not found', 'being reviewed'], f"patterns: passive {passive!r}"
        nominal = [r[2].split(' | ')[0] for r in rows if r[1] == 'nominalization']
        assert nominal == ['make a decision', 'performed an analysis'], f"patterns: nominalization {nominal!r}"
        # "is ready", "need", a causative "makes the", a noun that names a thing,
        # an auxiliary "Do", and "is indeed" are not listed.
        assert not any(r[0].startswith(f"{p}:5:") for r in rows), \
            f"patterns: false positive on line 5: {rows!r}"


def test_sentence_detectors_skip_non_prose():
    md = ('---\ntitle: The title is generated by the tool\n---\n\n'
          '# A heading is written here and is never counted as a sentence by the scan at all today\n\n'
          'Intro text with `a long inline code span that has many words inside it and keeps on going '
          'for a while now` is fine.\n\n'
          '```python\nx = "The value is computed by the function."\n```\n\n'
          '> A block quote is generated by someone.\n\n'
          '| a | The header is generated |\n|---|---|\n\n'
          '- A list item is written here.\n'
          '- Another item.\n\n'
          'The data is fine. <!-- the passive is written in a comment -->\n')
    tex = ('\\documentclass{article}\nThe preamble is ignored by the scan.\n\\begin{document}\n'
           '\\section{A section title is skipped}\n'
           'We ran the tool on each file~\\cite{a,b,c}, as described by Smith et al.~\\cite{s} in Fig.~2 '
           'of the paper and in the appendix of the original article today. % a note\n'
           '% a comment line is generated here\n'
           '\\begin{verbatim}\nThe code is generated here.\n\\end{verbatim}\n'
           'The value is fine.\n% the value is stored in a comment\n'
           "We quote ``the output is written to disk.'' Then we stop.\n"
           '\\end{document}\nThe epilogue is ignored.\n')
    with tempfile.TemporaryDirectory() as d:
        pm, pt = Path(d) / 'doc.md', Path(d) / 'paper.tex'
        write(pm, md)
        write(pt, tex)
        rows = ste_rows(pm)
        # Front matter, heading, code span, fence, block quote, a table header,
        # and an inline HTML comment add nothing. The list item stays.
        assert rows == [(f"{pm}:18:15", 'passive-verb')], f"skips md: {rows!r}"
        rows = ste_rows(pt)
        # The citations and "et al." / "Fig." leave one 28-word sentence. The
        # preamble, comments, verbatim block, quotation, and epilogue list no
        # passive.
        assert (f"{pt}:5:1", 'long-sentence') in rows, f"skips tex: {rows!r}"
        assert not any(kind == 'passive-verb' for _, kind in rows), f"skips tex: passive listed: {rows!r}"


def test_sentence_detectors_read_table_cells():
    """The STE rule set covers table cells, so each body cell is a paragraph of
    its own. The header row is skipped, a sentence does not run across cells,
    and rows are not compared for uniform runs."""
    long_cell = ('The archive that the server installs is built every night by the release '
                 'task from the tagged commit of the plugin and then copied to the shared '
                 'folder.')                                                    # 28 words
    half = 'One cell holds a sentence of exactly fifteen words that ends here at the end'
    md = ('| Term | The header is generated |\n'
          '|---|---|\n'
          f'| bundle | {long_cell} |\n'
          f'| `a|b` | {half} | {half} |\n'
          '| x | One short cell with nine words in it today. |\n'
          '| y | Another short cell with nine words in it now. |\n'
          '| z | A third short cell with nine words in it here. |\n')
    tex = ('\\documentclass{article}\n\\begin{document}\n'
           '\\begin{tabularx}{\\linewidth}{lX}\n\\toprule\n'
           'Term & Definition \\\\\n\\midrule\n'
           'test build & A bundle that is kept on the machine\n'
           '  of the developer & third cell \\\\ \\bottomrule\n'
           '\\end{tabularx}\n'
           'The text after the table is written here.\n\\end{document}\n')
    with tempfile.TemporaryDirectory() as d:
        pm, pt = Path(d) / 'table.md', Path(d) / 'table.tex'
        write(pm, md)
        write(pt, tex)
        rows = ste_rows(pm)
        assert rows == [(f"{pm}:3:12", 'long-sentence'), (f"{pm}:3:49", 'passive-verb')], \
            f"md table: {rows!r}"
        rows = ste_rows(pt)
        assert rows == [(f"{pt}:7:28", 'passive-verb'), (f"{pt}:10:26", 'passive-verb')], \
            f"tex table: {rows!r}"


def test_sentence_detectors_usage_and_unreadable_paths():
    for script in STE_DETECTORS:
        rc, out, err = run(script)
        assert rc == 2 and 'usage' in err, f"no args: {script}: rc={rc} err={err!r}"
        with tempfile.TemporaryDirectory() as d:
            rc, out, err = run(script, str(Path(d) / 'missing.md'))
            assert rc == 2 and 'cannot read any of the 1 path(s)' in err, f"unreadable: {script}: rc={rc} err={err!r}"
            p = Path(d) / 'doc.md'
            write(p, 'One sentence.\n')
            rc, out, err = run(script, str(p), str(Path(d) / 'gone.md'))
            assert rc == 0 and 'scanned 1 file(s)' in err, f"partial: {script}: rc={rc} err={err!r}"


# ---------- rule IDs ----------

LAYER_PREFIX = {'rules-general.md': 'G', 'rules-scientific.md': 'S',
                'rules-latex.md': 'L', 'rules-economist.md': 'E', 'rules-ste.md': 'T'}
KEY_DEF_RE = re.compile(r'^[ \t]*(?:- |\d+\. )?\*\*(?P<name>(?:[^*\n]|\*(?!\*))+?)\*\* \(`(?P<key>[GSLTE]\.[a-z0-9-]+)`\)', re.M)
KEY_REF_RE = re.compile(r'`([GSLTE]\.[a-z0-9-]+)`')
RULE_BULLET_RE = re.compile(r'^[ \t]*- \*\*(?P<bold>[^"*](?:[^*\n]|\*(?!\*))*)\*\*', re.M)
SELF_CHECK_HEADING_RE = re.compile(r'^## Self-check', re.I | re.M)


def test_rule_ids_unique_and_resolvable():
    """Every rule bullet in the five rule sets defines one key with the prefix
    of its rule set, and keys are unique across the rule sets. Every self-check item contains
    a key, and every key cited in the rule sets, the rationale, or a SKILL.md is
    defined. Keys are the stable handle that survives renames and insertions."""
    shared = SCRIPTS.parent / 'shared'
    defined = {}
    for name in RULE_SETS:
        text = (shared / name).read_text(encoding='utf-8')
        heading = SELF_CHECK_HEADING_RE.search(text)
        rules, checks = (text[:heading.start()], text[heading.end():]) if heading else (text, '')
        assert checks, f"keys: {name} has no self-check section"
        for m in KEY_DEF_RE.finditer(rules):
            key = m.group('key')
            assert key.startswith(LAYER_PREFIX[name] + '.'), f"keys: {key} in {name} has the wrong prefix"
            assert key not in defined, f"keys: {key} defined twice ({defined[key]}, {name})"
            defined[key] = name
        for m in RULE_BULLET_RE.finditer(rules):
            line = rules[m.start():rules.find('\n', m.start())]
            assert KEY_DEF_RE.match(line), f"keys: rule without a key in {name}: {line.strip()[:70]!r}"
        for item in re.finditer(r'^\d+\. \*\*.*$', checks, re.M):
            assert KEY_REF_RE.search(item.group(0)), f"keys: self-check item without a key in {name}: {item.group(0)[:70]!r}"
    assert len(defined) > 80, f"keys: only {len(defined)} keys defined"
    referencing = ([shared / n for n in RULE_SETS] + [shared / 'rules-rationale.md',
                                                  shared / 'glossary-format.md']
                   + sorted((SCRIPTS.parent / 'skills').glob('*/SKILL.md')))
    for path in referencing:
        for key in KEY_REF_RE.findall(path.read_text(encoding='utf-8')):
            assert key in defined, f"keys: {key} cited in {path.name} is not defined in any rule set"


# An umbrella rule, the policy for fixes, and the scope and precedence of the
# STE rule set have nothing to scan for.
SELF_CHECK_EXEMPT = {'G.plain-language', 'G.reformulate', 'T.scope', 'T.precedence'}


def test_every_rule_id_in_a_self_check_item():
    """Every rule ID appears in the self-check section of its rule set, except
    the rule IDs in SELF_CHECK_EXEMPT."""
    shared = SCRIPTS.parent / 'shared'
    for name in RULE_SETS:
        text = (shared / name).read_text(encoding='utf-8')
        heading = SELF_CHECK_HEADING_RE.search(text)
        rules, checks = text[:heading.start()], text[heading.end():]
        cited = set(KEY_REF_RE.findall(checks))
        for m in KEY_DEF_RE.finditer(rules):
            key = m.group('key')
            assert key in cited or key in SELF_CHECK_EXEMPT, \
                f"self-check: {key} in {name} is in no self-check item"



# ---------- rev17 regressions ----------

def test_extract_repo_text_generated_marker_needs_a_comment_line():
    # A prose file that merely mentions a generated-file marker phrase is
    # scanned. A generated header on a comment line is skipped and named on
    # stderr.
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'WRITING.md',
              '# Writing rules for this project\n\nThey were generated by `/ai-slop:install-project-writing-rules` from the skill.\n')
        write(Path(d) / 'CONTRIBUTING.md',
              '# Contributing\n\nPlease do not edit generated files under `build/`.\n')
        write(Path(d) / 'gen.go',
              '// Code generated by protoc-gen-go. DO NOT EDIT.\n// a real comment\npackage x\n')
        write(Path(d) / 'doc.md', '<!-- generated by docgen -->\n# API\n\nprose\n')
        rc, out, err = run('extract_repo_text.py', d, '--no-commits')
        assert rc == 0, f"generated marker: rc={rc} err={err!r}"
        paths = _scan_paths(out)
        assert 'WRITING.md' in paths and 'CONTRIBUTING.md' in paths, \
            f"generated marker: prose mentioning the phrase was dropped: {paths!r}"
        assert 'gen.go' not in paths and 'doc.md' not in paths, \
            f"generated marker: generated file scanned: {paths!r}"
        assert 'skipped 2 generated file(s)' in err and 'gen.go' in err and 'doc.md' in err, \
            f"generated marker: skipped files not named on stderr: {err!r}"


def test_extract_repo_text_bad_commit_range_exits_2():
    with tempfile.TemporaryDirectory() as d:
        _git_repo_with_commit(d, 'Subject line', 'body text')
        rc, out, err = run('extract_repo_text.py', d, '--commits=nosuchbranch..HEAD')
        assert rc == 2, f"bad range: rc={rc} err={err!r}"
        assert '--commits=nosuchbranch..HEAD' in err, f"bad range: not named: {err!r}"
        assert out == '', f"bad range: stdout not empty: {out!r}"


def test_extract_repo_text_commit_spec_rejects_options():
    # A value git would read as an option never reaches git.
    with tempfile.TemporaryDirectory() as d:
        _git_repo_with_commit(d, 'Subject line', 'body text')
        target = Path(d) / 'pwned.txt'
        rc, out, err = run('extract_repo_text.py', d, f'--commits=--output={target}')
        assert rc == 2 and 'usage' in err, f"option spec: rc={rc} err={err!r}"
        assert not target.exists(), "option spec: git wrote the --output file"


def test_extract_repo_text_skips_front_matter_indented_code_and_pins():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'doc.md',
              '---\nname: review\nlicense: CC\n---\n# Title\n\nProse here.\n\n'
              '    indented_code();\n    more_code();\n\nAfter the block.\n\n'
              '1. A list item\n\n    Continuation paragraph inside the list.\n')
        write(Path(d) / 'requirements.txt', 'requests==2.31.0\n')
        rc, out, err = run('extract_repo_text.py', d, '--no-commits')
        assert rc == 0, f"md skips: rc={rc} err={err!r}"
        text = _scan_text(out)
        assert 'name: review' not in text and 'license: CC' not in text, f"front matter scanned: {out!r}"
        assert 'indented_code' not in text and 'more_code' not in text, f"indented code scanned: {out!r}"
        assert 'Prose here.' in text and 'After the block.' in text, f"prose dropped: {out!r}"
        assert 'Continuation paragraph inside the list.' in text, f"list continuation dropped: {out!r}"
        assert 'requirements.txt' not in _scan_paths(out), f"requirements.txt scanned as prose: {out!r}"


def test_find_em_dashes_ignores_tex_comments_and_banners():
    # The ` -- ` separator in the grounding comments that the plugin writes, and a
    # comment banner of many dashes, must not count toward the dash density.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'g.tex'
        write(p, 'A claim~\\cite{k}.\n% GROUNDING: k -- "quote"\n'
                 '% GROUNDING: j -- TODO verify -- paywalled\nA dash---here. % and -- in a comment\n')
        rc, out, err = run('find_em_dashes.py', str(p))
        rows = [l for l in out.split('\n') if '\thyphens-as-dash\t' in l]
        assert len(rows) == 1 and ':4:' in rows[0], f"tex comments: {rows!r}"
        q = Path(d) / 'b.py'
        write(q, '# ---------- section ----------\nx = 1  # a -- dash in a comment\n')
        rc, out, err = run('find_em_dashes.py', str(q))
        rows = [l for l in out.split('\n') if '\thyphens-as-dash\t' in l]
        assert len(rows) == 1 and ':2:' in rows[0], f"banner: {rows!r}"


def test_find_em_dashes_and_find_sentence_initial_pronouns_honor_nested_fences():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'f.md'
        write(p, '````markdown\ntemplate -- outer. This shows X.\n```text\ninner -- code. This shows Y.\n'
                 '```\nstill -- inside. This shows Z.\n````\nprose -- outside. This shows W.\n')
        rc, out, err = run('find_em_dashes.py', str(p))
        rows = [l for l in out.split('\n') if '\thyphens-as-dash\t' in l]
        assert len(rows) == 1 and ':8:' in rows[0], f"glyph fences: {rows!r}"
        rc, out, err = run('find_sentence_initial_pronouns.py', str(p))
        rows = [l for l in out.split('\n') if l]
        assert len(rows) == 1 and ':8:' in rows[0], f"reference fences: {rows!r}"


def test_verify_references_merges_dblp_for_doi_entries():
    # CrossRef records the year 2023 for the DOI of an ICSE 2024 paper. The
    # local DBLP database records 2024 for its title, so the entry with 2024
    # matches only when the run reads the database.
    doi = '10.1145/3597503.3639187'
    bib = (f'@inproceedings{{nam, title = {{Using an {{LLM}} to Help With Code Understanding}},\n'
           f'  booktitle = {{ICSE}}, year = {{2024}}, doi = {{{doi}}}}}\n')
    web = FakeScholarlyWeb(works=[_work(
        doi, 'Using an LLM to Help With Code Understanding',
        'Proceedings of the IEEE/ACM 46th International Conference on Software Engineering', 2023)])
    rc, verdicts, err = _verify(bib, web)
    assert rc == 0 and verdicts['nam'][0] == 'year-mismatch', (verdicts, err)
    with tempfile.TemporaryDirectory() as d:
        rc, verdicts, err = _verify(bib, web, dblp=build_dblp_fixture(d))
    assert rc == 0 and verdicts == {}, (verdicts, err)


DBLP_DUMP = b'''<?xml version="1.0" encoding="ISO-8859-1"?>
<!DOCTYPE dblp SYSTEM "dblp.dtd">
<dblp>
<inproceedings key="conf/icse/Nam24"><author>Daye Nam</author><author>J&uuml;rgen M&ouml;ller</author><title>Using an LLM to Help With Code Understanding.</title><year>2024</year><booktitle>ICSE</booktitle><ee>https://doi.org/10.1145/3597503.3639187</ee></inproceedings>
<www key="homepages/x/JaneDoe"><author>Jane Doe</author><title>Home Page</title></www>
<article key="journals/corr/abs-2310-06770"><author>Carlos E. Jimenez</author><title>SWE-bench: Can Language Models Resolve Real-World GitHub Issues?</title><journal>CoRR</journal><year>2023</year><ee>https://doi.org/10.48550/arXiv.2310.06770</ee></article>
<inproceedings key="conf/iclr/Jimenez24"><author>Carlos E. Jimenez</author><title>SWE-bench: Can Language Models Resolve Real-world Github Issues?</title><year>2024</year><booktitle>ICLR</booktitle></inproceedings>
<proceedings key="conf/x/2020"><editor>Ann &Aring;berg</editor><title>Proceedings of X &amp; Y</title><year>2020</year><booktitle>X</booktitle></proceedings>
</dblp>
'''


def build_dblp_fixture(d):
    """Build a DBLP database from DBLP_DUMP in `d` with build_dblp_database.py and
    return its path."""
    import gzip
    dump, db = Path(d) / 'dblp.xml.gz', Path(d) / 'dblp.db'
    with gzip.open(dump, 'wb') as f:
        f.write(DBLP_DUMP)
    rc, out, err = run('build_dblp_database.py', '--dump', str(dump), '--db', str(db))
    assert rc == 0 and db.is_file(), f"build_dblp_database: rc={rc} out={out!r} err={err!r}"
    return db


def test_build_dblp_database_builds_the_database_from_a_dump():
    # Entities are resolved, a homepage record is skipped, an edited volume
    # lists its editors, and the title index answers a phrase query. A second
    # run leaves the database alone, and a missing dump is an invalid argument.
    import sqlite3
    with tempfile.TemporaryDirectory() as d:
        db = build_dblp_fixture(d)
        con = sqlite3.connect(str(db))
        keys = [r[0] for r in con.execute('SELECT key FROM publications ORDER BY id')]
        assert keys == ['conf/icse/Nam24', 'journals/corr/abs-2310-06770',
                        'conf/iclr/Jimenez24', 'conf/x/2020'], keys
        names = {r[0] for r in con.execute('SELECT name FROM authors')}
        assert {'Jürgen Möller', 'Ann Åberg'} <= names and 'Jane Doe' not in names, names
        hits = con.execute("SELECT rowid FROM publications_fts WHERE publications_fts MATCH "
                           "'\"swe bench can language models\"'").fetchall()
        assert len(hits) == 2, hits
        assert dict(con.execute('SELECT key, value FROM metadata'))['publication_count'] == '4'
        con.close()
        rc, out, err = run('build_dblp_database.py', '--dump', str(Path(d) / 'dblp.xml.gz'), '--db', str(db))
        assert rc == 0 and 'exists' in out, (rc, out, err)
        rc, out, err = run('build_dblp_database.py', '--dump', str(Path(d) / 'none.gz'), '--db', str(Path(d) / 'x.db'))
        assert rc == 2 and 'no dump' in err, (rc, err)


def test_build_dblp_database_resolves_an_entity_split_across_chunks():
    # A title of 200,000 entities is longer than a read of the dump, so a
    # read ends inside an entity in one of two dumps that differ by one byte.
    # build_dblp_database.py resolves every entity in both dumps.
    import gzip
    import sqlite3
    title = '&uuml;' * 200_000
    for pad in ('', 'x'):
        with tempfile.TemporaryDirectory() as d:
            dump, db = Path(d) / 'dblp.xml.gz', Path(d) / 'dblp.db'
            with gzip.open(dump, 'wb') as f:
                f.write(('<?xml version="1.0" encoding="ISO-8859-1"?>\n<!DOCTYPE dblp SYSTEM "dblp.dtd">\n'
                         f'<dblp>\n<article key="journals/x/A{pad}"><author>Ann</author><title>{title}</title>'
                         '<journal>X</journal><year>2020</year></article>\n</dblp>\n').encode('ascii'))
            rc, out, err = run('build_dblp_database.py', '--dump', str(dump), '--db', str(db))
            assert rc == 0, (rc, err)
            con = sqlite3.connect(str(db))
            stored = con.execute('SELECT title FROM publications').fetchone()[0]
            con.close()
            assert stored == 'ü' * 200_000, (pad, stored[:40], len(stored))


def test_verify_references_reads_the_local_dblp_database():
    # Without a network, the local DBLP database finds a title as a phrase,
    # with LaTeX braces and a hyphen, and a title in other case. The published
    # version comes before the CoRR preprint, so an entry for the preprint
    # does not match its year. A title that DBLP does not hold goes to
    # CrossRef. A missing or unreadable database is reported with the command
    # that builds it.
    bib = ('@inproceedings{iclr, title = {{SWE}-bench: Can Language Models Resolve Real-world {G}ithub Issues?},\n'
           '  booktitle = {ICLR}, year = {2024}}\n'
           '@article{corr, title = {{SWE}-bench: Can Language Models Resolve Real-world {G}ithub Issues?},\n'
           '  journal = {CoRR}, year = {2023}}\n'
           '@inproceedings{icse, title = {Using an {LLM} to help with code understanding}, year = {2024}}\n'
           '@misc{unknown, title = {A title that no record has at all}}\n')
    with tempfile.TemporaryDirectory() as d:
        rc, verdicts, err = _verify(bib, FakeScholarlyWeb(down=True), dblp=build_dblp_fixture(d))
        assert rc == 0 and '4 publications' in err, (rc, err)
        assert {key: v[0] for key, v in verdicts.items()} == {
            'corr': 'year-mismatch', 'unknown': 'unchecked-offline'}, verdicts
        junk = Path(d) / 'junk.db'
        write(junk, 'not a database')
        rc, verdicts, err = _verify('@misc{nodata, note = {x}}\n', FakeScholarlyWeb(down=True), dblp=junk)
        assert rc == 0 and 'is not a DBLP database' in err, (rc, err)
        bib = Path(d) / 'refs.bib'
        write(bib, '@misc{nodata,\n  note = {placeholder}\n}\n')
        rc, out, err = run('verify_references.py', str(bib), '--dblp', str(Path(d) / 'missing.db'))
        assert rc == 0, (rc, err)
        for token in ('no local DBLP database', 'build_dblp_database.py', '--db', 'AI_SLOP_DBLP', 'DBLP not checked'):
            assert token in err, f"missing {token!r}: {err!r}"



# Four DBLP records and the entries that dblp.org exported for them, without
# the timestamp field. A paper comes before the proceedings that it names in
# <crossref>, as in the dump. The entries cover editors and a series from the
# proceedings, an ampersand, accents with a dotless i, braced words of
# uppercase letters, escaped underscores, a CoRR preprint, and line breaks.
DBLP_BIBTEX_DUMP = b"""<?xml version="1.0" encoding="ISO-8859-1"?>
<!DOCTYPE dblp SYSTEM "dblp.dtd">
<dblp>
<inproceedings mdate="2023-03-10" key="conf/semweb/NiesMVCGMW13"><author>Tom De Nies</author><author>Sara Magliacane</author><author>Ruben Verborgh</author><author>Sam Coppens</author><author>Paul Groth</author><author>Erik Mannens</author><author>Rik Van de Walle</author><title>Git2PROV: Exposing Version Control System Content as W3C PROV.</title><pages>125-128</pages><year>2013</year><booktitle>ISWC (Posters &amp; Demos)</booktitle><ee type="oa">https://ceur-ws.org/Vol-1035/iswc2013_demo_32.pdf</ee><crossref>conf/semweb/2013p</crossref><url>db/conf/semweb/iswc2013p.html#NiesMVCGMW13</url></inproceedings>
<proceedings mdate="2023-03-10" key="conf/semweb/2013p"><editor>Eva Blomqvist</editor><editor>Tudor Groza</editor><title>Proceedings of the ISWC 2013 Posters &amp; Demonstrations Track, Sydney, Australia, October 23, 2013</title><publisher>CEUR-WS.org</publisher><series href="db/series/ceurws/index.html">CEUR Workshop Proceedings</series><volume>1035</volume><year>2013</year><ee type="oa">https://ceur-ws.org/Vol-1035</ee><booktitle>ISWC (Posters &amp; Demos)</booktitle><url>db/conf/semweb/iswc2013p.html</url></proceedings>
<article mdate="2026-01-26" key="journals/corr/abs-2512-22256" publtype="informal"><author>Zhonghao Jiang</author><author>David Lo 0001</author><author>Zhongxin Liu 0002</author><title>Agentic Software Issue Resolution with Large Language Models: A Survey.</title><year>2025</year><month>December</month><volume>abs/2512.22256</volume><journal>CoRR</journal><ee type="oa">https://doi.org/10.48550/arXiv.2512.22256</ee><url>db/journals/corr/corr2512.html#abs-2512-22256</url></article>
<www key="homepages/x/JaneDoe"><author>Jane Doe</author><title>Home Page</title></www>
<article mdate="2024-12-09" key="journals/tse/ChenCL24"><author orcid="0009-0005-6072-4064">Pengzhou Chen</author><author>Tao Chen 0001</author><author>Miqing Li</author><title>MMO: Meta Multi-Objectivization for Software Configuration Tuning.</title><pages>1478-1504</pages><year>2024</year><month>June</month><volume>50</volume><journal>IEEE Trans. Software Eng.</journal><number>6</number><ee type="oa">https://doi.org/10.1109/TSE.2024.3388910</ee><url>db/journals/tse/tse50.html#ChenCL24</url></article>
<inproceedings mdate="2021-07-02" key="conf/iwpc/LanghoutA21"><author>Chris Langhout</author><author>Maur&iacute;cio Aniche</author><title>Atoms of Confusion in Java.</title><pages>25-35</pages><year>2021</year><booktitle>ICPC</booktitle><ee>https://doi.org/10.1109/ICPC52881.2021.00012</ee><crossref>conf/iwpc/2021</crossref><url>db/conf/iwpc/icpc2021.html#LanghoutA21</url></inproceedings>
<proceedings mdate="2021-07-02" key="conf/iwpc/2021"><title>29th IEEE/ACM International Conference on Program Comprehension, ICPC 2021, Madrid, Spain, May 20-21, 2021</title><booktitle>ICPC</booktitle><publisher>IEEE</publisher><year>2021</year><isbn>978-1-6654-1403-6</isbn><ee>https://doi.org/10.1109/ICPC52881.2021</ee><url>db/conf/iwpc/icpc2021.html</url></proceedings>
</dblp>
"""

DBLP_EXPORTS = {
    'conf/semweb/NiesMVCGMW13': r"""@inproceedings{DBLP:conf/semweb/NiesMVCGMW13,
  author       = {Tom De Nies and
                  Sara Magliacane and
                  Ruben Verborgh and
                  Sam Coppens and
                  Paul Groth and
                  Erik Mannens and
                  Rik Van de Walle},
  editor       = {Eva Blomqvist and
                  Tudor Groza},
  title        = {Git2PROV: Exposing Version Control System Content as {W3C} {PROV}},
  booktitle    = {Proceedings of the {ISWC} 2013 Posters {\&} Demonstrations Track,
                  Sydney, Australia, October 23, 2013},
  series       = {{CEUR} Workshop Proceedings},
  volume       = {1035},
  pages        = {125--128},
  publisher    = {CEUR-WS.org},
  year         = {2013},
  url          = {https://ceur-ws.org/Vol-1035/iswc2013\_demo\_32.pdf},
  biburl       = {https://dblp.org/rec/conf/semweb/NiesMVCGMW13.bib},
  bibsource    = {dblp computer science bibliography, https://dblp.org}
}
""",
    'journals/corr/abs-2512-22256': r"""@article{DBLP:journals/corr/abs-2512-22256,
  author       = {Zhonghao Jiang and
                  David Lo and
                  Zhongxin Liu},
  title        = {Agentic Software Issue Resolution with Large Language Models: {A}
                  Survey},
  journal      = {CoRR},
  volume       = {abs/2512.22256},
  year         = {2025},
  url          = {https://doi.org/10.48550/arXiv.2512.22256},
  doi          = {10.48550/ARXIV.2512.22256},
  eprinttype   = {arXiv},
  eprint       = {2512.22256},
  biburl       = {https://dblp.org/rec/journals/corr/abs-2512-22256.bib},
  bibsource    = {dblp computer science bibliography, https://dblp.org}
}
""",
    'journals/tse/ChenCL24': r"""@article{DBLP:journals/tse/ChenCL24,
  author       = {Pengzhou Chen and
                  Tao Chen and
                  Miqing Li},
  title        = {{MMO:} Meta Multi-Objectivization for Software Configuration Tuning},
  journal      = {{IEEE} Trans. Software Eng.},
  volume       = {50},
  number       = {6},
  pages        = {1478--1504},
  year         = {2024},
  url          = {https://doi.org/10.1109/TSE.2024.3388910},
  doi          = {10.1109/TSE.2024.3388910},
  biburl       = {https://dblp.org/rec/journals/tse/ChenCL24.bib},
  bibsource    = {dblp computer science bibliography, https://dblp.org}
}
""",
    'conf/iwpc/LanghoutA21': r"""@inproceedings{DBLP:conf/iwpc/LanghoutA21,
  author       = {Chris Langhout and
                  Maur{\'{\i}}cio Aniche},
  title        = {Atoms of Confusion in Java},
  booktitle    = {29th {IEEE/ACM} International Conference on Program Comprehension,
                  {ICPC} 2021, Madrid, Spain, May 20-21, 2021},
  pages        = {25--35},
  publisher    = {{IEEE}},
  year         = {2021},
  url          = {https://doi.org/10.1109/ICPC52881.2021.00012},
  doi          = {10.1109/ICPC52881.2021.00012},
  biburl       = {https://dblp.org/rec/conf/iwpc/LanghoutA21.bib},
  bibsource    = {dblp computer science bibliography, https://dblp.org}
}
""",
}


def _export_dblp_records_dump(d):
    import gzip
    dump = Path(d) / 'dblp.xml.gz'
    with gzip.open(dump, 'wb') as f:
        f.write(DBLP_BIBTEX_DUMP)
    return dump


def test_export_dblp_records_reproduces_the_exports_of_dblp():
    # The entries are those of dblp.org, in the order of the request. An
    # unknown key is reported, and the entries of the other keys are written.
    with tempfile.TemporaryDirectory() as d:
        dump = str(_export_dblp_records_dump(d))
        keys = list(DBLP_EXPORTS)[::-1]
        rc, out, err = run('export_dblp_records.py', '--dump', dump, *keys)
        assert rc == 0 and not err, (rc, err)
        assert out == '\n'.join(DBLP_EXPORTS[k] for k in keys), out
        rc, out, err = run('export_dblp_records.py', '--dump', dump, '--drop', 'biburl',
                           '--drop', 'bibsource', 'journals/tse/ChenCL24', 'conf/x/None99')
        assert rc == 1 and 'not in the DBLP dump: key conf/x/None99' in err, (rc, err)
        assert out.startswith('@article{DBLP:journals/tse/ChenCL24,') and 'bib' not in out[40:], out


def test_export_dblp_records_lean_entries():
    # --lean leaves out the editors, the publisher, and the URL and arXiv
    # number beside a DOI, and cuts the title of the proceedings after the
    # venue and its year, without "Proceedings of the" and joint events. A
    # paper without a DOI keeps its URL, and a title of proceedings without a
    # part such as "ICPC 2021" stays in full.
    with tempfile.TemporaryDirectory() as d:
        dump = str(_export_dblp_records_dump(d))
        rc, out, err = run('export_dblp_records.py', '--dump', dump, '--lean', 'conf/iwpc/LanghoutA21',
                           'journals/corr/abs-2512-22256', 'conf/semweb/NiesMVCGMW13')
        assert rc == 0, (rc, err)
        langhout, corr, nies = out.split('\n\n')
        assert langhout == r"""@inproceedings{DBLP:conf/iwpc/LanghoutA21,
  author       = {Chris Langhout and
                  Maur{\'{\i}}cio Aniche},
  title        = {Atoms of Confusion in Java},
  booktitle    = {29th {IEEE/ACM} International Conference on Program Comprehension,
                  {ICPC} 2021},
  pages        = {25--35},
  year         = {2021},
  doi          = {10.1109/ICPC52881.2021.00012}
}""", langhout
        assert 'doi          = {10.48550/ARXIV.2512.22256}' in corr
        assert not re.search(r'^  (url|eprint|eprinttype|biburl) ', corr, re.M), corr
        assert 'url          = {https://ceur-ws.org/Vol-1035/iswc2013\\_demo\\_32.pdf}' in nies, nies
        assert 'Sydney, Australia' in nies and not re.search(r'^  (editor|publisher) ', nies, re.M), nies
        assert 'NiesMVCGMW13: the title of the proceedings has no part' in err, err
    # The title of each proceedings, and the booktitle that --lean writes for
    # a paper in it. A comma inside the name of a venue does not start a
    # further event, and a title without a part such as "POPL 1994" before
    # the dates keeps them.
    saner = 'IEEE International Conference on Software Analysis, Evolution and Reengineering, SANER 2026'
    titles = (
        ('Proceedings of the 2026 IEEE/ACM 3rd International Flaky Tests Workshop, FTW 2026, Rio de Janeiro, '
         'Brazil, April 12-18, 2026', '2026 IEEE/ACM 3rd International Flaky Tests Workshop, FTW 2026'),
        ("Proceedings of the 9th Annual ACM Symposium on Parallel Algorithms and Architectures, SPAA '97, "
         "Newport, RI, USA, June 23-25, 1997",
         "9th Annual ACM Symposium on Parallel Algorithms and Architectures, SPAA '97"),
        ('Proceedings of the Workshop on X, January 20, 1994, Portland, Oregon, USA, in conjunction with POPL 1994',
         'Workshop on X, January 20, 1994, Portland, Oregon, USA, in conjunction with POPL 1994'),
        ('Proceedings of the 15th International Conference on Mining Software Repositories, MSR 2018, '
         'Gothenburg, Sweden, May 28-29, 2018',
         '15th International Conference on Mining Software Repositories, MSR 2018'),
        ('Fortieth AAAI Conference on Artificial Intelligence, Thirty-Eighth Conference on Innovative '
         'Applications of Artificial Intelligence, Sixteenth Symposium on Educational Advances in '
         'Artificial Intelligence, AAAI 2026, Singapore, January 20-27, 2026',
         'Fortieth AAAI Conference on Artificial Intelligence, AAAI 2026'),
        (saner + ', Limassol, Cyprus, March 17-20, 2026', saner),
    )
    import gzip
    import html
    xml = ''.join(f'<inproceedings key="conf/p/P{i}"><author>Ann Lee</author><title>Paper {i}.</title>'
                  f'<year>2020</year><booktitle>P</booktitle><crossref>conf/p/{i}</crossref></inproceedings>\n'
                  f'<proceedings key="conf/p/{i}"><title>{html.escape(title, quote=False)}</title><year>2020</year>'
                  f'</proceedings>\n' for i, (title, _) in enumerate(titles))
    with tempfile.TemporaryDirectory() as d:
        dump = Path(d) / 'dblp.xml.gz'
        with gzip.open(dump, 'wb') as f:
            f.write(('<?xml version="1.0" encoding="ISO-8859-1"?>\n<!DOCTYPE dblp SYSTEM "dblp.dtd">\n'
                     f'<dblp>\n{xml}</dblp>\n').encode('ascii'))
        rc, out, err = run('export_dblp_records.py', '--dump', str(dump), '--lean',
                           *(f'conf/p/P{i}' for i in range(len(titles))))
        assert rc == 0, (rc, err)
    booktitles = [' '.join(re.sub(r'[{}]', '', value).split())
                  for value in re.findall(r'^  booktitle += \{(.*?)\},$', out, re.M | re.S)]
    assert booktitles == [lean for _, lean in titles], booktitles
    assert 'conf/p/P2: the title of the proceedings has no part' in err, err


def test_update_bib_entries_rewrites_a_bibliography():
    # update_bib_entries.py rewrites the entries with a DBLP key in place. It keeps the
    # text between the entries, the entries without a DBLP key, the entries
    # with the field manualupdate, and an entry with a record that is not in
    # the dump, and a second run changes nothing.
    with tempfile.TemporaryDirectory() as d:
        dump = str(_export_dblp_records_dump(d))
        rc, lean, err = run('export_dblp_records.py', '--dump', dump, '--lean', 'conf/iwpc/LanghoutA21')
        assert rc == 0, (rc, err)
        manual = ('@article{DBLP:journals/tse/ChenCL24,\n'
                  '  manualupdate = {Title of the paper. DBLP has "a title".},\n'
                  '  title        = {A Title}\n}')
        other = '@misc{site,\n  title = {A Site},\n  url = {https://example.org}\n}'
        gone = '@article{DBLP:conf/x/None99,\n  title = {Gone}\n}'
        bib = Path(d) / 'references.bib'
        bib.write_text('% Papers.\n@inproceedings{DBLP:conf/iwpc/LanghoutA21,\n  title = {Old}\n}\n\n'
                       f'{manual}\n\n{other}\n\n{gone}\n', encoding='utf-8')
        rc, out, err = run('update_bib_entries.py', '--dump', dump, '--lean', str(bib))
        text = bib.read_text(encoding='utf-8')
        assert rc == 1 and not out, (rc, out, err)
        assert text == f'% Papers.\n{lean}\n{manual}\n\n{other}\n\n{gone}\n', text
        assert '1 entries written from DBLP, 1 of them changed' in err, err
        assert 'field manualupdate marks them as changed by hand: DBLP:journals/tse/ChenCL24' in err, err
        assert 'not in the DBLP dump: key conf/x/None99; the entry stays as it is' in err, err
        rc, out, err = run('update_bib_entries.py', '--dump', dump, '--lean', str(bib))
        assert bib.read_text(encoding='utf-8') == text and '1 of them changed' not in err, err
        rc, out, err = run('update_bib_entries.py', '--dump', dump, str(bib), 'conf/iwpc/LanghoutA21')
        assert rc == 2 and 'unrecognized arguments' in err, (rc, err)
        rc, out, err = run('update_bib_entries.py', '--dump', dump)
        assert rc == 2 and 'BIB' in err, (rc, err)
        rc, out, err = run('update_bib_entries.py', '--dump', dump, str(Path(d) / 'none.bib'))
        assert rc == 1 and 'no BibTeX file at' in err, (rc, err)
        rc, out, err = run('update_bib_entries.py', '--dump', str(Path(d) / 'none.gz'), str(bib))
        assert rc == 1 and 'no DBLP dump at' in err and 'build_dblp_database.py' in err, (rc, err)


def test_export_dblp_records_finds_a_record_by_title():
    # --title searches the database that build_dblp_database.py builds from the same dump.
    with tempfile.TemporaryDirectory() as d:
        dump = _export_dblp_records_dump(d)
        db = Path(d) / 'dblp.db'
        rc, out, err = run('build_dblp_database.py', '--dump', str(dump), '--db', str(db))
        assert rc == 0, (rc, out, err)
        rc, out, err = run('export_dblp_records.py', '--db', str(db), '--title', 'Atoms of confusion in {J}ava')
        assert rc == 0 and out == DBLP_EXPORTS['conf/iwpc/LanghoutA21'], (rc, out, err)
        rc, out, err = run('export_dblp_records.py', '--db', str(db), '--title', 'A title that no record has')
        assert rc == 1 and "not in the DBLP dump: title 'A title that no record has'" in err, (rc, err)


def test_export_dblp_records_usage_and_missing_dump():
    with tempfile.TemporaryDirectory() as d:
        rc, out, err = run('export_dblp_records.py', '--dump', str(Path(d) / 'dblp.xml.gz'))
        assert rc == 2 and 'name at least one DBLP key' in err, (rc, err)
        rc, out, err = run('export_dblp_records.py', '--db', str(Path(d) / 'dblp.db'), 'conf/x/A20')
        assert rc == 1 and 'no DBLP dump at' in err and 'build_dblp_database.py' in err, (rc, err)


def test_export_dblp_records_braces_names_and_unmapped_characters():
    # In the title, words of uppercase letters are braced, except a single
    # letter that starts the value and a word with a period, and a Greek
    # letter stays UTF-8. In the authors, a quoted nickname is braced, and a
    # homonym number is dropped.
    import gzip
    records = (
        ('A Study of LLMs: A Survey.', "Florian 'Floyd' Mueller"),
        ('Why AI? The U.S. View of IEEE/ACM.', 'Hao Li 0094'),
        ('&Ouml;tzi and &#945;-Tests.', 'Jean-Marc J&eacute;z&eacute;quel'),
    )
    xml = ''.join(f'<article key="journals/x/K{i}"><author>{author}</author><title>{title}</title>'
                  f'<journal>X</journal><year>2020</year></article>\n' for i, (title, author) in enumerate(records))
    with tempfile.TemporaryDirectory() as d:
        dump = Path(d) / 'dblp.xml.gz'
        with gzip.open(dump, 'wb') as f:
            f.write(('<?xml version="1.0" encoding="ISO-8859-1"?>\n<!DOCTYPE dblp SYSTEM "dblp.dtd">\n'
                     f'<dblp>\n{xml}</dblp>\n').encode('ascii'))
        rc, out, err = run('export_dblp_records.py', '--dump', str(dump), 'journals/x/K0', 'journals/x/K1', 'journals/x/K2')
        assert rc == 0, (rc, err)
    for field in ('{A Study of LLMs: {A} Survey}', '{Why AI? The U.S. View of {IEEE/ACM}}',
                  r'{{\"{O}}tzi and α-Tests}', "{Florian {'}Floyd{'} Mueller}", '{Hao Li}',
                  r"{Jean{-}Marc J{\'{e}}z{\'{e}}quel}"):
        assert field in out, (field, out)


def test_verify_references_resolves_datacite_dois_at_doi_org():
    # A DOI that CrossRef does not hold is resolved at doi.org with a request
    # for CSL JSON, and its record (no container, publisher arXiv) matches an
    # entry filed under CoRR. A DOI that neither CrossRef nor doi.org resolves
    # is reported.
    csl = {'title': 'SWE-bench: Can Language Models Resolve Real-World GitHub Issues?',
           'issued': {'date-parts': [[2023]]}, 'publisher': 'arXiv', 'DOI': '10.48550/ARXIV.2310.06770'}
    web = FakeScholarlyWeb(csl={'10.48550/arXiv.2310.06770': csl})
    bib = ('@article{swe, title = {{SWE}-bench: Can Language Models Resolve Real-World {GitHub} Issues?},\n'
           '  journal = {CoRR}, year = {2023}, doi = {10.48550/arXiv.2310.06770}}\n'
           '@article{gone, title = {A Study}, doi = {10.1145/0000000.9999999}}\n')
    rc, verdicts, err = _verify(bib, web)
    assert rc == 0 and {key: v[0] for key, v in verdicts.items()} == {'gone': 'doi-not-found'}, (verdicts, err)
    assert web.hosts() == ['api.crossref.org', 'doi.org'] * 2, web.hosts()


def test_verify_references_retries_a_rate_limit():
    # After HTTP 429, the script waits for the Retry-After seconds and sends
    # the request to CrossRef again. A 429 that persists leaves the entry
    # `unchecked-offline`.
    import urllib.error
    work = FakeScholarlyWeb(works=[_work('10.1/x', 'A Study', 'X', 2020)])

    def limited(times):
        def web(req):
            if len(work.requests) < times:
                work.requests.append(req)
                raise urllib.error.HTTPError(req.full_url, 429, 'Too Many Requests', {'Retry-After': '7'}, None)
            return work(req)
        return web
    bib = '@article{a, title = {A Study}, year = {2020}, doi = {10.1/x}}\n'
    sleeps = []
    rc, verdicts, err = _verify(bib, limited(1), sleeps=sleeps)
    assert rc == 0 and verdicts == {} and len(work.requests) == 2 and 7.0 in sleeps, (verdicts, work.requests, sleeps)
    work.requests.clear()
    rc, verdicts, err = _verify(bib, limited(100))
    assert rc == 0 and verdicts['a'][0] == 'unchecked-offline', (verdicts, err)


class FakeResponse:
    """A urlopen response with a body and headers, usable in a with block."""

    def __init__(self, body, headers=None):
        import io
        self.stream = io.BytesIO(body)
        self.headers = headers or {}

    def read(self, n=-1):
        return self.stream.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_verify_references_crossref_query_and_responses():
    # The CrossRef search sends the title with the first three author names
    # and a field list, and with --mailto, the contact address in the query
    # and the User-Agent. A value that is not an address is dropped with a
    # warning. A gzipped answer is decompressed.
    import gzip
    import urllib.parse
    seen = []
    body = gzip.compress(b'{"message": {"items": [{"title": ["A Study"], "DOI": "10.1/x"}]}}')

    def web(req):
        seen.append(req)
        return FakeResponse(body, {'Content-Encoding': 'gzip'})
    bib = '@article{a, title = {A Study}, author = {Doe, {Jane} and John Smith and {OpenAI} and Ann Lee and others}}\n'
    rc, verdicts, err = _verify(bib, web, '--mailto', 'me@example.org')
    assert rc == 0 and verdicts == {}, (verdicts, err)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(seen[0].full_url).query)
    assert query['query.bibliographic'] == ['A Study Jane Doe John Smith OpenAI'], query
    assert {'DOI', 'title', 'container-title', 'issued'} <= set(query['select'][0].split(',')), query
    assert query['mailto'] == ['me@example.org'], query
    assert 'mailto:me@example.org)' in seen[0].get_header('User-agent'), seen[0].headers
    seen.clear()
    rc, verdicts, err = _verify(bib, web, '--mailto', '@example.org')
    assert rc == 0 and 'is not an email address' in err, (rc, err)
    assert 'mailto' not in seen[0].full_url and 'mailto' not in seen[0].get_header('User-agent'), seen[0].full_url


def test_verify_references_retries_a_title_split_by_a_line_break():
    # A title with a word split by a line break matches the indexed spelling.
    # When the first search does not find a match, the script searches again
    # with the hyphens of the title removed. A compound keeps its hyphen, so
    # its first search matches.
    def search(query):
        title = 'Modeling Library Popularity' if 'popularity' in query else 'Model-driven testing of robots'
        return [_work('10.1/x', title, 'X', 2020)]
    web = FakeScholarlyWeb(search=search)
    bib = ('@article{split, title = {Modeling library popu-larity}, author = {A B}}\n'
           '@article{compound, title = {Model-Driven Testing of Robots}, author = {C D}}\n')
    rc, verdicts, err = _verify(bib, web)
    assert rc == 0 and verdicts == {}, (verdicts, err)
    import urllib.parse
    queries = [urllib.parse.parse_qs(urllib.parse.urlsplit(req.full_url).query)['query.bibliographic'][0]
               for req in web.requests]
    assert queries == ['Modeling library popu-larity A B', 'Modeling library popularity A B',
                       'Model-Driven Testing of Robots C D'], queries


def test_update_dblp_database_reads_the_checksum_before_downloading():
    # update_dblp_database.py finds the newest dump and reads its checksum
    # before the download. Without a checksum, it checks the gzip header and
    # builds the database. A wrong checksum discards the download and leaves
    # the dump and the database as they were. The test replaces only the
    # network.
    import contextlib
    import gzip
    import hashlib
    import io
    import urllib.error
    sys.path.insert(0, str(SCRIPTS))
    import build_dblp_database
    import update_dblp_database
    payload = gzip.compress(DBLP_DUMP)

    def network(md5):
        def urlopen(req, timeout=None):
            url = req.full_url
            if req.get_method() == 'HEAD':
                response = FakeResponse(b'')
                response.status = 200
                return response
            if url.endswith('.md5'):
                if md5 is None:
                    raise urllib.error.HTTPError(url, 404, 'Not Found', {}, None)
                return FakeResponse(f'{md5}  dblp.xml.gz\n'.encode())
            return FakeResponse(payload, {'Content-Length': str(len(payload))})
        return urlopen

    def update(db, md5):
        out, err = io.StringIO(), io.StringIO()
        saved = build_dblp_database.urllib.request.urlopen
        build_dblp_database.urllib.request.urlopen = network(md5)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = update_dblp_database.main(['update_dblp_database.py', '--db', str(db)])
        finally:
            build_dblp_database.urllib.request.urlopen = saved
        return rc, err.getvalue()

    with tempfile.TemporaryDirectory() as d:
        db, dump = Path(d) / 'dblp.db', Path(d) / 'dblp.xml.gz'
        rc, err = update(db, None)
        assert rc == 0 and db.is_file() and dump.read_bytes() == payload, (rc, err)
        assert 'only the gzip header is checked' in err, err
        dump.write_bytes(b'old')
        built = db.read_bytes()
        rc, err = update(db, '0' * 32)
        assert rc == 1 and 'does not match the published checksum' in err, (rc, err)
        assert dump.read_bytes() == b'old' and db.read_bytes() == built, 'a wrong download changed a file'
        assert not (Path(d) / 'dblp.xml.gz.part').exists()
        rc, err = update(db, hashlib.md5(payload).hexdigest())
        assert rc == 0 and dump.read_bytes() == payload and 'gzip header' not in err, (rc, err)


def test_find_latex_root_skips_subfiles_chapters():
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'thesis.tex',
              '\\documentclass{book}\n\\usepackage{subfiles}\n\\begin{document}\n\\subfile{ch1}\n\\end{document}\n')
        for ch in ('ch1', 'ch2'):
            write(Path(d) / f'{ch}.tex',
                  '\\documentclass[thesis.tex]{subfiles}\n\\begin{document}\nText.\n\\end{document}\n')
        rc, out, err = run('find_latex_root.py', d)
        assert rc == 0 and out.strip().endswith('thesis.tex'), f"subfiles: rc={rc} out={out!r}"


def test_find_ungrounded_citations_follows_input_and_multiline_cites():
    import json
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'main.tex',
              '\\documentclass{a}\n\\begin{document}\nA claim~\\cite{a,\n  b}.\n'
              '% GROUNDING: a -- "x"\n\\input{sec}\n\\end{document}\n')
        write(Path(d) / 'sec.tex', 'Second~\\cite{c}.\n')
        rc, out, err = run('find_ungrounded_citations.py', str(Path(d) / 'main.tex'))
        assert rc == 0, f"follow: rc={rc} err={err!r}"
        assert 'considered 2 cite call(s) across 2 file(s)' in err, f"follow: summary: {err!r}"
        missing = [l for l in out.split('\n') if '\tungrounded-citation\t' in l]
        assert len(missing) == 1 and '\tc\t' in missing[0] and 'sec.tex' in missing[0], \
            f"follow: expected only sec.tex's cite missing: {missing!r}"
        rc, out, err = run('extract_cites.py', d)
        sites = [(s['line'], s['end_line'], s['keys'], s['grounded']) for s in json.loads(out)['sites']]
        assert sites == [(3, 4, ['a', 'b'], True), (1, 1, ['c'], False)], f"follow: extract disagrees: {sites!r}"


def test_insert_grounding_multiline_cite_comment_after_closing_line():
    import json
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'main.tex'
        write(tex, '\\documentclass{a}\n\\begin{document}\nA claim~\\cite{m1,\n  m2}.\n\\end{document}\n')
        rc, out, err = run('extract_cites.py', d)
        extract = Path(d) / 'e.json'
        write(extract, out)
        write(Path(d) / 'q.json', json.dumps({'m1': {'quote': 'one'}, 'm2': {'todo': 'paywalled'}}))
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert rc == 0 and 'inserted 2' in err, f"multiline insert: rc={rc} err={err!r}"
        lines = tex.read_text(encoding='utf-8').splitlines()
        assert lines[3] == '  m2}.' and lines[4].startswith('% GROUNDING: m1') \
            and lines[5].startswith('% GROUNDING: m2'), f"multiline insert: placement: {lines!r}"
        rc, out, err = run('extract_cites.py', d)
        write(extract, out)
        rc, out, err = run('insert_grounding.py', str(extract), str(Path(d) / 'q.json'))
        assert 'inserted 0' in err, f"multiline insert: not idempotent: {err!r}"


def test_parse_bib_entries_escaped_quotes_concatenation_and_accents():
    import parse_bib_entries
    text = (r'@article{esc, title = "Quoted \"inner\" title", journal = JCS # " Letters", year = 2020}' + '\n'
            r'@article{acc, title = {Gr{\"u}n and M{\"u}ller: {\'E}tude of \c{c} and \ss}, year = {2020}}' + '\n')
    entries = {k: f for k, _, f in parse_bib_entries.iter_entries(text)}
    assert entries['esc']['title'] == 'Quoted "inner" title', entries['esc']
    assert entries['esc']['journal'] == 'JCS Letters', entries['esc']
    assert entries['acc']['title'] == 'Grün and Müller: Étude of ç and ß', entries['acc']


def test_check_quotes_and_mark_quotes_unverified():
    import json
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / 'smith.txt'
        write(src, 'Intro.\nWe found that the effect per-\nsisted across all three groups, "as expected".\n')
        page = Path(d) / 'lee.html'
        write(page, '<html><body><script>x()</script><p>Latency fell by 40&#37; after the change.</p></body></html>')
        pdf = Path(d) / 'jones.pdf'
        pdf.write_bytes(b'%PDF-1.4\x00binary')
        quotes = Path(d) / 'q.json'
        write(quotes, json.dumps({
            'smith': {'quote': 'the effect persisted across all three groups, \u201cas expected\u201d', 'source': str(src)},
            'lee': {'quote': 'Latency fell by 40% after the change.', 'source': str(page)},
            'wrong': {'quote': 'a sentence that is not in the file', 'source': str(src)},
            'jones': {'quote': 'anything', 'source': str(pdf)},
            'gone': {'quote': 'anything', 'source': str(Path(d) / 'missing.txt')},
            'nosrc': {'quote': 'anything'},
            'todo': {'todo': 'paywalled'},
        }))
        rc, out, err = run('check_quotes.py', str(quotes))
        assert rc == 0, f"check_quotes: rc={rc} err={err!r}"
        verdicts = {l.split('\t')[0]: l.split('\t')[1] for l in out.split('\n') if l}
        assert verdicts == {'smith': 'confirmed', 'lee': 'confirmed', 'wrong': 'not-in-source',
                            'jones': 'unverifiable', 'gone': 'unreachable', 'nosrc': 'unverifiable'}, verdicts
        assert json.loads(quotes.read_text(encoding='utf-8'))['wrong']['quote'], "check_quotes: rewrote the quotes"
        assert run('check_quotes.py', str(quotes), '--apply')[0] == 2, 'check_quotes: accepted --apply'
        rc, marked, err = run('mark_quotes_unverified.py', str(quotes))
        assert rc == 0 and marked == out, f"mark_quotes_unverified: rc={rc} err={err!r}"
        data = json.loads(quotes.read_text(encoding='utf-8'))
        assert data['wrong'] == {'todo': 'unverified', 'source': str(src)}, data['wrong']
        assert data['smith']['quote'].startswith('the effect'), "check_quotes: confirmed quote altered"
        assert '1 downgraded' in err, f"mark_quotes_unverified: summary: {err!r}"


def test_check_quotes_sources_dir_and_bad_json():
    import json
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'src').mkdir()
        write(Path(d) / 'src' / 'k.md', 'The quote is here.\n')
        quotes = Path(d) / 'q.json'
        write(quotes, json.dumps({'k': {'quote': 'The quote is here.', 'source': 'k.md'}}))
        rc, out, err = run('check_quotes.py', str(quotes), '--sources-dir', str(Path(d) / 'src'))
        assert rc == 0 and 'k\tconfirmed' in out, f"sources-dir: rc={rc} out={out!r}"
        write(quotes, '{not json')
        rc, out, err = run('check_quotes.py', str(quotes))
        assert rc == 2 and 'not valid JSON' in err, f"bad json: rc={rc} err={err!r}"


# ---------- the plugin follows its own rules ----------

def test_first_party_prose_avoids_the_plain_words_seeds():
    """`G.plain-words` names "lives in" as a colorful synonym for "is in",
    "shape" as one for "structure" or "format", and "cut" as one for "publish"
    or "create". The Markdown, docstrings, and comments of the plugin itself must not
    use them or a variant such as "lives under", "shaped", or "re-cut", except
    inside double quotes or a code span. "Cut" counts only before a release, a
    tag, a branch, or a reference, since the rules use it for removing text.
    CHANGELOG.md, this file, and the upstream-owned files are skipped."""
    repo_root = SCRIPTS.parent.parent.parent
    rc, out, err = run('extract_repo_text.py', str(repo_root), '--no-commits')
    assert rc == 0, f"self-scan: rc={rc} err={err!r}"
    seed = re.compile(r'\blives? (?:in|here|under|outside|inside|on|at)\b'
                      r'|(?<!\w)[Ss]hap(?:e|es|ed|ing)\b'
                      r'|\b[Rr]e-?cut\b'
                      r'|\b[Cc]ut(?:s|ting)? (?:(?:a|an|the|this|each|every|new|next) )*'
                      r'(?:revs?|releases?|tags?|branch(?:es)?|references?)\b')
    skip = ('CHANGELOG.md', 'lint_markdown.py', 'fix_markdown.py', 'check_baseline.py', 'refresh_vendored_code.py',
            'run_smoke_suite.py', '_vendor/', 'bundled_licenses/')
    offenders = []
    for line in out.split('\n'):
        if not line or line.startswith('commit '):
            continue
        rel, _, rest = line.partition(':')
        if any(s in rel for s in skip):
            continue
        _, _, text = rest.partition(':')
        text = re.sub(r'"[^"]*"', '', re.sub(r'`[^`]*`', '', text))
        if seed.search(text):
            offenders.append(line[:120])
    assert not offenders, "\"lives in\", \"shape\", or \"cut\" (G.plain-words) in first-party prose:\n  " + "\n  ".join(offenders)


def test_first_party_prose_follows_the_glossary():
    """Each deprecated term in GLOSSARY.md is forbidden in every sense in the
    Markdown, docstrings, comments, and messages of this repository, outside
    double quotes, code spans, italic mentions, and the code blocks of
    Markdown. The test reads the table with find_deprecated_terms.py, which
    matches whole words, the plural, and a phrase across a line break, so the
    test splits the words that a hyphen joins, as in "rule-set". Since
    extract_repo_text.py skips YAML front matter and JSON files, the test adds
    the front matter of each skill and the descriptions in the manifests. The
    test skips CHANGELOG.md, since each of its entries has the terms of its
    date, and the upstream-owned files."""
    repo_root = SCRIPTS.parent.parent.parent
    rc, out, err = run('extract_repo_text.py', str(repo_root), '--no-commits')
    assert rc == 0, f"self-scan: rc={rc} err={err!r}"
    skip = ('CHANGELOG.md', 'lint_markdown.py', 'fix_markdown.py', 'check_baseline.py', 'refresh_vendored_code.py',
            '_vendor/', 'bundled_licenses/')
    fenced = {}
    def in_code_block(rel, number):
        if not rel.endswith('.md'):
            return False
        if rel not in fenced:
            inside, numbers = False, set()
            for i, text in enumerate((repo_root / rel).read_text(encoding='utf-8').split('\n'), 1):
                if re.match(r'\s*(```|~~~)', text):
                    inside = not inside
                elif inside:
                    numbers.add(i)
            fenced[rel] = numbers
        return int(number) in fenced[rel]
    scanned = out.split('\n')
    tracked = subprocess.run(['git', '-C', str(repo_root), 'ls-files', '*.md', '*.json'],
                             capture_output=True, text=True, check=True).stdout.split()
    for rel in tracked:
        if any(s in rel for s in skip):
            continue
        texts = (repo_root / rel).read_text(encoding='utf-8').split('\n')
        if rel.endswith('.json'):
            scanned += [f'{rel}:{i}:{json.loads(t.split(":", 1)[1].strip().rstrip(","))}'
                        for i, t in enumerate(texts, 1) if t.lstrip().startswith('"description":')]
        elif texts[0] == '---' and '---' in texts[1:]:
            scanned += [f'{rel}:{i}:{t}' for i, t in enumerate(texts[1:texts.index('---', 1)], 2)]
    lines = []
    for line in scanned:
        rel, _, rest = line.partition(':')
        if not line or line.startswith('commit ') or any(s in rel for s in skip):
            continue
        number, _, text = rest.partition(':')
        if in_code_block(rel, number):
            continue
        text = re.sub(r'`[^`]*`', '``', text)
        text = re.sub(r'(?<=[A-Za-z])-(?=[A-Za-z])', ' ', text)
        text = re.sub(r'"[^"]*"|“[^”]*”', '""', text)
        text = re.sub(r'(?<![*\w])\*[^*\s][^*]*\*(?![*\w])', '**', text)
        lines.append(f'{rel}:{number}:{text}')
    ran = subprocess.run([sys.executable, str(SCRIPTS / 'find_deprecated_terms.py'), str(repo_root / 'GLOSSARY.md'),
                          f'--root={repo_root}'], input='\n'.join(lines) + '\n', capture_output=True, text=True)
    assert ran.returncode == 0, f"find_deprecated_terms: rc={ran.returncode} err={ran.stderr!r}"
    uses = [row.split('\t') for row in ran.stdout.splitlines() if row]
    assert not uses, "deprecated terms of GLOSSARY.md in first-party prose:\n  " + "\n  ".join(
        f"{use[0]}: {use[1]!r}, preferred term: {use[2]}" for use in uses)


def test_first_party_prose_avoids_possessives_on_text_units():
    """`G.possessive-on-things` prefers the of-phrase, a preposition, or a noun
    adjunct over 's on a thing. The heads below are the text and repository
    units that the plugin writes about most, and the revision in 2026-10_rev5
    removed every 's on them outside double quotes and code spans. A person,
    a named tool, a fixed phrase, and a document standing for its authors keep
    's and are not listed. CHANGELOG.md, this file, and the upstream-owned
    files are skipped."""
    repo_root = SCRIPTS.parent.parent.parent
    rc, out, err = run('extract_repo_text.py', str(repo_root), '--no-commits')
    assert rc == 0, f"self-scan: rc={rc} err={err!r}"
    seed = re.compile(r"\b(?:sentence|paragraph|section|document|report|repository|repo"
                      r"|set|catalog|file|rule|issue|skill|branch|root|project|plugin"
                      r"|entry|citation|script|linter|glossary|line)'s\b")
    skip = ('CHANGELOG.md', 'lint_markdown.py', 'fix_markdown.py', 'check_baseline.py', 'refresh_vendored_code.py',
            'run_smoke_suite.py', '_vendor/', 'bundled_licenses/')
    offenders = []
    for line in out.split('\n'):
        if not line or line.startswith('commit '):
            continue
        rel, _, rest = line.partition(':')
        if any(s in rel for s in skip):
            continue
        _, _, text = rest.partition(':')
        text = re.sub(r'"[^"]*"', '', re.sub(r'`[^`]*`', '', text))
        if seed.search(text):
            offenders.append(line[:120])
    assert not offenders, "'s on a text or repository unit (G.possessive-on-things) in first-party prose:\n  " + "\n  ".join(offenders)


# ---------- find_repeated_sentences.py ----------

def test_find_repeated_sentences_lists_pasted_and_partial_copies():
    # A sentence pasted verbatim, a copy with a changed ending, and a short
    # sentence pasted twice are listed at the later sentence with the line of
    # the earlier one. A label that three sections repeat is boilerplate, and
    # a repeat inside a fenced block is not prose.
    text = ("# Review\n\n"
            "The comparison with the baseline is not fair because the tool gets more time.\n\n"
            "Only 25 crates is small sample.\n\n"
            "Good - clear, well organized, and easy to follow.\n\n"
            "Good - clear, well organized, and easy to follow.\n\n"
            "Good - clear, well organized, and easy to follow.\n\n"
            "The comparison with the baseline is not fair because the tool gets more time. Please rerun it.\n\n"
            "The comparison with the baseline is not fair, and the budget differs as well.\n\n"
            "Only 25 crates is small sample.\n\n"
            "```\nThe comparison with the baseline is not fair because the tool gets more time.\n```\n")
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'r.md', text)
        rc, out, err = run('find_repeated_sentences.py', str(Path(d) / 'r.md'))
        assert rc == 0, (rc, err)
        rows = [l.split('\t') for l in out.splitlines()]
        where = [(r[0].rsplit(':', 2)[1], r[2].split(' | ')[0]) for r in rows]
        assert where == [('13', 'line 3'), ('15', 'line 3'), ('17', 'line 5')], out
        assert all(r[1] == 'repeated-sentence' for r in rows), out
        assert '3 finding(s) [repeated-sentence=3]' in err, err


def test_find_repeated_sentences_usage_and_unreadable_paths():
    rc, out, err = run('find_repeated_sentences.py')
    assert rc == 2 and 'usage' in err, (rc, err)
    rc, out, err = run('find_repeated_sentences.py', '/nonexistent/file.md')
    assert rc == 2 and 'cannot read any of the 1 path(s)' in err, (rc, err)


# ---------- the cross-reference detectors ----------

def crossref_rows(out):
    """Map the stdout of a cross-reference detector to (file name, line,
    col, kind)."""
    rows = []
    for row in out.splitlines():
        where, kind, _ = row.split('\t')
        path, line, col = where.rsplit(':', 2)
        rows.append((Path(path).name, int(line), int(col), kind))
    return rows


def test_find_unreferenced_figures_and_tables_resolves_labels_across_files():
    # Labels and references resolve across the root and its \input files. A
    # float counts as referenced through any of its labels, including one in a
    # file that the float pulls in. A reference or label in a comment, an
    # \iffalse block, or a listing does not count.
    main = ('\\documentclass{article}\n'
            '\\begin{document}\n'
            '\\input{sec/intro}\n'
            '\\begin{figure}\\caption{A.\\label{fig:a}}\\end{figure}\n'
            '\\begin{table}\\label{tab:b}\\end{table}\n'
            '\\begin{figure}\\label{fig:c}\\end{figure}\n'
            '\\begin{figure*}\\label{fig:d}\\end{figure*}\n'
            '\\begin{figure}\\input{sec/plot}\\end{figure}\n'
            '\\begin{table}\\caption{Unused.}\\label{tab:unused}\\end{table}\n'
            '\\begin{figure}\\caption{No label.} % \\label{fig:e}\n'
            '\\end{figure}\n'
            '\\cref{fig:a,tab:b} and \\crefrange{fig:c}{fig:d}.\n'
            '% \\ref{tab:unused} and \\ref{fig:e}\n'
            '\\iffalse \\ref{tab:unused} \\iftoggle{x}{y}{z} \\fi\n'
            '\\begin{lstlisting}\n\\ref{tab:unused}\n\\end{lstlisting}\n'
            '\\end{document}\n')
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'sec').mkdir()
        write(Path(d) / 'main.tex', main)
        write(Path(d) / 'sec' / 'intro.tex', 'See Figure~\\ref{fig:plot}.\n')
        write(Path(d) / 'sec' / 'plot.tex', '\\caption{Plot}\\label{fig:plot}\n')
        rc, out, err = run('find_unreferenced_figures_and_tables.py', str(Path(d) / 'main.tex'))
        assert rc == 0, (rc, err)
        assert crossref_rows(out) == [('main.tex', 9, 1, 'unreferenced-figure-or-table'),
                                      ('main.tex', 10, 1, 'unreferenced-figure-or-table')], out
        assert 'tab:unused | Unused.' in out and 'no label | No label.' in out, out
        assert 'scanned 3 file(s); 2 finding(s) [unreferenced-figure-or-table=2]' in err, err


def test_cross_reference_detectors_list_reference_wording():
    # A lowercase name before \ref, a name before a command that prints the
    # name itself, and a typed number are listed at the name, also when the
    # reference is on the next line. A capitalized name before \ref, a bare
    # \autoref, "line 5", the verb "listing", a lowercase letter after
    # "appendix", text in a listing, and a label, reference, or citation key
    # that contains "Table 1" are not.
    main = ('\\begin{figure}\\label{fig:x}\\end{figure}\n'
            'See section~\\ref{sec:a} and Section~\\autoref{sec:b}, or\n'
            'Table 2 and Figure~\\ref{fig:x}, figure\n'
            '\\ref{fig:x}, Appendix A, and Fig. 3a.\n'
            'In line 5 of \\autoref{alg:a}, listing 5 tools, the appendix a figure.\n'
            '\\begin{lstlisting}\ntable 2 and section~\\ref{x}\n\\end{lstlisting}\n'
            '\\begin{table}\\label{TABLE 1: Demographics}\\end{table}\n'
            'Table~\\ref{TABLE 1: Demographics} and \\cite{table 2}.\n')
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'p.tex', main)
        rc, out, err = run('find_lowercase_cross_references.py', str(Path(d) / 'p.tex'))
        assert rc == 0, (rc, err)
        assert crossref_rows(out) == [('p.tex', 2, 5, 'lowercase-cross-reference'),
                                      ('p.tex', 3, 33, 'lowercase-cross-reference')], out
        rc, out, err = run('find_hard_coded_cross_references.py', str(Path(d) / 'p.tex'))
        assert rc == 0, (rc, err)
        assert crossref_rows(out) == [('p.tex', 2, 29, 'typed-name'),
                                      ('p.tex', 3, 1, 'typed-number'),
                                      ('p.tex', 4, 14, 'typed-number'),
                                      ('p.tex', 4, 30, 'typed-number')], out
        rc, out, err = run('find_unreferenced_figures_and_tables.py', str(Path(d) / 'p.tex'))
        assert rc == 0 and out == '', (rc, out, err)


CROSS_REFERENCE_DETECTORS = ('find_unreferenced_figures_and_tables.py', 'find_lowercase_cross_references.py',
                         'find_hard_coded_cross_references.py')


def test_cross_reference_detectors_usage_and_unreadable_root():
    for script in CROSS_REFERENCE_DETECTORS:
        rc, out, err = run(script)
        assert rc == 2 and f'usage: {script} <root.tex>' in err, (script, rc, err)
        rc, out, err = run(script, '/nonexistent/paper.tex')
        assert rc == 2 and 'cannot read any of the 1 root(s)' in err, (script, rc, err)
        with tempfile.TemporaryDirectory() as d:
            write(Path(d) / 'p.tex', LATEX_BODY)
            rc, out, err = run(script, str(Path(d) / 'p.tex'))
            assert rc == 0 and out == '' and '0 finding(s)' in err, (script, rc, out, err)


# ---------- write_global_writing_rules.py ----------

# The token limits of the core export: at most 3,000 tokens, and about 2,000 for
# the general rules (request of the maintainer, 2026-12-18). On 2026-12-18 the
# core had about 3.8 characters per token with the Qwen4 tokenizer and 3.95
# with o200k, so the test, which has no tokenizer, counts 3.7 characters per
# token to stay below both.
CORE_MAX_TOKENS = 3000
CORE_GENERAL_MAX_TOKENS = 2400
CHARS_PER_TOKEN = 3.7


def _rules_of(name):
    """The (name, key) pairs of the rules in a rule set, in their order,
    without its self-check."""
    text = (SCRIPTS.parent / 'shared' / name).read_text(encoding='utf-8')
    match = SELF_CHECK_HEADING_RE.search(text)
    rules = text[:match.start()] if match else text
    return [(m.group('name'), m.group('key')) for m in KEY_DEF_RE.finditer(rules)]


def test_write_global_writing_rules_writes_the_core_by_default():
    """Without --full, the export is the core: the bold name and the rule ID of
    each rule of the selected rule sets, in the order of the rule sets and under the
    headings of their sections, and a section with the absolute paths of the
    full rule sets and the skills that apply them. The core holds every rule and
    no text that the rule sets do not have, lints clean, and stays within the
    token limits."""
    shared = SCRIPTS.parent / 'shared'
    with tempfile.TemporaryDirectory() as d:
        expected = {
            (): (['General rules'], ['rules-general.md']),
            ('--economist',): (['General rules', 'Economist style rules'],
                               ['rules-general.md', 'rules-economist.md']),
            ('--ste', '--economist'): (['General rules', 'Economist style rules',
                                        'Simplified Technical English rules'],
                                       ['rules-general.md', 'rules-economist.md', 'rules-ste.md']),
        }
        for index, (flags, (headings, rule_sets)) in enumerate(expected.items()):
            out = Path(d) / f'core-{index}.md'
            rc, _, err = run('write_global_writing_rules.py', str(out), *flags)
            assert rc == 0 and err.startswith('created ') and 'core of' in err, (flags, rc, err)
            text = out.read_text(encoding='utf-8')
            assert text.startswith('# Writing rules\n'), text[:80]
            assert 'generated by `/ai-slop:install-global-writing-rules`' in text and 'tropes.fyi' in text, text[:900]
            assert ('For a commit message, run the check in a command of its own' in text
                    and 'a warning does not stop a chained commit' in text), text[:900]
            assert re.findall(r'^## (.+)$', text, re.M) == headings + [
                'Full rules and review skills'], (flags, text[:200])
            body, pointers = text.split('## Full rules and review skills')
            rules = re.findall(r'^ *- \*\*(.+?)\*\* \(`([GSLTE]\.[a-z0-9-]+)`\)$', body, re.M)
            assert rules == [rule for name in rule_sets for rule in _rules_of(name)], \
                f"core {flags}: rules differ from the rule sets"
            for name in ('rules-general.md', 'rules-economist.md', 'rules-ste.md'):
                assert (f'`{shared / name}`' in pointers) == (name in rule_sets), (flags, name, pointers)
            for skill in ('review-document', 'review-diff', 'review-repo', 'apply-review-report', 'install-hooks'):
                assert f'- `{skill}` ' in pointers, (skill, pointers)
                assert (SCRIPTS.parent / 'skills' / skill / 'SKILL.md').is_file(), skill
            tokens = math.ceil(len(text) / CHARS_PER_TOKEN)
            limit = CORE_GENERAL_MAX_TOKENS if not flags else CORE_MAX_TOKENS
            assert tokens <= limit, f"core {flags}: about {tokens} tokens, more than {limit}"
            rc, lint_out, lint_err = run('lint_markdown.py', str(out))
            assert rc == 0, f"core lint {flags}: {lint_out!r} {lint_err!r}"


def _export_with_extra_rules(d, *flags):
    """Run a copy of write_global_writing_rules.py with a general rule set that ends with a
    section without a rule, a section with a nested rule, and a fenced block that
    shows a rule and a self-check heading, after its self-check. Return the
    exit code, the export, and stderr."""
    plugin = Path(d) / 'plugin'
    shutil.copytree(SCRIPTS.parent / 'shared', plugin / 'shared')
    (plugin / 'scripts').mkdir()
    shutil.copy(SCRIPTS / 'write_global_writing_rules.py', plugin / 'scripts')
    shutil.copytree(SCRIPTS.parent / '.claude-plugin', plugin / '.claude-plugin')
    rule_set = plugin / 'shared' / 'rules-general.md'
    rule_set.write_text(rule_set.read_text(encoding='utf-8') + (
        '\n## Section without a rule\n\nText.\n\n## Test rules\n\n'
        '- **Do one thing** (`G.test-one`). Details.\n'
        '  - **Do a nested thing** (`G.test-two`). More.\n\n'
        '```md\n- **In a fence** (`G.test-three`).\n## Self-check in a fence\n```\n'), encoding='utf-8')
    out = Path(d) / 'export.md'
    ran = subprocess.run([sys.executable, str(plugin / 'scripts' / 'write_global_writing_rules.py'), str(out), *flags],
                         capture_output=True, text=True)
    return ran.returncode, out.read_text(encoding='utf-8') if out.exists() else '', ran.stderr


def test_write_global_writing_rules_core_keeps_rules_nested_and_skips_fences():
    """The core keeps a section heading only when the section has a rule,
    keeps a rule that the rule set nests under another rule nested, and leaves
    out a rule in a fenced block of the rule set."""
    with tempfile.TemporaryDirectory() as d:
        rc, text, err = _export_with_extra_rules(d)
        assert rc == 0, (rc, err)
        assert ('### Test rules\n\n- **Do one thing** (`G.test-one`)\n'
                '  - **Do a nested thing** (`G.test-two`)\n') in text, text[-900:]
        assert 'Section without a rule' not in text and 'G.test-three' not in text, text[-900:]


def test_write_global_writing_rules_writes_general_rule_set():
    """With --full, the export holds the general rule set under its own heading,
    and it lints clean. The rule set loses its self-check, and the opening
    paragraph has a request for the check instead. The file does not carry a
    rule set for a single genre or file format, and --ste adds the STE rule set, also
    without its self-check. Each rule of the core is in the full export with
    the same name and key."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'rules' / 'writing-rules.md'
        rc, _, err = run('write_global_writing_rules.py', str(out), '--full')
        assert rc == 0 and err.startswith('created ') and 'full' in err, (rc, err)
        text = out.read_text(encoding='utf-8')
        assert text.startswith('# Writing rules\n'), text[:80]
        assert 'replies in chat' in text and 'commit messages' in text, text[:600]
        assert 'generated by `/ai-slop:install-global-writing-rules`' in text, text[:900]
        assert re.findall(r'^## (.+)$', text, re.M) == ['General rules'], text[:300]
        assert '### Language' in text, "general rule set headings not demoted"
        assert 'Self-check' not in text, "self-check section exported"
        assert 'Check each text against these rules' in text, text[:900]
        assert 'For a commit message, run the check in a command of its own' in text, text[:900]
        assert '# Writing rules: general rule set' not in text, "title of the rule set leaked"
        for name, key in _rules_of('rules-general.md'):
            assert f'**{name}** (`{key}`)' in text, f"{key}: name differs from the core"
        rc, lint_out, lint_err = run('lint_markdown.py', str(out))
        assert rc == 0, f"export lint rc={rc} out={lint_out!r} err={lint_err!r}"

        ste = Path(d) / 'ste.md'
        rc, _, err = run('write_global_writing_rules.py', str(ste), '--full', '--ste')
        assert rc == 0, (rc, err)
        ste_text = ste.read_text(encoding='utf-8')
        headings = re.findall(r'^## (.+)$', ste_text, re.M)
        assert headings == ['General rules', 'Simplified Technical English rules'], headings
        assert 'Self-check' not in ste_text, "STE self-check section exported"
        assert '### Editing existing text' in ste_text, "STE section before the self-check lost"
        rc, lint_out, lint_err = run('lint_markdown.py', str(ste))
        assert rc == 0, f"STE export lint rc={rc} out={lint_out!r} err={lint_err!r}"


def test_write_global_writing_rules_economist_and_combined_rule_sets():
    """A full export holds every line of the rules of each selected rule set and
    no line of its self-check. The order of the flags does not change the
    export, and the attribution of the Economist rule set stays."""
    shared = SCRIPTS.parent / 'shared'
    with tempfile.TemporaryDirectory() as d:
        combined = []
        for index, flags in enumerate((('--economist',),
                                       ('--economist', '--ste'),
                                       ('--ste', '--economist'))):
            out = Path(d) / f'export-{index}.md'
            rc, _, err = run('write_global_writing_rules.py', str(out), '--full', *flags)
            assert rc == 0, (flags, rc, err)
            text = out.read_text(encoding='utf-8')
            selected = ['rules-general.md', 'rules-economist.md']
            headings = ['General rules', 'Economist style rules']
            if '--ste' in flags:
                selected.append('rules-ste.md')
                headings.append('Simplified Technical English rules')
                combined.append(text)
            assert re.findall(r'^## (.+)$', text, re.M) == headings, (flags, headings)
            for name in selected:
                source = (shared / name).read_text(encoding='utf-8')
                check = SELF_CHECK_HEADING_RE.search(source)
                rules, self_check = source[source.index('\n## ') + 1:check.start()], source[check.end():]
                for line in rules.splitlines():
                    if line.strip() and not line.startswith('#'):
                        assert line in text, f"{name}: line missing: {line[:60]!r}"
                items = [line for line in self_check.splitlines() if re.match(r'\d+\. ', line)]
                assert items and not any(line in text for line in items), f"{name}: self-check exported"
            assert 'Lane Greene' in text and '2023' in text, "source attribution lost"
            rc, lint_out, lint_err = run('lint_markdown.py', str(out))
            assert rc == 0, f"Economist export lint: {lint_out!r} {lint_err!r}"
        assert combined[0] == combined[1], "flag order changed the export"


def test_write_global_writing_rules_drops_only_the_self_check_section():
    """The full export leaves out the self-check section of a rule set and keeps
    the sections after it, and a fenced block that shows a self-check heading
    stays as the rule set has it."""
    with tempfile.TemporaryDirectory() as d:
        rc, text, err = _export_with_extra_rules(d, '--full')
        assert rc == 0, (rc, err)
        assert 'Self-check before presenting text' not in text, 'the self-check was exported'
        assert '### Section without a rule' in text and '### Test rules' in text, text[-900:]
        assert '```md\n- **In a fence** (`G.test-three`).\n## Self-check in a fence\n```' in text, text[-900:]


def test_write_global_writing_rules_replaces_only_an_earlier_export():
    """A second export replaces the first without --force, and a core export
    replaces a full one. A file that is not an export, such as an export of an
    earlier name of the skill, is left alone (exit 3) until --force is
    passed."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'writing-rules.md'
        rc, _, err = run('write_global_writing_rules.py', str(out), '--full')
        assert rc == 0, (rc, err)
        rc, _, err = run('write_global_writing_rules.py', str(out))
        assert rc == 0 and err.startswith('replaced '), (rc, err)
        assert '## Full rules and review skills' in out.read_text(encoding='utf-8'), \
            "the core did not replace the full export"

        old = Path(d) / 'old.md'
        write(old, '# Writing rules\n\nThis file was generated by `/ai-slop:export` on 2026-09-24.\n')
        rc, _, err = run('write_global_writing_rules.py', str(old))
        assert rc == 3 and 'generated by `/ai-slop:export`' in old.read_text(encoding='utf-8'), (rc, err)

        own = Path(d) / 'own.md'
        write(own, '# My rules\n\nWrite short sentences.\n')
        rc, _, err = run('write_global_writing_rules.py', str(own))
        assert rc == 3 and 'not written by /ai-slop:install-global-writing-rules' in err, (rc, err)
        assert own.read_text(encoding='utf-8').startswith('# My rules'), "own file changed"
        rc, _, err = run('write_global_writing_rules.py', str(own), '--force')
        assert rc == 0 and err.startswith('replaced '), (rc, err)


def test_write_global_writing_rules_usage_errors():
    """A missing output path, the rule sets for research articles and LaTeX,
    and an unknown option, such as --tropes or --replaces=, exit 2 and write
    nothing."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'writing-rules.md'
        rc, _, err = run('write_global_writing_rules.py')
        assert rc == 2 and 'usage' in err, (rc, err)
        for flag in ('--latex', '--scientific', '--tropes=x.md', '--replaces=old.md'):
            rc, _, err = run('write_global_writing_rules.py', str(out), '--full', flag)
            assert rc == 2 and 'usage' in err, (flag, rc, err)
        assert not out.exists(), "a failed export wrote the file"


# ---------- write_project_writing_rules.py ----------

def test_write_project_writing_rules_assembles_rule_sets():
    """WRITING.md holds the header and every selected rule set verbatim from its
    first `## ` heading (self-check included). A heading that repeats one of
    an earlier rule set gets the rule set name, so a LaTeX project lints clean. An
    existing file stays until --force is passed, and --scientific and --latex
    select their rule sets."""
    import json
    shared = SCRIPTS.parent / 'shared'
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'WRITING.md'
        rc, _, err = run('write_project_writing_rules.py', str(out), '--latex')
        assert rc == 0 and err.startswith('created '), (rc, err)
        text = out.read_text(encoding='utf-8')
        assert text.startswith('# Writing rules for this project\n'), text[:80]
        assert text.count('\n# ') == 0, "second H1"
        version = json.loads((SCRIPTS.parent / '.claude-plugin' / 'plugin.json')
                             .read_text(encoding='utf-8'))['version']
        assert f'(skill version {version})' in text, text[:900]
        assert 'tropes.fyi' in text and '## AI writing tropes to avoid' not in text, text[:900]
        assert 'maintainer' not in text.lower(), "maintainer note leaked"
        for name in ('rules-general.md', 'rules-scientific.md', 'rules-latex.md'):
            source = (shared / name).read_text(encoding='utf-8')
            body = source[source.index('\n## ') + 1:]
            assert body.startswith('## ') and len(body.splitlines()) > 20, name
            for line in body.splitlines():
                if line.strip() and not line.startswith('#'):
                    assert line in text, f"{name}: line missing: {line[:60]!r}"
        assert '## Voice (scientific)' in text and '## Citations (LaTeX)' in text, \
            "repeated headings not labeled"
        assert 'Self-check before presenting text (LaTeX)' in text, "self-check dropped"
        rc, lint_out, lint_err = run('lint_markdown.py', str(out))
        assert rc == 0, f"WRITING.md lint rc={rc} out={lint_out!r} err={lint_err!r}"

        rc, _, err = run('write_project_writing_rules.py', str(out))
        assert rc == 3 and '--force' in err, (rc, err)
        assert out.read_text(encoding='utf-8') == text, "existing WRITING.md changed"
        rc, _, err = run('write_project_writing_rules.py', str(out), '--force')
        assert rc == 0 and err.startswith('replaced '), (rc, err)
        general = out.read_text(encoding='utf-8')
        assert 'Choose the verb tense by section' not in general, "scientific rule set without a flag"

        sci = Path(d) / 'sci.md'
        rc, _, err = run('write_project_writing_rules.py', str(sci), '--scientific', '--ste')
        assert rc == 0, (rc, err)
        sci_text = sci.read_text(encoding='utf-8')
        assert 'Choose the verb tense by section' in sci_text
        assert 'Write LaTeX quotation marks' not in sci_text, "LaTeX rule set without a flag"
        assert 'Self-check before presenting text (STE)' in sci_text, "STE rule set missing"

        for argv in ((), (str(Path(d) / 'x.md'), '--tropes=x.md')):
            rc, _, err = run('write_project_writing_rules.py', *argv)
            assert rc == 2 and 'usage' in err, (argv, rc, err)
        assert not (Path(d) / 'x.md').exists(), "a failed build wrote the file"


# ---------- commit messages (scripts/ and the hooks at the repository root) ----------

REPO = SCRIPTS.parent.parent.parent
COMMIT_CHECKER = REPO / 'scripts' / 'check_commit_format.py'
COMMIT_RANGE_CHECKER = REPO / 'scripts' / 'check_commit_range.py'
VALID_MESSAGE = ('fix(scripts): name the cause of a failed catalog download\n\n'
                 '- fetch_tropes.py printed "no catalog" after a DNS or TLS\n'
                 '  error.\n'
                 '- It now names the cause, such as an HTTP status.\n')


def _git(d, *args, check=True, email='t@e.x'):
    env = {**os.environ, 'GIT_AUTHOR_NAME': 'T', 'GIT_AUTHOR_EMAIL': email,
           'GIT_COMMITTER_NAME': 'T', 'GIT_COMMITTER_EMAIL': email,
           'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}
    result = subprocess.run(['git', *args], cwd=d, env=env, capture_output=True, text=True)
    assert result.returncode == 0 or not check, f"git {args}: {result.stderr}"
    return result


def _check_commit_format(message):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'COMMIT_EDITMSG'
        path.write_bytes(message.encode('utf-8'))
        result = subprocess.run([PYTHON, str(COMMIT_CHECKER), str(path)],
                                capture_output=True, text=True)
    return result.returncode, result.stderr


def test_check_commit_format_accepts_the_format():
    """The format of AGENTS.md: a Conventional Commits subject of at most 72
    characters, a blank line, 1 to 5 bullets of at most 2 lines of 72
    characters, and the trailers. Comment lines and the diff below the
    scissors line of `git commit --verbose` do not count."""
    x66, a66 = 'x' * 66, 'ä' * 66
    cases = {
        'bullets': VALID_MESSAGE,
        'trailer': VALID_MESSAGE + '\nCo-Authored-By: Claude <noreply@anthropic.com>\n',
        'no scope': 'docs: shorten the README\n\n- Move the install steps to a table.\n',
        'skill scope': 'feat(review-repo): read Vue templates\n\n- a\n',
        'breaking change': 'feat(review-document)!: require a report path\n\n- a\n',
        'release': 'chore(release): 2026-12_rev1\n\n- a\n',
        'first release of a month': 'chore(release): 2026-12\n\n- a\n',
        'comments and scissors': VALID_MESSAGE + '# Please enter the message.\n'
            '# ------------------------ >8 ------------------------\n'
            'diff --git a/README.md b/README.md\n',
        'carriage returns': 'docs: fix a typo\r\n\r\n- Correct the name.\r\n',
        'five bullets': 'chore: tidy\n\n- a\n- b\n- c\n- d\n- e\n',
        '72 characters': f'docs: {x66}\n\n- a\n',
        'umlauts count as one character': f'docs: {a66}\n\n- a\n',
    }
    for name, message in cases.items():
        rc, err = _check_commit_format(message)
        assert rc == 0, f"{name}: rc={rc} err={err!r}"


def test_check_commit_format_rejects_violations():
    x67, x71 = 'x' * 67, 'x' * 71
    cases = {
        'no type': ('Name the cause of a failed download\n\n- a\n', 'does not have the form'),
        'unknown type': ('feature: add a chart\n\n- a\n', "type 'feature'"),
        'unknown scope': ('feat(parser): add a mode\n\n- a\n', "scope 'parser'"),
        'empty scope': ('feat(): add a mode\n\n- a\n', "scope ''"),
        'release without a version': ('chore(release): publish the glossary\n\n- a\n',
                                      'chore(release): YYYY-0M_revN'),
        'release of another type': ('feat(release): 2026-12\n\n- a\n', 'chore(release)'),
        'subject of 73 characters': (f'docs: {x67}\n\n- a\n', '73 characters'),
        'period at the end': ('docs: fix a typo.\n\n- a\n', 'period'),
        'no body': ('docs: fix a typo\n', 'blank line'),
        'no blank line': ('docs: fix a typo\n- a\n', 'blank line'),
        'paragraph body': ('docs: fix a typo\n\nThe README named the wrong file.\n',
                           'neither a bullet'),
        'six bullets': ('chore: tidy\n\n- a\n- b\n- c\n- d\n- e\n- f\n', '6 bullets'),
        'bullet of three lines': ('chore: tidy\n\n- a\n  b\n  c\n', 'more than 2 lines'),
        'line of 73 characters': (f'chore: tidy\n\n- {x71}\n', '73 characters'),
        'blank line between bullets': ('chore: tidy\n\n- a\n\n- b\n', 'neither a bullet'),
        'continuation without a bullet': ('chore: tidy\n\n  a\n', 'neither a bullet'),
        'empty': ('# only a comment\n', 'empty'),
    }
    for name, (message, expected) in cases.items():
        rc, err = _check_commit_format(message)
        assert rc == 1 and expected in err, f"{name}: rc={rc} err={err!r}"
        assert 'AGENTS.md' in err, f"{name}: no pointer to AGENTS.md: {err!r}"


def test_check_commit_range_skips_released_merged_and_dependabot_commits():
    """check_commit_range.py checks the commits after the tag 2026-11_rev9, so
    the released history keeps its messages. Merges and Dependabot commits are
    skipped."""
    def check(d, revision_range):
        return subprocess.run([PYTHON, str(COMMIT_RANGE_CHECKER), revision_range],
                              cwd=d, capture_output=True, text=True)

    with tempfile.TemporaryDirectory() as d:
        _git(d, 'init', '-q')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'Released message; release 2026-11_rev9')
        _git(d, 'tag', '2026-11_rev9')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'docs: add a note\n\n- a')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'Bump actions/checkout from 4 to 5',
             email='49699333+dependabot[bot]@users.noreply.github.com')
        _git(d, 'checkout', '-q', '-b', 'side')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'test: cover a case\n\n- a')
        _git(d, 'checkout', '-q', '-')
        _git(d, 'merge', '-q', '--no-ff', '--no-edit', 'side')
        result = check(d, 'HEAD')
        assert result.returncode == 0, f"valid range: {result.stderr!r}"

        _git(d, 'commit', '-q', '--allow-empty', '-m', 'Fix the hook\n\n# a kept line')
        sha = _git(d, 'rev-parse', '--short', 'HEAD').stdout.strip()
        result = check(d, 'HEAD~1..HEAD')
        assert result.returncode == 1 and f'commit {sha}: ' in result.stderr, result.stderr
        assert "'# a kept line'" in result.stderr, f"a committed # line is skipped: {result.stderr!r}"

        _git(d, 'tag', '-d', '2026-11_rev9')
        result = check(d, 'HEAD')
        assert result.returncode == 2 and '2026-11_rev9' in result.stderr, result.stderr


def test_check_commit_range_reads_the_skills_of_each_commit():
    """A scope may name a skill in the tree of its own commit, so a released
    commit keeps its scope when a later commit renames the skill. A commit
    after the rename may not use the old name."""
    with tempfile.TemporaryDirectory() as d:
        skills = Path(d) / 'plugins' / 'ai-slop' / 'skills'
        _git(d, 'init', '-q')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'Released message; release 2026-11_rev9')
        _git(d, 'tag', '2026-11_rev9')
        (skills / 'review').mkdir(parents=True)
        (skills / 'review' / 'SKILL.md').write_text('---\nname: review\n---\n')
        (skills / 'review' / 'references').mkdir()
        (skills / 'review' / 'references' / 'SKILL.md').write_text('a nested file\n')
        _git(d, 'add', '-A')
        _git(d, 'commit', '-q', '-m', 'feat(review): add the skill\n\n- a')
        _git(d, 'mv', str(skills / 'review'), str(skills / 'review-document'))
        _git(d, 'commit', '-q', '-m', 'feat(review-document)!: rename the skill\n\n- a')
        (Path(d) / 'sub').mkdir()
        result = subprocess.run([PYTHON, str(COMMIT_RANGE_CHECKER), 'HEAD'],
                                cwd=Path(d) / 'sub', capture_output=True, text=True)
        assert result.returncode == 0, f"scopes of their own commits: {result.stderr!r}"

        for scope in ('review', 'references'):
            _git(d, 'commit', '-q', '--allow-empty', '-m', f'fix({scope}): fix a step\n\n- a')
            sha = _git(d, 'rev-parse', '--short', 'HEAD').stdout.strip()
            result = subprocess.run([PYTHON, str(COMMIT_RANGE_CHECKER), 'HEAD~1..HEAD'],
                                    cwd=d, capture_output=True, text=True)
            assert result.returncode == 1 and f"commit {sha}: the scope '{scope}'" in result.stderr, \
                f"{scope}: {result.stderr!r}"
            _git(d, 'reset', '-q', '--hard', 'HEAD~1')


def test_commit_checkers_usage_errors():
    for checker, cases in ((COMMIT_CHECKER, ([], ['--range', 'HEAD'], ['a', 'b'], ['/nonexistent/COMMIT_EDITMSG'])),
                           (COMMIT_RANGE_CHECKER, ([], ['--range', 'HEAD'], ['--all'], ['a', 'b']))):
        for args in cases:
            result = subprocess.run([PYTHON, str(checker), *args], capture_output=True, text=True)
            assert result.returncode == 2, f"{checker.name} {args}: rc={result.returncode} err={result.stderr!r}"


PI_EXTENSIONS = ('lint-markdown-files.ts', 'scan-briefs.ts', 'scan-inserted-text.ts', 'scan-posted-texts.ts',
                 'scan-replies.ts')
AGENT_HOOK_FILES = (('scripts/check_commit_format.py', 'scripts/lint_markdown_files.py', '.githooks/commit-msg',
                     'GLOSSARY.md', '.claude/settings.json', '.codex/hooks.json',
                     '.pi/extensions/shared/run-python-script.ts')
                    + tuple(f'.pi/extensions/{name}' for name in PI_EXTENSIONS))


def _repository_with_agent_hooks(d, markdown=False):
    """A repository with copies of the commit message checker, the Markdown
    checks, the Git hook with the glossary that it reads, and the hooks of
    Claude Code, Codex, and pi of this repository, links to the helper scripts of the plugin, and the tag 2026-11_rev9 on its
    first commit. With markdown, it also holds the limits checker, with the
    limits of LIMITS_CONFIG."""
    files = AGENT_HOOK_FILES + (('scripts/check_markdown_limits.py',) if markdown else ())
    for relative in files:
        (Path(d) / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / relative, Path(d) / relative)
    helpers = Path(d) / 'plugins' / 'ai-slop' / 'scripts'
    helpers.mkdir(parents=True)
    for path in SCRIPTS.iterdir():
        if path.is_file():
            (helpers / path.name).symlink_to(path)
    if markdown:
        write(Path(d) / 'scripts' / 'markdown_limits.toml', LIMITS_CONFIG)
    _git(d, 'init', '-q')
    _git(d, 'commit', '-q', '--allow-empty', '-m', 'Released message')
    _git(d, 'tag', '2026-11_rev9')


# The hooks run git, so the tests hide the global and system configuration.
HOOK_ENV = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}


def test_commit_msg_hook_refuses_a_bad_message_and_skips_merges():
    with tempfile.TemporaryDirectory() as d:
        _repository_with_agent_hooks(d)
        _git(d, 'config', 'core.hooksPath', '.githooks')
        result = _git(d, 'commit', '-q', '--allow-empty', '-m', 'Add a note', check=False)
        assert result.returncode != 0 and 'does not have the form' in result.stderr, result.stderr
        result = _git(d, 'commit', '-q', '--allow-empty', '-m', 'docs: add a note\n\n- a \u2192 b', check=False)
        assert result.returncode != 0 and 'G.ascii-glyphs' in result.stderr, result.stderr
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'docs: add a note\n\n- a')
        _git(d, 'checkout', '-q', '-b', 'side')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'test: cover a case\n\n- a')
        _git(d, 'checkout', '-q', '-')
        _git(d, 'commit', '-q', '--allow-empty', '-m', 'docs: add a second note\n\n- a')
        _git(d, 'merge', '-q', '--no-ff', '--no-edit', 'side')


def test_lint_markdown_files_checks_an_edited_markdown_file():
    """scripts/lint_markdown_files.py runs the Markdown lint and the limits
    on an edited Markdown file of the repository and exits 1 on a violation.
    It skips upstream-owned files, ignored files, other repositories, files
    in the directory of Git, and files that are not Markdown."""
    def check(project, *paths):
        return subprocess.run([PYTHON, str(project / 'scripts' / 'lint_markdown_files.py'), *map(str, paths)],
                              capture_output=True, text=True, env=HOOK_ENV)

    with tempfile.TemporaryDirectory() as d:
        project, other = Path(d) / 'project', Path(d) / 'other'
        project.mkdir()
        _repository_with_agent_hooks(project, markdown=True)
        notes = project / 'notes.md'
        write(notes, '# Notes\n\nText.\n')
        result = check(project, notes)
        assert result.returncode == 0 and not result.stdout and not result.stderr, result
        write(notes, '# Notes\n\nText.\n\n# Second title\n')
        result = check(project, notes)
        assert result.returncode == 1 and 'notes.md:5' in result.stderr and 'md025' in result.stderr, result
        write(project / 'README.md', '# R\n\n' + 'Line.\n' * 7)
        result = check(project, project / 'README.md')
        assert result.returncode == 1 and 'README.md: 9 lines, more than 8 (readme source)' in result.stderr, result
        assert check(project).returncode == 2

        bad = '# One\n\n# Two\n'
        vendored = project / 'plugins' / 'ai-slop' / 'scripts' / '_vendor' / 'NOTES.md'
        vendored.parent.mkdir()
        write(vendored, bad)
        write(project / '.gitignore', 'ignored.md\n')
        write(project / 'ignored.md', bad)
        write(project / 'notes.txt', bad)
        other.mkdir()
        _git(other, 'init', '-q')
        write(other / 'notes.md', bad)
        write(project / '.git' / 'notes.md', bad)
        for path in (vendored, project / 'ignored.md', project / 'notes.txt', other / 'notes.md',
                     project / '.git' / 'notes.md'):
            result = check(project, path)
            assert result.returncode == 0 and not result.stderr, (path, result)


def _hook_lines(project, client, event):
    """Return the commands of the hooks of .claude/settings.json or
    .codex/hooks.json for an event, from each group without a matcher and
    each group with a matcher that matches the tool."""
    import json
    path = project / ('.claude/settings.json' if client == 'claude' else '.codex/hooks.json')
    groups = json.loads(path.read_text(encoding='utf-8'))['hooks'].get(event['hook_event_name'], [])
    tool = event.get('tool_name', '')
    return [hook['command'] for group in groups
            if 'matcher' not in group or re.fullmatch(group['matcher'], tool) for hook in group['hooks']]


def _run_hook_lines(project, client, event, cwd=None):
    """Run each hook command of an agentic coding tool for an event, with the event as
    JSON on stdin, in the directory cwd (the project by default), and return
    the (exit code, stderr) of each command."""
    import json
    env = {**HOOK_ENV, 'CLAUDE_PROJECT_DIR': str(project)}
    return [(r.returncode, r.stderr) for r in (
        subprocess.run(command, shell=True, cwd=cwd or project, input=json.dumps(event), capture_output=True,
                       text=True, env=env)
        for command in _hook_lines(project, client, event))]


def test_hooks_of_the_repository_call_the_commands():
    """Each hook command of .claude/settings.json and .codex/hooks.json
    blocks with exit code 2 when a runner finds an error: before a post or a
    brief, after an edit that inserts a text with an error or breaks a
    Markdown limit, and at the end of a turn or of a subagent,
    once. Every other result lets the action proceed: a clean text, an older
    line of a person next to the inserted text, and a file that the runner
    cannot read. The commands also work from a subdirectory. The test skips
    without jq except in CI."""
    if shutil.which('jq') is None:
        assert not os.environ.get('CI'), 'CI needs jq for the test of the hooks of the agentic coding tools'
        print('  (skipped: no jq)')
        return
    glyph = 'A → B.'
    with tempfile.TemporaryDirectory() as d:
        project = Path(d) / 'project'
        project.mkdir()
        _repository_with_agent_hooks(project, markdown=True)
        (project / 'docs').mkdir()
        write(project / 'old.md', '# Old\n\nOld — text.\n')
        _git(project, 'add', 'old.md')
        _git(project, 'commit', '-q', '--no-verify', '-m', 'Add old')
        write(project / 'old.md', '# Old\n\nOld — text.\n\nA person — wrote this.\n\nNew text.\n')
        write(project / 'new.md', f'# New\n\n{glyph}\n')
        write(project / 'bad.md', '# A\n\n# B\n')
        write(project / 'data.json', '{"a": "→"}\n')
        write(project / 'docs' / 'n.md', f'# N\n\n{glyph}\n')

        def codes(client, event, cwd=None):
            return [code for code, _ in _run_hook_lines(project, client, event, cwd)]

        def pre(tool, **tool_input):
            return {'hook_event_name': 'PreToolUse', 'session_id': 's', 'cwd': str(project), 'tool_name': tool,
                    'tool_input': tool_input}

        def stop(name, text, active=False):
            return {'hook_event_name': name, 'session_id': 's', 'cwd': str(project),
                    'last_assistant_message': text, 'stop_hook_active': active}

        for client in ('claude', 'codex'):
            for cwd in (project, project / 'docs'):
                assert codes(client, pre('Bash', command=f'gh pr comment 1 --body "{glyph}"'), cwd) == [2], \
                    (client, cwd)
            assert codes(client, pre('Bash', command='gh pr comment 1 --body "A to B."')) == [0], client
            assert codes(client, pre('Bash', command='gh pr comment 1 --body "$BODY"')) == [0], client
            assert codes(client, pre('Bash', command='ls')) == [0], client
            for name in ('Stop', 'SubagentStop'):
                assert codes(client, stop(name, glyph)) == [2], (client, name)
                assert codes(client, stop(name, glyph, active=True)) == [0], (client, name)
                assert codes(client, stop(name, 'Fine.')) == [0], (client, name)

        for tool, key in (('Agent', 'prompt'), ('Task', 'prompt'), ('SendMessage', 'message'),
                          ('SubagentHandback', 'message')):
            assert codes('claude', pre(tool, **{key: glyph})) == [2], tool
            assert codes('claude', pre(tool, **{key: 'Check the parser.'})) == [0], tool

        def post(tool, path, text):
            tool_input = {'file_path': str(path)}
            if tool == 'Write':
                tool_input['content'] = text
            elif tool == 'Edit':
                tool_input.update(old_string='a', new_string=text)
            else:
                tool_input['edits'] = [{'old_string': 'a', 'new_string': 'x'}, {'old_string': 'b', 'new_string': text}]
            return {'hook_event_name': 'PostToolUse', 'session_id': 's', 'cwd': str(project), 'tool_name': tool,
                    'tool_input': tool_input}

        for tool in ('Edit', 'Write', 'MultiEdit'):
            found = _run_hook_lines(project, 'claude', post(tool, project / 'new.md', glyph))
            assert [c for c, _ in found] == [2, 0] and 'new.md:3:3: error' in found[0][1], (tool, found)
            assert codes('claude', post(tool, project / 'old.md', 'New text.')) == [0, 0], tool
            found = _run_hook_lines(project, 'claude', post(tool, project / 'bad.md', '# B'))
            assert [c for c, _ in found] == [0, 2] and 'md025' in found[1][1], (tool, found)
            assert codes('claude', post(tool, project / 'data.json', '{"a": "→"}')) == [0, 0], tool

        def patch(body, end='\n'):
            text = f'*** Begin Patch\n{body}*** End Patch\n'.replace('\n', end)
            return {'hook_event_name': 'PostToolUse', 'session_id': 's', 'cwd': str(project),
                    'tool_name': 'apply_patch', 'tool_input': {'command': text}}

        for end in ('\n', '\r\n'):
            found = _run_hook_lines(project, 'codex', patch(f'*** Add File: new.md\n+# New\n+\n+{glyph}\n', end))
            assert [c for c, _ in found] == [2, 0] and 'new.md:3:3: error' in found[0][1], (end, found)
        assert codes('codex', patch('*** Update File: old.md\n@@\n A person — wrote this.\n+\n+New text.\n')) \
            == [0, 0]
        assert codes('codex', patch(f'*** Add File: n.md\n+# N\n+\n+{glyph}\n'), project / 'docs') == [2, 0]
        assert codes('codex', patch('*** Update File: gone.md\n*** Move to: bad.md\n@@\n-a\n+# B\n')) == [0, 2]
        assert codes('codex', patch('*** Add File: data.json\n+{"a": "→"}\n')) == [0, 0]
        assert codes('codex', patch('*** Delete File: old.md\n')) == [0, 0]


def test_pi_extensions_of_the_repository_call_the_commands():
    """The extensions in .pi/extensions/ block a post and a brief with an
    error. After an edit or a write, they append the findings of the inserted
    text and of the Markdown checks to the tool result, with a note that the
    file is saved, and set `isError` on the result. An older line next to a
    clean insertion and a clean write do not give a note. Before the end of a
    run, scan-replies.ts continues the run once with the findings of the last
    reply. The test loads the extensions with Node.js in
    the order of their names and skips without Node.js except in CI."""
    import json

    node = shutil.which('node')
    if node is None:
        assert not os.environ.get('CI'), 'CI needs Node.js for the pi extension test'
        print('  (skipped: no Node.js)')
        return
    glyph = 'A → B.'
    with tempfile.TemporaryDirectory() as d:
        project, home = Path(d) / 'project', Path(d) / 'home'
        project.mkdir()
        home.mkdir()
        _repository_with_agent_hooks(project, markdown=True)
        write(Path(d) / 'driver.mjs', PI_DRIVER)
        write(project / 'old.md', '# Old\n\nOld — text.\n')
        _git(project, 'add', 'old.md')
        _git(project, 'commit', '-q', '--no-verify', '-m', 'Add old')
        write(project / 'old.md', '# Old\n\nOld — text.\n\nNew text.\n')
        write(project / 'bad.md', '# A\n\n# B\n')
        write(project / 'glyph.md', f'# A\n\n{glyph}\n')
        write(project / 'clean.md', '# C\n\nClean.\n')
        write(home / 'notes.md', f'# H\n\n{glyph}\n')
        output = [{'type': 'text', 'text': 'output'}]

        def call(tool, call_id, **tool_input):
            return {'on': 'tool_call', 'event': {'toolName': tool, 'toolCallId': call_id, 'input': tool_input}}

        def result(tool, call_id, **tool_input):
            return {'on': 'tool_result', 'event': {'toolName': tool, 'toolCallId': call_id, 'input': tool_input,
                                                   'content': output, 'isError': False}}

        def reply(text):
            return {'on': 'message_end', 'event': {'message': {'role': 'assistant',
                                                               'content': [{'type': 'text', 'text': text}]}}}

        def settle(outcome='completed'):
            return {'on': 'agent_before_settle', 'event': {'outcome': outcome}}

        start = {'on': 'before_agent_start', 'event': {}}
        steps = [call('bash', 'c1', command=f'gh pr comment 1 --body "{glyph}"'),
                 call('bash', 'c2', command='git status'),
                 call('subagent', 'c3', task=f'Check {glyph}'),
                 call('Agent', 'c4', prompt=glyph),
                 result('read', 'c5', path='bad.md'),
                 result('edit', 'c6', path='bad.md', edits=[{'oldText': 'A', 'newText': '# B'}]),
                 result('edit', 'c7', path='old.md', edits=[{'oldText': 'x', 'newText': 'New text.'}]),
                 result('write', 'c8', path='@glyph.md', content=f'# A\n\n{glyph}\n'),
                 result('write', 'c9', path='clean.md', content='# C\n\nClean.\n'),
                 result('write', 'c10', path='~/notes.md', content=f'# H\n\n{glyph}\n'),
                 start, reply(f'Done {glyph}'), settle(), reply(f'Still {glyph}'), settle(),
                 start, reply(f'Again {glyph}'), settle(),
                 start, reply(f'Stopped {glyph}'), settle('aborted'), settle()]
        ran = subprocess.run([node, '--no-warnings', str(Path(d) / 'driver.mjs'), _pi_extensions(project),
                              json.dumps(steps), str(project)], capture_output=True, text=True,
                             env={**HOOK_ENV, 'HOME': str(home)})
        assert ran.returncode == 0, ran.stderr
        (post, status, brief, agent, read, lint, clean_edit, glyph_write, clean_write, home_write,
         _, _, first, _, second, _, _, third, _, _, aborted, stale) = json.loads(ran.stdout)
        assert post['block'] and 'G.ascii-glyphs' in post['reason'], post
        assert brief['block'] and 'text:1:9: error' in brief['reason'], brief
        assert agent['block'] and 'text:1:3: error' in agent['reason'], agent
        assert status is None and read is None and clean_edit is None and clean_write is None, \
            (status, read, clean_edit, clean_write)
        assert lint['isError'] and lint['content'][0] == output[0] and 'saved' in lint['content'][1]['text'] \
            and 'md025' in lint['content'][2]['text'], lint
        assert glyph_write['isError'] and 'glyph.md:3:3: error' in glyph_write['content'][2]['text'], glyph_write
        assert home_write['isError'] and 'notes.md:3:3: error' in home_write['content'][2]['text'], home_write
        for continued in (first, third):
            assert continued['continue'] is True and 'text:1:' in continued['entries'][0]['content'], continued
        assert second is None and aborted is None and stale is None, (second, aborted, stale)


PROSE_TEXT = '''# Notes

The parser \u2014 and the lexer fail.
He said "the parser \u2014 works" and left. Use `a \u2014 b` in code.

> A quoted \u2014 line.

```text
code \u2014 here
```

Pages 12\u201318 differ, and A \u2013 B too. A -- B as well.
The cache \u2192 store is \u201cstale\u201d\u2026 and\u00a0slow.
This shows the plan.
'''


def _findings(out):
    """Return (line, label, rule ID, kind) for each finding that a runner
    prints."""
    rows = []
    for line in out.splitlines():
        m = re.match(r'^.*?:(\d+):\d+: (error|warning): .*? \(([^()]+)\): ([\w-]+)', line)
        if m:
            rows.append((int(m.group(1)), m.group(2), m.group(3), m.group(4)))
    return rows


def test_scan_files_sorts_findings_into_errors_and_warnings():
    """A glyph in prose is an error, a glyph in a quotation or a block quote
    is a warning, and a glyph in code or an en-dash in a range does not give
    a finding. An ASCII dash, another en-dash, and the findings of the
    reference detector are warnings. The exit code is 1 with an error and 0
    without."""
    with tempfile.TemporaryDirectory() as d:
        doc = Path(d) / 'notes.md'
        write(doc, PROSE_TEXT)
        rc, _, err = run('scan_files.py', str(doc))
        rows = _findings(err)
        assert rc == 1 and 'error(s)' in err, (rc, err)
        assert (3, 'error', 'G.em-dash-glyphs', 'em-dash-glyph') in rows, rows
        assert (4, 'warning', 'G.em-dash-glyphs', 'em-dash-glyph') in rows, rows
        assert (6, 'warning', 'G.em-dash-glyphs', 'em-dash-glyph') in rows, rows
        assert not [r for r in rows if r[0] in (9,)], 'a glyph in fenced code gave a finding'
        assert len([r for r in rows if r[0] == 4]) == 1, 'a glyph in a code span gave a finding'
        assert [r[3] for r in rows if r[0] == 12] == ['en-dash', 'hyphens-as-dash'], rows
        assert all(r[1] == 'warning' and r[2] == 'G.em-dashes' for r in rows if r[0] == 12), rows
        assert sorted(r[3] for r in rows if r[0] == 13) == ['arrow', 'curly-quote', 'curly-quote',
                                                           'ellipsis', 'non-breaking-space'], rows
        assert all(r[1] == 'error' and r[2] == 'G.ascii-glyphs' for r in rows if r[0] == 13), rows
        assert (14, 'warning', 'G.anchor-pronouns', 'sentence-initial-pronoun') in rows, rows

        clean = Path(d) / 'clean.md'
        write(clean, '# Clean\n\nThe parser fails.\n')
        rc, out, err = run('scan_files.py', str(clean))
        assert rc == 0 and not out and not err, (rc, err)
        for script in RUNNERS:
            rc, _, err = run(script, '--unknown')
            assert rc == 2 and f'usage: {script}' in err, (script, err)
        assert run('scan_files.py')[0] == 2
        assert run('scan_files.py', str(Path(d) / 'missing.md'))[0] == 2


def test_scan_commit_message_skips_the_comments_and_the_diff():
    """scan_commit_message.py scans a commit message file without the comment
    lines and without the lines from the scissors line on, and the line
    numbers stay those of the file. The comment character comes
    from core.commentChar, and with `auto`, from the scissors line. A
    `commit-msg` hook can therefore stop a commit with an error in its
    message."""
    with tempfile.TemporaryDirectory() as d:
        _git(d, 'init', '-q')

        def check(*args, script='scan_commit_message.py'):
            result = subprocess.run([PYTHON, str(SCRIPTS / script), *args], cwd=d,
                                    capture_output=True, text=True, env=HOOK_ENV)
            return result.returncode, result.stdout, result.stderr

        msg = Path(d) / 'COMMIT_EDITMSG'
        write(msg, 'fix: drop the cache\n# A comment — with a dash.\n\nThe cache was stale — and slow.\n'
                   '# ------------------------ >8 ------------------------\n'
                   '+ a line of the diff — with a dash\n')
        rc, out, err = check(str(msg))
        assert rc == 1 and _findings(err) == [(4, 'error', 'G.em-dash-glyphs', 'em-dash-glyph')], (rc, err)
        assert 'commit again' in err, err
        assert check(str(msg), script='scan_files.py')[0] == 2, 'a commit message file is not a prose file'
        write(msg, 'fix: drop the cache\n# A comment — with a dash.\n')
        assert check(str(msg)) == (0, '', '')
        assert check(str(Path(d) / 'missing'))[0] == 2
        assert check(str(msg), str(msg))[0] == 2

        semicolon = ('fix: drop the cache\n; A comment — with a dash.\n# Not a comment — here.\n'
                     '; ------------------------ >8 ------------------------\n+ diff — line\n')
        write(msg, semicolon)
        _git(d, 'config', 'core.commentChar', ';')
        rc, out, err = check(str(msg))
        assert rc == 1 and [r[0] for r in _findings(err)] == [3], err
        _git(d, 'config', 'core.commentChar', 'auto')
        rc, out, err = check(str(msg))
        assert rc == 1 and [r[0] for r in _findings(err)] == [3], err


def test_scan_text_and_scan_posted_texts_read_stdin():
    """scan_text.py scans a text on stdin as Markdown, and
    scan_posted_texts.py scans the texts that a shell command on stdin posts,
    with the escapes of an ANSI-C quote decoded. Both print the findings on stderr, exit with 1 on an
    error, and name the next step. A command that posts nothing, an empty
    text, and a text with only warnings exit with 0. A text that is unknown
    before the command runs gives a note and exit code 0."""
    def check(script, *args, stdin):
        result = subprocess.run([PYTHON, str(SCRIPTS / script), *args], input=stdin,
                                capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr

    rc, out, err = check('scan_text.py', stdin='A reply — here.\n\nThis shows it.\n')
    assert rc == 1 and not out and _findings(err) == [(1, 'error', 'G.em-dash-glyphs', 'em-dash-glyph'),
                                                  (3, 'warning', 'G.anchor-pronouns', 'sentence-initial-pronoun')], err
    assert err.splitlines()[0].startswith('text:1:9: error') and 'send the text again' in err, err
    assert check('scan_text.py', stdin='')[0] == 0
    rc, out, err = check('scan_text.py', stdin='This shows it.\n')
    assert rc == 0 and 'warning(s), which leave the exit code at 0' in err, err
    rc, out, err = check('scan_posted_texts.py', stdin='gh pr create --title "Fix it" --body "A → B"\n')
    assert rc == 1 and err.startswith('gh pr create --body:1:3: error') and 'run the command again' in err, err
    rc, out, err = check('scan_posted_texts.py', stdin="gh pr comment 1 --body $'A \\u2192 B'\n")
    assert rc == 1 and _findings(err) == [(1, 'error', 'G.ascii-glyphs', 'arrow')], err
    assert check('scan_posted_texts.py', stdin='ls -la\n') == (0, '', '')
    rc, out, err = check('scan_posted_texts.py', stdin='gh pr create --body "$BODY"\n')
    assert rc == 0 and 'not scanned: gh pr create --body' in err and 'cannot read the' not in err, err
    rc, out, err = check('scan_posted_texts.py', stdin='gh pr create --body "a\n')
    assert rc == 0 and 'not scanned: the command line cannot be parsed' in err, err
    assert check('scan_text.py', 'notes.md', stdin='x')[0] == 2
    assert check('scan_posted_texts.py', 'notes.md', stdin='x')[0] == 2


def test_scan_files_scans_only_the_changed_lines():
    """With --changed, scan_files.py keeps the findings on the lines that differ from HEAD, also
    across a hunk of several lines, with diff.interHunkContext set, and for
    a link to a tracked file. Every line counts in a file that is not in
    HEAD and outside Git, and no line in a file that Git ignores. --exclude
    skips a file if its path relative to the root of its repository
    matches a pattern, and `--` ends the options."""
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d) / 'repo'
        (repo / 'docs').mkdir(parents=True)
        _git(repo, 'init', '-q')
        write(repo / '.gitignore', 'ignored.md\n')
        write(repo / 'docs' / 'a.md', '# A\n\nOld — dash.\n\nText.\nMore.\n')
        (repo / 'link.md').symlink_to('docs/a.md')
        _git(repo, 'add', '.')
        _git(repo, 'commit', '-q', '-m', 'Start')
        write(repo / 'docs' / 'a.md', '# A, changed\n\nOld — dash.\n\nNew → arrow.\nAnd … more.\n')
        write(repo / 'docs' / 'new.md', '# N\n\nNew … file.\n')
        write(repo / 'ignored.md', '# I\n\nA — B.\n')
        write(repo / '-x.md', '# X\n\nA — B.\n')
        outside = Path(d) / 'outside.md'
        write(outside, '# O\n\nA — B.\n')

        def rows(*args):
            result = subprocess.run([PYTHON, str(SCRIPTS / 'scan_files.py'), *args], cwd=repo,
                                    capture_output=True, text=True, env=HOOK_ENV)
            return result.returncode, [(r[0], r[3]) for r in _findings(result.stderr)]

        a = str(repo / 'docs' / 'a.md')
        assert rows(a) == (1, [(3, 'em-dash-glyph'), (5, 'arrow'), (6, 'ellipsis')])
        assert rows('--changed', a) == (1, [(5, 'arrow'), (6, 'ellipsis')])
        _git(repo, 'config', 'diff.interHunkContext', '5')
        assert rows('--changed', a) == (1, [(5, 'arrow'), (6, 'ellipsis')])
        assert rows('--changed', str(repo / 'link.md')) == (1, [(5, 'arrow'), (6, 'ellipsis')])
        assert rows('--changed', str(repo / 'docs' / 'new.md')) == (1, [(3, 'ellipsis')])
        assert rows('--changed', str(repo / 'ignored.md')) == (0, [])
        assert rows('--changed', str(outside)) == (1, [(3, 'em-dash-glyph')])
        assert rows('--changed', '--exclude=docs/*.md', a) == (0, [])
        assert rows('--exclude=a.md', a)[0] == 1, 'the path is relative to the root'
        assert rows('--', '-x.md') == (1, [(3, 'em-dash-glyph')])
        _git(repo, 'add', '.')
        _git(repo, 'commit', '-q', '-m', 'Add')
        assert rows('--changed', a) == (0, [])


def test_scan_inserted_text_scans_only_the_inserted_text():
    """scan_inserted_text.py reads the parts that an edit inserted into a
    file on stdin, separated by NUL. The runner keeps an error only at a position inside a
    part, so that an older glyph on the same line or elsewhere in the file
    does not count, and a warning on a line that a part touches. A deletion
    and a part that the file does not contain do not give a finding, and a CRLF file
    and a source comment work as well."""
    with tempfile.TemporaryDirectory() as d:
        doc = Path(d) / 'a.md'
        write(doc, '# A\n\nOld — the text.\n\nNew → arrow and the rest.\nThis shows it.\n')

        def rows(path, stdin, *args):
            result = subprocess.run([PYTHON, str(SCRIPTS / 'scan_inserted_text.py'), *args, str(path)],
                                    input=stdin, capture_output=True, text=True)
            return result.returncode, [(r[0], r[1], r[3]) for r in _findings(result.stderr)]

        assert rows(doc, 'New → arrow') == (1, [(5, 'error', 'arrow')])
        assert rows(doc, 'the') == (0, []), 'a short part leaves out the glyphs around it'
        assert rows(doc, 'Old — the\0This shows it.') == (1, [(3, 'error', 'em-dash-glyph'),
                                                              (6, 'warning', 'sentence-initial-pronoun')])
        assert rows(doc, '') == (0, [])
        assert rows(doc, 'not in the file') == (0, [])
        crlf = Path(d) / 'crlf.md'
        crlf.write_bytes('# C\r\n\r\nOld — one.\r\nNew … two.\r\nNext.\r\n'.encode())
        assert rows(crlf, 'New … two.\nNext.') == (1, [(4, 'error', 'ellipsis')])
        source = Path(d) / 'tool.py'
        write(source, '# Old — comment.\nx = 1  # New → comment.\n')
        assert rows(source, 'x = 1  # New → comment.') == (1, [(2, 'error', 'arrow')])
        assert rows(doc, 'x', '--changed')[0] == 2
        assert subprocess.run([PYTHON, str(SCRIPTS / 'scan_inserted_text.py'), str(doc), str(source)],
                              input='x', capture_output=True, text=True).returncode == 2


def test_scan_files_reads_latex_source_comments_and_the_optional_detectors():
    """In LaTeX, a glyph in a verbatim environment or in \\verb does not give
    a finding, and a glyph in a quotation or a grounding comment is a warning. In
    a source file, only the comments count, at their column in the source.
    --ste makes a sentence of more than 35 words an error, and --glossary
    lists each use of a deprecated term of the glossary as a warning."""
    with tempfile.TemporaryDirectory() as d:
        tex = Path(d) / 'paper.tex'
        write(tex, '\\documentclass{article}\n\\begin{document}\n'
                   'The parser \u2014 fails.\n'
                   'He wrote ``a \u2014 b\'\' and \\verb|c \u2014 d|.\n'
                   '% GROUNDING: key -- "quote \u2014 here"\n'
                   '\\begin{verbatim}\nx \u2014 y\n\\end{verbatim}\n\\end{document}\n')
        rc, _, out = run('scan_files.py', str(tex))
        rows = _findings(out)
        assert rc == 1 and (3, 'error', 'G.em-dash-glyphs', 'em-dash-glyph') in rows, rows
        assert [r[1] for r in rows if r[0] == 4] == ['warning'], rows
        assert [r[1] for r in rows if r[0] == 5] == ['warning'], rows
        assert not [r for r in rows if r[0] == 7], rows

        source = Path(d) / 'tool.py'
        write(source, '# A comment \u2014 here.\nx = "a string \u2014 here"\n')
        rc, _, out = run('scan_files.py', str(source))
        rows = [line for line in out.splitlines() if not line.startswith('scan_files:')]
        assert rc == 1 and rows[0].startswith(f'{source}:1:13: error'), out
        assert len(rows) == 1, 'a string literal is not scanned'

        long = Path(d) / 'brief.md'
        words = ' '.join(['word'] * 36)
        write(long, f'# Brief\n\nThe {words} end.\n\nThe {" ".join(["word"] * 28)} end.\n')
        assert run('scan_files.py', str(long))[0] == 0
        rc, _, out = run('scan_files.py', '--ste', str(long))
        rows = _findings(out)
        assert rc == 1 and [r for r in rows if r[2] == 'T.short-sentences'] == [
            (3, 'error', 'T.short-sentences', 'long-sentence'),
            (5, 'warning', 'T.short-sentences', 'long-sentence')], rows

        glossary = Path(d) / 'GLOSSARY.md'
        write(glossary, '# Glossary\n\n| Deprecated term | Preferred term |\n|---|---|\n| widget | component |\n')
        notes = Path(d) / 'notes.md'
        write(notes, '# Notes\n\nThe widget fails.\n')
        rc, _, out = run('scan_files.py', f'--glossary={glossary}', str(notes))
        assert rc == 0 and f'{notes}:3:1: warning: Use one term for one concept (G.one-term): deprecated-term: "widget"' in out, out


def test_runner_findings_name_the_rules_of_the_rule_sets():
    """Each finding that a runner prints names its rule by the bold name and
    the rule ID of a rule in the rule sets, as a review does, for the glyph,
    reference, sentence, and glossary detectors."""
    shared = SCRIPTS.parent / 'shared'
    names = {}
    for name in RULE_SETS:
        text = (shared / name).read_text(encoding='utf-8')
        rules = text[:SELF_CHECK_HEADING_RE.search(text).start()]
        for m in KEY_DEF_RE.finditer(rules):
            names[m.group('key')] = m.group('name')
    with tempfile.TemporaryDirectory() as d:
        glossary = Path(d) / 'GLOSSARY.md'
        write(glossary, '# Glossary\n\n| Deprecated term | Preferred term |\n|---|---|\n| widget | component |\n')
        doc = Path(d) / 'notes.md'
        long = ' '.join(['word'] * 36)
        write(doc, PROSE_TEXT + f'\nThe widget fails. Both are slow. There is no output.\n\nThe {long} end.\n')
        _, _, err = run('scan_files.py', '--ste', f'--glossary={glossary}', str(doc))
    found = re.findall(r': (?:error|warning): (.+?) \(([GSLTE]\.[a-z0-9-]+)\): ', err)
    assert {'G.em-dash-glyphs', 'G.ascii-glyphs', 'G.em-dashes', 'G.anchor-pronouns', 'G.one-term',
            'T.short-sentences'} <= {key for _, key in found}, found
    for rule, key in found:
        assert names.get(key) == rule.replace('\\*', '*'), (key, rule, names.get(key))


CORE_TEXT = (PROSE_TEXT + '\nBoth fail. The fix has no effect. The file was written by the tool.\n\n'
             f'The {" ".join(["word"] * 40)} end.\n')


def test_runners_apply_only_the_rules_of_the_core():
    """Without --ste, each finding of the runners names a rule of the core,
    the export of write_global_writing_rules.py, also through the hooks after
    an edit in Claude Code, Codex, and pi in this repository. With --ste, the
    findings for the same text include rules of the STE rule set, which are
    not in the core, so a wrong filter fails the test. The part with the
    hooks skips without jq or Node.js except in CI."""
    import json
    with tempfile.TemporaryDirectory() as d:
        core = Path(d) / 'writing-rules.md'
        rc, _, err = run('write_global_writing_rules.py', str(core))
        assert rc == 0, err
        core_keys = set(re.findall(r'\(`([GSLTE]\.[a-z0-9-]+)`\)', core.read_text(encoding='utf-8')))
        doc = Path(d) / 'notes.md'
        write(doc, CORE_TEXT)

        def keys(*args):
            return {row[2] for row in _findings(run('scan_files.py', *args, str(doc))[2])}

        default = keys()
        assert len(default) >= 6 and default <= core_keys, sorted(default - core_keys)
        outside = keys('--ste') - core_keys
        assert outside and all(key.startswith('T.') for key in outside), sorted(outside)

        if shutil.which('jq') is None or shutil.which('node') is None:
            assert not os.environ.get('CI'), 'CI needs jq and Node.js for the test of the hooks after an edit'
            print('  (skipped the hooks: no jq or Node.js)')
            return
        project = Path(d) / 'project'
        project.mkdir()
        _repository_with_agent_hooks(project, markdown=True)
        target = project / 'notes.md'
        write(target, CORE_TEXT)
        lines = ''.join(f'+{line}\n' for line in CORE_TEXT.splitlines())
        events = {
            'claude': {'hook_event_name': 'PostToolUse', 'tool_name': 'Write',
                       'tool_input': {'file_path': str(target), 'content': CORE_TEXT}},
            'codex': {'hook_event_name': 'PostToolUse', 'tool_name': 'apply_patch',
                      'tool_input': {'command': f'*** Begin Patch\n*** Add File: notes.md\n{lines}*** End Patch\n'}},
        }
        for client, event in events.items():
            found = {row[2] for _, err in _run_hook_lines(project, client, event) for row in _findings(err)}
            assert len(found) >= 6 and found <= core_keys, (client, sorted(found - core_keys))
        write(Path(d) / 'driver.mjs', PI_DRIVER)
        steps = [{'on': 'tool_result', 'event': {'toolName': 'write', 'toolCallId': 'c1', 'isError': False,
                                                 'input': {'path': 'notes.md', 'content': CORE_TEXT},
                                                 'content': [{'type': 'text', 'text': 'ok'}]}}]
        ran = subprocess.run([shutil.which('node'), '--no-warnings', str(Path(d) / 'driver.mjs'),
                              _pi_extensions(project), json.dumps(steps), str(project)],
                             capture_output=True, text=True, env=HOOK_ENV)
        assert ran.returncode == 0, ran.stderr
        texts = '\n'.join(part['text'] for part in json.loads(ran.stdout)[0]['content'])
        found = {row[2] for row in _findings(texts)}
        assert len(found) >= 6 and found <= core_keys, ('pi', sorted(found - core_keys))


def _posts(line, cwd):
    sys.path.insert(0, str(SCRIPTS))
    import parse_shell_command
    return parse_shell_command.posts(line, cwd)


def test_parse_shell_command_reads_the_texts_that_a_command_posts():
    """The parser finds the title and the body of gh, glab, gh api, and git
    push options: in quotes, in a heredoc of a command substitution, in a
    file that the line writes first, on the standard input, after wrappers,
    and in the string of bash -c. A body that is only an expansion, and a
    body file that does not exist, are unreadable."""
    with tempfile.TemporaryDirectory() as d:
        write(Path(d) / 'body.md', 'From a file.\n')
        cases = {
            'gh pr create --title "T" --body "$(cat <<\'EOF\'\nLine one.\nEOF\n)"':
                [('gh pr create --title', 'T'), ('gh pr create --body', 'Line one.')],
            "cd sub && gh pr comment 5 -b 'Done' && cd .. && gh issue comment 1 -F body.md":
                [('gh pr comment --body', 'Done'), ('gh issue comment --body-file', 'From a file.\n')],
            "cat > /tmp/x.md <<'EOF'\nWritten.\nEOF\ngh pr create -t T --body-file /tmp/x.md":
                [('gh pr create --title', 'T'), ('gh pr create --body-file', 'Written.\n')],
            'echo "Piped." | gh issue comment 3 --body-file -':
                [('gh issue comment --body-file', 'Piped.\n')],
            'gh pr edit 1 --body-file - <<EOF\nHome is $HOME.\nEOF':
                [('gh pr edit --body-file', 'Home is .\n')],
            'PR=$(gh pr create --title T --body "B and $X.")':
                [('gh pr create --title', 'T'), ('gh pr create --body', 'B and .')],
            'timeout 60 env A=1 gh pr review 3 --comment -b "Fine."': [('gh pr review --body', 'Fine.')],
            'gh pr close 3 -c "Closed."': [('gh pr close --comment', 'Closed.')],
            'bash -c "gh pr comment 1 --body \'Inner.\'"': [('gh pr comment --body', 'Inner.')],
            'glab mr note 4 -m "Note." && glab mr create -t T -d "Desc."':
                [('glab mr note --message', 'Note.'), ('glab mr create --title', 'T'),
                 ('glab mr create --description', 'Desc.')],
            "gh api repos/o/r/issues/1/comments -f body='Api.'":
                [('gh api repos/o/r/issues/1/comments body', 'Api.')],
            'git push -o merge_request.title="Title." origin HEAD':
                [('git push -o merge_request.title', 'Title.')],
            'gh api repos/o/r/pulls/1': [],
            'gh api graphql -f query=\'mutation { x(body: "a") }\'': [],
            'gh pr merge 1 --body "Merged."': [],
            'gh pr view 1 && echo "gh pr create --body x"': [],
        }
        for line, expected in cases.items():
            found = _posts(line, d)
            assert found.texts == expected and not found.unreadable, (line, found.texts, found.unreadable)
        for line in ('gh pr create --title "$TITLE" --body "$BODY"', 'gh pr create --body-file gone.md',
                     'gh pr create --title "open'):
            found = _posts(line, d)
            assert found.unreadable and not found.texts, (line, found.texts, found.unreadable)


RUNNERS = ('scan_files.py', 'scan_inserted_text.py', 'scan_commit_message.py', 'scan_text.py',
           'scan_posted_texts.py')


def _setup(script, project, *args):
    return subprocess.run([PYTHON, str(SCRIPTS / script), str(project), *args],
                          capture_output=True, text=True, env=HOOK_ENV)


def test_copy_runners_and_remove_runners():
    """copy_runners.py copies the runners and the detectors with the version
    into .ai-slop/hooks/ and does not write a configuration of an agentic
    coding tool. Every runner of the copy works with every option without the
    plugin, and a runner of the copy that an exception stops exits with 2, so
    that a hook command lets the action proceed. A note names a copy that Git
    ignores, and remove_runners.py removes the copy, and .ai-slop/ only when
    nothing else is left in it."""
    import json
    with tempfile.TemporaryDirectory() as d:
        project = Path(d)
        _git(project, 'init', '-q')
        result = _setup('copy_runners.py', project)
        assert result.returncode == 0 and 'Git ignores' not in result.stderr, result.stderr
        assert sorted(p.name for p in project.iterdir()) == ['.ai-slop', '.git'], \
            'a configuration of an agentic coding tool'
        hooks = project / '.ai-slop' / 'hooks'
        version = json.loads((SCRIPTS.parent / '.claude-plugin' / 'plugin.json').read_text())['version']
        assert (hooks / 'VERSION').read_text().strip() == version

        write(project / 'a.md', '# A\n\nA widget fails.\n')
        _git(project, 'add', 'a.md')
        _git(project, 'commit', '-q', '-m', 'Add a')
        write(project / 'a.md', '# A\n\nA widget fails.\n\nA — B.\n\nThis shows it.\n')
        write(project / 'GLOSSARY.md', '# Glossary\n\n| Deprecated term | Preferred term |\n|---|---|\n| widget | component |\n')
        write(project / 'msg', 'fix: a\n\n- A — B\n')
        def copy(runner):
            return [PYTHON, '-I', str(hooks / runner)]
        cases = [('scan_files.py', [str(project / 'a.md')], None, 'G.em-dash-glyphs'),
                 ('scan_files.py', ['--changed', str(project / 'a.md')], None, 'G.em-dash-glyphs'),
                 ('scan_inserted_text.py', [str(project / 'a.md')], 'A — B.', 'G.em-dash-glyphs'),
                 ('scan_commit_message.py', [str(project / 'msg')], None, 'G.em-dash-glyphs'),
                 ('scan_text.py', ['--ste'], 'A — B.\n', 'G.em-dash-glyphs'),
                 ('scan_text.py', ['--glossary=GLOSSARY.md'], 'A widget — fails.\n', 'G.one-term'),
                 ('scan_posted_texts.py', [], 'gh pr comment 1 --body "A → B"\n', 'G.ascii-glyphs')]
        assert {case[0] for case in cases} == set(RUNNERS)
        for runner, args, stdin, key in cases:
            ran = subprocess.run(copy(runner) + args, input=stdin, capture_output=True, text=True, cwd=d,
                                 env=HOOK_ENV)
            assert ran.returncode == 1 and key in ran.stderr and 'Traceback' not in ran.stderr, \
                (runner, args, ran.stderr)
        (hooks / 'find_deprecated_terms.py').unlink()
        ran = subprocess.run(copy('scan_text.py') + ['--glossary=GLOSSARY.md'], input='A widget fails.\n',
                             capture_output=True, text=True, cwd=d, env=HOOK_ENV)
        assert ran.returncode == 2 and 'an exception stopped the runner' in ran.stderr, ran.stderr

        write(project / '.gitignore', '.ai-slop/\n')
        result = _setup('copy_runners.py', project)
        assert result.returncode == 0 and 'Git ignores .ai-slop/hooks/' in result.stderr, result.stderr
        write(project / '.ai-slop' / 'notes.txt', 'x')
        assert _setup('remove_runners.py', project).returncode == 0
        assert not hooks.exists() and (project / '.ai-slop' / 'notes.txt').exists()
        (project / '.ai-slop' / 'notes.txt').unlink()
        assert _setup('copy_runners.py', project).returncode == 0 and _setup('remove_runners.py', project).returncode == 0
        assert not (project / '.ai-slop').exists()
        assert _setup('remove_runners.py', project).returncode == 0, 'the project does not have a copy'
        for script in ('copy_runners.py', 'remove_runners.py'):
            assert _setup(script, project, '--off').returncode == 2
            assert _setup(script, project, 'b').returncode == 2
            assert _setup(script, project / 'missing').returncode == 2


# Loads the extensions in the order given and runs the handlers of each step
# as pi does: a tool_call ends at the first block, a tool_result handler sees
# the result of the handlers before it, and every other event gives the last
# result that is not undefined. A step without a handler gives null.
PI_DRIVER = '''
import { execSync } from "node:child_process";
const [, , extensions, steps, cwd] = process.argv;
const handlers = {};
for (const extension of JSON.parse(extensions)) {
  (await import(extension)).default({ on: (name, handler) => { (handlers[name] ??= []).push(handler); } });
}
const ctx = { cwd, hasUI: false, ui: { notify() {} }, signal: undefined,
  sessionManager: { getSessionId: () => "s-pi" } };
const results = [];
for (const step of JSON.parse(steps)) {
  if (step.exec) { execSync(step.exec, { cwd, env: { ...process.env, ...step.env } }); continue; }
  let event = step.event, result = null;
  for (const handler of handlers[step.on] ?? []) {
    const value = await handler(event, ctx);
    if (value === undefined) continue;
    result = value;
    if (step.on === "tool_call" && value.block) break;
    if (step.on === "tool_result") event = { ...event, ...value };
  }
  results.push(result);
}
process.stdout.write(JSON.stringify(results));
'''


def _pi_extensions(project):
    """The paths of the extensions of pi in .pi/extensions/ of the project,
    as JSON, in the order in which pi loads them."""
    import json
    return json.dumps([str(project / '.pi' / 'extensions' / name) for name in sorted(PI_EXTENSIONS)])


LIMITS_CHECKER = REPO / 'scripts' / 'check_markdown_limits.py'
LIMITS_CONFIG = '''chars_per_token = 4
chars_per_token_source = "tokens source"

[[limit]]
paths = ["CHANGELOG.md"]
changelog_headings = ["Added", "Changed", "Removed", "Fixed", "Unchanged"]
source = "structure source"

[[limit]]
paths = ["CHANGELOG.md"]
max_bullet_sentences = 4
after_release = "2026-11_rev9"
source = "bullet source"

[[limit]]
paths = ["skills/*/SKILL.md"]
max_body_tokens = 10
source = "skill source"

[[limit]]
paths = ["AGENTS.md", "CLAUDE.md"]
max_lines = 5
source = "agents source"

[[limit]]
paths = ["README.md"]
max_lines = 8
max_section_lines = 3
source = "readme source"
'''
VALID_CHANGELOG = '''# Changelog

Notable changes.

## [Unreleased]

### Added

- One sentence. Two, e.g., with `a.b` and "a quote. Here." Three. Four.

## [2026-11_rev9] - 2026-11-25

### Changed

- Released. Bullets. Keep. Their. Sentences.
  A continuation line.

### Unchanged

- A heading of its own.

## [2026-11] - 2026-11-01

### Fixed

- The first release of a month.
'''


def _check_limits(root, *files, config=None):
    args = ['--root', str(root)] + (['--config', str(config)] if config else [])
    return subprocess.run([PYTHON, str(LIMITS_CHECKER), *args, *map(str, files)],
                          capture_output=True, text=True)


def _limits_fixture(d, changelog=VALID_CHANGELOG):
    root = Path(d)
    (root / 'scripts').mkdir()
    write(root / 'scripts' / 'markdown_limits.toml', LIMITS_CONFIG)
    write(root / 'CHANGELOG.md', changelog)
    (root / 'skills' / 'a').mkdir(parents=True)
    write(root / 'skills' / 'a' / 'SKILL.md', '---\nname: a\ndescription: ' + 'x' * 200 + '\n---\n\n# A\n')
    write(root / 'AGENTS.md', '# Agents\n\nA.\n')
    write(root / 'CLAUDE.md', '@AGENTS.md\n')
    write(root / 'README.md', '# R\n\n## S\n\nText.\n')
    return root


def test_markdown_limits_hold_in_the_repository():
    """The README, AGENTS.md with CLAUDE.md, each SKILL.md, and the changelog
    stay within the limits of scripts/markdown_limits.toml, and every limit
    names its source."""
    import tomllib
    result = subprocess.run([PYTHON, str(LIMITS_CHECKER)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    config = tomllib.loads((REPO / 'scripts' / 'markdown_limits.toml').read_text(encoding='utf-8'))
    assert all(limit.get('source') for limit in config['limit']), config
    assert config.get('chars_per_token_source'), config


def test_markdown_limits_report_each_violation():
    """A file over a limit fails with the file, the count, the limit, and its
    source. The front matter of a SKILL.md does not count, and the sentence
    cap skips the releases up to after_release."""
    with tempfile.TemporaryDirectory() as d:
        root = _limits_fixture(d)
        result = _check_limits(root)
        assert result.returncode == 0, result.stderr

        write(root / 'skills' / 'a' / 'SKILL.md', '---\nname: a\n---\n\n' + 'y' * 41 + '\n')
        write(root / 'CLAUDE.md', '@AGENTS.md\n\nOne.\n')
        write(root / 'README.md', '# R\n\n## S\n\n1\n2\n3\n\n## T\n')
        changelog = VALID_CHANGELOG.replace('Three. Four.', 'Three. Four. Five.')
        write(root / 'CHANGELOG.md', changelog)
        result = _check_limits(root)
        assert result.returncode == 1, result.stderr
        for expected in ('skills/a/SKILL.md: the body has about 11 tokens, more than 10 (skill source)',
                         'AGENTS.md and CLAUDE.md: 6 lines, more than 5 (agents source)',
                         'README.md: 9 lines, more than 8 (readme source)',
                         'README.md:3: the section has 5 lines, more than 3 (readme source)',
                         'CHANGELOG.md:9: the bullet has 5 sentences, more than 4 (bullet source)'):
            assert expected in result.stderr, (expected, result.stderr)
        assert 'CHANGELOG.md:15' not in result.stderr, result.stderr

        result = _check_limits(root, root / 'CLAUDE.md')
        assert result.returncode == 1 and 'AGENTS.md and CLAUDE.md' in result.stderr \
            and 'README.md' not in result.stderr, result.stderr
        write(root / 'docs.md', '# Docs\n' * 300)
        assert _check_limits(root, root / 'docs.md').returncode == 0


def test_changelog_structure_rejects_each_violation():
    """The changelog of AGENTS.md: CalVer versions newest first with dates in
    their month, an optional [Unreleased] at the top, and the headings Added,
    Changed, Removed, Fixed, and Unchanged in this order with bullets only."""
    released = '## [2026-11_rev9] - 2026-11-25\n\n### Changed\n\n- A.\n'
    older = '## [2026-11_rev8] - 2026-11-20\n\n### Fixed\n\n- B.\n'
    cases = {
        'first line': ('# Changes\n\n' + released, "starts with the heading '# Changelog'"),
        'version without a date': ('# Changelog\n\n## [2026-11_rev9]\n\n### Added\n\n- A.\n',
                                   'a version heading is'),
        'unreleased with a date': ('# Changelog\n\n## [Unreleased] - 2026-11-26\n\n### Added\n\n- A.\n',
                                   'a version heading is'),
        'semantic version': ('# Changelog\n\n## [1.2.0] - 2026-11-25\n\n### Added\n\n- A.\n',
                             'a version heading is'),
        'unreleased below a release': ('# Changelog\n\n' + released + '\n## [Unreleased]\n',
                                       'is not older than the version above it'),
        'older version first': ('# Changelog\n\n' + older + '\n' + released,
                                'is not older than the version above it'),
        'date outside the month': ('# Changelog\n\n## [2026-11_rev9] - 2026-12-01\n\n### Added\n\n- A.\n',
                                   'is not in the month of the version'),
        'later date below': ('# Changelog\n\n' + released + '\n' + older.replace('2026-11-20', '2026-11-30'),
                             'is later than the date above it'),
        'unknown heading': ('# Changelog\n\n' + released.replace('Changed', 'Security'),
                            'the headings of a version are'),
        'headings out of order': ('# Changelog\n\n' + released + '\n### Added\n\n- B.\n',
                                  'the headings of a version are'),
        'heading twice': ('# Changelog\n\n' + released + '\n### Changed\n\n- B.\n',
                          'the headings of a version are'),
        'heading without a bullet': ('# Changelog\n\n' + released.replace('- A.\n', '') + '\n### Fixed\n\n- B.\n',
                                     'the heading Changed has no bullet'),
        'release without a heading': ('# Changelog\n\n## [2026-11_rev9] - 2026-11-25\n\n' + older,
                                      'the version 2026-11_rev9 has no heading'),
        'paragraph in a section': ('# Changelog\n\n' + released + '\nA paragraph.\n',
                                   'holds only bullets'),
        'continuation after a blank line': ('# Changelog\n\n' + released + '\n  more\n',
                                            'holds only bullets'),
        'bold label instead of a heading': ('# Changelog\n\n## [2026-11_rev9] - 2026-11-25\n\n- **Added**: A.\n',
                                            'holds only bullets'),
    }
    with tempfile.TemporaryDirectory() as d:
        root = _limits_fixture(d)
        for name, (changelog, expected) in cases.items():
            write(root / 'CHANGELOG.md', changelog)
            result = _check_limits(root, root / 'CHANGELOG.md')
            assert result.returncode == 1 and expected in result.stderr \
                and '(structure source)' in result.stderr, f'{name}: {result.stderr!r}'
        write(root / 'CHANGELOG.md', '# Changelog\n\n## [Unreleased]\n\n' + released)
        result = _check_limits(root, root / 'CHANGELOG.md')
        assert result.returncode == 0, f'an empty [Unreleased] is allowed: {result.stderr!r}'


def test_markdown_limits_usage_and_config_errors():
    """An entry without paths or a source, an unknown key, a sentence cap
    without after_release, or a token budget without chars_per_token is a
    invalid configuration (exit 2), and so is a missing configuration."""
    with tempfile.TemporaryDirectory() as d:
        root = _limits_fixture(d)
        bad = {
            'no source': '[[limit]]\npaths = ["README.md"]\nmax_lines = 1\n',
            'unknown key': '[[limit]]\npaths = ["README.md"]\nmax_line = 1\nsource = "s"\n',
            'cap without a release': '[[limit]]\npaths = ["CHANGELOG.md"]\nmax_bullet_sentences = 4\nsource = "s"\n',
            'tokens without a ratio': '[[limit]]\npaths = ["a"]\nmax_body_tokens = 4\nsource = "s"\n',
            'no entry': 'chars_per_token = 4\n',
            'not TOML': '[[limit\n',
        }
        for name, text in bad.items():
            write(root / 'bad.toml', text)
            result = _check_limits(root, config=root / 'bad.toml')
            assert result.returncode == 2, f'{name}: rc={result.returncode} err={result.stderr!r}'
        result = _check_limits(root, config=root / 'missing.toml')
        assert result.returncode == 2, result.stderr


TESTS = [
    test_glyph_detectors_count_every_occurrence,
    test_find_em_dash_glyphs_two_on_one_line_distinct_columns,
    test_glyph_detectors_clean_ascii_file,
    test_find_em_dashes_counts_hyphens_as_a_dash,
    test_find_em_dashes_skips_options_ranges_and_code,
    test_glyph_detectors_all_unreadable_exits_2,
    test_glyph_detectors_partial_read_exits_0,
    test_find_sentence_initial_pronouns_lists_unanchored_pronouns_only,
    test_find_sentence_initial_pronouns_skips_dummy_it_and_connectives,
    test_find_sentence_initial_pronouns_skips_latex_comments_and_verbatim,
    test_find_sentence_initial_pronouns_reads_any_s_verb_after_a_singular_demonstrative,
    test_reference_detectors_clean_file,
    test_reference_detectors_all_unreadable_exits_2,
    test_reference_detectors_partial_read_exits_0,
    test_find_stand_ins_lists_stand_ins,
    test_find_quantifiers_used_as_pronouns_lists_sentence_initial_quantifiers,
    test_find_quantifiers_used_as_pronouns_lists_clause_final_quantifiers,
    test_find_no_plus_noun_phrases_lists_no_before_a_noun_phrase,
    test_find_no_plus_noun_phrases_lists_no_on_the_object_of_a_verb,
    test_sentence_detectors_count_long_sentences_and_similar_lengths,
    test_find_passive_verbs_and_find_nominalizations_list_their_patterns,
    test_sentence_detectors_skip_non_prose,
    test_sentence_detectors_read_table_cells,
    test_sentence_detectors_usage_and_unreadable_paths,
    test_rule_ids_unique_and_resolvable,
    test_every_rule_id_in_a_self_check_item,
    test_skills_serve_the_slash_commands,
    test_skill_commands_from_another_project,
    test_find_latex_root_empty,
    test_find_latex_root_single,
    test_find_latex_root_prefer_main,
    test_find_latex_root_prefer_paper,
    test_find_latex_root_ambiguous,
    test_find_latex_root_commented_only,
    test_find_latex_root_subdir,
    test_find_latex_root_root_with_includes,
    test_check_trope_catalog_reports_the_changes_of_the_catalog,
    test_tropes_baseline_maps_every_entry_to_rules,
    test_trope_catalog_scripts_usage_errors,
    test_check_trope_catalog_preserves_network_error_details,
    test_check_trope_catalog_reports_response_failures,
    test_check_trope_catalog_downloader_keeps_the_request_contract,
    test_check_trope_catalog_extracts_the_catalog,
    test_check_trope_catalog_rejects_bodies_without_the_catalog_structure,
    test_check_trope_catalog_reads_a_local_copy_like_the_download,
    test_check_trope_catalog_rejects_malformed_local_copies,
    test_skills_do_not_load_the_catalog,
    test_check_bib_fields_flags_only_missing,
    test_check_bib_fields_summary_on_clean_input,
    test_check_bib_fields_all_unreadable_exits_2,
    test_check_bib_fields_partial_read_exits_0,
    test_citation_detectors_basic,
    test_citation_detectors_clean_file,
    test_find_ungrounded_citations_per_key_grounding_not_flagged,
    test_find_citations_of_three_or_more_works_optional_args,
    test_citation_detectors_truncate_respects_120_chars,
    test_citation_detectors_all_unreadable_exits_2,
    test_citation_detectors_partial_read_exits_0,
    test_lint_markdown_clean_file,
    test_lint_markdown_trailing_whitespace,
    test_lint_markdown_eof_newline_missing,
    test_lint_markdown_multiple_blank_lines,
    test_lint_markdown_heading_level_jump,
    test_lint_markdown_multiple_h1,
    test_lint_markdown_blanks_around_headings,
    test_lint_markdown_violation_block_missing_label,
    test_lint_markdown_violation_block_clean_passes,
    test_lint_markdown_writing_md_second_h1,
    test_lint_markdown_writing_md_without_a_second_title,
    test_fix_markdown_normalizes,
    test_fix_markdown_keeps_structural_findings,
    test_lint_markdown_unreadable_exits_2,
    test_version_strings_in_sync,
    test_pi_package_manifest,
    test_skills_portable_for_pi,
    test_check_baseline_passes_on_bundled_yaml,
    test_detect_scope_file_tex,
    test_detect_scope_file_pdf,
    test_detect_scope_file_markdown,
    test_detect_scope_dir_latex,
    test_detect_scope_dir_pdf,
    test_detect_scope_dir_general,
    test_detect_scope_dir_empty_defaults_general,
    test_detect_scope_commented_tex_is_not_latex,
    test_detect_scope_ambiguous_roots_are_latex,
    test_extract_repo_text_prose_markdown_skips_code_fences,
    test_extract_repo_text_markdown_prose_fences_are_scanned,
    test_extract_repo_text_extracts_only_comments_from_source,
    test_extract_repo_text_hash_comments_not_values,
    test_extract_repo_text_skips_generated_file,
    test_extract_repo_text_skips_lockfile_and_binary,
    test_extract_repo_text_walk_prunes_denylisted_dirs,
    test_extract_repo_text_respects_gitignore,
    test_extract_repo_text_excludes_committed_vendor_dir,
    test_extract_repo_text_not_a_directory_exits_2,
    test_extract_repo_text_summary_on_stderr,
    test_extract_repo_text_python_docstring_and_hash,
    test_extract_repo_text_shell_comments_skip_shebang,
    test_extract_repo_text_java_javadoc_and_line,
    test_extract_repo_text_js_ts_block_and_line,
    test_extract_repo_text_latex_body_and_comments,
    test_extract_repo_text_commit_messages_scanned,
    test_extract_repo_text_no_commits_flag_suppresses,
    test_extract_repo_text_commits_count_selector,
    test_extract_repo_text_bad_commits_value_is_usage_error,
    test_extract_repo_text_extracts_prose_string_literals,
    test_extract_repo_text_skips_strings_in_tests_and_markup,
    test_extract_repo_text_reads_markup_and_template_text,
    test_extract_repo_text_reads_jsx_text,
    test_extract_repo_text_reads_text_keys_catalogs_and_features,
    test_extract_repo_text_no_strings_flag,
    test_extract_repo_text_exclude_patterns,
    test_find_deprecated_terms_matches_the_table_of_deprecated_terms,
    test_find_deprecated_terms_reads_other_formats,
    test_find_deprecated_terms_reads_extract_repo_text_output_from_stdin,
    test_find_deprecated_terms_skips_terms_and_identifier_references,
    test_find_terms_listed_as_deprecated,
    test_definition_detectors_list_deficient_definitions,
    test_term_check_detectors_check_the_source_cells,
    test_glossary_scripts_exit_codes,
    test_glossary_format_example_parses,
    test_rule_sets_exist,
    test_rule_sets_lint_clean,
    test_no_dangling_rules_md_references,
    test_verify_references_compares_an_entry_with_the_record_of_its_doi,
    test_verify_references_looks_up_a_title_without_a_doi,
    test_verify_references_reports_a_failed_lookup_as_unchecked_offline,
    test_verify_references_subprocess_unchecked_no_network,
    test_verify_references_all_unreadable_exits_2,
    test_verify_references_partial_read_exits_0,
    test_parse_citations_iter_cite_calls,
    test_parse_citations_recognizes_plural_forms,
    test_parse_citations_recognizes_grounding_comment_forms,
    test_insert_grounding_grounds_key_recognizes_per_key_form,
    test_parse_bib_entries_iter_entries,
    test_extract_cites_basic,
    test_extract_cites_follows_input,
    test_extract_cites_no_root_exits_2,
    test_extract_cites_sentence_split_abbrev_aware,
    test_extract_cites_claim_excludes_preamble_and_structure,
    test_extract_cites_claim_stops_at_paragraph_break,
    test_extract_cites_multiline_cite,
    test_extract_cites_addbibresource_and_missing_key_meta,
    test_extract_cites_commented_input_skipped,
    test_extract_cites_ambiguous_roots_exits_2,
    test_insert_grounding_inserts_quote_and_todo_idempotently,
    test_insert_grounding_dry_run_does_not_write,
    test_insert_grounding_bad_json_exits_2,
    test_insert_grounding_non_dict_extract_exits_2,
    test_insert_grounding_blank_quote_becomes_todo,
    test_insert_grounding_key_match_ignores_quote_body,
    test_insert_grounding_preserves_crlf,
    test_insert_grounding_cluster_one_comment_per_key_preserves_indent,
    test_insert_grounding_resumable_over_absent_keys,
    test_insert_grounding_preserves_missing_final_newline,
    test_insert_grounding_same_line_comment_idempotent,
    test_insert_grounding_non_string_quote_becomes_todo,
    test_insert_grounding_replaces_todo_stubs,
    test_grounding_comment_block_read_write_agree,
    test_extract_repo_text_generated_marker_needs_a_comment_line,
    test_extract_repo_text_bad_commit_range_exits_2,
    test_extract_repo_text_commit_spec_rejects_options,
    test_extract_repo_text_skips_front_matter_indented_code_and_pins,
    test_find_em_dashes_ignores_tex_comments_and_banners,
    test_find_em_dashes_and_find_sentence_initial_pronouns_honor_nested_fences,
    test_verify_references_accepts_any_recorded_year_and_venue_abbreviations,
    test_verify_references_merges_dblp_for_doi_entries,
    test_build_dblp_database_builds_the_database_from_a_dump,
    test_build_dblp_database_resolves_an_entity_split_across_chunks,
    test_verify_references_reads_the_local_dblp_database,
    test_export_dblp_records_reproduces_the_exports_of_dblp,
    test_export_dblp_records_lean_entries,
    test_update_bib_entries_rewrites_a_bibliography,
    test_export_dblp_records_finds_a_record_by_title,
    test_export_dblp_records_usage_and_missing_dump,
    test_export_dblp_records_braces_names_and_unmapped_characters,
    test_verify_references_resolves_datacite_dois_at_doi_org,
    test_verify_references_retries_a_rate_limit,
    test_verify_references_crossref_query_and_responses,
    test_verify_references_retries_a_title_split_by_a_line_break,
    test_update_dblp_database_reads_the_checksum_before_downloading,
    test_find_latex_root_skips_subfiles_chapters,
    test_find_ungrounded_citations_follows_input_and_multiline_cites,
    test_insert_grounding_multiline_cite_comment_after_closing_line,
    test_parse_bib_entries_escaped_quotes_concatenation_and_accents,
    test_check_quotes_and_mark_quotes_unverified,
    test_check_quotes_sources_dir_and_bad_json,
    test_first_party_prose_avoids_the_plain_words_seeds,
    test_first_party_prose_avoids_possessives_on_text_units,
    test_first_party_prose_follows_the_glossary,
    test_find_repeated_sentences_lists_pasted_and_partial_copies,
    test_find_repeated_sentences_usage_and_unreadable_paths,
    test_find_unreferenced_figures_and_tables_resolves_labels_across_files,
    test_cross_reference_detectors_list_reference_wording,
    test_cross_reference_detectors_usage_and_unreadable_root,
    test_write_global_writing_rules_writes_the_core_by_default,
    test_write_global_writing_rules_core_keeps_rules_nested_and_skips_fences,
    test_write_global_writing_rules_writes_general_rule_set,
    test_write_global_writing_rules_economist_and_combined_rule_sets,
    test_write_global_writing_rules_drops_only_the_self_check_section,
    test_write_global_writing_rules_replaces_only_an_earlier_export,
    test_write_global_writing_rules_usage_errors,
    test_write_project_writing_rules_assembles_rule_sets,
    test_check_commit_format_accepts_the_format,
    test_check_commit_format_rejects_violations,
    test_check_commit_range_skips_released_merged_and_dependabot_commits,
    test_check_commit_range_reads_the_skills_of_each_commit,
    test_commit_checkers_usage_errors,
    test_commit_msg_hook_refuses_a_bad_message_and_skips_merges,
    test_lint_markdown_files_checks_an_edited_markdown_file,
    test_hooks_of_the_repository_call_the_commands,
    test_pi_extensions_of_the_repository_call_the_commands,
    test_scan_files_sorts_findings_into_errors_and_warnings,
    test_scan_commit_message_skips_the_comments_and_the_diff,
    test_scan_text_and_scan_posted_texts_read_stdin,
    test_scan_files_scans_only_the_changed_lines,
    test_scan_inserted_text_scans_only_the_inserted_text,
    test_scan_files_reads_latex_source_comments_and_the_optional_detectors,
    test_runner_findings_name_the_rules_of_the_rule_sets,
    test_runners_apply_only_the_rules_of_the_core,
    test_parse_shell_command_reads_the_texts_that_a_command_posts,
    test_copy_runners_and_remove_runners,
    test_markdown_limits_hold_in_the_repository,
    test_markdown_limits_report_each_violation,
    test_changelog_structure_rejects_each_violation,
    test_markdown_limits_usage_and_config_errors,
]


def main():
    failed = 0
    for t in TESTS:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            print(f"FAIL  {t.__name__}: {e}", file=sys.stderr)
            failed += 1
        except Exception as e:
            print(f"ERROR {t.__name__}: {type(e).__name__}: {e}", file=sys.stderr)
            failed += 1
    if failed:
        print(f"\n{failed}/{len(TESTS)} failure(s)", file=sys.stderr)
        return 1
    print(f"\nAll {len(TESTS)} tests passed.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
