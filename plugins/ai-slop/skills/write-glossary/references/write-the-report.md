# Write the report

Read the report template in `../review-document/references/report-template.md`
for its schema, without running the review workflow. Write `ai-slop-report.md`
in that format. Include the `**Paper:**` path, the version from the metadata of
the skill, the review date, and a `**Glossary:**` line with the path and the
status that the skill gives (created, updated, converted, or checked). Use
`Violations by section` for a single document or `Violations by file` for source spread
across files. Each `#### Violation N` must contain `Rule`, `Location`, `Quote`,
`Suggested change`, and `Reason`, with a rule ID from the general rule set (or
`T.one-meaning` in STE mode) and an exact source quote that
`/ai-slop:apply-review-report` can locate. Put a supporting passage elsewhere in
the document in `Reason` with its location, and make replacements preserve the
surrounding argument.

Use `Cross-cutting metrics` for the scope actually checked and counts of confirmed
terminology violations, not word quotas. After a term check, add the subsection
`### Term check` there: whether the agent could search the web, and a table
with the columns Term, Verdict, Source, Sentence with the term, Date read, and
Proposed term, in which a proposed term gets an entry of its own below the term
that it would replace. Put proposed definitions, proposed terms, coined terms with
their arguments, terms that are not established with their uses, ambiguous
synonym groups, and conflicts in `Items requiring author judgment`. State when
the check did not confirm any violation. For PDF input, explain that applying suggestions
requires editable source.

The report is a generated artifact. If the working directory is in a git
repository, add `ai-slop-report.md` to its root `.gitignore` when absent.
`GLOSSARY.md` is maintained content and must not be added to `.gitignore`.
Do not change project instruction files or the source document.

Run `python3 "<skill-dir>/../../scripts/lint_markdown.py" <output>` separately on
each written output and correct each finding of the linter. Read the outputs
back, then give the user their paths and the main terminology decisions or
unresolved questions. Stop after the outputs, without committing or applying
source changes. The user can apply concrete source suggestions with
`/ai-slop:apply-review-report`.
