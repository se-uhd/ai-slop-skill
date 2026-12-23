---
name: apply-review-report
description: Apply the suggested changes of a review report of `/ai-slop:review-document` to the source, replacing each flagged quote with its suggested change and inserting `% GROUNDING` TODO stubs for ungrounded citations. Also applies a terminology report of `/ai-slop:check-repo-glossary` to the files of a repository, one file at a time after the user agrees, updates every place that quotes a changed string literal, and runs the build after an edit of code. For GLOSSARY.md, the skill corrects the defects that the report names, keeps each entry valid under the glossary format, and runs the glossary detectors after each change. Proposed entries and renames of identifiers change a file only when the user decides them. Use when the user has a generated `ai-slop-report.md` (or equivalent) and wants the suggestions applied to the paper or the repository.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev19"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: apply-review-report

This skill applies an earlier review report of `/ai-slop:review-document` to the document that the review read, whether LaTeX, Markdown, or plain text. For each violation, it locates the quoted text in the document and replaces it with the suggested change. A review report of `/ai-slop:review-repo` is applied one file at a time. The skill applies a terminology report of `/ai-slop:check-repo-glossary` to the files of the repository and to its glossary, as `references/apply-a-terminology-report.md` describes.

**Audience and tone.** The user has already reviewed the report and wants it applied. Trust the `Suggested change` fields in the report. Do not re-derive a review or substitute your own style preference. Check that applying a suggestion in its current context preserves the argument as well as the facts. Removing a purpose statement, a meaningful contrast, an essential qualification, or an inference counts as a meaning change even when all reported numbers remain. Skip and explain such a change unless the user explicitly approved that specific change in meaning.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Resolve `../../shared/` and the other paths of the plugin relative to that directory, while keeping the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:apply-review-report`. In Codex, select the `ai-slop:apply-review-report` skill through `/skills` or a `$` mention. In pi, invoke `/skill:apply-review-report`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Has a generated `ai-slop-report.md` (or a review report with the same structure) and wants the suggested changes applied to the paper.
2. Has a terminology report of `/ai-slop:check-repo-glossary` and wants each concept to have one term in the files and in the glossary.
3. Asks to "apply the review", "revise according to the report", or "fix the slop".

Do not invoke when the user wants a fresh review (use `/ai-slop:review-document` instead), or when no report file exists.

## Inputs

Both inputs default to the current working directory. No arguments are required.

- **Report.** Defaults to `ai-slop-report.md` in the working directory. If that file does not exist, ask the user to point to the review report (or to run `/ai-slop:review-document` first). The review report must match the schema produced by `/ai-slop:review-document` (i.e., Violations by section or, for a review report of `/ai-slop:review-repo`, Violations by file, then Cross-cutting metrics and Items requiring author judgment). Accept the headings Issues by section, Issues by file, and `#### Issue <N>` as well, which the review reports up to 2026-12_rev16 use. A report with the header line `**Glossary:** <path>, <status>` is a terminology report of `/ai-slop:check-repo-glossary`.
- **Document.** The `**Paper:**` header of the report contains the path of the file that the review read. Use that path when it exists. In a review report of `/ai-slop:review-repo` and in a terminology report, `**Paper:**` names the root of the repository, and the `### <relpath>` headings name the files. Otherwise auto-detect a LaTeX root by running `python3 "<skill-dir>/../../scripts/find_latex_root.py"`. Exit 0 means that the printed path is the paper. Exit 2 means that the script printed several possible roots, so ask the user. Exit 1 without a path in the review report means that there is nothing to edit, so stop. Edit a Markdown or plain-text document the same way as LaTeX, minus the LaTeX-only steps (following `\input`, the syntax check in step 3, and the TODO stubs in step 4). PDF input is not supported, since this skill edits source text.

**Optional path overrides.** Paths can still be passed as arguments. The first argument is the report path, and the second is the document path. For a review report of `/ai-slop:review-repo` or a terminology report, the second argument selects one file, and only the violations under its `### <relpath>` heading are applied. Without it, the skill applies a terminology report to each file in turn after the user agrees.

## Workflow

1. **Read the review report.** Parse the violation blocks under `Violations by section` (or, in a review report of `/ai-slop:review-repo`, under `Violations by file`, taking only the blocks under the `### <relpath>` heading that matches the document being edited). Each block has `Rule`, `Location`, `Quote`, and `Suggested change`. Skip blocks under "Items requiring author judgment". Those blocks need human input. Blocks under a `### commit <sha>` heading do not name a file, so list them as skipped. For a terminology report, read `references/apply-a-terminology-report.md` now and follow it together with the steps below. The reference adds the agreement with the user, the changes of the glossary, and the items under author judgment that the user decides.

2. **Read the document.** For LaTeX, open the source root and follow `\input{}` / `\include{}` to gather the full text, and note which file contains each section if the paper is multi-file. For Markdown or plain text, open the file named in the report header or on the command line.

