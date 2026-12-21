---
name: review-diff
description: Review only the modified parts of a git-versioned document for AI slop and rule violations. Use when the user has uncommitted edits or a feature branch and wants to audit only what they changed, not the whole draft. Triggers on prompts such as "check my edits", "review what I just changed", "audit this branch's prose", or `/ai-slop:review-diff`. Uses the same rule sets as `/ai-slop:review-document` (general by default; `--scientific` and LaTeX rule sets as detected; `--ste` for the Simplified Technical English rule set; `--economist` for core Economist style advice), scoped to the diff. Writes a structured Markdown report that `/ai-slop:apply-review-report` can apply.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev16"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: review-diff

This skill reviews only the lines that changed in a git-versioned document. It runs `git diff <base>` (default base: `HEAD`), restricts the rule checks to lines added or modified in `.tex`, `.md`, and `.txt` files, applies the LaTeX rule sets to the `.tex` changes and the general rule set to the rest, and writes the same `ai-slop-report.md` schema as `/ai-slop:review-document` so `/ai-slop:apply-review-report` can apply the suggestions unchanged.

**Audience and tone.** The default user is an author who is iterating on a draft and wants a quick pass over their latest edits before committing or sharing. Frame each violation as a suggestion, not as a fault of the author.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Resolve `../../shared/` and the other paths of the plugin relative to that directory, while keeping the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:review-diff`. In Codex, select the `ai-slop:review-diff` skill through `/skills` or a `$` mention. In pi, invoke `/skill:review-diff`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Has a paper repo with uncommitted edits (or a feature branch) and asks to check just the changes, for example, "review my edits before I commit", "audit what I just changed", "check this branch's prose".
2. Runs `/ai-slop:review-diff` with or without a base ref.

Do not invoke for a full-paper pass (use `/ai-slop:review-document`) or when the working directory is not a git repository (tell the user and suggest `/ai-slop:review-document` instead).

## Inputs

The skill auto-detects the paper and the diff in the current working directory.

**Base ref.** Defaults to `HEAD` (so the review covers staged + unstaged changes in the working tree, and new untracked files). The user may pass any git ref as a positional argument:

- No argument -> `git diff HEAD` (uncommitted changes vs the last commit).
- A branch or commit-ish (e.g., `main`, `abc1234`) -> `git diff <ref>` (working tree vs that ref).

If the working directory is not inside a git repository (`git rev-parse --is-inside-work-tree` returns non-zero), stop and tell the user, e.g., "Not a git repository; use `/ai-slop:review-document` for a full-paper review."

**Paper detection.** Run `python3 "<skill-dir>/../../scripts/find_latex_root.py"` to learn whether a LaTeX root exists, which steps 8 and 9 need for following `\input` / `\include`. Exit 0 means that the printed path is the root. Exit 2 means that the script printed several possible roots, so ask the user. Exit 1 means that the tree does not contain a `.tex` root, which this skill accepts. Which rule sets apply is decided per changed file in step 6, so a code repository with one paper under a subdirectory still gets its Markdown changes reviewed. Do not review a PDF with this skill, because Git cannot give a diff of it.

**STE mode.** `--ste` adds the Simplified Technical English rule set to every changed file, as in `/ai-slop:review-document`.

**Economist mode.** `--economist` adds `rules-economist.md` to every changed file, as in `/ai-slop:review-document`. Keep project and research conventions and the stricter STE limits when both flags are selected (`E.precedence`).

## Workflow

1. **Verify git context.** Run `git rev-parse --is-inside-work-tree`. If not in a git repo, stop with the message above. Otherwise capture the repo root for later path resolution.

2. **Resolve inputs.** Auto-detect the LaTeX root, if any (see Paper detection). Parse the base ref (default `HEAD`) from the user's message.

3. **Compute the diff.** Run `git diff --unified=0 <base> -- '*.tex' '*.md' '*.txt'` to list changed lines. Parse the unified-diff hunk headers (`@@ -<old_start>,<old_count> +<new_start>,<new_count> @@`) to extract per-file line ranges of added or modified lines in the new tree (the working-tree side). Track these as the **changed-line set** per file. `git diff` does not list untracked files, so also run `git ls-files --others --exclude-standard -- '*.tex' '*.md' '*.txt'` and add every line of each listed file to the changed-line set. If no matching files changed, write an empty report (Summary: "No changes since `<base>`."), print it, and stop.

4. **Expand to paragraph context.** For each changed-line range, expand outward in the new file to the nearest preceding and following blank line so that the changed prose is reviewed in its full paragraph. Record both:
   - the **changed lines** (used to limit the violations to the change), and
   - the **surrounding paragraph** (used as context so multi-line patterns or sentence-length checks have enough text to operate on).

5. **Identify sections.** For each changed paragraph, walk backward in the new file to the nearest preceding `\section{}` or `\subsection{}` (for Markdown, the nearest preceding `#` / `##` heading) to map the paragraph to its section. The section mapping selects the section-aware rules (e.g., verb tense, threats-to-validity specificity), which apply only when the scientific rule set is in scope.

