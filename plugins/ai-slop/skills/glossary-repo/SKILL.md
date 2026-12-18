---
name: glossary-repo
description: Build or maintain GLOSSARY.md for a whole repository and check its terminology. Use when the user asks for a glossary of a code base, a project, or a paper repository, or for a check that its documentation, code comments, user-facing messages, and LaTeX or Markdown files use one term for each concept. Reads every text file of the repository through the shared repository scan, including the comments and prose string literals of source code, and the identifiers that name each concept. Checks each term against sources outside the repository. Flags competing names, conflicting meanings, undefined terms, avoided vocabulary, and newly invented labels for existing concepts. Writes a glossary and a terminology report grouped by file, validates an existing glossary with --check, or converts it to the format and to ISO 704 definitions with --convert. --ste adds the Simplified Technical English layer. Does not change the repository files that it checks.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev8"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop Review: Repository Glossary Mode

Read the text of a whole repository to establish its concepts, record one term
for each concept in `GLOSSARY.md`, and check how the repository names them.
This mode is the repository counterpart of `/ai-slop:glossary`, which works on
one document. The glossary is maintained project content, and the terminology
report records suggestions for revising the files. Preserve distinctions that
matter to the project, and preserve their explanation in connected prose.

## Client and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`,
using the path supplied by the client. Resolve bundled files relative to that
directory, while keeping the working directory at the user's project. Quote
script paths and do not require a client-specific environment variable.

In Claude Code, invoke `/ai-slop:glossary-repo`. In Codex, select the
`ai-slop:glossary-repo` skill through `/skills` or a `$` mention. In pi, invoke
`/skill:glossary-repo`. References to other `/ai-slop:` commands below mean
the corresponding sibling skill in any client.

## Inputs and outputs

The skill reads the repository rooted at the current working directory. A
positional path to a directory overrides it. For one document, use
`/ai-slop:glossary`.

- **Glossary.** The default is `GLOSSARY.md` at the repository root, or the
  glossary that is named in the project instructions. `--glossary=<path>` selects
  another path, resolved from the repository root.
- **Check mode.** `--check` reads the existing glossary and writes only
  `ai-slop-report.md`. If the glossary does not exist, explain that a normal
  invocation creates it and stop. Without `--check`, the skill creates or
  updates the glossary and checks the repository against it in the same run.
- **Convert mode.** `--convert` rewrites the existing glossary into the format
  and its definitions into the form of ISO 704 before the check (see Convert
  an existing glossary).
- **Scan options.** `--exclude=<glob>` (repeatable) skips the files that match
  a shell pattern relative to the root, such as `data/*`. `--no-strings` reads
  only the comments of source files and not their string literals.
  `--commits=<spec>` adds commit messages, which the scan leaves out by
  default, with the selectors of `/ai-slop:review-repo`.
- **STE.** `--ste` loads the Simplified Technical English layer (see Check the
  repository).

The skill writes the glossary (not in check mode) and `ai-slop-report.md` in
the working directory. It does not edit the other files of the repository.

## Scan the repository

Run `python3 "<skill-dir>/../../scripts/scan_repo.py" <root> --no-commits`,
or with the user's `--commits=<spec>` in place of `--no-commits`, and append
the user's `--exclude` and `--no-strings` arguments. Each stdout line is
`<relpath>:<line>:<text>`. The scan covers the tracked files, reads Markdown,
plain text, and LaTeX in full, and extracts the comments, doc-comments, and
prose string literals of source and config files and the text of user
interface templates, in HTML files, in the template literals of JavaScript
and TypeScript, and in JSX. Text between tags appears as `>text<`, and a
string literal or attribute value keeps its quote characters, which tells
both from a comment. Short strings under keys that name text, such as
`label: 'Manage users'`, are included too, so the labels of the interface
reach the check. The module docstring of the script documents what it skips, such as generated files, test strings,
vendored directories, and binaries. Save the output to a file in the
scratchpad or a temporary directory and read it from there.

Before reading the lines, list the directories with their line counts, for
example with `cut -d: -f1 <scan> | sed 's|/[^/]*$||' | sort | uniq -c`. Sort
the directories into the following kinds:

