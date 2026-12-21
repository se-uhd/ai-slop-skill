# What does the hook after an edit give the agent?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

After an edit, the file already contains the text of the agent. A hook can block, which shows its output to the agent as an error, or it can add a note to the result of the edit. Claude Code and Codex read a note from `additionalContext` in the output of a PostToolUse hook, and a pi extension can append text to the result of a tool call.

## Considered Options

* Block with exit code 2 and the prompt.
* Add the prompt as a note, without blocking.
* Give nothing after an edit, and remind the agent only before a commit.

## Decision(s)

The second option, because the edit is already in the file, and a block does not undo it. The note asks the agent to revise its own text, which it can do with the next edit.

* Claude Code: the PostToolUse hook for `Edit`, `Write`, and `MultiEdit` prints `additionalContext` with the prompt.
* Codex: the PostToolUse hook for `apply_patch` prints the same output.
* pi: the extension appends the prompt to the result of `edit` and `write`.

## Consequences

* Each edit adds the prompt, about 40 tokens, to the context of the agent.
* An agent can ignore the note. The block before a commit or a post gives a second reminder ([ADR-004](004-a-block-before-a-commit-or-a-post.md)).
* A test with Codex CLI 0.179.0 on 2026-12-21 showed the note: after the edit, the agent read the `WRITING.md` of the project.