6. **Determine which rule sets to load.** Same rule sets as `/ai-slop:review-document` under `../../shared/`. Decide per changed file. Run `python3 "<skill-dir>/../../scripts/detect_scope.py" <file>` on each. For a `latex` file (any `.tex`), load the general, scientific, and LaTeX rule sets. For a `general` file, load `rules-general.md`, plus `rules-scientific.md` when `--scientific` was passed (a non-LaTeX research manuscript). With `--ste`, also load `rules-ste.md` for every changed file, and apply its limit wherever it and the general rule set disagree (`T.precedence`). With `--economist`, also load `rules-economist.md` for every changed file, retaining the conventions and STE limits of the other selected rule sets (`E.precedence`). Read each selected rule set file. Each rule set adds its own rules and self-check section. Read the applicable project `GLOSSARY.md`, or a glossary named in project instructions, before checking terminology, preserving its concept boundaries, accepted variants, and scope exceptions. Treat the deprecated terms that the glossary itself lists as reference material, not as violations in that file. When the glossary has a table of deprecated terms, run `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`. Each line of its output names a term that is also a deprecated term of the glossary, so report that term under author judgment as a defect of the glossary. Then run `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> <file> ...` over the changed files and keep the warnings on changed lines, judging each against the scope in its entry. The `Rule` field of a violation must carry the rule name as written in the rule set, followed by its rule ID in parentheses, as in `Default to a period instead of a semicolon (G.semicolons)`.

7. **Per-paragraph pass.** For each changed paragraph, check the prose against the rules. Apply `G.context-first` before reporting a warning as a violation: read the surrounding context, identify the function of the sentence, and require a concrete benefit from the proposed edit. Word matches and counts are not violations by themselves. Preserve purpose, distinctions, logical relations, scope, emphasis, and voice. Read adjacent paragraphs as context for `G.connected-prose`, and check that a revision preserves the development of the argument. A violation is in scope only if at least one line of the offending quote falls inside the changed-line set. A pre-existing violation on an unchanged line is out of scope, even when adjacent to a change. For each in-scope violation, record:
   - The rule name with its rule ID, as in `Default to a period instead of a semicolon (G.semicolons)`.
   - The location (`file:line` in the new file).
   - A short verbatim quote of the offending text, with enough surrounding context to be unique within the paper.
   - A concrete suggested replacement.
   - A **Reason** explaining the problem in context and the benefit of the replacement, or naming the explicit convention being corrected.

   In STE mode, list a changed sentence that an STE rewrite would weaken under **Items requiring author judgment** instead of reporting it, as described in `../review-document/references/optional-rule-sets.md`.

   With `--economist`, apply the Economist pass in `../review-document/references/optional-rule-sets.md`. Use surrounding paragraphs as context, but report a violation of an `E.` rule only when its quote overlaps a changed line. Put unresolved factual questions under author judgment. Name the selected optional rule sets in the report Summary and apply them to report prose too. Economist mode alone does not add STE metrics.

