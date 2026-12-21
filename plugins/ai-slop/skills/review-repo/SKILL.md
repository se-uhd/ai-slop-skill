---
name: review-repo
description: Review the natural-language text of a whole code repository for AI slop and rule violations, covering every Markdown, plain-text, and LaTeX file plus the comments, doc-comments, user-facing string literals, and UI template text of its source and config files, not just one document or a diff. Use when the user wants to audit the prose spread across a codebase (READMEs, changelogs, design docs, the comments in code and config, and the messages that the code shows). Triggers on prompts such as "scan this repo for slop", "check the prose across the codebase", "audit the comments and docs", or `/ai-slop:review-repo`. Loads the general rules by default. `--scientific` adds the scientific rule set, `--ste` adds the Simplified Technical English rule set, and `--economist` adds core Economist style advice. Writes a structured Markdown report grouped by file.
license: CC-BY-4.0
metadata:
  version: "2026-12_rev17"
  homepage: https://github.com/se-uhd/ai-slop-skill
---

# AI Slop: review-repo

This skill reviews the natural-language text spread across a whole repository, rather than a single document (`/ai-slop:review-document`) or the changed lines of one (`/ai-slop:review-diff`). It extracts every Markdown, plain-text, and LaTeX file in full, the comments, doc-comments, and prose string literals of the source and config files, and the commit messages of the repository, then checks that prose against the general rules and writes an `ai-slop-report.md` grouped by file (and by commit). It is the right mode for problems that build up over many commits and that a diff review never revisits, such as a British spelling, an em-dash, or a stock phrase in a committed comment or a commit message.

**Audience and tone.** The default user maintains a codebase and wants a review of all its prose: READMEs, changelogs, design notes, and the comments in code and config. Frame each violation as a suggestion, not as a fault of the author.

## Agentic coding tools and paths

This workflow works in Claude Code, Codex, and pi. Resolve `<skill-dir>` to the absolute directory containing this `SKILL.md`, using the skill path supplied by the agentic coding tool. Substitute that directory in every command below and keep the script path quoted. Resolve `../../shared/` and the other paths of the plugin relative to that directory, while keeping the working directory at the user's project. The workflow does not require an environment variable of one agentic coding tool.

In Claude Code, invoke `/ai-slop:review-repo`. In Codex, select the `ai-slop:review-repo` skill through `/skills` or a `$` mention. In pi, invoke `/skill:review-repo`. References to other `/ai-slop:` commands below mean the corresponding sibling skill in any agentic coding tool.

## When to use

Invoke this skill when the user:

1. Asks to check or audit the prose across a whole repository, for example, "check the repo for slop", "audit the comments and docs", or "find British spellings and tropes across the codebase".
2. Runs `/ai-slop:review-repo`, optionally with a path to the repo root, `--scientific`, `--economist`, `--ste`, a flag for commit messages (`--commits=<spec>` or `--no-commits`), `--no-strings`, and `--exclude=<glob>`.

Do not invoke for a single document (use `/ai-slop:review-document`) or for only the changed lines (use `/ai-slop:review-diff`). This skill does review the `.tex` files in a repository (as prose, against the general rules), but for the LaTeX-specific checks (e.g., citations, BibTeX, and section-aware rules) a single paper is still better served by `/ai-slop:review-document` with the dedicated LaTeX rule set.

## Inputs

The skill reviews the repository rooted at the current working directory by default.

**Repo root.** A positional path argument overrides the default (`/ai-slop:review-repo path/to/repo`). The path must be a directory.

