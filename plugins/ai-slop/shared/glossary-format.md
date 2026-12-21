# Glossary format

The glossary skills, such as `/ai-slop:write-glossary` and
`/ai-slop:write-repo-glossary`, write and check `GLOSSARY.md` in this format. A glossary contains one term for each concept that
readers of a project have to tell apart, the definition of the term, and the
terms that the project forbids for it. It also contains decisions, their
sources, and whether authors outside the project use each term for its concept. The uses of
each term in the text are evidence for a check, so they belong in the
terminology report (`ai-slop-report.md`), which a later check writes again.

## Principles

1. State each fact once. A variant, an identifier, or a decision belongs to the
   entry of its concept. Put a distinction between two concepts in a note of
   the entry of the term that readers confuse with the other, and use the
   defined term in other entries without explaining it again.
2. Define each concept by its kind and by what sets it apart. A definition
   must contain the superordinate concept, that is, the broader kind of thing, and
   the delimiting characteristics that distinguish the concept from the other
   concepts of that kind (ISO 704:2022, 3.3). It should give the minimum that
   keeps readers from confusing the concept with related concepts, not a full
   account of it (ISO 704:2009, 6.2). Notes add what readers also need.
   Behavior, procedures, defaults, file layouts, counts, and history belong in
   the documentation that the Source cell lists.
3. Put content with the same parts in every entry into a table, and use prose
   for the scope paragraph, the lead sentences, and the open questions.
4. Include the concepts that readers have to tell apart, such as the object of
   study or the parts of a system, roles, data, units, measures, and named
   artifacts. An ordinary word needs an entry only when the project gives it a
   special meaning or uses it for two concepts.
5. Use the terms of the field. A term should be one that sources outside the
   project use for the concept, and a coined term must have an argument in its
   entry (see Term check).

## Structure

A glossary must have a scope paragraph, one section for each group of
concepts, a table of deprecated terms, and a list of open questions:

```markdown
# Glossary

<Scope paragraph>

## <Group of concepts>

<Lead sentence, when the entries share a relation>

| Term | Definition | Code | Source |
|---|---|---|---|

<Value table, when a concept has a closed set of values>

## Deprecated terms

| Deprecated term | Preferred term | Scope and reason |
|---|---|---|

## Open questions

- <Question>
```

Do not add separate tables for accepted variants, abbreviations, identifiers,
decisions, or the status of a definition, or a column of locations where a
word is used. Each of these belongs in a cell of an entry or in the
report.

### Scope paragraph

One paragraph under the title, without a heading, must contain the following:

- The documents, directories, and genres that the glossary covers, such
  as the documentation, the code comments, and the messages that users see.
- The text that keeps its own wording: quotations, identifiers, and records
  that keep the terms of their date, such as a changelog, dated decision
  records, and logs. Name these records by path or pattern (`docs/adr/*`),
  because the check reads its exceptions from this paragraph.
- The source that takes precedence when sources disagree, such as a codebook, a
  standard, or the wording of the user interface.
- That a Source cell that starts with "Proposed" marks a definition inferred
  from use, which the authors have not confirmed.

### Groups of concepts

Each group of concepts must be a `##` section named with a noun phrase in
sentence case, such as "Builds and releases", "Populations", or "Coding and
checks".
Order the sections, and the entries within a section, so that a term is defined
before an entry uses it and a superordinate concept comes before the concepts
of its kind (ISO 704:2009, 6.3.5). When the entries of a section stand in one relation,
such as populations that are each drawn from the one above or the stages of a
pipeline, order the entries by that relation and state it once in a lead sentence
above the table. Divide a section into `###` subsections only when it covers
two subsystems or holds more than about 15 entries.

### Concept table

The columns must be Term, Definition, Code, and Source. Leave out the Code
column when no code names the concepts, as in the glossary of a paper.

- **Term.** The preferred term as it appears in running text, lowercase unless
  it is a proper noun. List accepted variants, such as an abbreviation or a
  short form for later mentions, in parentheses after the term:
  `Global South (GS)`, `release tag (the tag)`. State a condition on a variant
  in a note. An abbreviation and its full form both designate the concept, so
  the full form must be a variant in the Term cell and never the definition
  (ISO 704:2009, 6.1). Two terms that differ only in one qualifier, such as a
  read lock and a write lock, can share an entry.
