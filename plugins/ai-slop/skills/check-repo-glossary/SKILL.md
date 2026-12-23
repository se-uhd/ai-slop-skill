---
name: check-repo-glossary
description: Check a whole repository and its existing GLOSSARY.md against each other without changing either. Use when the user asks for a check that the documentation, code comments, user-facing messages, and LaTeX or Markdown files of a repository use one term for each concept, or for a check of a repository glossary that already exists. Reads every text file of the repository through the text extraction of the plugin. Flags competing names, conflicting meanings, undefined terms, uses of deprecated terms, newly invented labels for existing concepts, deficient definitions, and Source cells that the term check left incomplete. Writes a terminology report grouped by file. --ste adds the Simplified Technical English rule set. To create or update the glossary, use write-repo-glossary. For one document, use check-glossary.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev19"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: check-repo-glossary

This skill checks which terms a repository uses for the concepts of its
glossary, and whether the glossary itself follows the format. It writes only
the terminology report and changes neither the glossary nor the other files of
the repository. It is the repository counterpart of `/ai-slop:check-glossary`.

## Agentic coding tools and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`,
using the path supplied by the agentic coding tool. Resolve the files of the plugin relative to that
directory, while keeping the working directory at the user's project. Quote
script paths and do not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:check-repo-glossary`. In Codex, select the
`ai-slop:check-repo-glossary` skill through `/skills` or a `$` mention. In pi,
invoke `/skill:check-repo-glossary`. References to other `/ai-slop:` commands
below mean the corresponding sibling skill in any agentic coding tool.

## Inputs and outputs

The skill reads the repository rooted at the current working directory. A
positional path to a directory overrides it.

- **Glossary.** The default is `GLOSSARY.md` at the repository root, or the
  glossary that is named in the project instructions. `--glossary=<path>` selects
  another path, resolved from the repository root. If the glossary does not
  exist, explain that `/ai-slop:write-repo-glossary` creates it and stop.
- **Extraction options.** `--exclude=<glob>`, `--no-strings`, and
  `--commits=<spec>` work as in `/ai-slop:write-repo-glossary`.
- **STE.** `--ste` loads the Simplified Technical English rule set.

The skill writes only `ai-slop-report.md` in the working directory.

## Workflow

1. **Extract the text of the repository.** Read
   `../write-repo-glossary/references/extract-the-repository-text.md` and
   follow it.

2. **Establish the concepts.** Read the glossary, then
   `../write-repo-glossary/references/establish-the-concepts.md`, and follow it.

3. **Check the glossary.** Run
   `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`.
   Each finding of the detector names a deprecated term that matches a term or a
   variant of one.
   Then run each definition detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_leading_articles.py`, `find_definitions_with_several_sentences.py`,
   `find_circular_definitions.py`, and `find_negative_definitions.py`. Report
   the defects that both find under `G.distinct-synonyms` and
   `G.definition-form`, as `../write-repo-glossary/references/check-the-repository.md`
   describes, and keep the glossary as it is.

4. **Check the Source cells.** Run each term-check detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_unknown_verdicts.py`, `find_verdicts_without_evidence.py`,
   `find_quotes_without_the_term.py`, and `find_coined_label_mismatches.py`.
   Do not search for sources, and list the findings of these detectors under author
   judgment, since `/ai-slop:write-repo-glossary` runs the term check.

5. **Check the repository.** Pipe the extracted text into
   `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> --root=<root> --counts`,
   adding an `--exclude=<glob>` for each record or data path that the glossary
   exempts, in its scope paragraph or, in an older format, wherever it lists
   the exempt files. Run it again without `--counts` to list the uses. Then
   read `../write-repo-glossary/references/check-the-repository.md` and follow
   it. Put each proposed addition to the glossary in the report, written in
   full in the format of the glossary.

6. **Write the report.** Read
   `../write-repo-glossary/references/write-the-report.md` and follow it, with
   the glossary status `checked`.

## Files of the plugin

- `../../shared/glossary-format.md` defines the format of the glossary and
  the term check.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `../write-repo-glossary/references/` holds the steps that this skill shares
  with `/ai-slop:write-repo-glossary` and `/ai-slop:convert-repo-glossary`.
- `../../scripts/` holds the scripts of the steps. Inputs, outputs, exit
  codes, and limitations are in their module docstrings.
