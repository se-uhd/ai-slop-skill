# Check the document against the glossary

Reread the source against the glossary, including passages that introduce terms
absent from it. Trace each important concept across sections and check its
definition, first use, and later names. Search for known forms as fixed strings
when helpful, but read their contexts before reporting a violation.

## Deprecated terms

`find_deprecated_terms.py` lists each use of a deprecated term in the document
with the preferred term that the glossary lists. The list holds warnings, and
the Scope and reason cell of the entry determines whether a use is in the
deprecated sense. The script also names on stderr each deprecated term that is
a term of the glossary, which is a defect of the glossary (below). With `--ste`, also apply
`T.one-meaning` to the key words of the document that are not glossary terms,
and report a word that takes a second meaning.

Accepted abbreviations, ordinary inflections, and contextually clear short forms
are not unwanted synonyms. A vocabulary restriction applies to its stated sense,
not every occurrence of a word. For example, a preference for *commit history*
over *logs* in a discussion of version control does not rename runtime logs.

## Competing names

Report competing names for the same referent, a term used for conflicting
concepts, uses that contradict a definition, and technical terms that need a
definition at first use. Also inspect new compounds, renamed abstractions, and
longer paraphrases that appear to name an existing concept, even when the glossary
does not list them as synonyms. Absence from the glossary alone is not a defect,
and adding another entry must not conceal a second name for the same thing.

For a suspected synonym or new label, show the source passage that establishes
the concept and the passage that uses the competing name. Explain why they refer
to the same thing and how the change improves the reader's understanding. Keep
genuine distinctions, a clear reference to an established concept, and approved
short forms. Do not replace ordinary descriptive wording with the full preferred
term in every sentence if the reference is already clear.

Check the scope and exceptions of the entries of the table of deprecated terms
before flagging a match. Preserve quotations, attributed terminology, titles, literal identifiers,
commands, and external names, and check the surrounding author's prose instead.
When a glossary choice is only proposed, identify it as a proposed convention
in the report. Put an uncertain equivalence or a conflicting authoritative definition
under author judgment, and do not give it an automatic replacement.

## Defects of the glossary

Report a defect of the glossary itself as a violation in the glossary under
`G.distinct-synonyms`, with a suggested change of its line: a deprecated term
that is also a term leaves the table of deprecated terms while a note of the
term states the distinction, and a deprecated term without a sense that the document
uses correctly in other senses gets the deprecated sense.

Report a deficient definition as a violation in the glossary under
`G.definition-form`, with the definition rewritten in the form of the format
as the suggested change. The definition detectors list only the definitions that a pattern
marks as deficient, so apply the substitution test to the other definitions. The
Reason must name the defect and its clause of ISO 704 from the list of
deficient definitions in `../../shared/glossary-format.md`.
