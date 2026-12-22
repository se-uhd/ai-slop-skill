# Write the report of a repository glossary

Read the report template in `../review-document/references/report-template.md`
for its schema, without running the review workflow. Write `ai-slop-report.md`
in that format, with the repository root as `**Paper:**`, `### <relpath>`
headings under "Violations by file", as `/ai-slop:review-repo` does, and the
following header lines under `**Reviewed:**`:

```text
**Repo scope:** root=<repo root>, files=<N reviewed>, commits=<N reviewed>, prose lines=<N>
**Glossary:** <path>, <created | updated | converted | checked>
```

`prose lines` counts the extracted lines that the check read, after the
exclusions. Include the version from the metadata of the skill and the review
date. Each `#### Violation N` must contain `Rule`, `Location`, `Quote`,
`Suggested change`, and `Reason`, with a rule ID from the general rule set
(or `T.one-meaning` in STE mode) and an exact quote from one line of the file,
not the extracted line and without the comment leader of a wrapped
doc-comment, so that `/ai-slop:apply-review-report` can locate it. In the
Reason of a violation with a deprecated term, give the entry of the glossary
(`GLOSSARY.md:<line>`), and in the Reason of a violation with a second name, state
that the glossary does not list it. Put a supporting passage from another file
in `Reason` with its location.

Use `Cross-cutting metrics`, in place of the subsections of the template, for
the scope actually checked: the directories read in full and those covered by
searches, the excluded records and data, the counts from
`find_deprecated_terms.py --counts`, and the counts of confirmed terminology
violations. After a term check, add the subsection `### Term check` there: whether
the agent could search the web, and a table with the columns Term, Verdict,
Source, Sentence with the term, Date read, and Proposed term, in which a
proposed term gets an entry of its own below the term that it would replace.
Put proposed definitions, proposed terms, coined terms with their arguments,
open questions, identifiers that use another name, and uses in records under
`Items requiring author judgment`. Write each proposed definition in full, in
the format of the glossary and with its source, so that the authors can
confirm it as written. State when the check did not confirm any violation.

The report is a generated artifact. Add `ai-slop-report.md` to the root
`.gitignore` of the repository when it is absent. `GLOSSARY.md` is maintained
content and must not be added to `.gitignore`. Do not change project
instruction files or the files that the report covers.

Run `python3 "<skill-dir>/../../scripts/lint_markdown.py" <output>` separately
on each written output and correct each finding of the linter. Read the outputs
back, then give the user their paths, the main terminology decisions, and the
open questions. Stop after the outputs, without committing or applying
changes. `/ai-slop:apply-review-report ai-slop-report.md <file>` applies the
suggested changes for one file, and without `<file>`, it applies them to each
file in turn and to the glossary after the user agrees.
