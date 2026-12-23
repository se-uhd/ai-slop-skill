---
name: remove-lint-hooks
description: Turn off the lint hooks of ai-slop for the Markdown linter and the commit format that install-lint-hooks turned on in one project, and remove the hook commands and the copy of the runners that releases up to 2026-12_rev17 wrote into `.ai-slop/hooks/`. Use when the user asks to remove or turn off the lint hooks of ai-slop or the hooks of a release up to 2026-12_rev17 in a project, or runs `/ai-slop:remove-lint-hooks`. Keeps every other entry of the hook configuration.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev19"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: remove-lint-hooks

This skill turns off the lint hooks for the Markdown linter and the commit format that `/ai-slop:install-lint-hooks` turned on in one project. It also removes the hooks of releases up to 2026-12_rev17, which copied runners into `.ai-slop/hooks/` and wrote hook commands that call them. The hooks that remind the agent of the writing rules come with the plugin. They stay active as long as the plugin and the writing rules are installed.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Keep the working directory at the user's project.

In Claude Code, invoke `/ai-slop:remove-lint-hooks`. In Codex, select the `ai-slop:remove-lint-hooks` skill through `/skills` or a `$` mention. In pi, invoke `/skill:remove-lint-hooks`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## Inputs

- **Lint hooks.** The lint hooks that the user names. When the user does not name a lint hook, turn off both lint hooks.
- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory.

## Workflow

1. **Remove the hooks of earlier releases.** List the files of the project with a call of `.ai-slop/hooks/`, which `git grep -l -F .ai-slop/hooks` lists, and search the hook configurations that Git ignores as well, such as `.claude/settings.local.json`. In each file, remove each hook command that calls `.ai-slop/hooks/`, and keep every other entry. Remove an entry of the configuration that is empty after the removal, such as a matcher without hooks. Delete a file that only called the runners, such as a pi extension. Then delete `.ai-slop/hooks/`.

2. **Markdown linter.** Delete `.ai-slop/markdown-lint.json`.

3. **Commit format.** Remove the line that calls `.ai-slop/check_commit_format.py` from the hook `commit-msg` in the directory that `git config core.hooksPath` names, and delete the hook when no other command is left in it. Then delete `.ai-slop/check_commit_format.py`, `.ai-slop/check_commit_range.py`, and `.ai-slop/commit-format.json`. Tell the user when `core.hooksPath` names a directory that is then empty. Also name each file that still calls `.ai-slop/check_commit_range.py`, such as a CI workflow, which `git grep -l -F .ai-slop/check_commit_range.py` lists.

4. **Clean up.** Delete `.ai-slop/` when no file is left in it. Tell the user which files the skill changed or deleted.

## Constraints

- **Project only.** Never change the global configuration of an agentic coding tool or of Git.
- **Hooks of ai-slop only.** Keep every hook command that does not call a file in `.ai-slop/`.
- **No commits.** Leave the change in the working tree. The user inspects it with `git status` and commits when satisfied.
