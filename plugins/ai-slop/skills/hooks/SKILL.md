---
name: hooks
description: Copy the deterministic checks of ai-slop into one project, so that its hooks can check the prose that agents write, or remove the copy. The checks do not depend on an agent client. Each project calls `.ai-slop/hooks/check_prose.py` from the hooks of its clients and from its Git hooks, with command-line options and the text or the files to check, and exit code 1 marks an issue. Use when the user asks to set up, update, or remove the writing hooks, or runs `/ai-slop:hooks`. Writes `.ai-slop/hooks/` into the project, and the hook commands of a client only on request. `--off` removes the copy.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev14"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: hooks

This skill copies the checks of ai-slop into one project, or removes them. `check_prose.py` applies the deterministic scans that the review skills run first: the glyph scan, the reference scan, and the repeat scan, plus the sentence scan of the STE rule set with `--ste` and the glossary scan with `--glossary`. An issue is a row that does not need judgment, such as an em-dash or an arrow in prose, and it sets exit code 1. A warning needs judgment, so it does not change the exit code. The rules that need judgment stay with `/ai-slop:review` and its variants.

**Scope.** The checks do not depend on the agent clients that call them. The project calls them from its own hooks, with one hook command per hook that reads the event of the client and passes the text or the path that the check needs, so a change of a client needs a change of that hook command and not a release of ai-slop. The skill writes into the project only, never into a global configuration.

## Client and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the client. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project. No client-specific environment variable is required.

In Claude Code, invoke `/ai-slop:hooks`. In Codex, select the `ai-slop:hooks` skill through `/skills` or a `$` mention. In pi, invoke `/skill:hooks`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any client.

## When to use

Invoke this skill when the user:

1. Asks to set up, update, or remove the writing hooks of ai-slop in a project, or to check what agents write in it.
2. Runs `/ai-slop:hooks`.

Do not invoke when the user wants to audit existing text (use `/ai-slop:review`, `/ai-slop:review-diff`, or `/ai-slop:review-repo`) or wants the rules in every session without hooks (use `/ai-slop:init`).

## Inputs

- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.
- **`--off`.** Removes the copy from the project.

## Workflow

1. **Run the helper.** Run `python3 "<skill-dir>/../../scripts/setup_hooks.py" [<project>] [--off]`. Without `--off`, it copies `check_prose.py` and the scans that it imports into `.ai-slop/hooks/`, with the version of the plugin in `VERSION`, and replaces an earlier copy. With `--off`, it removes `.ai-slop/hooks/`. On exit code 2, such as for a usage error, a missing project directory, or a file that it cannot write, pass the message on and stop.

2. **Explain the calls.** Tell the user which input of `check_prose.py` each hook passes. The section "Call the checks from an agent client" of <https://github.com/se-uhd/ai-slop-skill/blob/main/docs/hooks.md> lists them, and the section "Call the checks from Git" gives the Git hook for commit messages:
   - before a shell command: `--shell-command`, with the command on stdin
   - before a call that posts a text, such as a tool of an MCP server: `--text`, with the fields of the text on stdin
   - before a call that hands a brief to a subagent: `--text`, with the brief on stdin
   - after an edit: `--inserted` and the path of the edited file, with the inserted text on stdin
   - at the end of a turn or of a subagent: `--text`, with the last reply on stdin
   - in the Git hook `commit-msg`: `--message "$1"`

   A hook command must block the action of its client on exit code 1 and let the action proceed on every other code. A hook command at the end of a turn must block only once per turn, so that the agent does not loop on a wrong issue.

3. **Write the hook commands on request.** When the user asks, add the hook commands to the hook configuration of the project and the Git hook, in the format of the client that the user names. Model them on the configurations of the ai-slop repository: `.claude/settings.json`, `.codex/hooks.json`, and `.pi/extensions/ai-slop-checks.ts`, at <https://github.com/se-uhd/ai-slop-skill>. Call `.ai-slop/hooks/check_prose.py` in place of `plugins/ai-slop/scripts/check_prose.py`, and leave out `check_markdown_files.py` and the `--exclude` option, which are for that repository only. Keep every other entry of the configuration. Without a request, do not write a client configuration.

4. **Clean up an earlier setup.** A release before 2026-12_rev12 wrote `.ai-slop/hooks.toml`, `.ai-slop/state/`, and hooks that run `.ai-slop/hooks/prose_hook.py`: groups in `.claude/settings.json` and `.codex/hooks.json`, and the pi extension `.pi/extensions/ai-slop-hooks.ts`. The helper replaces the earlier copy with one that does not contain `prose_hook.py`, and these hooks skip a missing script, so they now let every action proceed without a check. When the project contains any of these files or groups, tell the user, and remove them on request.

5. **Report what happened.** Tell the user which files the helper copied or removed, and pass on its warning about a copy that Git ignores, since another clone then does not get the checks. The checks need `python3` on the `PATH`, and the hook commands of the agent clients also need `jq`. Codex runs the hooks of a project only in a trusted project after a review with `/hooks`, and pi loads an extension only at the root of a trusted project.

## Bundled files

- `../../scripts/setup_hooks.py` copies and removes the checks (step 1).
- `../../scripts/check_prose.py` sorts the rows of the scans into issues and warnings, and `../../scripts/shell_line.py` reads the texts that a shell command posts. Their module docstrings describe the inputs, the options, and the limits of the parser.

## Constraints

- **Project only.** Never write into the global configuration of a client.
- **No client code in the copy.** The copy reads files or stdin and takes command-line options. Only the hook commands in the configuration of the project read the event of a client.
- **No commits.** Leave the new files in the working tree. The user inspects them with `git diff` and commits when satisfied.