3. **Apply each violation.** For each violation, in document order:
   - Locate the `Quote` text in the paper. Use the `Location` hint (`file:line`) to disambiguate if the same text appears multiple times.
   - Before replacing, check the surrounding paragraph and its connection to adjacent paragraphs for a loss of purpose, distinctions, logical relations, emphasis, scope, evidential strength, or continuity. Skip a suggestion that causes such a loss unless the user explicitly approved that specific change.
   - If the quote is found exactly and that check passes, replace it with `Suggested change` with a tool call of the agentic coding tool that edits a file or applies a patch. Use one edit or patch hunk per violation (do not combine several violations into one edit, which makes diffs harder to review). Check the passage again after replacement, especially after splitting sentences or removing transitions. If the revision causes a loss that the user did not explicitly approve, restore the original and log the violation as skipped.
   - If the quote is not found (the paper may have been edited since review), log it as a skipped violation with the reason. Do not attempt fuzzy matching that could change the wrong text.
   - If the quote appears in multiple locations and the `Location` hint does not uniquely identify one, prefer the location closest to the hint and log the ambiguity in the summary.
   - For a LaTeX document, if the suggestion would break LaTeX (e.g., mismatched braces, undefined macros, broken `\cite{}` keys), log it as skipped with the reason rather than apply it.

4. **Insert TODO stubs (LaTeX only).** For every `\cite{}` listed in the **Grounding to-do** section of the review report, insert a `% GROUNDING: TODO verify <key>` comment on its own line directly below the line on which that `\cite{}` call ends (one edit or patch hunk per citation, matching the indentation of the `\cite{}` line). A TODO stub placed inside the line would comment out the rest of it, and `/ai-slop:ground-citations` never edits a TODO stub on the same line as the citation. These TODO stubs mark the citations that still need a supporting quote. Never invent the quote. The author can fill them by hand, or run `/ai-slop:ground-citations`, which fetches each cited source and replaces the TODO stub with a retrieved verbatim quote. Skip and log any citation if its location cannot be matched.

5. **Cross-cutting metrics.** These metrics are aggregate counts, not individual edits. The specific instances behind them should already appear under "Violations by section" (or "Violations by file" in a review report of `/ai-slop:review-repo`). Do not invent new edits to balance a metric.

6. **Summarize.** Print a summary to the console with the following lists:
   - **Applied:** violations with the `Quote` located and replaced, plus the TODO stubs inserted.
   - **Skipped:** violations with a `Quote` that could not be uniquely located or a suggestion that was unsafe to apply, with reasons.
   - **Author judgment required:** the items copied from the "Items requiring author judgment" section, so that the user knows what still needs manual attention.

7. **Stop.** Do not regenerate the report. Do not commit the changes. The user runs `git diff` to inspect and `git commit` when satisfied.

## Files of the plugin

- `../../shared/rules-general.md`, `../../shared/rules-scientific.md`, `../../shared/rules-latex.md`, `../../shared/rules-economist.md`, `../../shared/rules-ste.md`: the rule sets. Read them only as a fallback when the user asks *why* a violation was reported. This skill applies the suggested changes in the review report as written and does not re-derive them from the rules.
- `../../scripts/find_latex_root.py`: used by the Inputs section to locate the LaTeX root.
- `references/apply-a-terminology-report.md`: the steps for a terminology report of `/ai-slop:check-repo-glossary`.
- `../../shared/glossary-format.md`: the format that each entry of the glossary must keep after a change.
- `../../scripts/find_deprecated_terms.py`, `../../scripts/find_terms_listed_as_deprecated.py`, the definition detectors, the term-check detectors, and `../../scripts/lint_markdown.py`: the checks of a terminology report and of the glossary.

## Constraints

- **Trust the suggested changes in the report.** Do not re-derive them from the rule sets. If a suggestion looks wrong, flag it in the "Skipped" list with the reason rather than silently substituting your own.
- **Edit only what the violations of the review report cover.** Do not "improve" prose that was not flagged. Do not add or remove citations, change figures, or restructure sections. In a terminology report, the items under author judgment that the user decides count as covered. So does each place that quotes a changed string literal.
- **Reformulate, do not delete.** Apply each suggested change as written. If the suggested change of a violation would delete a substantive statement (a claim, example, or qualification, not mere filler) and nothing indicates that the author asked for a cut, treat it as a suggestion that looks wrong. Log it in the "Skipped" list with the reason rather than delete. Genuine filler flagged by the concision rules may be removed.
- **One edit or patch hunk per violation.** Several changes in one hunk make the diff harder to review.
- **Preserve formatting.** Match the surrounding context (line breaks, indentation, comment placement) when replacing.
- **Do not commit.** Leave the changes in the working tree. The user owns the commit.
