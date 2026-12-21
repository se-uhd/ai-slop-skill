---
name: write-repo-glossary
description: Write or update GLOSSARY.md for a whole repository, and check the terminology of the repository against it. Use when the user asks for a glossary of a code base, a project, or a paper repository. Reads every text file of the repository through the text extraction of the plugin, including the comments and prose string literals of source code, and the identifiers that name each concept. Checks each term against sources outside the repository. Flags competing names, conflicting meanings, undefined terms, uses of deprecated terms, and newly invented labels for existing concepts. Writes a glossary and a terminology report grouped by file. --ste adds the Simplified Technical English rule set. Does not change the repository files that it checks. To check a repository against its glossary without changing the glossary, use check-repo-glossary. To convert an existing glossary to the format of the plugin, use convert-repo-glossary. For one document, use write-glossary.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev18"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: write-repo-glossary

This skill reads the text of a whole repository to establish its concepts,
records one term for each concept in `GLOSSARY.md`, and checks how the
repository names them. It is the repository counterpart of
`/ai-slop:write-glossary`, which works on one document. The glossary is
maintained project content, and the terminology report records suggestions for
revising the files. Preserve distinctions that matter to the project, and
preserve their explanation in connected prose.

## Agentic coding tools and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`,
using the path supplied by the agentic coding tool. Resolve the files of the plugin relative to that
directory, while keeping the working directory at the user's project. Quote
script paths and do not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:write-repo-glossary`. In Codex, select the
`ai-slop:write-repo-glossary` skill through `/skills` or a `$` mention. In pi,
invoke `/skill:write-repo-glossary`. References to other `/ai-slop:` commands
below mean the corresponding sibling skill in any agentic coding tool.

## Inputs and outputs

The skill reads the repository rooted at the current working directory. A
positional path to a directory overrides it.

- **Glossary.** The default is `GLOSSARY.md` at the repository root, or the
  glossary that is named in the project instructions. `--glossary=<path>` selects
  another path, resolved from the repository root.
- **Extraction options.** `--exclude=<glob>` (repeatable) skips the files that
  match a shell pattern relative to the root, such as `data/*`. `--no-strings`
  reads only the comments of source files and not their string literals.
  `--commits=<spec>` adds commit messages, which the extraction leaves out by
  default, with the selectors of `/ai-slop:review-repo`.
- **STE.** `--ste` loads the Simplified Technical English rule set.

The skill writes the glossary and `ai-slop-report.md` in the working
directory. It does not edit the other files of the repository.

## Workflow

1. **Extract the text of the repository.** Read
   `references/extract-the-repository-text.md` and follow it.

2. **Establish the concepts.** Read any existing glossary, then
   `references/establish-the-concepts.md`, and follow it.

3. **Write or maintain the glossary.** Prefer a term of the existing glossary,
   then the term of an explicit definition in a defining source, then the
   wording that users see in the interface and messages, then the predominant
   term across the repository. The term check of step 4 then shows whether
   sources outside the repository use the term. Do not invent a new label to
   replace several existing labels. A preference inferred from usage is a
   proposal. Do not silently replace an existing definition when a later
   passage disagrees with it. Record the disagreement in the report.

   Write the glossary in the format of `../../shared/glossary-format.md`, with
   the Code column. The scope paragraph must list the directories and genres
   that the glossary covers, the records and data that the check skips,
   and the source that takes precedence over other sources. Mark a definition
   as proposed unless a defining source contains it. Write each definition in
   the form that the format requires, following `G.definition-form`: the
   superordinate concept without an article, the delimiting characteristics,
   and notes for the rest. A definition and its notes must preserve what
   counts as an instance, what it excludes, and how it differs from
   neighboring concepts, without adding facts that the sources do not give.
   Apply the substitution test to each definition: put it in place of the term
   in a sentence of a defining source, and revise it when the meaning changes.
   With `--ste`, write the definitions, the notes, the scope paragraph, and the
   reasons in the table of deprecated terms in STE.

   An existing glossary must keep its structure, its definitions, and the
   edits of its authors. Add new concepts to the matching section, with
   "Proposed," in the Source cell. When the user asks to convert the glossary
   to the format, point to `/ai-slop:convert-repo-glossary`.

4. **Run the term check.** Read `references/run-the-term-check.md` and follow
   it for each term that the run writes or adds. Then run each term-check detector
   as `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_unknown_verdicts.py`, `find_verdicts_without_evidence.py`,
   `find_quotes_without_the_term.py`, and `find_coined_label_mismatches.py`.

5. **Check the glossary.** Never list a term of the glossary as deprecated.
   Run `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`.
   Each finding of the detector names a deprecated term that matches a term or a
   variant of one. Remove each such term from the table of deprecated terms and
   state the distinction in a note of the term, as
   `../../shared/glossary-format.md` requires, in an existing glossary too.
   Then run each definition detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_leading_articles.py`, `find_definitions_with_several_sentences.py`,
   `find_circular_definitions.py`, and `find_negative_definitions.py`. Revise
   each listed definition that you added or changed, unless the exception of
   its kind applies, and report the others as step 6 describes.

6. **Check the repository.** Pipe the extracted text into
   `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> --root=<root> --counts`,
   adding an `--exclude=<glob>` for each record or data path that the glossary
   exempts, in its scope paragraph or, in an older format, wherever it lists
   the exempt files. Run it again without `--counts` to list the uses. Then
   read `references/check-the-repository.md` and follow it.

7. **Write the report.** Read `references/write-the-report.md` and follow it,
   with the glossary status `created` or `updated`.

## Files of the plugin

- `../../shared/glossary-format.md` defines the format of the glossary and
  the term check.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `references/` holds the steps that `/ai-slop:check-repo-glossary` and
  `/ai-slop:convert-repo-glossary` share with this skill.
- `../../scripts/extract_repo_text.py` extracts the text of the repository,
  and `../../scripts/` holds the other scripts of the steps. Inputs, outputs,
  exit codes, and limitations are in their module docstrings.
