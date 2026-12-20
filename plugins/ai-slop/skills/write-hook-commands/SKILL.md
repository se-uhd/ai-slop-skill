---
name: write-hook-commands
description: Write the hook commands of Claude Code, Codex, or pi, and the Git hook for commit messages, that call the runners of the scans that copy-scans copied into `.ai-slop/hooks/` of one project. Use when the user asks for the hooks of ai-slop in the configuration of an agent client or in Git, or runs `/ai-slop:write-hook-commands`. Writes only the hook configuration of the project for the clients that the user names, and keeps every other entry. Run copy-scans first.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev16"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: write-hook-commands

This skill writes the hook commands that call the runners in `.ai-slop/hooks/` of one project, which `/ai-slop:copy-scans` writes. Each hook command reads the event of its client and passes the text or the path that the runner needs, and it blocks the action of the client when the runner finds an issue. The hook commands are the only part of the setup that depends on a client.

## Client and paths

This workflow works in Claude Code, Codex, and pi. Keep the working directory at the user's project. No client-specific environment variable is required.

In Claude Code, invoke `/ai-slop:write-hook-commands`. In Codex, select the `ai-slop:write-hook-commands` skill through `/skills` or a `$` mention. In pi, invoke `/skill:write-hook-commands`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any client.

## Inputs

- **Clients.** The clients that the user names: Claude Code, Codex, pi, Git, or several of them. When the user names none, ask which.
- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.
- **Glossary.** When the project has a `GLOSSARY.md` with a table of deprecated terms, pass `--glossary=<path>` to the runners, so that a use of a deprecated term is a warning.

## Workflow

1. **Check the copy.** When `.ai-slop/hooks/scan_text.py` does not exist in the project, tell the user to run `/ai-slop:copy-scans` first, and stop.

2. **Select the runner of each hook.** Each hook calls one runner in `.ai-slop/hooks/`:
   - before a shell command: `scan_posted_texts.py`, with the command on stdin
   - before a call that posts a text, such as a tool of an MCP server: `scan_text.py`, with the fields of the text on stdin
   - before a call that hands a brief to a subagent: `scan_text.py`, with the brief on stdin
   - after an edit: `scan_inserted_text.py <path>`, with the inserted text on stdin and a NUL character between two parts
   - at the end of a turn or of a subagent: `scan_text.py`, with the last reply on stdin
   - in the Git hook `commit-msg`: `scan_commit_message.py "$1"`

   A hook command must block the action of its client on exit code 1 and let the action proceed on every other code, so that a runner that cannot run never stops the agent. A hook command at the end of a turn must block only once per turn, so that the agent does not loop on a wrong issue. A hook command must not pass `--ste`, so that the hooks apply only the rules of the core that `/ai-slop:install-global-writing-rules` installs.

3. **Write the hook commands.** Add the hook commands to the hook configuration of the project in the format of each client that the user named. Model them on the configurations of the ai-slop repository at <https://github.com/se-uhd/ai-slop-skill>: `.claude/settings.json`, `.codex/hooks.json`, the extensions `scan-posted-texts.ts`, `scan-briefs.ts`, `scan-inserted-text.ts`, and `scan-replies.ts` in `.pi/extensions/` with their helper `.pi/extensions/shared/run-python-script.ts`, and `.githooks/commit-msg`. Call `.ai-slop/hooks/<runner>` in place of `plugins/ai-slop/scripts/<runner>`. Leave out `lint_markdown_files.py`, `lint-markdown-files.ts`, and `scripts/check_commit_format.py`, which are for that repository only. Keep every other entry of the configuration. For Git, add the call to an existing `commit-msg` hook, or create the hook and tell the user how to enable it, such as with `git config core.hooksPath`.

4. **Report what happened.** Tell the user which files the skill wrote or changed. The hook commands of the agent clients need `jq`, and the runners need `python3` on the `PATH`. Codex runs the hooks of a project only in a trusted project after a review with `/hooks`, and pi loads an extension only at the root of a trusted project.

## Constraints

- **Project only.** Never write into the global configuration of a client.
- **Named clients only.** Do not write the configuration of a client that the user did not name.
- **No commits.** Leave the new files in the working tree. The user inspects them with `git diff` and commits when satisfied.
