---
name: hooks
description: Turn on, update, or turn off the hooks of ai-slop in one project. The hooks check the prose that an agent writes in Claude Code, Codex, and pi with the deterministic scans of ai-slop. They check edited files, commit messages, the texts that the agent posts with gh, glab, or an MCP tool, the briefs and reports of subagents, and its replies, and they return each finding with its rule and line. Use when the user asks to set up, update, configure, or remove the writing hooks, or runs `/ai-slop:hooks`. Writes `.ai-slop/` and the hook configuration of each client into the project and never into the global configuration. `--off` removes them.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev4"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop Review: Hooks Mode

This skill turns on the hooks of ai-slop in one project, or turns them off. The hooks check the prose that an agent writes while it works, with the same deterministic scans that the review skills run first: the glyph scan, the reference scan, and the repeat scan, plus the sentence scan of the STE layer and the glossary scan when the configuration asks for them. A finding is a row that a script decides, such as an em-dash or an arrow in prose. The hooks give it back to the agent with its rule and its line, and they refuse a post, a brief, or a report that has one. A candidate needs judgment, so it is a note and never blocks. The rules that need judgment stay with `/ai-slop:review` and its variants.

**Scope.** The hooks apply to one project only. The skill writes their configuration into the project, and never into `~/.claude`, `~/.codex`, `~/.pi`, or any other global configuration of a client. Collaborators get the same hooks when the project commits the files.

## Client and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the client. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project. No client-specific environment variable is required.

In Claude Code, invoke `/ai-slop:hooks`. In Codex, select the `ai-slop:hooks` skill through `/skills` or a `$` mention. In pi, invoke `/skill:hooks`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any client.

## When to use

Invoke this skill when the user:

1. Asks to set up, update, or configure the writing hooks of ai-slop in a project, or to check what agents write in it.
2. Asks to turn the hooks off or to remove them from a project.
3. Runs `/ai-slop:hooks`.

Do not invoke when the user wants to audit existing text (use `/ai-slop:review`, `/ai-slop:review-diff`, or `/ai-slop:review-repo`) or wants the rules in every session without hooks (use `/ai-slop:init`).

## Inputs

- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.
- **`--off`.** Removes the hooks from the project.
- **`--clients=<list>`.** Configures only the named clients, from `claude`, `codex`, and `pi`. The default is all three, so that collaborators with another client get the same checks.

## Workflow

1. **Run the helper.** Run `python3 "<skill-dir>/../../scripts/setup_hooks.py" [<project>] [--clients=<list>] [--off]` with the inputs of the user. Do not write or edit the hook configuration by hand. The helper merges its hook groups into an existing `.claude/settings.json` and `.codex/hooks.json` and keeps every other key and group. Exit code 2 is a usage error or a JSON file that it cannot read, so pass the message on and stop.

   Without `--off`, the helper writes these files:
   - `.ai-slop/hooks/`: a copy of the hook (`prose_hook.py`) and the scans that it imports, with the version of the bundle in `VERSION`. A run replaces the copy, so a run after an update of ai-slop updates the hooks.
   - `.ai-slop/hooks.toml`: the configuration, only when it does not exist yet.
   - `.claude/settings.json`, `.codex/hooks.json`, and `.pi/extensions/ai-slop-hooks.ts`: the entries of Claude Code, Codex, and pi.

   With `--off`, the helper removes its groups from both JSON files, the pi extension, and `.ai-slop/` with the configuration.

2. **Adjust the configuration on request.** When the user asks for a change, edit `.ai-slop/hooks.toml`. The comments in the file name each setting. `[texts]` turns each kind of text on or off: `edits`, `commits`, `posts`, `briefs`, `reports`, and `replies`. `[scans]` sets `ste` (true, or a list of kinds such as `["briefs"]`), the `glossary` file, and the `exclude` patterns of files that the check of an edit skips, such as a file that documents glyphs. A `[[post-tools]]` table names a tool that posts a text, such as the tool of an MCP server that posts to a chat, with a regular expression for its whole name and the fields that hold the text.

3. **Report what happened.** Tell the user which files the helper wrote, kept, or removed, and pass on each warning about a file that Git ignores, since the hooks then do not reach another clone. Then tell the user these points:
   - Claude Code loads the hooks of `.claude/settings.json` at the start of the next session. `/hooks` lists them.
   - Codex runs the hooks of `.codex/hooks.json` only in a trusted project, after the user reviews them with `/hooks`. Codex sends the brief of a subagent encrypted, so the hooks cannot check briefs in Codex.
   - Pi loads `.pi/extensions/ai-slop-hooks.ts` when it starts at the root of a trusted project.
   - The hooks need `python3` 3.11 or later on the `PATH`.
   - To turn off one kind of text, set it to `false` in `.ai-slop/hooks.toml`. To turn all hooks off, run `/ai-slop:hooks --off`.

## Bundled files

- `../../scripts/setup_hooks.py` writes and removes the configuration (step 1).
- `../../scripts/prose_hook.py` is the hook, `../../scripts/check_prose.py` sorts the rows of the scans into findings and candidates, and `../../scripts/shell_line.py` reads the texts that a shell command posts and the directories of its commits. Their module docstrings describe the events, the rules of each kind of text, and the limits of the parser.
- `../../hooks/pi-extension.ts` is the pi extension that the helper copies.

## Constraints

- **Project only.** Never write a hook into the global configuration of a client.
- **Let the helper write the client configuration.** It keeps the entries of the user and replaces only its own groups.
- **No commits.** Leave the new files in the working tree. The user inspects them with `git diff` and commits when satisfied.
