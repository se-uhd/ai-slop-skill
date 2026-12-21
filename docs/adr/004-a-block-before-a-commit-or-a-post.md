# How does the hook remind the agent before a commit or a post?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

A commit message, a comment on a pull request, and the description of a merge request leave the session when their shell command runs. A note after the command comes too late, since the text is then in Git or on the server. A hook before the command can block it, and Claude Code, Codex, and pi show the reason of a block to the agent. A block of every such command would stop the agent forever.

## Considered Options

* Give nothing before the command, and rely on the note after an edit.
* Block every such command until a check of the text passes.
* Block the first such command with the prompt, and let the next such command pass.

## Decision(s)

The third option, because the agent gets the prompt before the text leaves the session, checks the text, and then sends the command again.

* A command commits or posts a text when a pattern of `commands` in `hooks/reminder.json` matches it: `git commit`, also with options such as `git -c key=value commit`, `git push` with the title or the description of a merge request, and the commands of `gh` and `glab` that create, comment on, or edit a pull request, a merge request, an issue, or a release.
* After a block, the next such command of the session within `reminderMinutes` (10 minutes) passes. The command can differ from the blocked one, since the agent often changes the text after its check.
* Claude Code and Codex: `remind_of_writing_rules.py` keeps the time of the block in a file per session in the temporary directory. pi: the extension keeps it in memory.

## Consequences

* Each commit or post costs the agent a second tool call.
* After a command that failed for another reason, the next attempt gets the prompt again.
* A text that an agent posts through another tool, such as a message to a chat through an MCP server, does not get the prompt.
* A test with Codex CLI 0.179.0 on 2026-12-21 showed the block, the check of the agent, and the second command that passed.
