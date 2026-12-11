---
name: revise
description: Apply the findings of an `/ai-slop:review` report to the source, replacing each flagged quote with its suggested revision and inserting `% GROUNDING` TODO stubs for ungrounded citations. Use when the user has a generated `ai-slop-report.md` (or equivalent) and wants the suggestions applied to the paper.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev4"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop Review: Revise Mode

This skill applies a previous `/ai-slop:review` report to the document that the review read, whether LaTeX, Markdown, or plain text. For each finding, it locates the quoted text in the document and replaces it with the suggested revision. A repo-mode report is applied one file at a time.

**Audience and tone.** The user has already reviewed the report and wants it applied. Trust the `Suggested revision` fields in the report. Do not re-derive a review or substitute your own style preference. Check that applying a suggestion in its current context preserves the argument as well as the facts. Removing a purpose statement, a meaningful contrast, an essential qualification, or an inference counts as a meaning change even when all reported numbers remain. Skip and explain such a change unless the user explicitly approved that specific change in meaning.

## Client and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the client. Substitute that directory in every command below and keep the script path quoted. Resolve `../../shared/` and other bundled paths relative to that directory, while keeping the working directory at the user's project. No client-specific environment variable is required.

In Claude Code, invoke `/ai-slop:revise`. In Codex, select the `ai-slop:revise` skill through `/skills` or a `$` mention. In pi, invoke `/skill:revise`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any client.

## When to use

Invoke this skill when the user:

1. Has a generated `ai-slop-report.md` (or similarly structured report) and wants the findings applied to the paper.
2. Asks to "apply the review", "revise according to the report", or "fix the slop".

Do not invoke when the user wants a fresh review (use `/ai-slop:review` instead), or when no report file exists.

## Inputs

Both inputs default to the current working directory. No arguments are required.

- **Report.** Defaults to `ai-slop-report.md` in the working directory. If that file does not exist, ask the user to point to the report (or to run `/ai-slop:review` first). The report must match the schema produced by `/ai-slop:review` (i.e., Findings by section or, for a repo-mode report, Findings by file, then Cross-cutting metrics and Items requiring author judgment).
- **Document.** The `**Paper:**` header of the report contains the path of the file that the review read. Use that path when it exists. Otherwise auto-detect a LaTeX root by running `python3 "<skill-dir>/../../scripts/find_latex_root.py"`. Exit 0 means that the printed path is the paper. Exit 2 means that multiple candidates were printed, so ask the user. Exit 1 with no path in the report means there is nothing to edit, so stop. Edit a Markdown or plain-text document the same way as LaTeX, minus the LaTeX-only steps (following `\input`, the syntax check in step 3, and the grounding stubs in step 4). PDF input is not supported, since revise mode edits source text.

**Optional path overrides.** Paths can still be passed as arguments. The first argument is the report path, and the second is the document path. For a repo-mode report, the second argument selects one file, and only the findings under its `### <relpath>` heading are applied.

## Workflow

1. **Read the report.** Parse the finding blocks under `Findings by section` (or, in a repo-mode report, under `Findings by file`, taking only the blocks under the `### <relpath>` heading that matches the document being edited). Each block has `Rule`, `Location`, `Quote`, and `Suggested revision`. Skip blocks under "Items requiring author judgment". Those blocks need human input. Blocks under a `### commit <sha>` heading do not name a file, so list them as skipped.

2. **Read the document.** For LaTeX, open the source root and follow `\input{}` / `\include{}` to gather the full text, and note which file contains each section if the paper is multi-file. For Markdown or plain text, open the file named in the report header or on the command line.