**Scope of the reviewed text.** `scripts/extract_repo_text.py` selects the text to review (see Workflow). In a git repository it reads the tracked files and so excludes `.gitignore`d build output and dependencies automatically. Outside a git repository it walks the whole tree, and in both cases it skips a denylist of vendored, build, dependency, and test-fixture directories. The script reads Markdown, plain-text, and LaTeX files in full, including the `%` comments in a `.tex` file, and extracts the comments, the doc-comments, and the string literals that read as prose (such as messages, help texts, and labels) from source and config files. A string literal keeps its quote characters in the output. It also extracts the text of user interface templates in HTML, Vue, and Svelte files, in the multi-line template literals of JavaScript and TypeScript, and in JSX: the text between the tags, line by line, and the values of the attributes that users read, such as `aria-label` and `title`. Strings and template text are not extracted from test files, since their strings are inputs and expected output, and `--no-strings` turns their extraction off. `--exclude=<glob>` (repeatable) skips the files that match a shell pattern relative to the root, such as a directory of collected data. It also extracts the commit messages of the repository (their subject and body), dropping merge commits and the standard trailer lines such as `Co-authored-by` and `Signed-off-by`. It skips generated files (a `DO NOT EDIT` or `@generated` marker on a comment line in the first ten lines, each named on stderr), lockfiles, dependency pins, and binaries. In Markdown, the script treats a fenced block as prose when its info string names a prose format (e.g., `markdown`, `text`), so a quoted template counts as content. It skips other fenced code, YAML front matter, and indented code blocks.

**Commit message scope.** By default the extraction covers the most recent 200 commits. Pass `--commits=<N>` for a different count, `--commits=all` for the full history, `--commits=<range>` for a git revision range (for example `--commits=main..HEAD` to review just the commits on a branch before they are pushed), or `--no-commits` to skip commit messages entirely. Pushed commit history is rewritten only by a deliberate repair, so violations in commit messages are mostly advisory: a guide for future messages, or for rewording the not-yet-pushed commits on a branch with an interactive rebase. `/ai-slop:apply-review-report` does not touch commit messages.

**Rule sets.** The general rule set always loads. Pass `--scientific` to also load the research article rule set when the prose of the repository is research writing (e.g., the Markdown or LaTeX of a thesis or paper repo). `.tex` files are reviewed as prose (their body and `%` comments) against the general (and, with `--scientific`, the research article) rule set. This skill does not load the dedicated LaTeX rule set. Pass `--ste` to also load the Simplified Technical English rule set (`rules-ste.md`) for a repository with prose in STE. Pass `--economist` to also load the core Economist advice (`rules-economist.md`). Both flags can be combined, keeping the stricter STE limits (`E.precedence`).

## Workflow

1. **Resolve the repo root.** Use the path argument if given, otherwise the current working directory. Confirm that it is a directory. If not, stop and tell the user.

2. **Extract the prose of the repository.** Run `python3 "<skill-dir>/../../scripts/extract_repo_text.py" <repo-root>`, appending the flag of the user for commit messages (`--commits=<spec>` or `--no-commits`), `--no-strings`, and `--exclude=<glob>` arguments when given. Each stdout line is `<relpath>:<line>:<text>`: a Markdown, plain-text, or LaTeX line, an extracted comment, a string literal with its quote characters, a line of template text between `>` and `<`, or a commit message line. File lines come first, grouped by file and sorted. Commit messages follow under a `commit <short-sha>` pseudo-path, newest first. The script prints a one-line summary to stderr (the files with text, prose vs comment-bearing, commit messages, total lines). If stdout is empty, write an empty report (Summary: "No natural-language text found to review.") and stop. A `--commits` range that git cannot resolve stops the script with exit 2 and git's message, so report that to the user instead of writing a report with an empty commit section. The stderr summary also counts the string literals and names each file skipped as generated. The module docstring of the script documents what it extracts and its heuristic limits (how comment detection handles strings, which files count as generated, and how commit messages are selected and their trailer lines dropped).

