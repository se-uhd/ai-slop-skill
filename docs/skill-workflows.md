# Skill workflows

## `/ai-slop:review`

Without a path, the review skill looks for a LaTeX root or a PDF in the working directory, and a Markdown or plain-text draft needs an explicit path. Given a document (LaTeX, PDF, or plain text), the review skill:

1. **Loads the rule sets** that the scope calls for, each carrying its own self-check: `shared/rules-general.md` (language, restricted vocabulary, terminology, active voice, punctuation, structure, rhetorical patterns, tone), `shared/rules-scientific.md` (the "significant" caveat, verb tense by section, citation style, statistical reporting per APA/IEEE/ACM, figures and tables, threats to validity), and `shared/rules-latex.md` (LaTeX quotes, caption punctuation, cross-reference and `\citeauthor` macros, `% GROUNDING`, BibTeX). The table under [Rule sets](rule-sets.md) shows which rule sets each input loads, and `--ste` adds `shared/rules-ste.md` to any row.
2. **Walks the document section by section**, with deterministic scans for the patterns that a reader misses (Unicode glyphs, unanchored references, sentences pasted from one place into another, and, in LaTeX source, unreferenced figures and tables and lowercase, doubled, or hard-coded cross-references), recording each violation as an issue with `Rule`, `Location` (`file:line` for text source, `Section: <name>` for PDF), `Quote` (verbatim, unique within the document), and `Suggested change` (concrete replacement text).
3. **Computes cross-cutting metrics** (dash density counting em-dashes and ASCII dashes, colon and semicolon density, the combined pause-mark count, restricted-word density per paragraph, sentence-length variance, verb-tense compliance, American-vs-British spelling, the "significant" audit, citation grounding, and, with `--ste`, the STE sentence metrics) and, for LaTeX, a grounding to-do list of ungrounded `\cite{}` calls plus a reference verification against CrossRef and DBLP for hallucinated or mismatched citations.
4. **Writes `ai-slop-report.md`** in the working directory with a stable schema so that `/ai-slop:revise` can act on it.

`/ai-slop:review` does not modify the document. The report is the only output, apart from adding its name to the top-level `.gitignore` when that line is missing.

## `/ai-slop:glossary`

Run `/ai-slop:glossary` without a filename to search the working directory and
relevant subdirectories for the main document. The skill uses project
instructions, the README, build configuration, and document content to identify
the main LaTeX, PDF, Markdown, or plain-text work. It prefers editable source
over a PDF of the same document and follows the files that a LaTeX root includes. A clear
candidate is used directly, with a question only when discovery does not find a
document or leaves genuine ambiguity.

`/ai-slop:glossary` reads a paper or document, groups its terms by concept, and
creates or maintains `GLOSSARY.md` in the format of `shared/glossary-format.md`.
Each group of concepts has a table of terms with their accepted variants,
definitions, and sources. A table of words to avoid and a list of open
questions follow. Each fact is in one place, so the format has no separate
tables for variants, identifiers, or decisions. Each definition follows ISO 704
(*Terminology work: Principles and methods*): it contains the broader concept and
what sets the concept apart, without an article, and it can replace the term in
a sentence without a change in meaning. Notes hold the other information.
Definitions carry source locations and supporting passages, and an
inferred definition is marked as proposed until the authors confirm it. Existing
definitions, distinctions, accepted abbreviations, and scoped vocabulary
restrictions are preserved rather than replaced by newly extracted preferences,
and an existing glossary keeps its structure unless you ask for a conversion.

The skill also checks each term that it writes against the literature and the
standards of the field of the document. A term is established only when a
work by other authors uses the exact term for the concept. The glossary then
cites the whole sentence of that source, copied from a page that the skill
read, and the report records the date on which the skill read the page. The Source cell of each row ends with the verdict of this term
check: established, narrower, broader, not established, or unchecked. A coined
term, which no source uses for the concept, stays in the glossary only with an
argument in its row. When the client cannot search the web or read a page,
the skill marks each term as unchecked. `scripts/scan_glossary.py --term-check` lists each
Source cell that does not have the form of its verdict.

