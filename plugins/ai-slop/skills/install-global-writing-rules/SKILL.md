---
name: install-global-writing-rules
description: Set up the core of the general writing rules for Claude Code, Codex, or pi across projects, with pointers to the full rules and the review skills, or export the full rules as one Markdown file for a system prompt with --full. Use when the user wants the assistant's replies, edits, comments, and commit messages to follow these rules, or runs `/ai-slop:install-global-writing-rules`. Claude Code uses ~/.claude/rules/writing-rules.md. Codex and pi use writing-rules.md in their home or agent directory with a reference in their global instructions. For an editable WRITING.md in one project, use `/ai-slop:install-project-writing-rules`.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev18"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: install-global-writing-rules

This skill writes the core of the general rule set into one Markdown file, under an instruction to apply it to all prose that the assistant writes: replies in chat, files that it creates or edits, code comments and docstrings, and commit messages. The bold name of each rule in a rule set states the rule, and the body of the rule adds its criteria, thresholds, and exceptions. The core consists of these names with their rule IDs, under the section headings of the rule set, and it ends with the paths of the full rule sets and the skills that apply them. Every session that loads the file carries all of it in its context, so the core stays below 3,000 tokens, where the full general rule set has more than 15,000. Claude Code loads the file from its rules directory. Codex and pi read it through a reference in their global instructions. The selected agentic coding tool determines the default destination and the step that loads the file.

**Audience and tone.** The user wants the assistant's own output to follow the rules everywhere, instead of auditing it afterward. The file applies to any prose, so it does not carry rules for a single genre or file format.

**Global and project rules.** `/ai-slop:install-project-writing-rules` writes a `WRITING.md` into one project, with the rule sets that the project calls for (the scientific and LaTeX rule sets for a paper), for co-authors to read and edit and to commit with the project. This skill writes one file for every session, with the general rule set and the Economist or STE rule sets on request, and replaces it on each run.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Resolve `../../shared/` and the other paths of the plugin relative to that directory, while keeping the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:install-global-writing-rules`. In Codex, select the `ai-slop:install-global-writing-rules` skill through `/skills` or a `$` mention. In pi, invoke `/skill:install-global-writing-rules`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Wants the assistant to follow the writing rules in chat replies and in every file that it touches, across projects.
2. Asks for the full rules as one file to add to a system prompt or to upload to a claude.ai Project, where the skills are not available (`--full`).
3. Runs `/ai-slop:install-global-writing-rules`.

Do not invoke when the user wants the rules of one project as an editable file (use `/ai-slop:install-project-writing-rules`) or wants to audit text (use `/ai-slop:review-document` or its variants).

## Inputs

**Agentic coding tool.** Use the current agentic coding tool unless the user names a different target. If you cannot identify the agentic coding tool and the user has not given an export path, ask which agentic coding tool to set up.

**Output path.** A positional path sets the file to write and skips the automatic Codex or pi registration step. Without a path, Claude Code uses `~/.claude/rules/writing-rules.md`. Codex uses `<codex-home>/writing-rules.md`, where `<codex-home>` is the configured `CODEX_HOME` or `~/.codex` when unset. Pi uses `<pi-agent-dir>/writing-rules.md`, where `<pi-agent-dir>` is the configured `PI_CODING_AGENT_DIR` or `~/.pi/agent` when unset. Expand these paths before passing them to the helper script. Never export the full rules into an existing `AGENTS.md`, `AGENTS.override.md`, or `CLAUDE.md` as part of automatic setup.

**Flags.** `--full` writes the complete rule sets instead of the core. `--economist` adds core advice from *Writing with Style: The Economist Guide* (`../../shared/rules-economist.md`). `--ste` adds the Simplified Technical English rule set (`../../shared/rules-ste.md`). Both rule sets apply to any prose and can be combined, with the stricter STE limits retained (`E.precedence`). The scientific and LaTeX rule sets are not available here, since they apply to research articles and LaTeX source. `/ai-slop:install-project-writing-rules` writes them into the `WRITING.md` of a paper project.

## Workflow

1. **Resolve the output path.** Take the positional path, or select the default for the target agentic coding tool as described in Inputs. Record whether the path was explicit.

2. **Write the file.** Run `python3 "<skill-dir>/../../scripts/write_global_writing_rules.py" <output> [--full] [--economist] [--ste]`. By default, the script takes the name and the rule ID of each rule from `../../shared/rules-general.md` and the requested optional rule sets, and adds the absolute paths of the full rule sets in the installed plugin. With `--full`, it writes the rule sets, each under its own heading, without the self-check of each rule set. The script writes the file in one step, so do not compose or edit the file by hand. The next step depends on its exit code:
   - `0`: the file is written. The script reports on stderr whether it created or replaced the file, with its size in bytes and approximate tokens.
   - `2`: invalid arguments, a file that could not be read, or an output file that could not be written. Pass the message on and stop.
   - `3`: a file that this skill did not write already exists at the output path. The script replaces a file from an earlier run without asking, because running this skill again is how the rules are refreshed. Any other file may hold the user's own rules, so ask before replacing it (e.g., "`<output>` exists and was not written by `/ai-slop:install-global-writing-rules`. Replace it (y/n)?"). On yes, run the script again with `--force`. On no, stop and leave the file as it is.

3. **Register the Codex or pi default.** Only after a successful export, when setting up Codex or pi without an explicit output path, add a reference in the global instructions of the agentic coding tool. For Codex, use a nonempty `<codex-home>/AGENTS.override.md` if present, otherwise `<codex-home>/AGENTS.md`. For pi, use the first of these files that exists in `<pi-agent-dir>`: `AGENTS.override.md`, which pi reads even when it is empty, then `AGENTS.md` or `AGENTS.MD`, then `CLAUDE.md` or `CLAUDE.MD`, and otherwise a new `AGENTS.md`. Preserve all existing text. If the selected file already contains an instruction to read the new file, leave it alone. Otherwise append a `## Writing conventions` section with this instruction, substituting the absolute path:

    ```markdown
    Read `/absolute/path/to/writing-rules.md` before writing prose, and apply its rules to replies, edited files, comments, and commit messages. Project-specific writing conventions take precedence.
    ```

    Create the selected file if missing. Keep the rules themselves in the export file. The separate file keeps the global instruction file small, and a later run replaces the rules without touching the user's own instructions. A Markdown link or Claude's `@path` syntax alone does not substitute for this explicit read instruction. If permissions prevent updating the global file, report that the export succeeded but registration did not, and show the reference to add. Claude Code reads its rules directory automatically, so the registration step does not apply.

