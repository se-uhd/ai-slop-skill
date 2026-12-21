# Check the repository against the glossary

## Deprecated terms

The counts of `find_deprecated_terms.py --counts` show how many uses each
deprecated term has and the scope that the glossary defines for it, such as the
Scope and reason cell or a sense in parentheses, and the terms without a use
come last with zero counts. A deprecated term that is also a term is named on
stderr and left out of the counts. Report it as a defect of the glossary
(below). Without a scope paragraph, check every extracted file except the
records and data. Judge every use of a term that the glossary deprecates in
every sense. For a term deprecated in one sense, read enough uses to find
those in the deprecated sense,
searching the list for the contexts in which that sense occurs, and report the
uses in that sense. The script lists warnings.

## Competing names

Trace each concept across the defining and using sources. Report a second name
for the same referent, a term used for conflicting concepts, a use that
contradicts a definition, a technical term that a document uses without a
definition, and a new compound, renamed abstraction, or long paraphrase that
names an existing concept, even when the glossary does not list it as a
synonym. Absence from the glossary alone is not a defect. To find second
names, search the extracted text for the phrases that share the head noun of
a term, such as "wall link" or "login link" beside "coffee link", and read the
labels and headings of the interface (the `>text<` lines and the quoted
strings in the UI code).

With `--ste`, also apply `T.one-meaning` to the key words of the repository
that are not glossary terms, such as "run", "check", or "issue", and report a
word that takes a second meaning within one document or one module.

For each suspected synonym or new label, quote the passage that establishes
the concept and the passage that uses the competing name, explain why they
refer to the same thing, and state how the change helps the reader. Keep
genuine distinctions, a clear reference to an established concept, and
approved short forms. Do not replace ordinary descriptive wording with the full
term in every sentence when the reference is already clear.

When a term appears in the deprecated sense in more places than the report can
list one by one, as a guide more than about 20, report a few representative
uses as violations, and put the count and the files under author judgment,
since the authors decide between revising every use and changing the glossary.

## Defects of the glossary

Report a defect of the glossary itself as a violation in the glossary under
`G.distinct-synonyms`, with a suggested change of its line:

- a deprecated term that is also a term: the revision removes it from the
  table of deprecated terms and states the distinction in a note of the term
- a deprecated term without a sense that the project uses correctly in other
  senses: the revision adds the deprecated sense
- an entry that rules out a label of the interface that is the
  reference of the glossary: the revision limits the entry to the other text

Report a deficient definition as a violation in the glossary under
`G.definition-form`, with the definition rewritten in the form of the format
as the suggested change. The definition detectors list only the definitions that a pattern
marks as deficient, so apply the substitution test to the other definitions. The
Reason must name the defect and its clause of ISO 704 from the list of
deficient definitions in `../../shared/glossary-format.md`.

Put a definition that the code contradicts under author judgment, since the
authors decide which of the two is right.

## Text that keeps its wording

Quotations, attributed terminology, titles, external names, commands, and
identifiers must keep their wording. A suggested change to a string literal changes what the
program prints, and tests or documentation can quote the message, so its
Reason must name the places that quote it, including generated files that the
extraction skips, such as an API specification. In STE mode, a string literal is a
literal string under `T.literals`: report a competing term in it, and leave its
wording otherwise as written. A suggested change must not rename an
identifier that uses a deprecated term or a second name, since renaming code is
a refactoring. List the identifier under author judgment with the files that
declare it.
