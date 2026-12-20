---
name: remove-scans
description: Remove the copy of the scans of ai-slop that copy-scans wrote into `.ai-slop/hooks/` of one project. Use when the user asks to remove or turn off the writing hooks of ai-slop in a project, or runs `/ai-slop:remove-scans`. Removes only the copy. The hook commands that call it stay, and they then let every action proceed.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev15"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: remove-scans

This skill removes the copy of the scans that `/ai-slop:copy-scans` wrote into `.ai-slop/hooks/` of one project, and `.ai-slop/` when nothing else is left in it. The hook commands of the project stay. A hook command blocks the action of its client only on exit code 1, and a runner that does not exist cannot exit with 1, so the hooks then let every action proceed.

## Client and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the client. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project. No client-specific environment variable is required.

In Claude Code, invoke `/ai-slop:remove-scans`. In Codex, select the `ai-slop:remove-scans` skill through `/skills` or a `$` mention. In pi, invoke `/skill:remove-scans`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any client.

## Inputs

- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.

## Workflow

1. **Remove the copy.** Run `python3 "<skill-dir>/../../scripts/remove_scans.py" [<project>]`. The script exits with 0 also when the project does not have a copy. On exit code 2, such as for a usage error, a missing project directory, or a file that it cannot remove, pass the message on and stop.

2. **Report what happened.** Tell the user which files the script removed. Name the files of the project that still call `.ai-slop/hooks/`, which `git grep -l -F .ai-slop/hooks` lists in a Git repository, and tell the user that these hook commands now let every action proceed, so the user can remove them or run `/ai-slop:copy-scans` again.

## Bundled files

- `../../scripts/remove_scans.py` removes the copy (step 1).

## Constraints

- **Copy only.** Do not edit the hook commands or any other file of the project.
- **No commits.** Leave the change in the working tree. The user inspects it with `git status` and commits when satisfied.
