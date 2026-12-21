---
name: write-glossary
description: Write or update GLOSSARY.md for a document, and check the terminology of the document against it. Use when the user asks for a glossary of a paper or document, proposed definitions, or a check that the literature of a field uses each term. Checks each term against the literature and the standards of the field of the document. Flags competing names, conflicting meanings, undefined terms, and newly invented labels for existing concepts. Supports LaTeX, PDF, Markdown, and plain text, and finds the main document when no filename is supplied. Writes a glossary and a terminology report. --ste adds the Simplified Technical English rule set. Does not rewrite the document. To check a document against its glossary without changing the glossary, use check-glossary. To convert an existing glossary to the format of the plugin, use convert-glossary. For the text of a whole repository, use write-repo-glossary.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev16"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: write-glossary

This skill reads a document to establish its concepts, writes one term for
each concept in a glossary with a definition, and checks which terms the
document uses for those concepts. The glossary is a maintained project
document, and the terminology report records suggestions for revising the
source. Preserve distinctions that matter to the argument of the author, and
preserve their explanation in connected prose.

## Agentic coding tools and paths

Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using
the path supplied by the agentic coding tool. Resolve the files of the plugin relative to that directory,
while keeping the working directory at the user's project. Quote script paths
and do not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:write-glossary`. In pi, invoke
`/skill:write-glossary`. In other agentic coding tools with Agent Skills, select the
`ai-slop:write-glossary` skill. Sibling command names below refer to their
skill entries as well.

## Inputs and outputs

The optional positional argument names a `.tex`, `.pdf`, `.md`, or plain-text
document. When it is omitted, find the main document as step 1 describes. The
default glossary is `GLOSSARY.md` in the working directory. A
`--glossary=<path>` argument selects another path, resolved from that
directory. `--ste` loads the Simplified Technical English rule set.

The skill writes the glossary and `ai-slop-report.md`, and the source document
stays unchanged. To check a document against its glossary without changing
the glossary, use `/ai-slop:check-glossary`. For the documentation, code
comments, and messages of a whole repository, use
`/ai-slop:write-repo-glossary`.

## Workflow

1. **Find and read the main document.** Read
   `references/find-the-main-document.md` and follow it.

2. **Establish the concepts.** Read `references/establish-the-concepts.md`
   and follow it. Read any existing glossary before extracting terms.

3. **Write or maintain the glossary.** Prefer a term of the existing glossary,
   then the term of an explicit definition in the document, then the
   predominant term of the author for the same concept. The term check of step
   4 then shows whether the field uses the term. Do not invent a new label to
   replace several existing labels. A preference inferred from usage is a
   proposal. Do not silently replace an existing definition when a later
   passage disagrees with it. Record the disagreement in the report.

   Write the glossary in the format of `../../shared/glossary-format.md`.
   Leave out the Code column unless the document uses identifiers for
   concepts, as the documentation of a library does. Each entry must
   give a concise definition and a Source cell in the form of the format, with
   the verdict of the term check. Mark a definition as proposed ("Proposed,"
   at the start of the Source cell) unless the source explicitly supplies it,
   and state any uncertainty that affects its scope. Write each definition in
   the form that the format describes, following `G.definition-form`: the
   superordinate concept without an article, the delimiting characteristics,
   and notes for the rest. A definition and its notes must preserve what
   counts as an instance, what it excludes, and how it differs from
   neighboring concepts, without adding facts that the source does not give.
   Apply the substitution test to each definition: put it in place of the term
   in a sentence of the document, and revise it when the meaning changes. With
   `--ste`, write the definitions, the notes, the scope paragraph, and the
   reasons in the table of deprecated terms in STE.

   An existing glossary must keep its structure, its definitions, and the
   edits of its authors. Add inferred entries to the matching section with
   "Proposed," in the Source cell, and leave established entries intact. Keep
   uncertain synonym groups and missing information under open questions
   instead of adding each competing name as a new accepted concept. When the
   user asks to convert the glossary to the format, point to
   `/ai-slop:convert-glossary`.

4. **Run the term check.** Read `references/run-the-term-check.md` and follow
   it for each term that the run writes or adds. Then run each term-check detector
   as `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_unknown_verdicts.py`, `find_verdicts_without_evidence.py`,
   `find_quotes_without_the_term.py`, and `find_coined_label_mismatches.py`.

5. **Check the glossary.** Never list a term of the glossary as deprecated.
   Run `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`.
   Each finding of the detector names a deprecated term that matches a term or a
   variant of one. Remove each such term from the table of deprecated terms and
   state the distinction in a note of the term, as
   `../../shared/glossary-format.md` requires, in an existing glossary too.
   Then run each definition detector as
   `python3 "<skill-dir>/../../scripts/<detector>.py" <glossary>`:
   `find_leading_articles.py`, `find_definitions_with_several_sentences.py`,
   `find_circular_definitions.py`, and `find_negative_definitions.py`. They
   list the definitions that a pattern marks as deficient, such as a
   definition that contains its term or two definitions that use each other's
   term. Revise each listed definition that you added or changed, unless the
   exception of its kind applies, and report the others as step 6 describes.

6. **Check the document.** When the glossary lists deprecated terms, run
   `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> <file> ...`
   over the document and the files that it includes, or over a text
   extraction of a PDF. Then read `references/check-the-document.md` and
   follow it.

7. **Write the report.** Read `references/write-the-report.md` and follow it,
   with the glossary status `created` or `updated`.

## Files of the plugin

- `../../shared/glossary-format.md` defines the format of the glossary and
  the term check.
- `../../shared/rules-general.md` and, with `--ste`, `../../shared/rules-ste.md`
  hold the terminology rules.
- `references/` holds the steps that `/ai-slop:check-glossary` and
  `/ai-slop:convert-glossary` share with this skill.
- `../../scripts/` holds the scripts of the steps. Inputs, outputs, exit
  codes, and limitations are in their module docstrings.