- **Definition.** The definition, followed by notes where readers need them.
  Write the definition as one statement that does not form a complete
  sentence. Begin it with the superordinate concept, without an article, and
  continue with the delimiting characteristics, as in "archive that the server
  installs" for *bundle* (ISO 704:2009, 6.3.2). Begin the definition of a term
  for an action with a verb, and the definition of a term for a property with
  a phrase such as "having" or "of". The definition must be able to replace the
  term in a sentence of the sources without a loss or change of meaning, which
  is the substitution test (ISO 704:2009, 6.3.4). Its superordinate concept
  must be a term defined in an earlier entry or a word that a general dictionary
  defines (ISO 704:2009, 6.3.5). Begin each note with "Note:" and give
  supplementary information (ISO 704:2009, 6.4), such as the distinction from
  a concept that readers confuse with this one, a condition on a variant, or
  an optional part. End the definition and each note with a period, and use
  the other terms of the glossary as they are defined.
- **Code.** The main identifiers that name the concept, each in a code span,
  such as a type, a module, a file, a configuration key, a command, or a route.
  An identifier that keeps a deprecated term must carry the reason in
  parentheses, as in `` `items` (the name in the API response) ``.
- **Source.** The source that supports the definition, followed by the
  verdict of the term check (see Term check). A source in the project is a
  location (`path:line`, a section of the document, or a PDF page) with a
  verbatim passage of at most about twelve words in double quotes. A source
  outside the project, such as a standard, must be cited by a link with its
  title and section, followed by the whole sentence of the source that
  contains the term, in double quotes. A definition inferred from use must
  start with "Proposed," and give the location of a typical use. Authors
  confirm a definition by deleting "Proposed,". The Source cell of a coined
  term starts with "Coined:" instead (see Term check).

### Deficient definitions

A definition with one of these defects needs a revision.
The definition detectors, such as `find_circular_definitions.py`, list the
definitions with a defect that a pattern can find, and a reviewer finds others with the
substitution test:

- It contains its term, or two definitions each contain the term of the other,
  so that a reader who substitutes one for the other cannot finish either
  (ISO 704:2009, 6.5.2).
- It defines the concept by what it is not, unless the concept is the opposite of a
  defined concept, as *nonconformity* is of *conformity* (ISO 704:2009, 6.5.4).
- It defines a second concept on the way, repeats a characteristic of the
  superordinate concept, or lists the kinds of the concept (ISO 704:2009,
  6.3.5). Give a second concept an entry of its own.
- It covers how the concept operates or how to use it instead of what it is,
  which makes it an explanation (ISO 704:2009, 6.4.5). That account belongs in
  the documentation that the Source cell lists.
- It defines the words of the term instead of the concept, as "tree bearing
  cones" does for *coniferous tree* (ISO 704:2009, 6.3.5).
- It includes instances that the sources exclude, or leaves out instances that
  they include (ISO 704:2009, 6.5.3).

### Value tables

A concept with a closed set of values, such as states, codes, roles, or
levels, must get a table with the columns Value and Meaning directly below the
concept table. A sentence with the name of the concept must introduce the table, and
the values that the code or the data uses literally must be in code spans. The
entry must not list the values again.

### Deprecated terms

