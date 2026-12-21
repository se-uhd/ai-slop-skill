---
name: install-hooks
description: Install the writing hooks of ai-slop in one project. Copies the runners and the detectors into `.ai-slop/hooks/`, then writes the hook commands of Claude Code, Codex, or pi, and the Git hook for commit messages, that call the runners. Use when the user asks to set up or update the writing hooks of ai-slop in a project, or to check the prose that agents write in it, or runs `/ai-slop:install-hooks`. Writes only `.ai-slop/hooks/` and the hook configuration of the project for the agentic coding tools that the user names, and keeps every other entry.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev17"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: install-hooks

This skill installs the writing hooks of ai-slop in one project. It copies the runners and the detectors that they import into `.ai-slop/hooks/`, and it writes the hook commands that call the runners for the agentic coding tools that the user names. A runner scans a text with the deterministic detectors that the review skills run first: the glyph and dash detectors, the reference detectors, and the detector for repeated sentences, plus the sentence detectors of the STE rule set with `--ste` and the detector for the deprecated terms of a glossary with `--glossary`. An error is a finding for text that breaks its rule in every context, such as an em-dash or an arrow in prose, and it sets exit code 1. For a warning, the agent must read the context to decide whether the text breaks the rule, so a warning does not change the exit code. The rules for which a reviewer decides each case stay with `/ai-slop:review-document` and its variants.

**Copy and hook commands.** The runners do not depend on an agentic coding tool. Each hook command reads the hook event of its agentic coding tool and passes the text or the path that the runner needs, so a change of an agentic coding tool requires a change of that hook command and not a release of ai-slop. The hook commands call the copy and not the installed plugin, because the directory of the plugin differs between the agentic coding tools and changes with each release. Once the copy is committed, collaborators who do not have ai-slop get the same hooks. A run of the skill after an update of the plugin replaces the copy and keeps the hook commands that the project already has.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:install-hooks`. In Codex, select the `ai-slop:install-hooks` skill through `/skills` or a `$` mention. In pi, invoke `/skill:install-hooks`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Asks to set up or update the writing hooks of ai-slop in a project, or to check the prose that agents write in it.
2. Runs `/ai-slop:install-hooks`.

Do not invoke when the user wants to audit existing text (use `/ai-slop:review-document`, `/ai-slop:review-diff`, or `/ai-slop:review-repo`), wants the rules in every session without hooks (use `/ai-slop:install-global-writing-rules`), or wants to remove the hooks (use `/ai-slop:remove-hooks`).

## Inputs

- **Targets.** The agentic coding tools that the user names, such as Claude Code, Codex, or pi, and Git for the Git hook. When the user does not name one and the project already has hook commands that call `.ai-slop/hooks/`, update the copy only. Otherwise ask which agentic coding tools to set up and whether to add the Git hook. When the user wants only the copy, such as for a CI job or for an agentic coding tool that this skill does not set up, skip steps 3 and 4.
- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.
- **Glossary.** When the project has a `GLOSSARY.md` with a table of deprecated terms, pass `--glossary=<path>` to the runners, so that a use of a deprecated term is a warning.

## Workflow

1. **Copy the runners.** Run `python3 "<skill-dir>/../../scripts/copy_runners.py" [<project>]`. The script copies the runners and the modules that they import into `.ai-slop/hooks/`, with the version of the plugin in `VERSION`, and replaces an earlier copy. On exit code 2, such as for invalid arguments, a missing project directory, or a file that it cannot write, pass the message on and stop.

2. **Find the existing hook commands.** List the files of the project with a call of `.ai-slop/hooks/`, which `git grep -l -F .ai-slop/hooks` lists in a Git repository. Keep each hook command that is there, and add only the hook commands that a named agentic coding tool does not have yet.

3. **Select the runner of each hook.** Each hook calls one runner in `.ai-slop/hooks/`:
   - before a shell command: `scan_posted_texts.py`, with the command on stdin
   - before a tool call that posts a text, such as a message to a chat through an MCP server: `scan_text.py`, with the fields of the text on stdin
   - before a tool call that hands a brief to a subagent: `scan_text.py`, with the brief on stdin
   - after an edit: `scan_inserted_text.py <path>`, with the inserted text on stdin and a NUL character between two parts
   - at the end of a turn or of a subagent: `scan_text.py`, with the last reply on stdin
   - in the Git hook `commit-msg`: `scan_commit_message.py "$1"`

   A hook command must block the action of its agentic coding tool on exit code 1 and let the action proceed on every other code, so that the agent can continue when the runner cannot scan the text. A hook command at the end of a turn must block only once per turn, so that the agent does not loop on an error that it cannot fix. A hook command must not pass `--ste`, so that the runners that the hooks call apply only the rules of the core that `/ai-slop:install-global-writing-rules` installs.

4. **Write the hook commands.** Add the hook commands to the hook configuration of the project in the format of each agentic coding tool that the user named. Model them on the configurations of the ai-slop repository at <https://github.com/se-uhd/ai-slop-skill>: `.claude/settings.json`, `.codex/hooks.json`, the extensions `scan-posted-texts.ts`, `scan-briefs.ts`, `scan-inserted-text.ts`, and `scan-replies.ts` in `.pi/extensions/` with the module that they share, `.pi/extensions/shared/run-python-script.ts`, and `.githooks/commit-msg`. Call `.ai-slop/hooks/<runner>` in place of `plugins/ai-slop/scripts/<runner>`. Leave out `lint_markdown_files.py`, `lint-markdown-files.ts`, and `scripts/check_commit_format.py`, which are for that repository only. Keep every other entry of the configuration. For Git, add the call to an existing `commit-msg` hook, or create the hook and tell the user how to enable it, such as with `git config core.hooksPath`.

5. **Report what happened.** Tell the user which files the skill copied, wrote, or changed, and pass on the note of the script about a copy that Git ignores, since another clone then does not get the copy. The runners need `python3` on the `PATH`, and the hook commands of the agentic coding tools also need `jq`. Codex runs the hooks of a project only in a trusted project after a review with `/hooks`, and pi loads an extension only at the root of a trusted project. When the project calls the runners from elsewhere, such as a CI job, name the runner of each hook from step 3, and `scan_files.py <file> ...`, which scans files as a whole, and with `--changed` only the lines that differ from HEAD in Git. Each runner prints its findings on stderr and ends with the next step for the text.

## Files of the plugin

- `../../scripts/copy_runners.py` copies the runners and the detectors (step 1).
- `../../scripts/run_scans.py` sorts the findings of the detectors into errors and warnings, and `../../scripts/parse_shell_command.py` reads the texts that a shell command posts. The options of these scripts and of the runners, and the limits of the parser, are in their module docstrings.

## Constraints

- **Project only.** Never write into the global configuration of an agentic coding tool.
- **Named agentic coding tools only.** Do not write the configuration of an agentic coding tool that the user did not name.
- **Runners independent of the agentic coding tools.** The runners read files or stdin and take command-line options. Only the hook commands in the configuration of the project read the hook event of an agentic coding tool.
- **No commits.** Leave the new files in the working tree. The user inspects them with `git diff` and commits when satisfied.
