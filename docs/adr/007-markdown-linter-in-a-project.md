# How does a project get the Markdown linter after each edit?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

Up to 2026-12_rev17, only the ai-slop repository ran `lint_markdown.py` after each edit of a Markdown file, through `scripts/lint_markdown_files.py`. The linter is useful in other projects as well. A project may follow another Markdown style, so the linter must not run in every project of a user who installs the plugin.

## Considered Options

* Run the linter after each edit in every project.
* Run the linter in a project that turns it on with a file of the project.
* Copy a hook command for the linter into each project that wants it.

## Decision(s)

The second option, because the hook can come with the plugin, and a project decides with one file.

* The file `.ai-slop/markdown-lint.json` turns the hook on, and it is the configuration of PyMarkdown for `lint_markdown.py`, such as `{}` for the defaults.
* Claude Code and Codex run `scripts/lint_markdown_after_edit.py` after an edit, and the pi extension does the same. On a finding, the hook exits with 2 or marks the result of pi as an error, so the agent sees the findings and fixes the file.
* `/ai-slop:install-lint-hooks` writes the file, and `/ai-slop:remove-lint-hooks` deletes it.

## Consequences

* A project can turn off single rules of the linter in the same file.
* The ai-slop repository keeps its own hook, which also checks the limits of `scripts/markdown_limits.toml` and skips the files that pymarkdown-skill owns.