A deprecated term is a term that a project forbids in its texts, listed in its
glossary with the preferred term to write in its place. A term can be a word or a phrase. The value
"non-preferred" of the [JATS term status](https://jats.nlm.nih.gov/archiving/tag-library/1.3/attribute/term-status.html)
reads "This term is deprecated in favor of a preferred term. Deprecated terms
include obsolete and superseded terms."

One table for the whole glossary, sorted alphabetically by its first column.
`parse_glossary.py` finds the table by its first header cell. Its columns:

- **Deprecated term.** The deprecated terms, separated by commas, as plain text
  without quotes, emphasis, or qualifiers, so that `find_deprecated_terms.py`
  and a test of the project can match them. A plural that does not end in "s"
  or "es" must be listed separately.
- **Preferred term.** The term from the concept tables, or a plain phrase when
  the deprecated term does not name a concept of the glossary.
- **Scope and reason.** The sense in which the term is deprecated, the part of
  the project where the restriction applies when it does not apply everywhere,
  and the reason in one sentence. A term deprecated in one sense remains
  correct in its other senses, and the cell must contain the sense. For a term
  deprecated only in one spelling of capitals, the cell must contain this
  restriction, as in "With a capital C", and the detector then matches that
  spelling only. Do not repeat the exceptions of the scope paragraph in the cell.

The table must never list a term of the concept tables or a variant of one,
not even in one sense. When readers use a term for a neighboring concept, as
"rating" for the score of a rating, a note of the term that readers confuse
must contain the distinction (principle 1).
`find_terms_listed_as_deprecated.py` lists each term that the table also
lists.

### Open questions

A bulleted list of the distinctions and choices that the sources leave open.
Each item must contain the terms, the competing readings with their
locations, and what would settle the question. Remove a settled question
from the list, and put the decision into the entries that it changes. Leave out
the section when no question is open.

## Existing glossaries

Keep the structure of an existing glossary unless the user asks to convert it.
A deprecated term that is also a term is a defect in any structure, and every
update must remove it from the table of deprecated terms and state the
distinction in a note of the term. A deficient definition is also a defect in
any structure. A check must report it, and an update must rewrite the
definitions that it adds or changes in the form of the Definition column. The
verdict of the term check fits into the Source cell of any table that has a
Source column, so an update can add it without a change of the structure.

In a conversion, keep the content of every definition, variant, restriction,
and decision. Give each old entry a new entry in the group of concepts that
it belongs to, with the file or section that defines the concept in the
Source cell. Rewrite each definition in the form of the Definition column, and
move the other sentences of the old definition into notes, or into the
documentation that the Source cell lists when a note would only repeat it.
Move accepted variants and abbreviations into the Term cells, identifier lists
into the Code cells, decisions into the definitions or the entries of the table
of deprecated terms that they settle, and a status column into the
"Proposed," marker. Move the deprecated terms of the old entries into the
table of deprecated terms with the preferred term and the sense that the old
entry gave. Drop the columns that list where a term is used.

## Term check

The term check determines whether sources outside the project use the terms
of the glossary for their concepts. A term is established only when such a
source uses the exact term as the name of the concept. The evidence is the
sentence of the source that contains the term, copied from a page that was
read and never quoted from memory. For an entry of a glossary, the evidence is
the term, a colon, and the definition of the entry. An inflection, such as the
plural, counts as the term. A passage about the concept without the term is not
evidence, and neither is a sentence in which the words of the term belong to
another phrase.

### Verdicts

The Source cell ends with the verdict of the term check, after the label
`Term check:`:

| Verdict | Meaning |
|---|---|
| `established` | A source uses the term for the concept of the glossary. |
| `narrower` | A source uses the term for a narrower concept, such as one kind of the concept of the glossary. |
| `broader` | A source uses the term for a broader concept, which includes the concept of the glossary. |
| `not established` | None of the sources that the search found uses the term for the concept. |
| `unchecked` | The term check did not run, for example because the agent could not search the web or read a page. |

A Source cell without the label counts as `unchecked`, so that a glossary
written before the term check stays valid. The verdict determines what
follows it:

- After `established`, `narrower`, or `broader`, cite the source as the
  Source column requires:
  `Term check: established, [<title>, <section>](<URL>), "<sentence>"`. When
  the same sentence also supports the definition, cite it only after the
  verdict. For `narrower` and `broader`, a note of the definition must state
  the concept for which the source uses the term.
- Nothing follows `not established` and `unchecked`. A term that is
  `not established` may stay only as a coined term. Otherwise, the authors
  replace it with the term of a source or remove its entry.

### Coined terms

A coined term is a term of a glossary that authors outside the project do not
use for its concept. Avoid coined terms. For a concept without an established
term, the text should use its identifier, such as a command, a setting, or a
class, or describe the concept, and the glossary should not list a term for
it. A coined term may stay in the glossary or enter it only when the field
does not have an established term for the concept and its entry contains a
strong argument for it. Its
Source cell must have this form:

`Coined: <the sources read in the search, and why none of their terms fits>; <why the authors need a term instead of an identifier or a description>; <the defining source in the project, with its location and passage>. Term check: not established`

The argument contains a defining source, so the definition of a coined term is
not inferred from use, and the cell does not start with "Proposed,". A
metaphor, a personification, or an invented compound (`G.no-coinages`,
`G.no-figurative-language`) is never a coined term.

### Procedure

The term check needs a tool that searches the web and a tool that reads a
page. Without them, the skill must tell the user that the check did not run
and give each term that it would check the verdict `unchecked`. The kinds of
source to search and the terms to check are in the section Term check of each
skill.

1. **Search.** Search for a source that uses the term word for word for the
   concept. A page that copies the entry of another source counts as that
   source.
2. **Evidence.** Read the page, and copy the evidence with the title, the
   section, and the URL of the source. Note the date on which you read the
   page for the report of the skill, since the glossary entry does not record
   it.
3. **Verdict.** Compare the concept of the source with the concept of the
   glossary, and give one of the verdicts.
4. **Other terms.** Where a source names the concept with another term,
   propose that term with its evidence and its verdict. Never propose a term
   that authors outside the project do not use word for word, such as an invented term or a term
   composed from the words of sources (`G.no-coinages`). Never propose a
   metaphor or a personification either (`G.no-figurative-language`), even
   when a source uses it as a name.
5. **Record.** Write each verdict with its source into the Source cell, and
   run the term-check detectors, such as `find_unknown_verdicts.py`. They list
   each Source cell that does not have the form of its verdict, such as a cell with a quoted
   sentence that does not contain the term. Ask the authors before you replace
   the term of an entry with the term of a source, and before you remove the entry
   of a term that is `not established`. For each term of a source that the
   authors accept, change the Term cell, and move the old term into the table
   of deprecated terms, with the source in the reason.

With many terms, the check may run in subagents, each with a batch of terms,
the kinds of source from the skill, and the full text of this section.
Before you take the result of a subagent, check that each quoted sentence
contains its term.

## Sources

The rules for definitions follow ISO 704, *Terminology work: Principles and
methods*. ISO 704:2022 replaces ISO 704:2009 and defines the intensional
definition, the form of the Definition column, in its clause 3.3. Its table of
contents keeps the subclauses of the 2009 edition with the clause numbers
above: the nature of intensional definitions (6.4.2), writing them
(6.4.3), the substitution principle (6.4.4), deficient definitions (6.5), and
information that supplements a definition (6.6).

## Example

```markdown
# Glossary

This glossary covers the README, the documents in `docs/`, and the comments
and user-facing messages of the code in `src/`. `CHANGELOG.md` and the
decision records in `docs/adr/*` keep the terms of their date, and quotations
and identifiers keep their wording. Where the documents disagree,
`docs/releasing.md` takes precedence. A source that starts with "Proposed" marks a
definition inferred from use, which the maintainers have not confirmed.

## Builds and releases

| Term | Definition | Code | Source |
|---|---|---|---|
| bundle | archive that the server installs, with one directory for the executable and the manifest. | `Bundle`, `dist/<id>.tar.gz` | `README.md:41`, "The bundle is the archive that the server installs". Term check: unchecked. |
| release tag (the tag) | signed git tag `v<version>` that marks a published version. Note: Write *the tag* only after the first mention in a section. | `RELEASE_TAG_RE` | Proposed, `docs/releasing.md:12`. Term check: unchecked. |
| release | published version of the project, made up of its release tag, its changelog section, and its bundle. | `publish_release()` | `docs/releasing.md:8`, "A release is the tag, the changelog section, and the bundle". Term check: established, [GitHub Docs, About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases), "Releases are deployable software iterations you can package and make available for a wider audience to download and use." |

`build.json` records the state of a build:

| Value | Meaning |
|---|---|
| `pending` | The build has started and has not finished. |
| `built` | The bundle exists, and its checksum is recorded. |
| `failed` | The build stopped with an error, and the log contains the name of the step. |

## Tests

| Term | Definition | Code | Source |
|---|---|---|---|
| system under test (SUT) | part of the software that a test checks. Note: The SUT of a unit test is one class or method. | `sut` | `README.md:12`, "the system under test is the code that a test checks". Term check: established, [xUnit Test Patterns, Glossary: SUT](http://xunitpatterns.com/SUT.html), "When we are writing unit tests the system under test (SUT) is whatever class (a.k.a. CUT), object (a.k.a. OUT) or method(s) (a.k.a. MUT) we are testing; when we are writing customer tests, the SUT is probably the entire application (a.k.a. AUT) or at least a major subsystem of it." |
| flaky test | test that passes and fails on the same code. | `FlakyTest` | `docs/design.md:8`, "a flaky test passes and fails on the same commit". Term check: established, [Luo et al., An Empirical Analysis of Flaky Tests, Abstract](https://mir.cs.illinois.edu/lamyaa/publications/fse14.pdf), "Unfortunately, in practice, some tests—often called flaky tests—have non-deterministic outcomes." |
| test smell | pattern in the code of a test that suggests a problem in the design of the test. Note: The ISTQB Glossary uses *test smell* for an aspect of any testware, not only of the code of a test. | `TestSmell` | `README.md:30`, "a test smell is a pattern in test code that suggests a design problem". Term check: broader, [ISTQB Glossary, test smell](https://glossary.istqb.org/en_US/term/test-smell), "test smell: An aspect of the testware that suggests potential problems, inefficiencies, or risks related to this testware." |

## Deprecated terms

| Deprecated term | Preferred term | Scope and reason |
|---|---|---|
| artifact, package | bundle | For the archive. "Package" remains correct for a Go package. |
| ship, shipping | publish | For making a release available. `publish_release()` performs the step. |

## Open questions

- release and version: `docs/releasing.md:8` uses "release" for the tag, the
  changelog section, and the bundle, and `src/version.py:3` uses "version" for
  the same set. A decision of the maintainers settles whether "version" names
  only the number.
```
