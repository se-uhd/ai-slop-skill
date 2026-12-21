# Where are the hooks that remind the agent of the writing rules defined?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

Up to 2026-12_rev17, the hooks were hook commands in the configuration of each project, which `/ai-slop:install-hooks` wrote for each agentic coding tool. An update of the plugin required a run of the skill in each project. Claude Code loads the hooks of a plugin from `hooks/hooks.json`. Codex loads them from the file that the key `hooks` of `.codex-plugin/plugin.json` names, and it sets `PLUGIN_ROOT` and `CLAUDE_PLUGIN_ROOT` for the hook commands. A pi package names its extensions under `pi.extensions` of `package.json`.

## Considered Options

* Write the hook commands into each project, as before.
* Define the hooks in the plugin for each agentic coding tool.

## Decision(s)

The second option, because the hooks do not depend on a project, and the plugin can update them with each release.

* Claude Code: `plugins/ai-slop/hooks/hooks.json` calls `scripts/remind_of_writing_rules.py claude-code`.
* Codex: `plugins/ai-slop/hooks/codex-hooks.json`, which `.codex-plugin/plugin.json` names, calls `scripts/remind_of_writing_rules.py codex`. Codex CLI 0.179.0 ran these hooks in a test on 2026-12-21.
* pi: the extension `plugins/ai-slop/pi/writing-rules-hooks.ts`, which `package.json` names, does the same in TypeScript.
* `hooks/reminder.json` holds the prompt and the patterns of the commands for all three.

## Consequences

* A project does not need a file for these hooks, and an update of the plugin updates them.
* A project cannot change the prompt, but its `WRITING.md` sets the rules that the prompt names ([ADR-006](006-active-only-with-installed-rules.md)).
* Codex runs the hooks of a plugin only after the user trusts them with `/hooks`.
* The Python script and the pi extension implement the same behavior twice, and the smoke suite tests both with sample events.