8. **Cross-cutting metrics, scoped to the diff.** Run each detector below as `python3 "<skill-dir>/../../scripts/<detector>.py" <file> [<file> ...]`. Compute on changed lines only:
   - Glyphs and dashes in changed lines. Run the glyph and dash detectors that `../review-document/references/metrics.md` lists (`find_em_dash_glyphs.py`, `find_non_ascii_glyphs.py`, and `find_em_dashes.py`) over the changed files, and keep the findings inside the changed-line set.
   - Reference warnings on changed lines, from the reference detectors that `../review-document/references/metrics.md` lists (`find_sentence_initial_pronouns.py`, `find_quantifiers_used_as_pronouns.py`, `find_summarizing_nouns.py`, `find_stand_ins.py`, and `find_no_plus_noun_phrases.py`) over the changed files, filtered the same way and tested per the **Reference** rules and `G.no-plus-noun`.
   - Repeated sentences on changed lines, from `python3 "<skill-dir>/../../scripts/find_repeated_sentences.py"` over the changed files. Keep a finding when its sentence (the later occurrence) is on a changed line, and test it per **Refer back instead of repeating** (`G.refer-back`) as `../review-document/references/metrics.md` describes. A changed sentence that an unchanged one repeats later is out of scope.
   - Cross-reference warnings on changed lines, when a `.tex` file changed. Run `find_unreferenced_figures_and_tables.py`, `find_lowercase_cross_references.py`, and `find_hard_coded_cross_references.py` over the LaTeX root from paper detection (or over the changed `.tex` files when no root exists), since labels and references resolve across the whole paper. Keep a finding when its line is in the changed-line set, so a new figure that nothing references is listed, and test the findings as described in `../review-document/references/metrics.md`. A diff that deletes the last reference to an unchanged figure does not produce a finding on a changed line and is not reported.
   - Restricted-word occurrences in changed lines.
   - Verb-tense compliance for changed paragraphs (against the section table in the scientific rule set, and only when that rule set is in scope).
   - American-vs-British spelling in changed lines.
   - "Significant" audit on changed lines.
   - STE sentence warnings on changed lines (STE mode only), from `find_long_sentences.py`, `find_consecutive_sentences_of_similar_length.py`, `find_passive_verbs.py`, and `find_nominalizations.py` over the changed files. A `long-sentence` or `consecutive-sentences-of-similar-length` finding contains the line on which its first sentence starts, and a `passive-verb` or `nominalization` finding contains the line of the matched words. Read the whole sentence and keep the finding when any of its lines is in the changed-line set. Keep a `consecutive-sentences-of-similar-length` finding when its sentences include a changed line. Test the findings as described in `../review-document/references/metrics.md`.

   Skip metrics that need full-paper context (e.g., em-dash *density* per page, sentence-length variance over runs of three sentences spanning unchanged prose, restricted-word density per paragraph when the diff changed only a fraction of the paragraph). Note the scoping in the report Summary.

   Density needs full-paper context, but a single mark that is the wrong choice does not. On a changed line, treat a semicolon joining two independent clauses that a period would separate (especially when the second opens with we, it, this, they, or these), an em-dash standing in for a period, or a colon used as a generic mid-sentence pause as a violation of its section, with the corrected punctuation as the suggested change.

9. **Citations and BibTeX, scoped to the diff.** On changed lines, look for newly added or modified `\cite{}` calls. Apply the same checks as `/ai-slop:review-document` step 5 (citation clusters with three or more entries lacking per-work explanation; missing grounding comments, with `% GROUNDING <key>:` counted as grounded like `% GROUNDING:`; and spelled-out author names that should use `\citeauthor{}`). For BibTeX field checks scoped to newly cited keys, identify the `.bib` files via `\bibliography{...}` / `\addbibresource{...}` directives, run `python3 "<skill-dir>/../../scripts/check_bib_fields.py" <bibfiles>`, and report only entries cited in newly added `\cite{}` calls. Do not flag pre-existing citations that the diff did not touch. Standard BibTeX semantics apply (no `crossref` inheritance), so sanity-check flagged entries. Always list changed `\cite{}` calls that lack a grounding comment under **Grounding to-do** (the same always-on list as `/ai-slop:review-document`, restricted to changed citations). For newly cited keys, also run `python3 "<skill-dir>/../../scripts/verify_references.py" <bibfiles> [--mailto you@example.org]` and report flagged entries cited in newly added `\cite{}` calls under **Reference verification** (advisory and dependent on network access, exactly as `../review-document/references/citations.md` describes, including the note when DBLP was not checked because the local database is missing).

