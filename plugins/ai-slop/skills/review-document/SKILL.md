---
name: review-document
description: Review a document (LaTeX, PDF, or plain prose) for AI slop and rule violations. Use when the user asks to check, audit, or review a draft (a `.tex`, `.pdf`, or text file) or other prose for AI tropes and, for research papers, for statistical reporting, citations, BibTeX correctness, and hallucinated references. The general rules apply by default. `--scientific` adds the scientific rule set, LaTeX source loads all three, and `--ste` adds the Simplified Technical English (STE) rule set to any input. `--economist` adds core Economist style advice. Writes a structured Markdown report with concrete suggested changes that `/ai-slop:apply-review-report` can apply.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev17"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: review-document

This skill checks a document (LaTeX, PDF, or plain prose) for AI slop and rule violations and produces a structured report. The files of the plugin that it reads are at `../../shared/`.

**Audience and tone.** The default user is an author reviewing their own draft. Frame each violation as a suggestion for clearer prose, not as a fault of the author. If a co-author or reviewer invokes this skill, treat the output as a starting point for revision, not as a rejection rubric.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Resolve `../../shared/` and the other paths of the plugin relative to that directory, while keeping the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:review-document`. In Codex, select the `ai-slop:review-document` skill through `/skills` or a `$` mention. In pi, invoke `/skill:review-document`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Asks to check a draft for AI slop, prose tics, or rule violations.
2. Hands you a path to a `.tex`, `.pdf`, or text file, or runs `/ai-slop:review-document` from the project directory.
3. Is preparing a draft for submission and wants a final pass.

Do not invoke for unrelated SE work that happens to mention writing. If the user wants to apply the suggested changes of an existing review report, switch to `/ai-slop:apply-review-report`.

## Inputs

The skill auto-detects the paper in the current working directory. No path argument is required.

**Auto-detection.** Run `python3 "<skill-dir>/../../scripts/find_latex_root.py"`. Exit 0 means that the printed path is the LaTeX root. Use it. Exit 2 means that the script printed several possible roots, none of them named `main.tex` or `paper.tex`. List them to the user and ask which to review. Exit 1 means that the tree does not contain a `.tex` root. Fall back to listing `.pdf` files in the working directory. If exactly one is present, use it. If multiple, ask the user. If none, stop and tell the user (e.g., "No `.tex` or `.pdf` found in the current directory.").

**Reading the paper.**

- LaTeX source (`.tex`): read the root and follow `\input{}` / `\include{}` for files inside the project tree. A flattened `.tex` works the same way.
- PDF (`.pdf`): extract text using whatever tool is available in the environment (e.g., `pdftotext`, `mutool draw -F txt`, or a Python library). If no extractor is available, tell the user which one to install rather than failing silently.

When both LaTeX source and PDF are available for the same paper, prefer the LaTeX source. It exposes LaTeX-specific artifacts (e.g., commented-out disclosures, `\todo{}` notes, missing grounding comments, spelled-out author names that should use `\citeauthor{}`) that get lost in the PDF.

**Optional path override.** If the user passes a path to a `.tex` or `.pdf` as an argument, use that instead of searching. A path to a plain-text file (`.md`, `.txt`, or similar) is also accepted and reviewed with the general rule set (add `--scientific`, described in step 2, to include the research article rules), so the skill works on prose that is not a LaTeX or PDF paper.

**Project glossary.** Read the applicable project `GLOSSARY.md`, or the glossary named in project instructions, before checking terminology. Preserve its concept boundaries, accepted variants, and scope exceptions when applying `G.one-term` and `G.distinct-synonyms`. When the glossary has a table of deprecated terms, run `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`. Each line of its output names a term that is also a deprecated term of the glossary, so report that term under author judgment as a defect of the glossary. Then run `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> <file> ...` over the input files and judge each listed use against the scope in its entry. Propose `/ai-slop:write-glossary` when the project does not have a glossary, and `/ai-slop:check-glossary` for a full audit of the definitions and of competing names.

**STE mode.** `--ste` adds the Simplified Technical English rule set (`rules-ste.md`) on top of the rule sets that the scope selects (see step 2). It works with every input type.

**Economist mode.** `--economist` adds `rules-economist.md` to any input. It applies core advice from Lane Greene's *Writing with Style: The Economist Guide*: reader knowledge, plain and precise words, sentence flow, argument, tone, and numerical context. Keep project and research conventions, and apply the stricter STE limits if both flags are passed (`E.precedence`).

## Workflow

1. **Resolve inputs.** Auto-detect the paper as described in Inputs (or use the path that the user supplied). Open the paper file (or extract text from PDF) and identify its sections (e.g., Abstract, Method, and Threats to Validity). For LaTeX, follow `\section{}` and `\subsection{}` markers.

2. **Determine which rule sets to load.** The rule sets are under `../../shared/`:
   - `rules-general.md`: always loaded (language, restricted vocabulary, terminology, active voice, punctuation, structure, rhetorical patterns, tone, prose self-check).
   - `rules-scientific.md`: research article conventions (research-coded phrases, the "significant" caveat, verb tense by section, citations, numbers and statistics, figures and tables, threats to validity).
   - `rules-latex.md`: LaTeX-source mechanics (LaTeX quotes, run-in caption punctuation, cross-reference and `\citeauthor` macros, `% GROUNDING` comments, BibTeX).
   - `rules-ste.md`: the optional Simplified Technical English rule set (sentence length and variation, active voice, one topic per paragraph, one meaning per word, verbs instead of nominalizations, articles, and one stylistic device per unit).
   - `rules-economist.md`: the optional Economist rule set (reader knowledge, precise wording, actors and actions, sentence flow, structure and pace, concision, tone, imagery, and numbers).

   Decide as follows:
   - **Is it LaTeX?** Run `python3 "<skill-dir>/../../scripts/detect_scope.py" <resolved-paper-path>`. Output `latex` means LaTeX source. Load the general, scientific, and LaTeX rule sets (a LaTeX paper is a research article, so the scientific rule set loads automatically). Output `general` means anything else, that is, Markdown, plain text, or PDF.
   - **Research article?** For `general` input, also load `rules-scientific.md` when the user passed `--scientific`, to treat a non-LaTeX manuscript (a Markdown or PDF paper) as a research article. Without the flag, load `rules-general.md` only.
   - **STE mode?** When the user passed `--ste`, also load `rules-ste.md`, whatever the two decisions above chose. Where it and the general rule set set different limits for the same construction, such as the exceptions for passive voice, apply the STE limit (`T.precedence`).
   - **Economist mode?** When the user passed `--economist`, also load `rules-economist.md`, whatever the preceding decisions chose. Keep explicit conventions from the other rule sets and apply the stricter STE limits when both optional rule sets are selected (`E.precedence`).

   Read each selected rule set file. Each rule set contributes its own rules and its own self-check section. Apply them together. The `Rule` field of a violation must carry the rule name as written in the rule set, followed by its rule ID in parentheses, as in `Default to a period instead of a semicolon (G.semicolons)`.

3. **Per-section pass.** For each paper section, read the prose in context before applying the rules. Apply **Use the rules as diagnostics, and judge each passage before changing it** (`G.context-first`): identify the purpose of the sentence and the concrete problem that an edit would solve, and report a match only when it causes a demonstrated problem in this passage. A word match or a metric is not proof of poor writing or LLM authorship. Check continuity across neighboring paragraphs under `G.connected-prose`, and ensure that suggested replacements preserve the development of the argument as well as individual claims. For each confirmed violation, record:
   - The rule name with its rule ID, as in `Default to a period instead of a semicolon (G.semicolons)`.
   - The location (`file:line` for LaTeX; `Section: <name>` for PDF).
   - A short verbatim quote of the offending text, with enough surrounding context to make the quote unique within the paper.
   - A concrete suggested replacement that solves the stated problem while preserving purpose, logical relations, scope, emphasis, and voice.
   - A **Reason** with an explanation of the problem in context and of the benefit of the replacement. A rule name or a preference for shorter or more explicit wording is not sufficient. Identify a correction required only by an explicit convention as a convention correction.

   For a violation of a **Reference** rule (an unanchored pronoun, a summarizing noun, or a first-mention definite) and for an empty head noun (`G.be-concrete`), record a suggested change only when the intended referent is identifiable with confidence from the text. Otherwise list it under **Items requiring author judgment** with the possible readings, so that `/ai-slop:apply-review-report` does not insert a guessed noun.

   In STE mode or Economist mode, read `references/optional-rule-sets.md` before the pass and apply its instructions for the selected rule sets.

   When the scientific rule set is loaded, do not fetch cited sources. If a claim attributed to a citation looks unsupported by what you know of the cited work (`S.ground-claims`), list it under **Items requiring author judgment** with the reason, not as a violation with a suggested change that rewrites the claim, because `/ai-slop:apply-review-report` would apply that edit although nobody has read the source. For LaTeX, step 5 also lists the citation as a grounding to-do, and `/ai-slop:ground-citations` checks the claim against the retrieved source.

4. **Cross-cutting metrics.** Compute and record the metrics for the rule sets in scope (when only the general rule set is loaded, skip the scientific metrics: verb-tense compliance and the "significant" audit). Read `references/metrics.md` before you start. It gives the command and the output format of each detector, the criterion that makes one of its findings a violation, and the target of each metric. Run the deterministic detectors first, instead of counting by eye, because the per-section reading pass undercounts glyphs, reference warnings, and sentence lengths:
   - Glyphs and dashes, from `find_em_dash_glyphs.py`, `find_non_ascii_glyphs.py`, and `find_em_dashes.py` over the paper file(s).
   - Reference and *no* + noun warnings, from `find_sentence_initial_pronouns.py`, `find_quantifiers_used_as_pronouns.py`, `find_summarizing_nouns.py`, `find_stand_ins.py`, and `find_no_plus_noun_phrases.py` over the paper file(s).
   - Repeated sentences, from `find_repeated_sentences.py` over the paper file(s), or over the text of a PDF saved as a `.txt` file.
   - Cross-reference warnings (LaTeX only), from `find_unreferenced_figures_and_tables.py`, `find_lowercase_cross_references.py`, and `find_hard_coded_cross_references.py` over the LaTeX root.
   - Sentence warnings (STE mode only), from `find_long_sentences.py`, `find_consecutive_sentences_of_similar_length.py`, `find_passive_verbs.py`, and `find_nominalizations.py` over the paper file(s), or over the text of a PDF saved as a `.txt` file.

   These counts are secondary signals, not the violations. A page can sit within every target in `references/metrics.md` and still contain an individual mark that is the wrong choice. When a specific em-dash, colon, or semicolon should be a different mark, record it as a violation of its section under step 3 (with the corrected punctuation as the suggested change), regardless of the per-page count. The most common case is a semicolon joining two independent clauses that a period would separate, especially when the second clause opens with we, it, this, they, or these. Promote an em-dash standing in for a period, and a colon used as a generic mid-sentence pause, the same way.

5. **Citations and BibTeX (LaTeX only).** Read `references/citations.md` before this step. It contains the command, the output format, the known limitations, and the way to report the result of each check below. Check for:
   - Citations of three or more works with `find_citations_of_three_or_more_works.py`, and `\cite{}` calls without a nearby grounding comment with `find_ungrounded_citations.py`, over the LaTeX root. List every `\cite{}` without a grounding comment under **Grounding to-do** in every review.
   - Spelled-out author names that should use `\citeauthor{}`. The script does not check this. Look for them by reading.
   - `.bib` entries with missing required fields, with `check_bib_fields.py` over the bib files that the LaTeX root names. Report each printed entry as a violation.
   - Hallucinated or mismatched references, with `verify_references.py` over the same `.bib` files. Report each entry that it prints under **Reference verification**, and apply the sanity check in `references/citations.md` before you call a reference likely fabricated.

6. **Write the report.** Save the assessment as `ai-slop-report.md` in the user's current working directory. The report is a generated artifact and must never be committed. If the working directory is inside a git repository, resolve its root with `git rev-parse --show-toplevel` and, when the top-level `.gitignore` does not already list `ai-slop-report.md`, append that line (creating the file if absent).

   Then run `python3 "<skill-dir>/../../scripts/fix_markdown.py" ai-slop-report.md`, which fixes what it can and then lints the report. If it exits non-zero, read the findings on its stdout (one per line, tab-separated `<file>:<line>\t<rule>\t<message>`), revise the report in place to address each, and re-run the linter. Repeat at most three iterations. After the third pass, proceed regardless of what the linter reports. The lint loop is internal quality control. Do not mention lint output, rule names, exit codes, or iteration counts in the user-facing summary.

   Then read the file back and quote its contents verbatim in your reply, rather than writing the report text a second time, so that the printed version is identical to the file. Use the template in `references/report-template.md`, since `/ai-slop:apply-review-report` parses its schema. Name the selected optional rule sets in the Summary. Write the report prose and suggested changes under those rule sets too (`T.scope`, `E.scope`), keeping quotations unchanged.

7. **Stop after the report.** Do not modify the paper. If the user wants the suggested changes applied, route the user to `/ai-slop:apply-review-report`.

## Files of the plugin

- `../../shared/rules-general.md`, `../../shared/rules-scientific.md`, and `../../shared/rules-latex.md` are the three rule sets that the scope selects from (general prose; research article conventions; LaTeX mechanics). `--economist` adds `../../shared/rules-economist.md`, and `--ste` adds `../../shared/rules-ste.md`. Load the subset that step 2 calls for.
- `../../scripts/` holds the scripts of the steps. Inputs, outputs, exit codes, and known limitations are in their module docstrings. `../../scripts/build_dblp_database.py` builds the local DBLP database that reference verification reads, and the review only names it. `../../scripts/export_dblp_records.py` writes the BibTeX entry of a DBLP record for a suggested fix.
- `references/optional-rule-sets.md`, `references/metrics.md`, `references/citations.md`, and `references/report-template.md` hold the details of steps 3, 4, 5, and 6. Read each one at the step where its name appears.

## Constraints

- **Quote verbatim.** The `Quote` field must match the paper text exactly, with enough surrounding context to be unique. `/ai-slop:apply-review-report` relies on exact-match lookup.
- **Suggest concrete revisions.** Avoid vague guidance ("rewrite to be clearer"). Where a rule has a specific replacement (e.g., a banned phrase, a restricted word, or a tense correction), provide it. Put a case that the author must decide in "Items requiring author judgment" rather than in "Violations by section".
- **Preserve the argument, not just the facts.** A `Suggested change` must preserve the purpose of the sentence, its conceptual distinctions, logical relations, emphasis, scope, and evidential strength as well as its factual content. A purpose statement, contrast, or useful summary is not filler merely because it is abstract. Prefer a local fix. Leave clear, effective prose alone unless the alternative has a benefit that the reason of the violation states (`G.context-first`). Propose deletion only for genuine empty filler or when the author has asked for cuts, and do not remove substantive content just to satisfy a criterion of style.
- **Do not editorialize.** Do not flag stylistic choices that the rules do not address (e.g., theoretical contribution, novelty argument), even if you notice them.
- **Do not modify the paper.** Write only `ai-slop-report.md` in the working directory, plus the report name in the top-level `.gitignore` when that line is missing (step 6).
