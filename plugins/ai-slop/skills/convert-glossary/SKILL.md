---
name: convert-glossary
description: Convert an existing glossary of a document into the GLOSSARY.md format of the plugin and its definitions into the form of ISO 704, run the term check on every term, and check the document against the converted glossary. Use when the user asks to convert, migrate, or reformat a glossary, or to rewrite its definitions. Lists each old entry with its new row, so that the author can check that no content was lost. Supports LaTeX, PDF, Markdown, and plain text, and finds the main document when no filename is supplied. --ste adds the Simplified Technical English rule set. Does not rewrite the document. To create a glossary, use write-glossary. For the glossary of a whole repository, use convert-repo-glossary.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev19"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: convert-glossary

This skill rewrites an existing glossary into the format of
`../../shared/glossary-format.md` and its definitions into the form of ISO
704, runs the term check on every term, and then checks the document against
the converted glossary. The conversion keeps the concepts, the terms, and the
content of the glossary, and the report lists where each sentence went.

## Agentic coding tools and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using
the path supplied by the agentic coding tool. Resolve the files of the plugin relative to that directory,
while keeping the working directory at the user's project. Quote script paths
and do not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:convert-glossary`. In pi, invoke
`/skill:convert-glossary`. In other agentic coding tools with Agent Skills, select the
`ai-slop:convert-glossary` skill. Sibling command names below refer to their
skill entries as well.

## Inputs and outputs

The optional positional argument names a `.tex`, `.pdf`, `.md`, or plain-text
document. When it is omitted, find the main document as step 1 describes. The
default glossary is `GLOSSARY.md` in the working directory. A
`--glossary=<path>` argument selects another path, resolved from that
directory. If the selected glossary does not exist, explain that
`/ai-slop:write-glossary` creates it and stop. `--ste` loads the Simplified
Technical English rule set.

The skill rewrites the glossary and writes `ai-slop-report.md`, and the source
document stays unchanged. For the glossary of a whole repository, use
`/ai-slop:convert-repo-glossary`.

## Workflow

1. **Find and read the main document.** Read
   `../write-glossary/references/find-the-main-document.md` and follow it.

2. **Establish the concepts.** Read the glossary, then
   `../write-glossary/references/establish-the-concepts.md`, and follow it.

3. **Convert the glossary.** Convert it as the section "Existing glossaries" of
   `../../shared/glossary-format.md` describes. Write each definition in the
   form that the format describes, following `G.definition-form`, and apply
   the substitution test to each rewritten definition: put it in place of the
   term in a sentence of the document, and revise it when the meaning changes.
   With `--ste`, write the definitions, the notes, the scope paragraph, and the
   reasons in the table of deprecated terms in STE. Record for each old entry its new entry,
   and each sentence that moved into a note, into the documentation, or out of
   the glossary.

4. **Run the term check.** Read
   `../write-glossary/references/run-the-term-check.md` and follow it for
   every term of the glossary. Then run each term-check detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_unknown_verdicts.py`, `find_verdicts_without_evidence.py`,
   `find_quotes_without_the_term.py`, and `find_coined_label_mismatches.py`.

5. **Check the glossary.** Run
   `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`.
   Each finding of the detector names a deprecated term that matches a term or a
   variant of one. Remove each such term from the table of deprecated terms and
   state the distinction in a note of the term, as `../../shared/glossary-format.md`
   requires. Then run each definition detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_leading_articles.py`, `find_definitions_with_several_sentences.py`,
   `find_circular_definitions.py`, and `find_negative_definitions.py`. Revise
   each listed definition until only the exceptions of its kind remain.

6. **Check the document.** When the glossary lists deprecated terms, run
   `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> <file> ...`
   over the document and the files that it includes, or over a text
   extraction of a PDF. Then read
   `../write-glossary/references/check-the-document.md` and follow it.

7. **Write the report.** Read `../write-glossary/references/write-the-report.md`
   and follow it, with the glossary status `converted`. List the conversion
   of step 3 under `Items requiring author judgment`, so that the author can
   check that no content was lost.

## Files of the plugin

- `../../shared/glossary-format.md` defines the format of the glossary, the
  conversion of an existing glossary, and the term check.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `../write-glossary/references/` holds the steps that this skill shares with
  `/ai-slop:write-glossary` and `/ai-slop:check-glossary`.
- `../../scripts/` holds the scripts of the steps. Inputs, outputs, exit
  codes, and limitations are in their module docstrings.