10. **Write the report.** Save `ai-slop-report.md` in the working directory. As in `/ai-slop:review-document`, the report must never be committed. Resolve the repository root with `git rev-parse --show-toplevel` and, when the top-level `.gitignore` does not already list `ai-slop-report.md`, append that line (creating the file if absent).

    Then run `python3 "<skill-dir>/../../scripts/fix_markdown.py" ai-slop-report.md`, which fixes what it can and then lints the report. If it exits non-zero, read the findings on its stdout (one per line, tab-separated `<file>:<line>\t<rule>\t<message>`), revise the report in place to address each, and re-run the linter. Repeat at most three iterations. After the third pass, proceed regardless of what the linter reports. The lint loop is internal quality control. Do not mention lint output, rule names, exit codes, or iteration counts in the user-facing summary.

    Then read the file back and quote its contents verbatim in your reply, rather than writing the report text a second time, so that the printed version is identical to the file. Use the report template in `../review-document/references/report-template.md` with one extra header line:

    ```text
    **Diff scope:** base=<base ref>, files=<list of changed files in the diff pathspec>
    ```

    Place this line under `**Reviewed:**`. The Summary should explicitly note that the review only covered changed lines, so a reader of the report does not assume that the rest of the paper was checked.

11. **Stop after the report.** Do not modify the paper. If the user wants the suggested changes applied, route the user to `/ai-slop:apply-review-report`. The schema is identical, so `/ai-slop:apply-review-report` works without changes.

## Report template

Identical to `/ai-slop:review-document` (same `Rule` / `Location` / `Quote` / `Suggested change` schema so `/ai-slop:apply-review-report` can act on it), with the extra `**Diff scope:**` header line described in step 10. See `../review-document/references/report-template.md` for the full template.

## Files of the plugin

- `../../shared/rules-general.md`, `../../shared/rules-scientific.md`, and `../../shared/rules-latex.md` are the three base rule sets. `../../shared/rules-economist.md` and `../../shared/rules-ste.md` are the optional rule sets selected by `--economist` and `--ste`. Load the subset that each changed file calls for (step 6).
- `../../scripts/` holds the scripts of the steps above: `find_latex_root.py` and `detect_scope.py` for root and scope detection, the detectors that `../review-document/references/metrics.md` and `../review-document/references/citations.md` list, `check_bib_fields.py` and `verify_references.py` for the BibTeX fields and reference verification, and `fix_markdown.py` for the report. Their module docstrings document inputs, outputs, exit codes, and known limitations. `../../scripts/build_dblp_database.py` builds the local DBLP database that reference verification reads, and the review only names it. `../../scripts/export_dblp_records.py` writes the BibTeX entry of a DBLP record for a suggested fix.

## Constraints

- **Diff scope is strict.** Only report a violation when at least one line of its quote is in the changed-line set. Do not report pre-existing violations on unchanged lines, even when they are inside a changed paragraph.
- **Same report schema.** The report must match the schema produced by `/ai-slop:review-document` so `/ai-slop:apply-review-report` works without changes. The only difference is the extra "Diff scope" header line and the scoping note in the Summary.
- **Do not modify the paper.** Write only `ai-slop-report.md` in the working directory, plus the report name in the top-level `.gitignore` when that line is missing (step 10).
- **Do not change git state.** The skill reads the diff and the working-tree files. Never run `git add`, `git stash`, `git commit`, or any other state-changing git command.
