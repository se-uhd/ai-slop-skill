---
name: install-lint-hooks
description: Turn on the two lint hooks of ai-slop in one project. The Markdown linter checks each Markdown file that an agent edits, and a Git hook checks the format of each commit message. Use when the user asks for Markdown linting or a commit format check in a project, or runs `/ai-slop:install-lint-hooks`. Writes only `.ai-slop/` and the Git hook `commit-msg` of the project. The hooks that remind the agent of the writing rules come with the plugin and turn on with the writing rules, so they do not need this skill.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev19"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: install-lint-hooks

This skill turns on the two lint hooks of ai-slop in one project. A lint hook is a hook that checks a text against rules that a program can test, such as the rules of PyMarkdown for a Markdown file or the format of a commit message. The plugin has two kinds of hooks. The hooks that remind the agent to check its text against the writing rules are active as soon as the plugin and the writing rules are installed, so this skill does not install them. The two lint hooks are active only in a project that turns them on:

- **Markdown linter.** After each edit of a Markdown file, the hook of the plugin runs `lint_markdown.py` on the file and shows the findings to the agent. The file `.ai-slop/markdown-lint.json` turns the hook on, and it is the configuration of PyMarkdown for the linter, such as `{}` for the defaults. The hook runs in Claude Code, Codex, and pi when the plugin is installed there.
- **Commit format.** The Git hook `commit-msg` runs a copy of `check_commit_format.py` on each commit message, whether an agent or a person commits, and stops a commit that breaks the format. The file `.ai-slop/commit-format.json` sets the format. Git cannot find the installed plugin, so the Git hook calls the copy in `.ai-slop/`.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project.

In Claude Code, invoke `/ai-slop:install-lint-hooks`. In Codex, select the `ai-slop:install-lint-hooks` skill through `/skills` or a `$` mention. In pi, invoke `/skill:install-lint-hooks`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Asks for Markdown linting or a check of the commit format in a project.
2. Runs `/ai-slop:install-lint-hooks`.

Do not invoke when the user wants the agent to follow the writing rules (use `/ai-slop:install-global-writing-rules` or `/ai-slop:install-project-writing-rules`, which also turn on the reminder hooks of the plugin), wants to audit existing text (use `/ai-slop:review-document`, `/ai-slop:review-diff`, or `/ai-slop:review-repo`), or wants to turn the lint hooks off (use `/ai-slop:remove-lint-hooks`).

## Inputs

- **Lint hooks.** The lint hooks that the user names: the Markdown linter, the commit format, or both. When the user names neither, ask.
- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory. Both hooks need a Git repository.

## Workflow

1. **Remove the hooks of earlier releases.** When files of the project call `.ai-slop/hooks/`, which `git grep -l -F .ai-slop/hooks` lists, follow step 1 of `/ai-slop:remove-lint-hooks` first. Releases up to 2026-12_rev17 copied runners into `.ai-slop/hooks/`, and this release does not have them.

2. **Markdown linter.** Write `.ai-slop/markdown-lint.json` with `{}`, or with the PyMarkdown settings that the user names, such as `{"plugins": {"md024": {"enabled": false}}}`. Keep an existing file. Run `python3 "<skill-dir>/../../scripts/lint_markdown.py" --config .ai-slop/markdown-lint.json <file>` on one Markdown file of the project to show the user the findings that the hook will give.

3. **Commit format.** Copy `<skill-dir>/../../scripts/check_commit_format.py` and `<skill-dir>/../../scripts/check_commit_range.py` into `.ai-slop/`, and replace earlier copies. Write `.ai-slop/commit-format.json` with the settings that the user names. The docstring of the script lists the keys and their defaults, which are the format of ai-slop-skill: Conventional Commits, a subject of at most 72 characters, and a body of 1 to 5 bullets. The key `bullets.maxWords` can also limit the words of a bullet. The key `summary`, such as `"summary": {}`, allows a commit summary before the bullets. By default, the commit summary is one sentence of at most 25 words on at most 2 lines. When the project describes its own format, such as in `AGENTS.md` or `CONTRIBUTING.md`, propose the settings for that format. Then add the line `python3 .ai-slop/check_commit_format.py "$1" || exit 1` to the hook `commit-msg` in the directory that `git config core.hooksPath` names. When the project does not set `core.hooksPath`, write `.githooks/commit-msg` with `#!/bin/sh` and the line, make it executable, and run `git config core.hooksPath .githooks`. Keep every other line of an existing hook.

4. **Report what happened.** Tell the user which files the skill wrote or changed. The hooks need `python3` on the `PATH`. Each clone must run `git config core.hooksPath .githooks` once, so propose a line for the README of the project. For the commit format, also propose a step for the CI of the project. The step runs `python3 .ai-slop/check_commit_range.py <range>` on the commits of a pull request, such as `origin/main..HEAD` after a checkout with the full history. A commit that skipped the Git hook, such as one made without `core.hooksPath`, then fails in CI. Codex runs the hooks of a plugin only after the user trusts them with `/hooks`.

## Files of the plugin

- `../../scripts/lint_markdown.py` is the Markdown linter, and `../../scripts/lint_markdown_after_edit.py` and `../../pi/writing-rules-hooks.ts` run it after an edit.
- `../../scripts/check_commit_format.py` checks a commit message. Its docstring lists the settings of `.ai-slop/commit-format.json`.
- `../../scripts/check_commit_range.py` checks the commit messages of a revision range with the same settings, and it imports `check_commit_format.py` from its own directory.

## Constraints

- **Project only.** Never write into the global configuration of an agentic coding tool or of Git.
- **Named lint hooks only.** Do not turn on a lint hook that the user did not name.
- **No commits.** Leave the new files in the working tree. The user inspects them with `git diff` and commits when satisfied.