3. **Determine which rule sets to load.** Read `../../shared/rules-general.md` always. Read `../../shared/rules-scientific.md` too when the user passed `--scientific`, `../../shared/rules-economist.md` when the user passed `--economist`, and `../../shared/rules-ste.md` when the user passed `--ste`. Do not load the dedicated LaTeX rule set (see Rule sets). Each rule set contributes its own rules and self-check. Read the applicable project `GLOSSARY.md`, or a glossary named in project instructions, before checking terminology, preserving its concept boundaries, accepted variants, and scope exceptions. Treat the deprecated terms that the glossary itself lists as reference material, not as violations in that file. When the glossary has a table of deprecated terms, run `python3 "<skill-dir>/../../scripts/find_terms_listed_as_deprecated.py" <glossary>`. Each line of its output names a term that is also a deprecated term of the glossary, so report that term under author judgment as a defect of the glossary. Then pipe the output of the extraction into `python3 "<skill-dir>/../../scripts/find_deprecated_terms.py" <glossary> --root=<repo-root>`, with `--exclude=<glob>` for the records that the glossary exempts, and judge each warning against the scope in its entry (`--counts` summarizes a long list by word). `/ai-slop:write-repo-glossary` creates a glossary for a repository that has none. The `Rule` field of a violation must carry the rule name as written in the rule set, followed by its rule ID in parentheses, as in `Default to a period instead of a semicolon (G.semicolons)`.

4. **Review file by file.** Group the output of the extraction by `<relpath>` and review each group's extracted text against the rules. Apply `G.context-first` before reporting a warning as a violation: read the surrounding context, identify the function of the sentence, and require a concrete benefit from the proposed edit. Word matches and counts are not violations by themselves. Preserve purpose, distinctions, logical relations, scope, emphasis, and voice. Read the source around extracted passages to assess continuity across sentences and paragraphs under `G.connected-prose`. Review the `commit <short-sha>` groups the same way as files. Take one group at a time and record only confirmed violations. For each violation record:
   - The rule name with its rule ID, as in `Default to a period instead of a semicolon (G.semicolons)`.
   - The location (`<relpath>:<line>`, or `commit <short-sha>:<line>` for a commit message).
   - A short verbatim quote of the offending text. The extraction strips comment markers, so read the file at that line when an exact quote matters. For a commit message use `git show <short-sha>`.
   - A concrete suggested replacement.
   - A **Reason** explaining the problem in context and the benefit of the replacement, or naming the explicit convention being corrected.

   When unsure whether a flagged line is prose or code that the extractor emitted by accident, open the file for context and drop the violation if it is not natural language.

   A suggested change to a string literal changes what the program prints, and tests or documentation can quote the message, so its Reason must name the places that quote it. In STE mode, a string literal is a literal string under `T.literals`, so the STE rules do not rewrite it, and the other rule sets still apply.

   In STE mode, list a sentence that an STE rewrite would weaken under **Items requiring author judgment** instead of reporting it, as described in `../review-document/references/optional-rule-sets.md`.

   With `--economist`, apply the Economist pass in `../review-document/references/optional-rule-sets.md` to the extracted prose. Keep research and project conventions and the stricter STE limits when selected (`E.precedence`). Cite the rule IDs with `E.` for confirmed violations, combine overlapping edits, and put unresolved facts under author judgment. Name the selected optional rule sets in the report Summary and apply them to report prose too. Economist mode alone does not add STE metrics or change which files or commits are reviewed.

5. **Cross-cutting metrics, repo-wide.** Compute the following metrics over the extracted text and report raw counts with locations, since per-page densities do not apply to a repository. Run each detector below as `python3 "<skill-dir>/../../scripts/<detector>.py" <file> [<file> ...]` over the Markdown, plain-text, and LaTeX files that the extraction listed:
   - Glyphs and dashes, from the glyph and dash detectors that `../review-document/references/metrics.md` lists (`find_em_dash_glyphs.py`, `find_non_ascii_glyphs.py`, and `find_em_dashes.py`). Take the counts from the detectors, and treat the findings as in that file.
   - Reference warnings, from the reference detectors that `../review-document/references/metrics.md` lists (`find_sentence_initial_pronouns.py`, `find_quantifiers_used_as_pronouns.py`, `find_summarizing_nouns.py`, `find_stand_ins.py`, and `find_no_plus_noun_phrases.py`), with the findings tested per the **Reference** rules and `G.no-plus-noun` as in that file.
   - American-vs-British spelling, which code comments often mix.
   - Restricted-word occurrences.
   - The "significant" audit and verb tense, when the scientific rule set is in scope.
   - Repeated sentences, from `find_repeated_sentences.py`, with the findings tested per **Refer back instead of repeating** (`G.refer-back`) as `../review-document/references/metrics.md` describes. The detector compares sentences within one file, not across files.
   - STE sentence warnings (STE mode only), from `find_long_sentences.py`, `find_consecutive_sentences_of_similar_length.py`, `find_passive_verbs.py`, and `find_nominalizations.py`, with the findings tested as described in `../review-document/references/metrics.md`.

   A single punctuation mark that is the wrong choice (a semicolon joining two independent clauses, an em-dash standing in for a period, a colon used as a generic mid-sentence pause) is a violation of its file under step 4. Read comments and commit messages for the same rules without the detectors.

