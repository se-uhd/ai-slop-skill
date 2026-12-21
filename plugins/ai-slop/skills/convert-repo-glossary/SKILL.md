---
name: convert-repo-glossary
description: Convert an existing glossary of a repository into the GLOSSARY.md format of the plugin and its definitions into the form of ISO 704, run the term check on every term, and check the repository against the converted glossary. Use when the user asks to convert, migrate, or reformat the glossary of a code base, a project, or a paper repository, or to rewrite its definitions. Lists each old entry with its new row, so that the authors can check that no content was lost. Reads every text file of the repository through the text extraction of the plugin. --ste adds the Simplified Technical English rule set. Does not change the other files of the repository. To create a glossary, use write-repo-glossary. For the glossary of one document, use convert-glossary.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev17"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: convert-repo-glossary

This skill rewrites an existing glossary of a repository into the format of
`../../shared/glossary-format.md` and its definitions into the form of ISO
704, runs the term check on every term, and then checks the repository against
the converted glossary. The conversion keeps the concepts, the terms, and the
content of the glossary, and the report lists where each sentence went. It is
the repository counterpart of `/ai-slop:convert-glossary`.

## Agentic coding tools and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`,
using the path supplied by the agentic coding tool. Resolve the files of the plugin relative to that
directory, while keeping the working directory at the user's project. Quote
script paths and do not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:convert-repo-glossary`. In Codex, select the
`ai-slop:convert-repo-glossary` skill through `/skills` or a `$` mention. In
pi, invoke `/skill:convert-repo-glossary`. References to other `/ai-slop:`
commands below mean the corresponding sibling skill in any agentic coding tool.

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

The skill rewrites the glossary and writes `ai-slop-report.md` in the working
directory. It does not edit the other files of the repository.

## Workflow

1. **Extract the text of the repository.** Read
   `../write-repo-glossary/references/extract-the-repository-text.md` and
   follow it.

2. **Establish the concepts.** Read the glossary, then
   `../write-repo-glossary/references/establish-the-concepts.md`, and follow it.

3. **Convert the glossary.** Convert it as the section "Existing glossaries" of
   `../../shared/glossary-format.md` describes, with the Code column. Write
   each definition in the form that the format requires, following
   `G.definition-form`, and apply the substitution test to each rewritten
   definition: put it in place of the term in a sentence of a defining source,
   and revise it when the meaning changes. With `--ste`, write the
   definitions, the notes, the scope paragraph, and the reasons in the table
   of deprecated terms in STE. Record for each old entry its new entry, and each sentence that
   moved into a note, into the documentation, or out of the glossary.

4. **Run the term check.** Read
   `../write-repo-glossary/references/run-the-term-check.md` and follow it
   for every term of the glossary. Then run each term-check detector as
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

6. **Check the repository.** Pipe the extracted text into
   `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> --root=<root> --counts`,
   adding an `--exclude=<glob>` for each record or data path that the glossary
   exempts in its scope paragraph. Run it again without `--counts` to list the
   uses. Then read `../write-repo-glossary/references/check-the-repository.md`
   and follow it.

7. **Write the report.** Read
   `../write-repo-glossary/references/write-the-report.md` and follow it, with
   the glossary status `converted`. List the conversion of step 3 under
   `Items requiring author judgment`, so that the authors can check that no
   content was lost.

## Files of the plugin

- `../../shared/glossary-format.md` defines the format of the glossary, the
  conversion of an existing glossary, and the term check.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `../write-repo-glossary/references/` holds the steps that this skill shares
  with `/ai-slop:write-repo-glossary` and `/ai-slop:check-repo-glossary`.
- `../../scripts/` holds the scripts of the steps. Inputs, outputs, exit
  codes, and limitations are in their module docstrings.
