# Apply a terminology report

A terminology report is the report of `/ai-slop:check-repo-glossary`, which
`/ai-slop:write-repo-glossary` and `/ai-slop:convert-repo-glossary` also
write. The report has the header line `**Glossary:** <path>, <status>` below
`**Reviewed:**`, its `**Paper:**` is the root of the repository, and its
violations stand under `### <relpath>` headings in `Violations by file`. Follow
these steps together with the steps of `SKILL.md`, which apply each violation
as an edit of its quote.

## Before the first edit

1. **Read the glossary.** Read the glossary that the `**Glossary:**` line
   names. Its scope paragraph names the records and data that keep their
   wording, such as a changelog or dated decision records. Before an edit of
   the glossary, read `../../shared/glossary-format.md`.
2. **Agree on the scope with the user.** With a path as the second argument,
   take only the violations under its heading. Without one, show the user
   the files with their number of violations. Show each violation in a string
   literal with the places that its `Reason` names. Also list the items under
   author judgment that the user can decide here: the proposed entries, the
   proposed terms, and the renames of identifiers. Mark an identifier that
   the users of the project read, such as a configuration key, a command-line
   option, or a field of a stored file. Such a rename breaks their
   configurations or files. Start after the user agrees, apply only what the
   user confirms, and take one file at a time.
3. **Record the findings of the glossary detectors.** Run each detector once
   on the glossary as it is, as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`, and keep
   the findings for a comparison after each edit of the glossary.
   `/ai-slop:check-repo-glossary` runs the same detectors:
   `find_terms_listed_as_deprecated.py`, the definition detectors
   `find_leading_articles.py`, `find_definitions_with_several_sentences.py`,
   `find_circular_definitions.py`, and `find_negative_definitions.py`, and the
   term-check detectors `find_unknown_verdicts.py`,
   `find_verdicts_without_evidence.py`, `find_quotes_without_the_term.py`, and
   `find_coined_label_mismatches.py`. Run
   `python3 "<skill-dir>/../../scripts/lint_markdown.py" <glossary>` as well.

## Violations in the files of the repository

- **Text that keeps its wording.** Skip a violation in a quotation, in a
  record or data path that the scope paragraph names, in an identifier or a
  command, or in the name of another project. List each such violation as
  skipped with the reason.
- **String literals.** A violation in a string literal changes the text that
  the program prints. Its `Reason` names the tests, documents, and generated
  files that quote the text. Search the repository for the old text as well.
  Update each place that quotes it in the same change, so that a test does
  not fail on the old wording.
- **Build.** After the edits of a code file, run the build or the tests that
  the project instructions or the README name. When the build fails because
  of an edit, undo the edit and list the violation as skipped.
- **Remaining uses.** After the edits of a file, run
  `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> <file>`
  and note the uses of deprecated terms that remain in the file.

## Violations in the glossary

The violations under the heading of the glossary correct its defects:
`G.distinct-synonyms` for a deprecated term that is also a term or that lacks
its sense, and `G.definition-form` for a deficient definition. Apply each as
its own edit, and keep the entry valid under `../../shared/glossary-format.md`.
An entry keeps one row with the columns of its table. A definition starts
with its superordinate concept, without an article, and does not form a
complete sentence. Each note starts with "Note:", and the table of deprecated
terms stays sorted by its first column. A term of the glossary is never also a
deprecated term. After each edit, run the glossary detectors again and compare
their findings with the findings of step 3. When the edit adds a finding, undo
it and list the violation as skipped with the finding.

## Items under author judgment

Skip these items unless the user decides one in this session:

- **Proposed entry or definition.** The report writes it in full in the
  format of the glossary. Insert it as written into the section of its group
  of concepts, after the entries that its definition uses. Then run the
  glossary detectors as for a violation in the glossary.
- **Proposed term.** When the user accepts the term of a source, change the
  Term cell. Move the old term into the table of deprecated terms with the
  source in the reason, as the procedure of the term check in
  `../../shared/glossary-format.md` describes. Then run the glossary
  detectors.
- **Rename of an identifier.** A rename is a refactoring. Rename only an
  identifier that the user confirms, with its declaration and each use. Use
  the rename refactoring of a language tool when the agentic coding tool has
  one, and run the build afterward.
- **Term check.** Leave the findings of the term-check detectors, the coined
  terms, and the open questions to `/ai-slop:write-repo-glossary`, which runs
  the term check.

## Summary

The summary also lists the renames, the result of each build, and the uses of
deprecated terms that remain. For the glossary, it gives the findings of the
detectors from step 3 and after the last edit. Offer
`/ai-slop:check-repo-glossary`, which shows what the report left open.
