# Hooks

The plugin has two kinds of hooks. The hooks that remind the agent of the writing rules are active as soon as the plugin and the writing rules are installed. The two lint hooks, for the Markdown linter and for the commit format, run only in a project that turns them on with `/ai-slop:install-lint-hooks`. The decisions behind each hook are in the [architecture decision records](adr/).

## Hooks that remind the agent of the writing rules

These hooks give the agent one prompt, which `plugins/ai-slop/hooks/reminder.json` sets:

> Check the text that you just wrote against the writing rules in `<path>`. Change only the sentences that break a rule.

`<path>` is the `WRITING.md` at the root of the project, which `/ai-slop:install-project-writing-rules` writes, or else the `writing-rules.md` that `/ai-slop:install-global-writing-rules` writes for the agentic coding tool. When neither file exists, the hooks do nothing ([ADR-006](adr/006-active-only-with-installed-rules.md)). The hooks give the prompt at two hook events:

| Hook event | What the hook does |
|---|---|
| After an edit | The hook adds the prompt to the result of the edit and does not block ([ADR-003](adr/003-a-note-after-an-edit.md)). |
| Before a shell command that commits or posts a text | The hook blocks the first such command with the prompt, and the next such command of the session within 10 minutes passes ([ADR-004](adr/004-a-block-before-a-commit-or-a-post.md)). |

A shell command commits or posts a text when a pattern of `commands` in `reminder.json` matches it: `git commit`, `git push` with the title or the description of a merge request, and the commands of `gh` and `glab` that create, comment on, or edit a pull request, a merge request, an issue, or a release.

The plugin holds the hooks for each agentic coding tool ([ADR-005](adr/005-hooks-in-the-plugin.md)):

| Agentic coding tool | Configuration | Program |
|---|---|---|
| Claude Code | `plugins/ai-slop/hooks/hooks.json` | `scripts/remind_of_writing_rules.py claude-code` |
| Codex | `plugins/ai-slop/hooks/codex-hooks.json`, which `.codex-plugin/plugin.json` names | `scripts/remind_of_writing_rules.py codex` |
| pi | the extension `plugins/ai-slop/pi/writing-rules-hooks.ts`, which `package.json` names | the extension itself |

Claude Code loads the hooks of a plugin at the start of a session. Codex runs them only after the user trusts them with `/hooks`. Pi loads the extension of the pi package at its start. The hooks need `python3` on the `PATH`.

## Lint hooks

A lint hook is a hook that checks a text against rules that a program can test, such as the rules of PyMarkdown for a Markdown file or the format of a commit message. `/ai-slop:install-lint-hooks` turns on the two lint hooks in one project, and `/ai-slop:remove-lint-hooks` turns them off.

The Markdown linter runs after each edit of a Markdown file in a project with the file `.ai-slop/markdown-lint.json` ([ADR-007](adr/007-markdown-linter-in-a-project.md)). The file is the configuration of PyMarkdown, such as `{}` for its defaults. `scripts/lint_markdown_after_edit.py` runs `lint_markdown.py` with this configuration in Claude Code and Codex, and the pi extension does the same. On a finding, the hook shows the findings to the agent, which then fixes the file.

The Git hook `commit-msg` checks the format of each commit message with the copy `.ai-slop/check_commit_format.py` and the settings in `.ai-slop/commit-format.json` ([ADR-008](adr/008-commit-format-in-a-project.md)). The docstring of `check_commit_format.py` lists the settings and their defaults. The Git hook checks the commits of agents and of people, and Git keeps a rejected message in `.git/COMMIT_EDITMSG` for the next attempt. The copy `.ai-slop/check_commit_range.py` checks the messages of a revision range with the same settings. The CI of a project can run it on the commits of a pull request.

## Hooks of this repository

The configurations of this repository run the Markdown checks of the repository after each edit: `.claude/settings.json` for Claude Code, `.codex/hooks.json` for Codex, and `.pi/extensions/lint-markdown-files.ts` for pi. Each of them runs `scripts/lint_markdown_files.py`, which runs `lint_markdown.py` and `check_markdown_limits.py` on a Markdown file except an upstream-owned one. The Git hook `.githooks/commit-msg` runs `check_commit_format.py` of the working tree with the settings in `.ai-slop/commit-format.json`. The hooks that remind the agent of the writing rules come from the installed plugin.
