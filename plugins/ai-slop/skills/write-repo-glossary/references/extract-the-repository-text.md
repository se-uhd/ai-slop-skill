# Extract the text of the repository

`/ai-slop:write-repo-glossary`, `/ai-slop:check-repo-glossary`, and
`/ai-slop:convert-repo-glossary` read the text of a repository as this file
describes.

## Run the extraction

Run `python3 "<skill-dir>/../../scripts/extract_repo_text.py" <root> --no-commits`,
or with the user's `--commits=<spec>` in place of `--no-commits`, and append
the user's `--exclude` and `--no-strings` arguments. Each stdout line is
`<relpath>:<line>:<text>`. The extraction covers the tracked files, reads
Markdown, plain text, and LaTeX in full, and extracts the comments,
doc-comments, and prose string literals of source and config files and the
text of user interface templates, in HTML files, in the template literals of
JavaScript and TypeScript, and in JSX. Text between tags appears as `>text<`,
and a string literal or attribute value keeps its quote characters, which
tells both from a comment. Short strings under keys that name text, such as
`label: 'Manage users'`, are included too, so the labels of the interface
reach the check. The module docstring of the script documents what it skips,
such as generated files, test strings, vendored directories, and binaries.
Save the output to a file in the scratchpad or a temporary directory and read
it from there.

## Sort the directories

Before reading the lines, list the directories with their line counts, for
example with `cut -d: -f1 <extracted-text> | sed 's|/[^/]*$||' | sort | uniq -c`.
Sort the directories into the following kinds:

- **Defining sources** state what the terms mean: the README files, the
  project instructions (`AGENTS.md`, `CLAUDE.md`), design documents,
  specifications, current decision records, a codebook, the main manuscript of
  a paper, and the docstrings of the main modules. Read in full the parts that
  describe the product, its concepts, and its terms, and search the parts on
  building, deployment, and tooling for the terms.
- **Using sources** use the terms: the other documentation, code comments,
  user-facing strings, scripts, and tests. Read them from the extracted text,
  one directory at a time, and keep a running list of concepts and names.
- **Records** keep the terms of their date: a changelog, dated notes, logs,
  release notes, decision records that describe a past state, and commit
  messages. Their former names help fill the table of deprecated terms. Do
  not change the records. Name them in the scope paragraph of the glossary.
- **Data** is text that the project stores but did not write as its own prose,
  such as collected documents, transcripts, datasets, fixtures, and the full
  texts of reviewed papers. Run the extraction again with an `--exclude`
  pattern for each data directory, and name the exclusion in the scope
  paragraph. If it is unclear whether a large directory is data or project
  prose, ask the user.

Sort a directory by what it holds, not by its name. A module named `data/`
that holds source code is a using source. When the using sources are too large
to read in one pass, as a guide more than about 5,000 extracted lines, read
them through searches instead: the warnings that `find_deprecated_terms.py`
lists and a search of the extracted text for the names, variants, and likely
competing names of each concept. The report must list the directories read in
full and those covered by searches.