4. **Print a short summary** that covers:
   - The file: created or replaced at `<output>`, the core or the full rules, with the rule sets and the token estimate of the script, rounded to the nearest hundred. The whole file stays in the context of every session that loads it.
   - For the core, the paths of the full rule sets in the file point into the installed plugin, so run the skill again after an update of the plugin.
   - How it loads. For the Codex or pi default, name the global instruction file updated or already referencing the export. For Claude Code, its user rules directory loads in every project and `.claude/rules/` in a repository loads in that project. An explicit path outside those Claude directories is an export only. Explain how to load it in the target agentic coding tool: an explicit read instruction in the `AGENTS.md` of Codex or pi, an `@<path>` import in Claude's `CLAUDE.md`, or a system prompt attachment.
   - Start a new session to use the setup automatically. The exported rules occupy context when read.
   - With the file at the default path, the hooks of the plugin remind the agent to check its text against the file after each edit and before each commit or post. In Codex, the user trusts these hooks once with `/hooks`. An explicit path does not turn the hooks on.

5. **Stop.** Do not review the project or edit files beyond the export and the Codex or pi registration described above. Do not commit.

## Files of the plugin

- `../../scripts/write_global_writing_rules.py` assembles and writes the file. Unless `--force` is passed, it replaces only a file that an earlier run wrote.
- `../../shared/rules-general.md`, `../../shared/rules-economist.md`, and `../../shared/rules-ste.md` are the rule sets available for the file. The core consists of the names of their rules.

## Constraints

- **Do not edit the file by hand.** The next run replaces it. Its header has an instruction for the user to keep their own additions in a separate file, such as another Markdown file under `~/.claude/rules/`.
- **Ask before replacing a file that this skill did not write.** It may hold the user's own rules.
- **Preserve existing instructions.** In Claude setup and explicit exports, write only the output file. In automatic Codex or pi setup, also append the reference to the effective global instruction file, and do not replace existing content. Do not change Codex or pi configuration or instruction-size limits.
- **No commits.** Leave a file written into a repository in the working tree for the user to inspect and commit.
