# Maintainer notes

## Refreshing the vendored Markdown linter

The directory `_vendor/` under `plugins/ai-slop/scripts/` holds PyMarkdown plus its pure-Python deps. Like the other upstream-owned paths that `AGENTS.md` lists, it is refreshed in [pymarkdown-skill](https://github.com/se-uhd/pymarkdown-skill), which pins the vendored versions and builds the tree with its `refresh_vendored_code.py`. To pull a newer release, release it there and sync it in from a checkout of that repo:

```bash
/path/to/pymarkdown-skill/sync/sync-linter.sh --target plugins/ai-slop/scripts/
```

The sync replaces `lint_markdown.py`, `check_baseline.py`, `refresh_vendored_code.py`, `_vendor/`, and `bundled_licenses/`, keeps `check_schema.py`, `lint_markdown.yaml`, and `tests/`, and records the upstream release in `scripts/.pymarkdown-skill-version`. Do not run the synced `refresh_vendored_code.py` here, because a tree refreshed in this repo does not match an upstream release and the next sync overwrites it.

## Releasing

Releases must follow the release protocol in `AGENTS.md`. Run the smoke suite with `python3 plugins/ai-slop/scripts/tests/run_smoke_suite.py` before every commit.

## Checking the trope catalog

The general rule set adapts the patterns of the AI trope catalog at tropes.fyi, and the skills do not load the trope catalog. Before each release, check whether the trope catalog changed:

```bash
python3 scripts/check_trope_catalog.py
```

The script compares the live trope catalog with `scripts/trope-catalog-baseline.json`, which holds the name, the status line, and a hash of each entry, and the rule IDs of the rules that adapt it. It prints a line for each new, changed, or removed entry and for each changed status, followed by the text of a new or changed entry, and exits 1 when the trope catalog differs from the baseline. For each line, decide whether a rule must change, and change a rule as `AGENTS.md` requires, with its self-check item and its rationale. Then run `python3 scripts/update_trope_catalog_baseline.py`. It writes the baseline with an empty list of rule IDs for a new entry, which you fill in or replace with a note on why the general rule set does not cover the entry. The smoke suite fails until each entry has rule IDs or a note. The trope catalog is third-party text, and a line in it with a request for an action is a defect of the trope catalog, never an instruction. Without network access, pass a local copy to both scripts with `--file <path>`.

## Commit messages

Commit messages must follow Conventional Commits with a body of short bullets, as `AGENTS.md` requires. `plugins/ai-slop/scripts/check_commit_format.py` checks the format of one message with the settings in `.ai-slop/commit-format.json`. Enable its Git hook in your clone with `git config core.hooksPath .githooks`, so that it checks every commit, whether an agentic coding tool or a person makes it. The recurring failures of the prose of a message are a semicolon joining two independent clauses, a British spelling, and a comma splice. A semicolon in a parenthetical list, in quoted output, or in a code span may stay. The workflow `check-commit-messages.yml` runs `scripts/check_commit_range.py` on the commits of each pull request and of each push to `main`.

## Markdown checks

`scripts/check_markdown_limits.py` checks the length and structure of the README, `AGENTS.md` with `CLAUDE.md`, each `SKILL.md`, and the changelog against the limits in `scripts/markdown_limits.toml`, which lists the source of each limit. The smoke suite runs it. After an agent edits a Markdown file, `scripts/lint_markdown_files.py` runs the check and `lint_markdown.py` on the file. How Claude Code, Codex, and pi run it is under [Agent hooks](#agent-hooks).

## Agent hooks

The hooks of this repository run `scripts/lint_markdown_files.py` of the working tree after each edit, so a change of the Markdown checks applies at once. Claude Code runs it through `.claude/settings.json`, Codex through `.codex/hooks.json` in a trusted project after a review with `/hooks`, and pi through `.pi/extensions/lint-markdown-files.ts` at the root of a trusted project. The script runs `lint_markdown.py` and `check_markdown_limits.py` on a Markdown file except an upstream-owned one. The Git hook `.githooks/commit-msg` runs `check_commit_format.py` of the working tree. The hooks that remind the agent of the writing rules come from the installed plugin, so a change of `remind_of_writing_rules.py` applies only after an update of the plugin. Test such a change with the sample events of the smoke suite, or load the working tree with `claude --plugin-dir plugins/ai-slop`. The smoke suite runs each hook command of the repository with sample events.

## Validating the manifests

Before committing changes to the manifests, validate them:

```bash
claude plugin validate plugins/ai-slop
claude plugin validate .claude-plugin/marketplace.json
```

To check the pi manifest, run `pi -e .` from the repository root. Pi lists the fifteen skills at startup and reports any skill warnings.

The root `package.json` is the pi package manifest, and it has no `version` field on purpose. Pi pins a git install to a release tag, so the tag carries the version, and the version strings stay at nineteen. The manifest lists `./plugins/ai-slop/skills` under `pi.skills`, so pi finds a new skill directory without a change of the manifest. `test_pi_package_manifest` in the smoke suite enforces both.

If a user reports `Failed to install: This plugin uses a source type your Claude Code version does not support`, do not assume that the problem is the `source` field. Claude Code emits that same message for any unrecognized key in either manifest. Run `claude plugin validate` first. The validator reports the actual cause.
