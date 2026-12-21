#!/usr/bin/env python3
"""write_project_writing_rules.py OUTPUT [--scientific] [--latex] [--economist] [--ste] [--force]

Write the WRITING.md of a project to OUTPUT: a header for the contributors of
the project and the rule sets that the project calls for.
`/ai-slop:install-project-writing-rules` selects the rule sets and handles
AGENTS.md and CLAUDE.md. This helper only writes OUTPUT, so the rules reach
the file without being retyped.

The general rule set is always included. `--scientific` adds the scientific
rule set, `--latex` adds the scientific and LaTeX rule sets (a LaTeX paper is a
research article), `--economist` adds the Economist rule set, and `--ste` adds the
STE rule set. Each rule set contributes everything from its first `## ` heading
onward, self-check included, in the order general, scientific, LaTeX,
Economist, STE. The H1 title and intro paragraph of a rule set, which describe
the file and the skills that load it, are left out. A heading that repeats one
of an earlier rule set, such as the `## Voice` of the scientific rule set, gets the
name of its rule set in parentheses, as the self-check headings do.

An existing OUTPUT is never replaced without `--force`, because the user may
have edited it. With `/ai-slop:install-project-writing-rules`, the agent asks the user first and
passes `--force` on yes.

A one-line summary goes to stderr: whether OUTPUT was created or replaced, the
rule sets, and the size of the file.

Exit codes
----------
  0  OUTPUT written.
  2  invalid arguments, a rule set could not be read, or OUTPUT could not be
     written.
  3  OUTPUT exists and --force was not passed.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import write_global_writing_rules  # noqa: E402

# (flag that selects the rule set, file, label), in the order in which the rule sets apply.
# The general rule set has no flag, and `--latex` also selects the scientific
# rule set. The label, as in the self-check headings of the rule sets, tells apart a
# heading that repeats one of an earlier rule set, such as `## Voice`.
LAYERS = (
    (None, 'rules-general.md', 'general'),
    ('scientific', 'rules-scientific.md', 'scientific'),
    ('latex', 'rules-latex.md', 'LaTeX'),
    ('economist', 'rules-economist.md', 'Economist'),
    ('ste', 'rules-ste.md', 'STE'),
)
FLAGS = ('scientific', 'latex', 'economist', 'ste')


def usage():
    print(__doc__.splitlines()[0].replace('write_project_writing_rules.py', 'usage: write_project_writing_rules.py', 1),
          file=sys.stderr)
    return 2


def parse_args(argv):
    """Return (output, flags, force), or None for invalid arguments."""
    output, flags, force = None, set(), False
    for arg in argv[1:]:
        if arg.startswith('--') and arg[2:] in FLAGS:
            flags.add(arg[2:])
        elif arg == '--force':
            force = True
        elif arg.startswith('-') or output is not None:
            return None
        else:
            output = arg
    if output is None:
        return None
    if 'latex' in flags:
        flags.add('scientific')
    return output, flags, force


def label_repeated_headings(text, label, seen):
    """Append ` (<label>)` to an ATX heading outside a fenced block when an
    earlier heading already used its text, and record the headings in seen.
    The Markdown linter rejects two headings with the same text."""
    out = []
    for line, fenced in write_global_writing_rules.outside_fences(text):
        if not fenced and write_global_writing_rules.HEADING_RE.match(line):
            hashes, title = line.split(' ', 1)
            if title.strip() in seen:
                title = f'{title.strip()} ({label})'
                line = f'{hashes} {title}'
            seen.add(title.strip())
        out.append(line)
    return '\n'.join(out)


def build(bodies, version):
    """Assemble WRITING.md from the bodies of the rule sets."""
    parts = [
        '# Writing rules for this project',
        'These rules apply to all prose in this repository. They were generated '
        'by `/ai-slop:install-project-writing-rules` from the '
        '[ai-slop-skill](https://github.com/se-uhd/ai-slop-skill) '
        f'(skill version {version}). They are the writing rules maintained by '
        'the [Software Engineering Group at Heidelberg University]'
        '(https://github.com/se-uhd), which adapt the AI trope catalog of '
        '[tropes.fyi](https://tropes.fyi) by [Ossama Chaib](https://ossama.is).',
        'Edit this file freely to add project-specific conventions. The '
        'sections below are a starting point. Once you edit them, this file is '
        'yours.',
        'To audit a draft against everything below, use the `ai-slop:review-document` '
        'skill (or `ai-slop:review-diff` to scope the audit to git-modified '
        'lines). In Claude Code, invoke `/ai-slop:review-document`. In Codex, select the '
        'skill through `/skills` or a `$` mention. In pi, invoke `/skill:review-document`.',
    ]
    parts += [body.strip() for body in bodies]
    return '\n\n'.join(parts) + '\n'


def main(argv):
    parsed = parse_args(argv)
    if parsed is None:
        return usage()
    output, flags, force = parsed
    out_path = Path(output).expanduser()
    existed = out_path.exists()
    if existed and not force:
        print(f"write_project_writing_rules: {output} exists. Pass --force to replace it.", file=sys.stderr)
        return 3

    bodies, names, seen = [], [], set()
    for flag, name, label in LAYERS:
        if flag is not None and flag not in flags:
            continue
        try:
            text = (write_global_writing_rules.SHARED / name).read_text(encoding='utf-8')
        except OSError as exc:
            print(f"write_project_writing_rules: cannot read rule set {name}: {exc}", file=sys.stderr)
            return 2
        body = write_global_writing_rules.from_first_h2(text)
        bodies.append(label_repeated_headings(body, label, seen))
        names.append(name)

    content = build(bodies, write_global_writing_rules.skill_version())
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding='utf-8')
    except OSError as exc:
        print(f"write_project_writing_rules: cannot write {output}: {exc}", file=sys.stderr)
        return 2
    size = len(content.encode('utf-8'))
    print(f"{'replaced' if existed else 'created'} {out_path}: {', '.join(names)}; "
          f"{size} bytes, about {size // 4} tokens", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