The same invocation validates the document against the glossary and writes
`ai-slop-report.md` with concrete source suggestions and questions for the author.
The check includes synonyms, conflicting meanings, undefined technical terms,
and newly invented names for concepts that already have a term. It compares
meanings in context, so a glossary does not have to enumerate every future coinage,
and the ordinary sense of a word is not automatically forbidden.
`scripts/scan_glossary.py` lists each use of a word that the glossary avoids,
and the reviewer judges each use by the scope in its row. A term of the
glossary is never a word to avoid, and the script reports a glossary that lists
one, so that a note of the term contains the distinction. With `--definitions`,
it also lists the definitions that contain their own term, define each other,
define a concept by what it is not, or hold more than one statement. The document
stays unchanged, and `/ai-slop:revise` can apply concrete source suggestions.
With `--ste`, the check also gives each key word one meaning (`T.one-meaning`),
and the glossary definitions follow the STE rules.

```text
/ai-slop:glossary
/ai-slop:glossary main.tex
/ai-slop:glossary draft.md
/ai-slop:glossary draft.md --check
/ai-slop:glossary draft.md --convert
/ai-slop:glossary paper.pdf --glossary=terminology/GLOSSARY.md
/ai-slop:glossary main.tex --ste
```

`--check` validates against an existing glossary without editing it, and
`--convert` rewrites an existing glossary into the format and its definitions
into the form of ISO 704 before the check.
`--glossary=<path>` selects a glossary instead of `GLOSSARY.md` in the working
directory. `/ai-slop:glossary` loads the general terminology rules, and only the term
check needs the web. The glossary is maintained project content,
while the generated report is ignored by git. `/ai-slop:review`, `/ai-slop:review-diff`, and
`/ai-slop:review-repo` also check terminology against the project glossary.

## `/ai-slop:glossary-repo`

`/ai-slop:glossary-repo` builds the glossary from the text of a whole
repository. It reads the same scan as `/ai-slop:review-repo` (Markdown,
plain-text, and LaTeX files, the comments and prose string literals of source
and config files, and the text of user interface templates) and searches the
code for the identifiers that name each
concept, which go in the Code column of the glossary. It sorts the directories
into defining sources, such as the README, design documents, and decision
records, and into using sources, records that keep the terms of their date,
and data. A changelog and other records supply former names for the table of
words to avoid, but they are not checked. A directory of collected data
is excluded with `--exclude=<glob>`. The term check of `/ai-slop:glossary`
applies to each term too, with standards, specifications, the documentation
of tools, books, and papers as the sources outside the repository.

The check covers the whole repository and writes `ai-slop-report.md` with
issues grouped by file. An issue on a string literal lists the tests and
documents that contain the message. A defect of the glossary itself, such as a
term that it also lists as a word to avoid or an avoided word without the
sense that the repository uses, is an issue on `GLOSSARY.md` with a suggested
change. A proposed definition is written in full, so that the authors can
confirm it as written. An identifier that uses another name is listed for
author judgment rather than renamed. `/ai-slop:revise ai-slop-report.md <file>`
applies the issues for one file.

```text
/ai-slop:glossary-repo
/ai-slop:glossary-repo --check
/ai-slop:glossary-repo --convert
/ai-slop:glossary-repo path/to/repo --exclude='data/*' --exclude='docs/archive/*'
/ai-slop:glossary-repo --ste
```

`--check` validates the repository against an existing glossary without
editing it, `--convert` rewrites the glossary into the format first,
`--glossary=<path>` selects another glossary, `--no-strings` reads
comments without string literals, and `--commits=<spec>` adds commit messages,
which the scan leaves out by default.

## `/ai-slop:review-diff`

`/ai-slop:review-diff` is a variant of `/ai-slop:review` for git-versioned documents. Instead of walking the full draft, it runs `git diff <base>` (default `HEAD`) and restricts the rule checks to the lines that you added or modified in `.tex`, `.md`, and `.txt` files. All three rule sets apply to the changed `.tex` files and the general rule set (plus the scientific rule set with `--scientific`) to the rest, so a code repository with one paper under a subdirectory still gets its Markdown changes reviewed. The output is the same `ai-slop-report.md` schema with one extra header line (`**Diff scope:** base=<ref>, files=<list>`), which lets `/ai-slop:revise` apply the suggestions unchanged.

