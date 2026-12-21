---
name: remove-hooks
description: Remove the writing hooks of ai-slop from one project, i.e., the hook commands that call `.ai-slop/hooks/` and the copy of the runners and the detectors that install-hooks wrote there. Use when the user asks to remove or turn off the writing hooks of ai-slop in a project, or runs `/ai-slop:remove-hooks`. Keeps every other entry of the hook configuration.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev16"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: remove-hooks

This skill removes the writing hooks that `/ai-slop:install-hooks` installed in one project. It removes the hook commands that call `.ai-slop/hooks/` first, so that a hook command never calls a runner that does not exist, and then the copy of the runners and the detectors in `.ai-slop/hooks/`, with `.ai-slop/` when nothing else is left in it.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:remove-hooks`. In Codex, select the `ai-slop:remove-hooks` skill through `/skills` or a `$` mention. In pi, invoke `/skill:remove-hooks`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## Inputs

- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.

## Workflow

1. **Find the hook commands.** List the files of the project with a call of `.ai-slop/hooks/`, which `git grep -l -F .ai-slop/hooks` lists in a Git repository. Search the hook configurations that Git ignores as well, such as `.claude/settings.local.json`.

2. **Remove the hook commands.** In each file, remove each hook command that calls `.ai-slop/hooks/`, and keep every other entry. Remove an entry of the configuration that is empty after the removal, such as a matcher without hooks. Delete a file that only called the runners, such as a pi extension or a `commit-msg` hook, and tell the user when `core.hooksPath` names a directory that is then empty.

3. **Remove the copy.** Run `python3 "<skill-dir>/../../scripts/remove_runners.py" [<project>]`. The script exits with 0 also when the project does not have a copy. On exit code 2, such as for invalid arguments, a missing project directory, or a file that it cannot remove, pass the message on and stop.

4. **Report what happened.** Tell the user which files the skill changed or deleted and which files the script removed.

## Files of the plugin

- `../../scripts/remove_runners.py` removes the copy (step 3).

## Constraints

- **Project only.** Never change the global configuration of an agentic coding tool.
- **Hooks of ai-slop only.** Keep every hook command that does not call `.ai-slop/hooks/`.
- **No commits.** Leave the change in the working tree. The user inspects it with `git status` and commits when satisfied.
