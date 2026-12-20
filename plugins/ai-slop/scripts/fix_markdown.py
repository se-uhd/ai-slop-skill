#!/usr/bin/env python3
"""fix_markdown.py [--config PATH] <path>

Apply the auto-fixable rules of the vendored code of PyMarkdown to a
Markdown file in place, then lint the file as `lint_markdown.py` does, so
that the output lists the findings that the fix could not remove. The
script takes the options of `lint_markdown.py`, which it imports, and
prints the same output with the same exit codes.

CLI
---
  python3 fix_markdown.py <path>
  python3 fix_markdown.py --config <yaml> <path>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lint_markdown  # noqa: E402  (exits 2 when _vendor/ is missing)


def main():
    path_arg, config = lint_markdown.parse_args("Fix")
    lint_markdown.read_markdown(path_arg)
    disabled_rules = lint_markdown.wrapper_disabled_rules(
        lint_markdown.read_config(config))
    # Under the explicit scheme 0 means nothing to fix and 3 means at
    # least one file was fixed. Anything else is worth a warning (the
    # lint below reports terminal conditions with a hard error).
    rc_fix, _, _ = lint_markdown.run_pymarkdown(
        'fix', Path(path_arg), config, disabled_rules)
    if rc_fix not in (0, 3):
        sys.stderr.write(f"fix_markdown.py: pymarkdown fix exited {rc_fix}\n")
    lint_markdown.lint(path_arg, config)


if __name__ == '__main__':
    main()