An issue is in scope only when at least one line of its quote falls on a changed line. Pre-existing issues on untouched lines are not reported. Cross-cutting metrics that need full-document context (e.g., em-dash *density* per page, sentence-length variance over runs of three sentences) are skipped, and only newly added or modified `\cite{}` calls are checked. `/ai-slop:review-diff` requires a git working tree. Outside one, fall back to `/ai-slop:review`.

## `/ai-slop:review-repo`

`/ai-slop:review-repo` is the whole-codebase counterpart to `/ai-slop:review` and `/ai-slop:review-diff`. Instead of one document, it runs `scripts/scan_repo.py` to extract the natural-language text of the repository: every Markdown, plain-text, and LaTeX file in full, the comments, doc-comments, and prose string literals of the source and config files, and the commit messages. The script reads comments in most common languages and config formats, such as Python, Java, Go, YAML, and Dockerfile, and the `COMMENT_SPECS`/`NAME_SPECS` tables in `scan_repo.py` list them all. It then scans that prose against the general rules and writes `ai-slop-report.md` with issues grouped by file (`### <relpath>`) and by commit (`### commit <short-sha>`), plus a `**Repo scope:**` header line. Comment detection is string-aware. A `//` or `#` inside a string literal is not mistaken for a comment. A string literal on one line that reads as prose, such as an error message or a help text, is extracted with its quote characters, except in test files, whose strings are inputs and expected output. The text of user interface templates is extracted too, from HTML, Vue, and Svelte files, from the multi-line template literals of JavaScript and TypeScript, such as an inline Angular template, and from the JSX of React components: the text between the tags and the values of the attributes that users read, such as `aria-label` and `title`. Text between tags appears as `>text<` in the scan, and a short string under a key that names text, such as `label: 'Manage users'`, is extracted whatever its length. Translation catalogs in JSON, the web app manifest, and Gherkin `.feature` files are read as well. `--no-strings` turns the extraction of strings and template text off, and `--exclude=<glob>` skips the files that match a shell pattern, such as a directory of collected data. In Markdown, a fenced block with a prose format (e.g., `markdown`, `text`) as its info string is read as prose, so a quoted template is content. Other fenced code is skipped.

In a git repository the scan covers the tracked files, so `.gitignore`d build output and dependencies are excluded automatically. Outside one it walks the whole tree. In both cases it skips a denylist of vendored, build, dependency, and test-fixture directories. Generated files (a `DO NOT EDIT` or `@generated` marker on a comment line in the first ten lines, each named on stderr), lockfiles, dependency pins, and binaries are skipped. LaTeX (`.tex`) files are reviewed as prose (body and `%` comments) against the general rules. `/ai-slop:review` remains the dedicated LaTeX tool for citations, BibTeX, and section-aware checks.

Commit messages are scanned too: the subject and body of each commit, with merge commits and the standard trailer lines (`Co-authored-by`, `Signed-off-by`, ...) dropped. The default covers the most recent 200 commits. `--commits=<N>` sets another count, `--commits=all` the full history, `--commits=<range>` a git revision range (e.g., `main..HEAD` for one branch), and `--no-commits` turns it off. Pushed history is rewritten only by a deliberate repair, so issues on commit messages are advisory (a guide for future messages, or for rewording the unpushed commits on a branch) and are not something revise applies. Because the report spans many files, `/ai-slop:revise` (a one-document-at-a-time tool) does not auto-apply it. Fix each file directly, or run `/ai-slop:revise ai-slop-report.md <file>` for one file, which applies the issues under the heading for that file. This skill catches the slop that a diff review never revisits: a British spelling, an em-dash, or a stock phrase that has been in a committed comment or a commit message for many commits.

## `/ai-slop:revise`

Given a previously generated report and the source of the document (LaTeX, Markdown, or plain text), the revise skill:

