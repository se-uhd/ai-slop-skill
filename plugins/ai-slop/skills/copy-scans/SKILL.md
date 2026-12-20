---
name: copy-scans
description: Copy the deterministic scans of ai-slop and their runners into `.ai-slop/hooks/` of one project, so that the hooks of the project can scan the prose that agents write. The runners do not depend on an agent client. Each runner takes command-line options and the text or the files to scan, and exit code 1 marks an issue. Use when the user asks to set up or update the writing hooks of ai-slop in a project, or runs `/ai-slop:copy-scans`. Writes only `.ai-slop/hooks/`. To write the hook commands that call the runners, use write-hook-commands. To remove the copy, use remove-scans.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev14"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: copy-scans

This skill copies the scans of ai-slop into one project, with the runners that the hooks of the project call. A runner applies the deterministic scans that the review skills run first: the glyph and dash scans, the reference scans, and the scan for repeated sentences, plus the sentence scans of the STE rule set with `--ste` and the scan for the deprecated terms of a glossary with `--glossary`. An issue is a row that does not need judgment, such as an em-dash or an arrow in prose, and it sets exit code 1. A warning needs judgment, so it does not change the exit code. The rules that need judgment stay with `/ai-slop:review-document` and its variants.

**Scope.** The runners do not depend on the agent clients that call them. The project calls them from its own hooks, with one hook command per hook that reads the event of the client and passes the text or the path that the runner needs, so a change of a client needs a change of that hook command and not a release of ai-slop. The skill writes into the project only, never into a global configuration.

## Client and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the client. Substitute that directory in every command below and keep the script path quoted. Keep the working directory at the user's project. No client-specific environment variable is required.

In Claude Code, invoke `/ai-slop:copy-scans`. In Codex, select the `ai-slop:copy-scans` skill through `/skills` or a `$` mention. In pi, invoke `/skill:copy-scans`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any client.

## When to use

Invoke this skill when the user:

1. Asks to set up or update the writing hooks of ai-slop in a project, or to scan what agents write in it.
2. Runs `/ai-slop:copy-scans`.

Do not invoke when the user wants to audit existing text (use `/ai-slop:review-document`, `/ai-slop:review-diff`, or `/ai-slop:review-repo`), wants the rules in every session without hooks (use `/ai-slop:install-global-writing-rules`), or wants to remove the copy (use `/ai-slop:remove-scans`).

## Inputs

- **Project directory.** An optional positional path. The default is the root of the Git repository of the working directory, or the working directory outside Git.

## Workflow

1. **Copy the scans.** Run `python3 "<skill-dir>/../../scripts/copy_scans.py" [<project>]`. The script copies the runners and the modules that they import into `.ai-slop/hooks/`, with the version of the plugin in `VERSION`, and replaces an earlier copy. On exit code 2, such as for a usage error, a missing project directory, or a file that it cannot write, pass the message on and stop.

2. **Name the runners.** Tell the user which runner each kind of input needs. Each runner prints its rows on stderr and ends with the next step for its input:
   - `scan_posted_texts.py` scans the titles, bodies, and comments that a shell command on stdin posts with `gh`, `glab`, or `git push`.
   - `scan_text.py` scans a text on stdin, such as a reply, a brief, or the fields of a text that a tool posts.
   - `scan_inserted_text.py <file>` scans the text that an edit inserted into the file, on stdin, with a NUL character between two parts.
   - `scan_commit_message.py <file>` scans a commit message file without the comment lines and without the lines from the scissors line on.
   - `scan_files.py <file> ...` scans files as a whole, and with `--changed` only the lines that differ from HEAD in Git.

3. **Report what happened.** Tell the user which files the script copied, and pass on its warning about a copy that Git ignores, since another clone then does not get the scans. The runners need `python3` on the `PATH`. Point to `/ai-slop:write-hook-commands`, which writes the hook commands of an agent client or the Git hook that call the runners.

## Bundled files

- `../../scripts/copy_scans.py` copies the scans (step 1).
- `../../scripts/run_scans.py` sorts the rows of the scans into issues and warnings, and `../../scripts/parse_shell_command.py` reads the texts that a shell command posts. The module docstrings of these scripts and of the runners describe the inputs, the options, and the limits of the parser.

## Constraints

- **Project only.** Never write into the global configuration of a client.
- **No client code in the copy.** The runners read files or stdin and take command-line options. Only the hook commands in the configuration of the project read the event of a client.
- **No commits.** Leave the new files in the working tree. The user inspects them with `git diff` and commits when satisfied.
