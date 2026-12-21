# Find the main document

`/ai-slop:write-glossary`, `/ai-slop:check-glossary`, and
`/ai-slop:convert-glossary` read one document. When the user does not name it,
find it with the steps below. Once you find one clear document, read it and
continue without asking the user to supply a filename.

## Select the document

List the documents that could be the main document, including LaTeX sources, PDFs, Markdown, and
plain text. Examine project instructions, the README, and build
configuration for pointers to the main manuscript or document. Search relevant
subdirectories, such as `paper/`, `manuscript/`, or `docs/`, when the root directory
does not contain it. Use filenames, titles, and document structure to distinguish
the main work from supporting material, and read enough context to make the
selection.

For LaTeX, run `python3 "<skill-dir>/../../scripts/find_latex_root.py"` to identify
the possible roots. Treat the returned path or list of paths as evidence alongside
the project context, and inspect alternatives when several manuscripts are
present. Select the root that builds the main manuscript, then follow its
`\input{}` and `\include{}` files as part of reading it. Prefer editable source,
including Markdown or plain text, over a generated PDF of the same work.

Do not mistake `GLOSSARY.md`, `WRITING.md`, instruction files, review reports,
bibliographies, vendored examples, archived drafts, or downloaded literature for
the main document. A README can be the main document when it contains the
primary exposition of the project rather than just instructions for building a paper.
A sole PDF could be the main work, but it is not proof of it. Ask the user
only if this search does not find a document or several documents remain
plausible without a clear basis for selecting one. Record the selected document
and the files actually read in the scope of the glossary and the report.

## Read the document

Read the full document before establishing its concepts. For LaTeX, follow
`\input{}` and `\include{}` inside the project tree, and examine the prose in
tables and captions as well as the body. For PDF, extract text with an available
tool and retain page or section locations. If extraction is unavailable or
incomplete, report that limit instead of claiming to have checked unseen text.