1. **Parses the report**, extracting the per-section issues.
2. **Locates each `Quote` in the document** using the `Location` hint in the report to disambiguate.
3. **Applies the `Suggested change`** with one edit per issue, so each change is one diff hunk.
4. **Inserts `% GROUNDING: TODO verify <key>` stubs (LaTeX only)** after the ungrounded `\cite{}` calls listed in the grounding to-do of the report, for the author to fill, or for `/ai-slop:ground` to replace with retrieved quotes.
5. **Skips issues** with a `Quote` that cannot be located uniquely or a suggestion that would break the markup (e.g., LaTeX), with reasons logged in the summary.
6. **Skips items in "Items requiring author judgment"** (they need manual decisions).
7. **Prints a summary** of applied, skipped, and author-judgment-required issues.

`/ai-slop:revise` does not regenerate the report and does not commit. The user runs `git diff` to inspect and `git commit` to keep the changes.

## `/ai-slop:ground`

Given a LaTeX root, the ground skill fills the grounding comments that the review flags as missing:

1. **Extracts the citations** with `scripts/extract_cites.py`, which resolves the root, follows `\input` / `\include`, and emits, per cited key, the claims attributed to it in the surrounding sentences and the BibTeX metadata (title, author, year, DOI, URL) needed to find the source.
2. **Fetches each source** with one agent per cited key, chunked into small slices to stay under rate limits. Each agent retrieves the source (online, or a user-supplied local file for a paywalled article or book) and copies a short verbatim quote that supports the claim.
3. **Checks each quote against its source** with `scripts/check_quotes.py`, which re-reads the file or page that the agent named and confirms that the quote occurs in it. A quote that it cannot find is downgraded to a `TODO verify -- unverified` stub, and a source that it cannot read as text (a PDF) is handed back for the skill to check by hand.
4. **Writes the comments back** with `scripts/insert_grounding.py`, inserting `% GROUNDING: <key> -- "<quote>"` after each ungrounded `\cite{}` call and replacing any `TODO verify` stub left by `/ai-slop:revise` or an earlier run (idempotently, matching indentation).

The anti-fabrication rule is mandatory. A quote is written only when the source was actually retrieved, and the check in step 3 enforces it wherever the source is text. Otherwise the comment is `% GROUNDING: <key> -- TODO verify -- <reason>` (`paywalled`, `abstract-only`, `book`, `not-found`, `source-does-not-support`, or `unverified`), never a quote from memory. A `source-does-not-support` result is reported as an issue rather than a gap, because it flags a likely miscitation. `/ai-slop:ground` is LaTeX-only and does not commit. The user inspects the edits with `git diff`. The grounding agents search the web with the claim sentences, so text of an unpublished manuscript leaves the machine. For a draft that must stay on the machine, use local sources.

## `/ai-slop:writing`

The writing skill is a one-shot setup command for new (or existing) project repositories. With `scripts/build_writing.py`, it builds a project-local `WRITING.md` from the bundled writing rules, then creates or updates `AGENTS.md` with an instruction to read `WRITING.md`. The rule sets follow the table under [Rule sets](rule-sets.md). `--general` keeps a code repository that contains a paper to the general rule set, and `--economist` and `--ste` add their rule sets. The skill also creates a `CLAUDE.md` import of `AGENTS.md`, or preserves an existing Claude reference to the rules. An existing `AGENTS.override.md` receives the reference too, because Codex and pi read it instead of `AGENTS.md`, even when it is empty. All three clients can use the generated rules without this plugin installed and when offline.

`WRITING.md` is a starting point that you can edit freely after generation, and the skill does not keep it in sync, so the skill confirms before it overwrites an existing `WRITING.md`. The updates of the instruction files are idempotent, that is, existing instructions are preserved, and a reference that is already present is not appended again. The writing skill does not modify your content and does not commit.

Conventions specific to one project, such as a venue's structural requirements (e.g., EMSE structured abstracts), preferred terminology, or a project glossary, belong in the `AGENTS.md` of the project. A `CLAUDE.md` containing `@AGENTS.md` also loads them in Claude Code, including older versions. This repository uses that arrangement for its maintainer guidance.

## `/ai-slop:init`