- **Defining sources** state what the terms mean: the README files, the
  project instructions (`AGENTS.md`, `CLAUDE.md`), design documents,
  specifications, current decision records, a codebook, the main manuscript of
  a paper, and the docstrings of the main modules. Read in full the parts that
  describe the product, its concepts, and its terms, and search the parts on
  building, deployment, and tooling for the terms.
- **Using sources** use the terms: the other documentation, code comments,
  user-facing strings, scripts, and tests. Read them from the scan output, one
  directory at a time, and keep a running list of concepts and names.
- **Records** keep the terms of their date: a changelog, dated notes, logs,
  release notes, decision records that describe a past state, and commit
  messages. Their former names help fill the table of vocabulary to avoid. Do
  not change the records. Name them in the scope paragraph of the glossary.
- **Data** is text that the project stores but did not write as its own prose,
  such as collected documents, transcripts, datasets, fixtures, and the full
  texts of reviewed papers. Run the scan again with an `--exclude` pattern for
  each data directory, and name the exclusion in the scope paragraph. If it is
  unclear whether a large directory is data or project prose, ask the user.

Sort a directory by what it holds, not by its name. A module named `data/`
that holds source code is a using source. When the using sources are too large
to read in one pass, as a guide more than about 5,000 scan lines, read them
through searches instead: the candidates that `scan_glossary.py` lists and a
search of the scan for the names, variants, and likely competing names of each
concept. The report must list the directories read in full and those covered by
searches.

## Establish the concepts

Read `../../shared/rules-general.md`, especially `G.one-term`,
`G.define-once`, `G.distinct-synonyms`, `G.definition-form`, `G.no-coinages`,
`G.no-figurative-language`, and `G.context-first`, and read
`../../shared/glossary-format.md`. With `--ste`,
also read `../../shared/rules-ste.md`. Check only terminology, and do
not fetch the trope catalog or audit unrelated style. Existing project
terminology, an explicitly designated codebook, and the wording of a user
interface that the project names as its reference take precedence over a newly
proposed preference.

Identify the concepts that readers need to distinguish, such as the parts of
the system, roles, data, units, states, processes, measures, and named
artifacts. For each concept, collect the following:

- the terms, abbreviations, and paraphrases that the documents, comments, and
  strings use for it, with their locations
- the passages that define it or state its scope
- the identifiers that name it, found by searching the code for the forms of
  each candidate term (snake_case, camelCase, PascalCase, kebab-case) with
  `git grep -n -i -E` and by reading the declarations of the main types,
  modules, configuration keys, and commands

Compare meanings before grouping names. Two subsystems can use one word for
different concepts, such as "host" for a developer machine and for a
production server, and related concepts, such as a session and the agent loop
inside it, must keep separate entries when the sources support the distinction.
Where the sources leave a distinction unclear, record the competing readings as
an open question instead of inventing a definition or treating the terms as
synonyms.

## Write or maintain the glossary

Skip this section in check mode.

Prefer a term of the existing glossary, then the term of an explicit
definition in a defining source, then the wording that users see in the
interface and messages, then the predominant term across the repository. The
term check (below) then shows whether sources outside the repository use the
term. Do not invent a new label to replace several existing labels. A
preference inferred from usage is a proposal. Do not silently replace an
existing definition when a later passage disagrees with it. Record the
disagreement in the report.

Write the glossary in the format of `../../shared/glossary-format.md`, with the
Code column. The scope paragraph must list the directories and kinds of text that
the glossary covers, the records and data that the check skips, and the source
that takes precedence over other sources. Mark a definition as proposed unless a defining
source contains it. Write each definition in the form that the format
requires, following `G.definition-form`: the superordinate concept without an
article, the delimiting characteristics, and notes for the rest. A definition
and its notes must preserve what counts as an instance, what it excludes, and
how it differs from neighboring concepts, without adding facts that the
sources do not give. Apply the substitution test to each definition: put it in
place of the term in a sentence of a defining source, and revise it when the
meaning changes. With `--ste`, write the definitions, the notes, the scope
paragraph, and the reasons in the avoid table in STE.

An existing glossary must keep its structure, its definitions, and the edits of
its authors, unless the user asks to convert it to the format or passes `--convert`
(see Convert an existing glossary). Add new
concepts to the matching section, with "Proposed," in the Source cell.