3. **Apply each finding.** For each finding, in document order:
   - Locate the `Quote` text in the paper. Use the `Location` hint (`file:line`) to disambiguate if the same text appears multiple times.
   - Before replacing, check the surrounding paragraph and its connection to adjacent paragraphs for a loss of purpose, distinctions, logical relations, emphasis, scope, evidential strength, or continuity. Skip a suggestion that causes such a loss unless the user explicitly approved that specific change.
   - If the quote is found exactly and that check passes, replace it with `Suggested revision` using the client's edit or patch tool. Use one edit or patch hunk per finding (do not bundle multiple findings into one edit, which makes diffs harder to review). Check the passage again after replacement, especially after splitting sentences or removing transitions. If the revision causes a loss that the user did not explicitly approve, restore the original and log the finding as skipped.
   - If the quote is not found (the paper may have been edited since review), log it as a skipped finding with the reason. Do not attempt fuzzy matching that could change the wrong text.
   - If the quote appears in multiple locations and the `Location` hint does not uniquely identify one, prefer the location closest to the hint and log the ambiguity in the summary.
   - For a LaTeX document, if the suggestion would break LaTeX (e.g., mismatched braces, undefined macros, broken `\cite{}` keys), log it as skipped with the reason rather than apply it.

4. **Insert grounding stubs (LaTeX only).** For every `\cite{}` listed in the **Grounding to-do** section of the report, insert a `% GROUNDING: TODO verify <key>` comment on its own line directly below the line on which that `\cite{}` call ends (one edit or patch hunk per citation, matching the indentation of the `\cite{}` line). A stub placed inside the line would comment out the rest of it, and `/ai-slop:ground` never edits a stub on the same line as the citation. These stubs are TODO markers for a supporting quote. Never invent the quote. The author can fill them by hand, or run `/ai-slop:ground`, which fetches each cited source and replaces the stub with a retrieved verbatim quote. Skip and log any citation if its location cannot be matched.

5. **Cross-cutting metrics.** These metrics are aggregate counts, not individual edits. The specific instances behind them should already appear under "Findings by section" (or "Findings by file" in a repo-mode report). Do not invent new edits to balance a metric.

6. **Summarize.** Print a summary to the console with the following lists:
   - **Applied:** findings with the `Quote` located and replaced, plus grounding stubs inserted.
   - **Skipped:** findings with a `Quote` that could not be uniquely located or a suggestion that was unsafe to apply, with reasons.
   - **Author judgment required:** findings copied from the "Items requiring author judgment" section, so that the user knows what still needs manual attention.

7. **Stop.** Do not regenerate the report. Do not commit the changes. The user runs `git diff` to inspect and `git commit` when satisfied.

## Bundled files

- `../../shared/rules-general.md`, `../../shared/rules-scientific.md`, `../../shared/rules-latex.md`, `../../shared/rules-economist.md`, `../../shared/rules-ste.md`: the rule layers. Read them only as a fallback when the user asks *why* a finding was flagged. Revise mode applies the suggested revisions in the report as written and does not re-derive them from the rules.
- `../../scripts/find_latex_root.py`: used by the Inputs section to locate the LaTeX root.

Revise mode does not load the trope catalog at runtime. The report already contains every suggested revision, so no trope source is needed.

## Constraints

- **Trust the suggested revisions in the report.** Do not re-derive them from the rule layers or tropes.fyi. If a suggestion looks wrong, flag it in the "Skipped" list with the reason rather than silently substituting your own.
- **Edit only what the findings of the report cover.** Do not "improve" prose that was not flagged. Do not add or remove citations, change figures, or restructure sections.
- **Reformulate, do not delete.** Apply each suggested revision as written. If the suggested revision of a finding would delete a substantive statement (a claim, example, or qualification, not mere filler) and nothing indicates that the author asked for a cut, treat it as a suggestion that looks wrong. Log it in the "Skipped" list with the reason rather than delete. Genuine filler flagged by the concision rules may be removed.
- **One edit or patch hunk per finding.** Bundling makes diffs harder to review.
- **Preserve formatting.** Match the surrounding context (line breaks, indentation, comment placement) when replacing.
- **Do not commit.** Leave the changes in the working tree. The user owns the commit.