6. **Write the report.** Save `ai-slop-report.md` in the working directory. It is a generated artifact and must never be committed, so resolve the repository root with `git rev-parse --show-toplevel` and add the report name to the top-level `.gitignore` if the name is not already in that file. Then run `python3 "<skill-dir>/../../scripts/fix_markdown.py" ai-slop-report.md` and iterate up to three times exactly as in `/ai-slop:review-document` step 6, then read the file back and echo it verbatim. Use the report template in `../review-document/references/report-template.md` with `### <relpath>` headings under "Violations by file" in place of section names, and one extra header line under `**Reviewed:**`:

   ```text
   **Repo scope:** root=<repo root>, files=<N reviewed>, commits=<N reviewed>, prose lines=<N>
   ```

   The Summary should state that the review covered the Markdown, plain-text, LaTeX, code/config comments, string literals, template text, and commit messages in the repository, and name what the extraction skipped (generated files, binaries, vendored directories, excluded paths, the strings and templates of test files, merge commits, and trailer lines). When there are violations in commit messages, note that they are advisory, since pushed history is rewritten only by a deliberate repair.

7. **Stop after the report.** Do not modify the repository. `/ai-slop:apply-review-report` operates on one document at a time, so a repo-wide report is not auto-applied. The user fixes each file directly, or runs `/ai-slop:apply-review-report ai-slop-report.md <file>` for one file, which applies the violations under the `### <relpath>` heading for that file. Violations under a `### commit <sha>` heading do not name a file and are never applied.

## Report template

Identical to `/ai-slop:review-document` (same `Rule` / `Location` / `Quote` / `Suggested change` schema), with `### <relpath>` headings under "Violations by file" instead of section names, and the extra `**Repo scope:**` header line from step 6. See `../review-document/references/report-template.md` for the full template.

## Files of the plugin

- `../../shared/rules-general.md`, `../../shared/rules-scientific.md`, `../../shared/rules-economist.md`, and `../../shared/rules-ste.md` are the rule sets that this skill can load (the LaTeX rule set never applies here).
- `../../scripts/extract_repo_text.py` extracts the natural-language text of the repository, `../../scripts/find_terms_listed_as_deprecated.py` lists each term of a project glossary that is also one of its deprecated terms, and `../../scripts/find_deprecated_terms.py` lists the uses of the deprecated terms of the glossary. The detectors of step 5 are in `../review-document/references/metrics.md`, and `../../scripts/fix_markdown.py` fixes and lints the report. Their module docstrings document inputs, outputs, exit codes, and known limitations.

## Constraints

- **Do not modify the repository.** Write only `ai-slop-report.md` in the working directory, plus the report name in the top-level `.gitignore` when that line is missing (step 6).
- **Quote verbatim.** Quote the actual text of the file, not the marker-stripped line of the extraction, so that a reader can find it.
- **Code is not prose.** The extractor is heuristic. If a flagged line is code that the extractor emitted by accident, drop the violation rather than rewriting code.
- **Do not change git state.** The skill reads files and writes the report. Never run `git add`, `git stash`, `git commit`, or any other state-changing git command.