## Term check

Run the term check of `../../shared/glossary-format.md` on each term that the
run writes or adds, and with `--convert` on every term of the glossary. Search
standards and their glossaries, specifications, the documentation of tools,
books, and papers. When a term is not established and the argument for a
coined term is weak, propose under author judgment that the files use the
identifier or a description, and list the uses of the term. Then run
`python3 "<skill-dir>/../../scripts/scan_glossary.py" <glossary> --term-check`
and correct each Source cell that it lists. In check mode, do not search, and
list the rows of this command under author judgment.

## Convert an existing glossary

With `--convert`, convert the existing glossary as the section "Existing
glossaries" of `../../shared/glossary-format.md` describes, before the check.
Without the flag, convert only when the user asks for it. Apply the
substitution test to each rewritten definition, and run
`scan_glossary.py <glossary> --lint --definitions`. Revise each listed
definition until only the exceptions of its kind remain, and run the term
check on every term. List the conversion in the report: for each old entry its
new row, and each sentence that moved into a note, into the documentation, or
out of the glossary, so that the author can check that no content was lost.

Never list a term of the glossary as vocabulary to avoid. Before finishing, run
`python3 "<skill-dir>/../../scripts/scan_glossary.py" <glossary> --lint --definitions`.
It exits with status 1 and names each avoided word that is also a term or a
variant of one. Remove each such word from the avoided vocabulary and state
the distinction in a note of the term, as
`../../shared/glossary-format.md` requires, in an existing glossary too. The
script also lists the definitions that a pattern marks as deficient, such as a
definition that contains its term or two definitions that use each other's
term. Revise each listed definition that you added or changed, unless the
exception in its kind applies, and report the others.

## Check the repository

Check the repository against the glossary in both modes.

1. **Avoided vocabulary.** Pipe the scan into
   `python3 "<skill-dir>/../../scripts/scan_glossary.py" <glossary> --root=<root> --counts`,
   adding an `--exclude=<glob>` for each record or data path that the glossary
   exempts, in its scope paragraph or, in an older format, wherever it lists
   the exempt files. The counts show how many uses each avoided word has and
   the scope that the glossary defines for it, such as the Scope and reason
   cell or a sense in parentheses, and the words without a use come last
   with zero counts. An avoided word that is also a term is named on stderr and
   left out of the counts. Report it as a defect of the glossary (below).
   Without a scope paragraph, check every scanned
   file except the records and data. Run the scan again without `--counts` to
   list the uses. Judge every use of a word that the glossary avoids in every
   sense. For a word avoided in one sense, read enough uses to find those in
   the avoided sense, searching the list for the contexts in which that sense
   occurs, and report the uses in that sense. The script lists candidates, and
   the scope decides each one.
2. **Competing names.** Trace each concept across the defining and using
   sources. Report a second name for the same referent, a term used for
   conflicting concepts, a use that contradicts a definition, a technical term
   that a document uses without a definition, and a new compound, renamed
   abstraction, or long paraphrase that names an existing concept, even when the
   glossary does not list it as a synonym. Absence from the glossary alone is
   not a defect. To find second names, search the scan for the phrases that
   share the head noun of a term, such as "wall link" or "login link" beside
   "coffee link", and read the labels and headings of the interface (the
   `>text<` lines and the quoted strings in the UI code).
3. **One meaning for each word.** With `--ste`, also apply `T.one-meaning` to
   the key words of the repository that are not glossary terms, such as "run",
   "check", or "issue", and report a word that takes a second meaning within
   one document or one module.

For each suspected synonym or new label, quote the passage that establishes
the concept and the passage that uses the competing name, explain why they
refer to the same thing, and state how the change helps the reader. Keep
genuine distinctions, a clear reference to an established concept, and
approved short forms. Do not replace ordinary descriptive wording with the full
term in every sentence when the reference is already clear.

When a word appears in the avoided sense in more places than the report can
list one by one, as a guide more than about 20, report a few representative
uses as findings, and put the count and the files under author judgment,
since the authors decide between a sweep and a change of the glossary.

Report a defect of the glossary itself as a finding on the glossary under
`G.distinct-synonyms`, with a suggested revision of its line:

