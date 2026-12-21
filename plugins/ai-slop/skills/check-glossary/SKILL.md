---
name: check-glossary
description: Check a document and its existing GLOSSARY.md against each other without changing either. Use when the user asks for a synonym audit, a check that a paper or document uses one term for each concept, or a check of a glossary that already exists. Flags competing names, conflicting meanings, undefined terms, uses of deprecated terms, newly invented labels for existing concepts, deficient definitions, and Source cells that the term check left incomplete. Supports LaTeX, PDF, Markdown, and plain text, and finds the main document when no filename is supplied. Writes a terminology report. --ste adds the Simplified Technical English rule set. To create or update the glossary, use write-glossary. For the text of a whole repository, use check-repo-glossary.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev17"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: check-glossary

This skill checks which terms a document uses for the concepts of its
glossary, and whether the glossary itself follows the format. It writes only
the terminology report and changes neither the glossary nor the document.
Preserve distinctions that matter to the argument of the author, and preserve
their explanation in connected prose.

## Agentic coding tools and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using
the path supplied by the agentic coding tool. Resolve the files of the plugin relative to that directory,
while keeping the working directory at the user's project. Quote script paths
and do not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:check-glossary`. In pi, invoke
`/skill:check-glossary`. In other agentic coding tools with Agent Skills, select the
`ai-slop:check-glossary` skill. Sibling command names below refer to their
skill entries as well.

## Inputs and outputs

The optional positional argument names a `.tex`, `.pdf`, `.md`, or plain-text
document. When it is omitted, find the main document as step 1 describes. The
default glossary is `GLOSSARY.md` in the working directory. A
`--glossary=<path>` argument selects another path, resolved from that
directory. If the selected glossary does not exist, explain that
`/ai-slop:write-glossary` creates it and stop. `--ste` loads the Simplified
Technical English rule set.

The skill writes only `ai-slop-report.md`. For the documentation, code
comments, and messages of a whole repository, use
`/ai-slop:check-repo-glossary`.

## Workflow

1. **Find and read the main document.** Read
   `../write-glossary/references/find-the-main-document.md` and follow it.

2. **Establish the concepts.** Read the glossary, then
   `../write-glossary/references/establish-the-concepts.md`, and follow it.

3. **Check the glossary.** Run
   `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`.
   Each finding of the detector names a deprecated term that matches a term or a
   variant of one.
   Then run each definition detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_leading_articles.py`, `find_definitions_with_several_sentences.py`,
   `find_circular_definitions.py`, and `find_negative_definitions.py`. Report
   the defects that both find under `G.distinct-synonyms` and
   `G.definition-form`, as `../write-glossary/references/check-the-document.md`
   describes, and keep the glossary as it is.

4. **Check the Source cells.** Run each term-check detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_unknown_verdicts.py`, `find_verdicts_without_evidence.py`,
   `find_quotes_without_the_term.py`, and `find_coined_label_mismatches.py`.
   Do not search for sources, and list the findings of these detectors under author
   judgment, since `/ai-slop:write-glossary` runs the term check.

5. **Check the document.** When the glossary lists deprecated terms, run
   `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> <file> ...`
   over the document and the files that it includes, or over a text
   extraction of a PDF. Then read
   `../write-glossary/references/check-the-document.md` and follow it. Put
   each proposed addition to the glossary in the report, written in full in
   the format of the glossary.

6. **Write the report.** Read `../write-glossary/references/write-the-report.md`
   and follow it, with the glossary status `checked`.

## Files of the plugin

- `../../shared/glossary-format.md` defines the format of the glossary and
  the term check.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `../write-glossary/references/` holds the steps that this skill shares with
  `/ai-slop:write-glossary` and `/ai-slop:convert-glossary`.
- `../../scripts/` holds the scripts of the steps. Inputs, outputs, exit
  codes, and limitations are in their module docstrings.