`/ai-slop:init` sets up the rules for the current client across projects, so that the assistant's replies in chat, the files it edits, its code comments, and its commit messages follow the rules without a review afterward. Every session that loads the file carries all of it in its context, so by default `scripts/export_rules.py` writes the core of the rules, below an instruction to apply the rules to the text that the assistant writes or changes, and to let the writing conventions of the project itself take precedence. The core consists of the section headings of the general rule set and the name and key of each rule. The script extracts them from `shared/rules-general.md`, where the bold name of each rule states the rule and the text after its key adds the tests, the thresholds, and the exceptions. The core ends with the absolute paths of the full rule sets in the installed plugin, which an agent reads when a case is unclear, and with the review skills that apply the full rules, with the occasions on which an agent runs each one. The core comes to about 2,100 tokens, against about 15,900 for the complete general rule set (Qwen4 tokenizer, measured on 2026-12-18). `--economist` and `--ste` add the names of the rules of their rule sets, for a total of about 2,700 tokens with both flags.

`--full` writes the complete general rule set instead, for a system prompt or a claude.ai Project, where the skills are not available. With `--full`, `--economist` and `--ste` add their complete rule sets. The full file leaves out the self-check of each rule set, a restatement of the rules item by item, and has a request for the check in its opening paragraph instead. Neither file carries rules for a single genre or file format. The scientific and LaTeX rule sets belong to a paper project and stay with `/ai-slop:writing`.

In Claude Code, the default output is `~/.claude/rules/writing-rules.md`. Claude Code reads every Markdown file under `~/.claude/rules/` at launch, in every project, so the rules load without an import in any `CLAUDE.md`. A path under `.claude/rules/` in a repository loads the file in that project only, and any other path writes the file for another use, such as knowledge for a claude.ai Project or an `@<path>` import. Running the skill again replaces the file with the current rules. The skill also replaces a file from `/ai-slop:export`, its former name. It removes `ai-slop.md`, the default file up to 2026-12_rev12, when an earlier run wrote it, so that the rules do not load twice. The skill asks before replacing any other file, so keep your own additions in a separate file. The paths in the core point into the installed version of the plugin, so run the skill again after an update. The file takes effect in the next session.

In Codex, the default output is `<codex-home>/writing-rules.md`, with `CODEX_HOME` or `~/.codex` determining the home directory. After exporting successfully, the skill appends an instruction to read that file to the effective global instruction file: a nonempty `AGENTS.override.md` if present, otherwise `AGENTS.md`. It preserves existing instructions, adds the reference only once, and changes a reference to `ai-slop.md` into one to the new file. The rules stay in the export file, so the global instruction file stays small and a later run replaces the rules without touching your own instructions. See [Codex instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md). Start a new session to use the setup automatically.

In pi, the default output is `<pi-agent-dir>/writing-rules.md`, with `PI_CODING_AGENT_DIR` or `~/.pi/agent` determining the agent directory. After exporting successfully, the skill appends the same read instruction to the first global context file that pi loads from that directory: an existing `AGENTS.override.md`, which pi reads even when it is empty, then `AGENTS.md` (or `AGENTS.MD`), then `CLAUDE.md` (or `CLAUDE.MD`), and otherwise a new `AGENTS.md`. It preserves existing instructions, adds the reference only once, and changes a reference to `ai-slop.md` in the same way. The rules stay in a separate file so the global context file stays small and a later run can replace them without touching your own instructions.

An explicit output path exports the file without changing the global instructions of Codex or pi. Run init in each client to set it up there, or name the target client in the request. The skill does not change the global configuration of any other client.

`/ai-slop:writing` writes a `WRITING.md` into one project, with the rule sets that the project calls for, for co-authors to read, edit, and commit. `/ai-slop:init` writes one file for every session and replaces it on each run.

## `/ai-slop:hooks`

`/ai-slop:hooks` copies the checks into `.ai-slop/hooks/` of a project, where its hooks call them, or removes the copy with `--off`. `scripts/setup_hooks.py` copies `check_prose.py` and the scans that it imports, with the version of the plugin, and does not write a configuration of a client or of Git. The skill then names the input of `check_prose.py` for each hook, and it writes the hook commands into the hook configuration of the project and its Git hook only when the user asks. It also names the files of an earlier setup, `.ai-slop/hooks.toml` and the hooks that run `prose_hook.py`, which skip the missing script after the update. [Hooks](hooks.md) describes the inputs, the exit codes, the issues and warnings, and the hook commands for each client.
