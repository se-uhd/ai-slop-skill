# Establish the concepts of the repository

Read `../../shared/rules-general.md`, especially `G.one-term`,
`G.define-once`, `G.distinct-synonyms`, `G.definition-form`, `G.no-coinages`,
`G.no-figurative-language`, and `G.context-first`, and read
`../../shared/glossary-format.md`. With `--ste`,
also read `../../shared/rules-ste.md`. Check only terminology, and do
not audit unrelated style. Existing project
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
