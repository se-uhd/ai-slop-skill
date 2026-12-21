# When are the hooks that remind the agent of the writing rules active?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

The hooks come with the plugin ([ADR-005](005-hooks-in-the-plugin.md)), so they run in every project of a user who installs the plugin. Some users install the plugin only for the review skills. The prompt must name the rules that the agent should apply, and these rules can differ by project: `/ai-slop:install-project-writing-rules` writes a `WRITING.md` with the rule sets of one project, and `/ai-slop:install-global-writing-rules` writes a `writing-rules.md` for all projects of one agentic coding tool.

## Considered Options

* Give the prompt in every project, and name the general rule set of the plugin.
* Give the prompt only where the writing rules are installed, and name the installed file.
* Give the prompt only in a project that turns the hooks on.

## Decision(s)

The second option, because the hooks remind the agent of rules that the user chose to install, and the installed file holds the rule sets that apply.

* The prompt names the `WRITING.md` at the root of the Git repository of the working directory, because it holds the rule sets of the project.
* Otherwise it names the global file: `~/.claude/rules/writing-rules.md` for Claude Code, `writing-rules.md` in `CODEX_HOME` (by default `~/.codex`) for Codex, and `writing-rules.md` in `PI_CODING_AGENT_DIR` (by default `~/.pi/agent`) for pi.
* When neither file exists, the hooks do nothing.

## Consequences

* The installation of the writing rules turns the hooks on, and the removal of the file turns them off.
* A user who installs the plugin only for the review skills does not get the prompt.