- an avoided word that is also a term: the revision removes the word from the
  avoided vocabulary and states the distinction in a note of the term
- an avoided word without a sense that the project uses correctly in other
  senses: the revision adds the avoided sense
- a row that rules out a label of the interface that is the
  reference of the glossary: the revision limits the row to the other text

Report a deficient definition as a finding on the glossary under
`G.definition-form`, with the definition rewritten in the form of the format
as the suggested revision. Run
`python3 "<skill-dir>/../../scripts/scan_glossary.py" <glossary> --definitions`
for the candidates that a pattern finds, and apply the substitution test to
the other definitions. The Reason must name the defect and its clause of ISO 704
from the list of deficient definitions in `../../shared/glossary-format.md`.

Put a definition that the code contradicts under author judgment, since the
authors decide which of the two is right.

Quotations, attributed terminology, titles, external names, commands, and
identifiers must keep their wording. A finding on a string literal changes what the
program prints, and tests or documentation can quote the message, so its
Reason must name the places that quote it, including generated files that the
scan skips, such as an API specification. In STE mode, a string literal is a
literal string under `T.literals`: report a competing term in it, and leave its
wording otherwise as written. A suggested revision must not rename an
identifier that uses an avoided word or a second name, since renaming code is a
refactoring. List the identifier under author judgment with the files that
declare it.

## Report and finish

Read the report template in `../review/references/report-template.md` for its schema, without
running the review workflow. Write `ai-slop-report.md` in that format, with
the repository root as `**Paper:**`, `### <relpath>` headings under "Findings
by file", as `/ai-slop:review-repo` does, and the following header lines under
`**Reviewed:**`:

```text
**Repo scope:** root=<repo root>, files=<N scanned>, commits=<N scanned>, prose lines=<N>
**Glossary:** <path>, <created | updated | checked>
```

`prose lines` counts the lines of the scan that the check read, after the
exclusions. Include the version from the metadata of this skill and the review
date. Each
`#### Finding N` must contain `Rule`, `Location`, `Quote`, `Suggested revision`,
and `Reason`, with a rule key from the general layer (or `T.one-meaning` in
STE mode) and an exact quote from one line of the file, not the scan line and
without the comment leader of a wrapped doc-comment, so that `/ai-slop:revise`
can locate it. In the Reason of a finding on avoided vocabulary, give the row of
the glossary (`GLOSSARY.md:<line>`), and in the Reason of a finding on a second
name, state that the glossary does not list it. Put a supporting passage from
another file in `Reason` with its location.

Use `Cross-cutting metrics`, in place of the subsections of the template, for
the scope actually checked: the directories read in full and those covered by
searches, the excluded records and data, the counts from
`scan_glossary.py --counts`, and the counts of confirmed terminology issues.
After a term check, add the subsection `### Term check` there: whether the
client could search the web, and a table with the columns Term, Verdict,
Source, Sentence with the term, Date read, and Proposed term, in which a
proposed term gets a row of its own below the term that it would replace.
Put proposed definitions, proposed terms, coined terms with their arguments,
open questions, identifiers that use another name, and uses in records under
`Items requiring author judgment`. Write each
proposed definition in full, in the format of the glossary and with its
source, so that the authors can confirm it as written. State when no
confirmed issue was found.

The report is a generated artifact. Add `ai-slop-report.md` to the root
`.gitignore` of the repository when it is absent. `GLOSSARY.md` is maintained
content and must not be added to `.gitignore`. Do not change project
instruction files or the files that the report covers.

Run `python3 "<skill-dir>/../../scripts/lint_markdown.py" <output>` separately
on each written output and correct introduced Markdown errors. Read the outputs
back, then give the user their paths, the main terminology decisions, and the
open questions. Stop after the glossary and the report, without committing or
applying changes. `/ai-slop:revise ai-slop-report.md <file>` applies the
findings for one file.

## Bundled files

- `../../shared/glossary-format.md` defines the format of the glossary.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `../../scripts/scan_repo.py` extracts the text of the repository, and
  `../../scripts/scan_glossary.py` lists the uses of avoided vocabulary. Inputs,
  outputs, exit codes, and limitations are in their module docstrings.
- `../../scripts/lint_markdown.py` lints the outputs.
