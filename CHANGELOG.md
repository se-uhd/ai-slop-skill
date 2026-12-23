# Changelog

Notable changes to the ai-slop plugin. The plugin uses CalVer and numbers the releases of a month (`YYYY-0M_revN`), as the README section "Versioning" describes. Every release is also a git tag. Only the git tags record the releases before `2026-06_rev13`.

## [2026-12_rev19] - 2026-12-23

### Added

- The new key `bullets.maxWords` of `.ai-slop/commit-format.json` sets the maximum number of words in a bullet. `check_commit_format.py` splits all the lines of a bullet at whitespace to count its words. The hyphen at the start of the bullet is not a word. Without the key, a bullet can have any number of words.
- With the new key `summary` of `.ai-slop/commit-format.json`, a commit summary can come before the bullets. A commit summary is one sentence that describes the whole change, ends with a period, and has a blank line after it. By default, the commit summary has at most 25 words on at most 2 lines, and `"summary": {"maxWords": 30}` changes one of these limits. Without the key, the bullets must follow the blank line after the subject, as before.
- `GLOSSARY.md` defines the term *commit summary* for the sentence before the bullets of a commit message.
- In `bullets`, the value `null` for `max` or `maxLines` now removes the limit, the same as for `maxWords`. Before, the script stopped with a Python traceback on such a value.
- The new helper script `check_commit_range.py` checks the commit messages of a revision range, such as `origin/main..HEAD`, in the format of `check_commit_format.py`. The script reads `.ai-slop/commit-format.json` at the root of the repository or the file that `--config` names. It skips merges and the commits by Dependabot and other GitHub bots, and it rejects a subject for a fixup, a squash, or an amend. The CI of a project can run the script on the commits of a pull request.

### Changed

- `check_commit_format.py` accepts a message with a subject that Git writes for a revert, such as `Revert "feat: add a cache"`, and does not check the rest of the message. The Git hook also accepts a subject for a fixup, a squash, or an amend, such as `fixup! feat: add a cache`. A range check rejects such a subject, because the author must squash the commit before a merge. Before, the script rejected each of these subjects.
- A trailer can now also start with `BREAKING CHANGE`, and `#` can follow its token, as in `Refs #12`. Conventional Commits 1.0.0 defines both forms for a footer. Before, the script reported such a line in the last paragraph as a line of the body.
- `/ai-slop:install-lint-hooks` also copies `check_commit_range.py` into `.ai-slop/`. The skill then proposes a step for the CI of the project that runs the copy on the commits of a pull request.
- `/ai-slop:remove-lint-hooks` also deletes `.ai-slop/check_commit_range.py`. The skill names each file that still calls the copy, such as a CI workflow.
- `scripts/check_commit_range.py` of this repository now uses the functions of the plugin version, so it also skips the commits by other GitHub bots. The script adds only the skip of the commits up to the tag `2026-11_rev9` and the skills as scopes.
- `/ai-slop:apply-review-report` also fixes the findings of `/ai-slop:check-repo-glossary`, whose report has the header line `**Glossary:**`. The skill edits one file at a time. It also corrects the defects of `GLOSSARY.md` that the report names, runs the glossary detectors after each change of the glossary, and undoes a change that adds a finding. A proposed entry, a proposed term, or the rename of an identifier changes a file only when the user decides it.
- In `GLOSSARY.md`, the Code and Source cells name the parts of code-slop 2026-12_rev7. For example, the entry for *vendored copy* names `install-vendored-copy` and not `vendor`, and the entry for *baseline* names `code-slop-baseline.csv`. code-slop 2026-12_rev7 does not check prose or the format of commit messages. Thus the entries for *writing rule*, *genre*, *message*, *passage*, *trope catalog*, and *commit summary* do not name a part of code-slop.
- The scope paragraph of `GLOSSARY.md` does not name the copy of the rules of ai-slop in `plugins/code-slop/rules/ai-slop/`. code-slop 2026-12_rev7 does not contain this copy.
- In `GLOSSARY.md`, the definitions of *push guard*, *launcher*, *wrapper script*, *hook command*, *suppression comment*, and *rule ID* describe the parts of code-slop 2026-12_rev7. For example, the push guard refuses a call and does not ask the user, and the reason of a suppression comment must contain a letter.
- In `GLOSSARY.md`, the term *follow-up* replaces "verification pass" for the review of a round of fixes, and the table of deprecated terms lists "verification pass". Wiegers (1995) names this step of an inspection a follow-up, and code-slop names the review type `follow-up`. Neither repository uses "verification pass" now.

### Removed

- `GLOSSARY.md` does not define *hook dispatcher*, *Stop guard*, *run ID*, and *deferred work*. code-slop 2026-12_rev7 removes these parts, and neither repository uses the terms. The deprecated term "work for later" stays in the table of deprecated terms.

### Fixed

- `check_commit_format.py` now uses the default of each key that an object in `bullets` does not have, such as `"maxLines": 2` for `{"max": 3}`. Before, the script stopped with a Python traceback when it read the missing key. A value of `bullets` or `summary` that is neither an object nor `null` now gives exit code 2 and a message.
- In `GLOSSARY.md`, the note of *release tag* says that the release tags from 2026-12_rev17 on are annotated and not signed. Before, the note said that the release tags of ai-slop are signed.
- The README section "Versioning" and `docs/maintainer-notes.md` give nineteen places of the version string, and the README names `plugins/ai-slop/.codex-plugin/plugin.json` among them. Before, both gave eighteen places, and the README did not name the manifest for Codex.

## [2026-12_rev18] - 2026-12-22

### Added

- After each edit, a hook of the plugin adds this prompt to the result of the edit: "Check the text that you just wrote against the writing rules in `<path>`. Change only the sentences that break a rule." `<path>` is the `WRITING.md` of the project or the global `writing-rules.md` of the agentic coding tool. Without one of these files, the hook does nothing.
- Before a commit or a post, a hook of the plugin blocks the shell command once with the same prompt. The hook matches `git commit` and the commands of `gh` and `glab` that post a text. The next such command of the session within 10 minutes passes. Claude Code reads the hooks from `hooks/hooks.json`, Codex from `hooks/codex-hooks.json`, and pi from the extension `pi/writing-rules-hooks.ts`.
- The new manifest `plugins/ai-slop/.codex-plugin/plugin.json` names the skills and the hooks for Codex. Codex runs the hooks after the user trusts them with `/hooks`. The pi package names the extension with the hooks under `pi.extensions` of `package.json`.
- In a project with the file `.ai-slop/markdown-lint.json`, a hook of the plugin runs the Markdown linter after each edit of a Markdown file. The file is the configuration of PyMarkdown, such as `{}` for the defaults. The agent gets the findings and fixes the file.
- The new rule **Check the wording against GLOSSARY.md in the working directory** (`G.project-glossary`) is part of the core of the writing rules. The rule asks the agent to read the `GLOSSARY.md` of the working directory before it writes. The agent then uses the terms of the glossary and writes the preferred term in place of a deprecated term.
- The new directory `docs/adr/` holds an architecture decision record (ADR) for each hook. Two more ADRs record the removal of the runners and of the rules for glyphs.

### Changed

- `/ai-slop:install-hooks` is now `/ai-slop:install-lint-hooks`, and it turns on the Markdown linter and the check of the commit format in one project. For the commit format, the skill copies `check_commit_format.py` into `.ai-slop/` and writes the format into `.ai-slop/commit-format.json`. Then it adds a call of the copy to the Git hook `commit-msg`.
- `/ai-slop:remove-hooks` is now `/ai-slop:remove-lint-hooks`, and it turns off the Markdown linter and the check of the commit format. The skill also removes the hook commands and the runners that earlier releases wrote into `.ai-slop/hooks/`.
- `check_commit_format.py` moves from `scripts/` of the repository into the plugin. The script reads the format of a project from `.ai-slop/commit-format.json`, and each setting is optional. The defaults are the format of ai-slop-skill, and the file of this repository adds its scopes and the subject of a release.
- The test of **Reserve em-dashes for interruptions and appositives that need setting off** (`G.em-dashes`) now applies to each mark for a dash. The marks are the glyph `—`, `--`, a spaced hyphen, and `---` in LaTeX. `find_em_dashes.py` reports the glyph as the new kind `em-dash`. Thus the dash density of a review counts the glyph and `--` together.
- After an edit, the hooks of this repository now run only the Markdown checks of the repository. The Git hook checks only the commit format. The hooks that remind the agent of the writing rules come from the installed plugin.
- In `GLOSSARY.md`, the entries for *runner*, *scan*, *finding*, *error*, and *warning* do not name the removed scripts of ai-slop. The table of deprecated terms does not contain `→`.

### Removed

- This release removes the runners `scan_files.py`, `scan_inserted_text.py`, `scan_commit_message.py`, `scan_text.py`, and `scan_posted_texts.py`. The release also removes `run_scans.py`, `parse_shell_command.py`, `copy_runners.py`, and `remove_runners.py`. The runners applied only the detectors to the texts of an agent, and only a glyph blocked an action. In a project with `.ai-slop/hooks/`, run `/ai-slop:remove-lint-hooks` to remove the old hook commands.
- This release removes the rules **Type dashes in their ASCII form in source** (`G.em-dash-glyphs`) and **Type arrows, quotes, and ellipses in ASCII** (`G.ascii-glyphs`). The release also removes their detectors `find_em_dash_glyphs.py` and `find_non_ascii_glyphs.py`. A person types these glyphs, and a word processor inserts them, so a glyph does not mark AI slop.

## [2026-12_rev17] - 2026-12-21

### Changed

- `GLOSSARY.md` is now the glossary of ai-slop-skill and code-slop-skill, and each term has one meaning in the two repositories. The prose of ai-slop-skill does not use a deprecated term in any sense. The original of the file is in ai-slop-skill, and a later release of code-slop-skill copies it byte for byte.
- In the prose, *agentic coding tool* replaces "agent client", *rule ID* replaces "rule key", and *detector* replaces "scan script". A *runner* runs scans. A *scan* is a check with a set of detectors, and its *findings* are *errors* or *warnings*. A review report lists *violations*.
- `/ai-slop:copy-scans` and `/ai-slop:write-hook-commands` are now one skill, `/ai-slop:install-hooks`. The skill copies the runners and the detectors into `.ai-slop/hooks/` and then writes the hook commands for the agentic coding tools that the user names. A run after an update of the plugin replaces the copy and keeps the hook commands. Without a named agentic coding tool, the skill updates only the copy of a project that has hook commands.
- `/ai-slop:remove-scans` is now `/ai-slop:remove-hooks`. The skill removes the hook commands that call `.ai-slop/hooks/` first and then the copy. Before this release, the skill removed only the copy, and the hook commands then called runners that did not exist.
- `copy_scans.py` is now `copy_runners.py`, and `remove_scans.py` is now `remove_runners.py`. When Git ignores the copy, `copy_runners.py` prints a note. Before this release, the script printed a warning, but *warning* now names only a finding of a scan. Run `/ai-slop:install-hooks` again to replace the copy in a project.
- The headings of the review report have "Violations" and "Violation" in place of "Issues" and "Issue", such as `## Violations by section` and `#### Violation <N>`. `/ai-slop:apply-review-report` and `check_schema.py` also accept the old headings.
- The runners give the label `error` to a finding that fails the scan, and their summary has the form "N error(s) and M warning(s)". Before this release, the label was `issue`.
- The summary line of a detector counts findings, such as `scanned 2 file(s); 3 finding(s) [em-dash-glyph=3]`. Before this release, the summary line counted "row(s)".
- A message of a script starts with the name of the script and not with "error:". `check_bib_fields.py` counts the entries "with missing fields", and not "missing-field issue(s)".
- The file that `/ai-slop:install-global-writing-rules` writes has the words "rule ID" and "criteria". Before this release, the file had "key" and "tests".
- The self-check items of the rule sets start with "Look for" and not with "Scan for", because *scan* now has the meaning of the glossary.
- In `shared/glossary-format.md`, a coined term is a term that authors outside the project do not use. The template of a Source cell for a coined term starts with "the sources read in the search". The scope paragraph of a glossary lists the genres that the glossary covers, and the check reads the exceptions from this paragraph.
- An *entry* is now the part of a glossary that holds one term. The glossary skills, `shared/glossary-format.md`, and the glossary detectors use this word and not *row*. A *row* is now only a row of a table.
- To meet a length limit, `AGENTS.md` and `scripts/check_markdown_limits.py` now tell the maintainer to condense the text. Its meaning must not change. The text must not get new AI slop, and only important but peripheral information can move to a separate file. Earlier, they said to move text instead of cutting it.
- The table of restricted words in `shared/rules-general.md` shows each word in italics, because the table mentions the words and does not use them.
- The docstrings, the comments, and the Markdown files do not have a *whose* clause on a thing. The smoke tests have new names, such as `test_rule_ids_unique_and_resolvable`.
- The plugin has 15 skills, so 18 version strings must agree.

## [2026-12_rev16] - 2026-12-20

### Changed

- The file that `/ai-slop:install-global-writing-rules` writes has a new instruction for commit messages. The agent must run the check of a commit message in a command of its own and judge each warning before it runs `git commit`. A warning does not stop a chained commit, so the agent can otherwise read the warning after the commit.
- `_vendor/` comes from pymarkdown-skill 0.5.1, with PyYAML 6.0.5 and wcwidth 0.9.6. PyMarkdown stays at 0.9.40, because 0.9.43 still reports md029 on some correctly numbered ordered lists.

## [2026-12_rev15] - 2026-12-20

### Added

- `/ai-slop:check-glossary` checks a `GLOSSARY.md` and the terms of a document without a change to either file. `/ai-slop:convert-glossary` converts a glossary to the format of `shared/glossary-format.md`. Before this release, `/ai-slop:glossary --check` and `/ai-slop:glossary --convert` did these tasks.
- `/ai-slop:check-repo-glossary` and `/ai-slop:convert-repo-glossary` do the same tasks for the glossary of a repository. Before this release, the options `--check` and `--convert` of `/ai-slop:glossary-repo` did these tasks.
- `/ai-slop:remove-scans` removes the copy of the scans from a project and names the files that still call `.ai-slop/hooks/`. Before this release, `/ai-slop:hooks --off` removed the copy.
- `/ai-slop:write-hook-commands` writes the hook commands that call the runners of a project, in the format of the agent client that the user names. Before this release, step 3 of `/ai-slop:hooks` wrote them on request.
- `print_rows.py` holds the command-line part of each `find_*.py` scan: the files, the rows, the summary, and the exit code. All scans now print the same summary line, such as `scanned 2 file(s); 3 row(s) [em-dash-glyph=3]`.
- `run_scans.py` holds the code that the runners share. It runs the scans on a text and sorts each row into an issue or a warning.
- `detect_verbs.py` holds the verb lists of `find_sentence_initial_pronouns.py` and `find_quantifiers_used_as_pronouns.py`. It also tells if a word agrees as a verb with the pronoun before it.
- `read_lines_outside_code.py` gives the lines outside fenced code blocks, LaTeX verbatim environments, and LaTeX comments. The glyph scans and the pronoun scans use it.
- `read_latex_sources.py` reads a LaTeX root with its `\input` files and gives the labels and the references. The cross-reference scans use it.
- `GLOSSARY.md` defines the term "runner" for a script that runs the scans on one kind of input. The row "scan" now defines a script that lists the places of one pattern, with the code `find_*.py`.
- `GLOSSARY.md` defines the term "deprecated term" in place of the row "words to avoid", with the definition of the JATS term status "non-preferred" as its source.
- `test_skill_commands_from_another_project` also reads the files in the `references/` directory of each skill. The test fails when a reference file names a script that does not exist.

### Changed

- Each skill, script, pi extension, and workflow now has a name of a verb and its object, such as `review-document` or `find_em_dash_glyphs.py`. A script with options for different tasks is now one script for each task. A call of an old name fails as a call of an unknown name.
- These skills have new names: `review` is `review-document`, `revise` is `apply-review-report`, and `ground` is `ground-citations`. Also, `init` is `install-global-writing-rules`, and `writing` is `install-project-writing-rules`.
- `/ai-slop:glossary` is `/ai-slop:write-glossary`, and `/ai-slop:glossary-repo` is `/ai-slop:write-repo-glossary`. Each skill keeps the steps that write a glossary, and the files in its `references/` directory have the names of the steps, such as `run-the-term-check.md`. The check skills and the convert skills read these files.
- `/ai-slop:hooks` is `/ai-slop:copy-scans`. The skill only copies the scans and the runners into `.ai-slop/hooks/` of a project.
- `check_prose.py` is now five runners. `scan_files.py` replaces a call with files, `scan_inserted_text.py` replaces `--inserted`, and `scan_commit_message.py` replaces `--message`. `scan_text.py` replaces `--text`, and `scan_posted_texts.py` replaces `--shell-command`.
- `scan_glyphs.py` is now `find_em_dash_glyphs.py`, `find_non_ascii_glyphs.py`, and `find_em_dashes.py`. The code of the scans spells each glyph as an escape sequence, so the hook commands after an edit do not exclude a file now.
- `scan_reference.py` is now five scans: `find_sentence_initial_pronouns.py`, `find_quantifiers_used_as_pronouns.py`, `find_summarizing_nouns.py`, `find_stand_ins.py`, and `find_no_plus_noun_phrases.py`.
- `scan_sentences.py` is now the four STE scans `find_long_sentences.py`, `find_consecutive_sentences_of_similar_length.py`, `find_passive_verbs.py`, and `find_nominalizations.py`. The module `split_sentences.py` keeps the split of paragraphs into sentences and the word counts.
- `scan_crossrefs.py` is now `find_unreferenced_figures_and_tables.py`, `find_lowercase_cross_references.py`, and `find_hard_coded_cross_references.py`.
- `scan_glossary.py` is now ten scripts. `find_deprecated_terms.py` finds the uses of the deprecated terms and keeps `--counts`. Four definition scans replace `--definitions`, such as `find_circular_definitions.py`, and four term-check scans replace `--term-check`, such as `find_unknown_verdicts.py`.
- `find_terms_listed_as_deprecated.py` replaces `scan_glossary.py --lint`. The scan prints a row for each term that the glossary also lists as deprecated, at the line that lists it, and exits with 0. Before this release, `--lint` named the term in a message and exited with 1.
- `parse_glossary.py` now parses the tables of a `GLOSSARY.md` for the glossary scripts. Before this release, `scan_glossary.py` had this code.
- `find_citation_issues.py` is now `find_citations_of_three_or_more_works.py` and `find_ungrounded_citations.py`. `parse_citations.py` holds the command-line part of the two scans.
- `scan_repeats.py` is `find_repeated_sentences.py`. `scan_io.py` is now `report_unreadable_paths.py` and `track_fenced_code_blocks.py`.
- `setup_hooks.py` is now `copy_scans.py` and `remove_scans.py`. `setup_dblp.py` is now `build_dblp_database.py` and `update_dblp_database.py`.
- `dblp_bibtex.py` is now `export_dblp_records.py`, and `update_bib_entries.py` replaces `dblp_bibtex.py --update`. `mark_quotes_unverified.py` replaces `check_quotes.py --apply`.
- These helper scripts have new names: `bib_parse.py` is `parse_bib_entries.py`, `build_writing.py` is `write_project_writing_rules.py`, and `cite_scan.py` is `parse_citations.py`. Also, `export_rules.py` is `write_global_writing_rules.py`, `scan_repo.py` is `extract_repo_text.py`, and `shell_line.py` is `parse_shell_command.py`.
- `schema_checks.py` is `check_schema.py`, and its function `schema_findings` is `check_schema`. The kinds of its rows are `issue-block-without-label` and `top-level-heading-after-title`.
- The smoke suite `tests/run_smoke.py` is `tests/run_smoke_suite.py`. The names of its tests use the new names of the scripts, such as `test_copy_scans_and_remove_scans`.
- `scripts/check_commit_message.py` is now `scripts/check_commit_format.py` for one message and `scripts/check_commit_range.py` for the commits of a range.
- `scripts/check_commit_range.py` compares the scope of each commit with the skills in the tree of that commit. Thus a released commit keeps a scope such as `review` when a later release renames the skill. Before this release, the script used the skills of the current tree, so the check of the full history after a force push failed.
- `scripts/check_tropes.py` is now `scripts/check_trope_catalog.py` and `scripts/update_trope_catalog_baseline.py`. The baseline has the name `scripts/trope-catalog-baseline.json`, and `scripts/check_markdown_files.py` is `scripts/lint_markdown_files.py`.
- The workflow `commit-messages.yml` is `check-commit-messages.yml`, and `smoke.yml` is `run-smoke-suite.yml`. Each job has the name of its workflow file, such as `check-commit-messages`.
- `.pi/extensions/ai-slop-checks.ts` is now one extension for each hook: `scan-posted-texts.ts`, `scan-briefs.ts`, `scan-inserted-text.ts`, `scan-replies.ts`, and `lint-markdown-files.ts`. `.pi/extensions/shared/run-python-script.ts` holds the code that they share.
- The hook commands of this repository and the Git hook `commit-msg` call the runners. Before this release, they called `check_prose.py` with an option.
- The kinds of the rows name what the scan finds, with the full words. For example, `em-dash` is `em-dash-glyph`, `nbsp` is `non-breaking-space`, `uniform-run` is `consecutive-sentences-of-similar-length`, and `glossary` is `deprecated-term`.
- The table "Words to avoid" of a glossary is now "Deprecated terms", with the columns "Deprecated term", "Preferred term", and "Scope and reason". The JATS term status uses "deprecated term" for a term that a preferred term replaces, and a term can be a word or a phrase. `parse_glossary.py` also reads the first header cell "Avoid" of the glossaries of other projects.
- `build_dblp_database.py` and `update_dblp_database.py` take `--db` in place of `--out`, as `export_dblp_records.py` and `update_bib_entries.py` do. The name `--out` did not identify the output, and the update script replaces a database that it also reads. The hint of `verify_references.py` and `export_dblp_records.py` shows the new option.
- The skills and the documents run `fix_markdown.py` in place of `lint_markdown.py --fix`. The linter of pymarkdown-skill now has this script, and the sync copies it.
- `lint_markdown.py`, `fix_markdown.py`, `refresh_vendored_code.py`, and `_vendor/` come from pymarkdown-skill 0.5.0. `refresh_vendor.py` has the new name `refresh_vendored_code.py`.
- The prose of the repository uses "scan" only for a `find_*.py` script and "check" for an item of a self-check. "The checks" is now "the scans" where the text names the scripts that `/ai-slop:copy-scans` copies.
- The plugin has 16 skills, so 19 version strings must agree.

### Removed

- `write_global_writing_rules.py` does not replace a file that `/ai-slop:export` wrote, and it does not accept `--replaces=<file>`. `/ai-slop:install-global-writing-rules` does not remove `ai-slop.md` now.
- `check_schema.py` and `/ai-slop:apply-review-report` do not read the labels of earlier reports now: `#### Finding N`, `Findings by section`, `Findings by file`, and `Suggested revision`. `check_schema.py` also does not accept the H1 "Writing rules for this paper" of an earlier `WRITING.md`.
- `/ai-slop:copy-scans` does not clean up the setup of a release before 2026-12_rev12.

### Fixed

- The smoke tests that read the prose of the repository skip `fix_markdown.py`, because the pymarkdown-skill repository owns it. Before this release, they skipped only the other upstream files.
- The row "version string" of `GLOSSARY.md` gives 19 places for the version string. Before this release, it gave 13 places.

## [2026-12_rev14] - 2026-12-19

### Changed

- `test_first_party_prose_follows_the_glossary` also reads the YAML front matter of the Markdown files and the descriptions in the JSON files. `scan_repo.py` skips these lines, so the test did not find the words to avoid in the descriptions of the skills and the manifests. The test also splits the words that a hyphen joins, such as "general-layer", because the table of words to avoid matches only whole words.

### Fixed

- The descriptions of five skills use "rule set" in place of "layer". Agent clients show these descriptions in the list of skills.
- The descriptions in `marketplace.json` and `plugin.json` use "plugin", "rule set", "reference verification", and the commands of the skills, such as `/ai-slop:review-repo`. Before this release, they used "bundle", "layer", "reference check", and names such as "Repository mode".
- The scientific and LaTeX rule sets and a comment of `scan_repo.py` do not use "layer" now. A comment and a message of the smoke suite do not use "layer" or "edit hook" now.

## [2026-12_rev13] - 2026-12-19

### Added

- `GLOSSARY.md` defines the terms of the repository in the format of `shared/glossary-format.md`. Each term has a source in the repository and the result of a term check against sources outside the repository. The table of words to avoid lists the words that the prose does not use, such as "bundle", "layer", and "init mode".
- The smoke test `test_first_party_prose_follows_the_glossary` fails on a word to avoid of `GLOSSARY.md` in the prose of the repository. The test does not check `CHANGELOG.md`, the upstream files, quotations, code spans, italic mentions, and code blocks.
- The Git hook `commit-msg` gives `GLOSSARY.md` to `check_prose.py`. A word to avoid in a commit message is a warning, so it does not stop the commit.
- `export_rules.py --replaces=<file>` removes that file after the export when an earlier export wrote it. Claude Code loads every file in its rules directory, so the old file would load the rules a second time. A file that the user wrote stays, and the script gives a warning.
- The smoke test `test_check_prose_applies_only_the_rules_of_the_core` writes the file of rules that `/ai-slop:init` installs. The test then checks that each row of `check_prose.py` without `--ste` names a rule in that file. The test also runs the hooks after an edit of Claude Code, Codex, and pi in this repository on the same text.
- The smoke test `test_export_rules_removes_the_file_of_the_earlier_name` covers `--replaces` for an earlier export, a file of the user, the output itself, and a missing file.
- The README section "Hooks" gives the steps to set up the hooks in a project. The steps include the skill, the hook commands, `python3` and `jq`, the trust of the project, and a new session.
- `docs/hooks.md` tells a hook command not to pass `--ste`, so that the hooks apply only the rules in the file that `/ai-slop:init` installs. The file also tells how to use the hook commands of this repository in another project.

### Changed

- The prose of the repository uses "plugin" and not "bundle" or "skill bundle", as Claude Code and Codex do.
- The prose of the repository uses "rule set" and not "rule layer" or "layer". The files `docs/rule-layers.md` and `review/references/optional-layers.md` have the new names `docs/rule-sets.md` and `review/references/optional-rule-sets.md`. The error messages of `export_rules.py` and `build_writing.py` also use "rule set".
- The skills and the documents name a skill by its command, such as `/ai-slop:revise`, and not as a mode, such as "revise mode". A mode is now only an option of a skill or a script, such as the check mode of `/ai-slop:glossary`. The title of each `SKILL.md` is "AI Slop:" and the name of the skill.
- The prose of the repository uses the terms of `GLOSSARY.md` for more concepts. "Version string" replaces "version callsite", "reference verification" replaces "reference check", and "DBLP dump" replaces "snapshot". "Vendored code" replaces "vendored tree", "release" replaces "rev", and "standard" replaces "specification" for ASD-STE100. A description replaces "sweep" and "revision counter".
- The field `Suggested revision` of an issue in a review report has the new name `Suggested change`, as on GitHub. `/ai-slop:revise` and `schema_checks.py` also accept the old label, so the reports of earlier releases stay valid.
- The glossary format names the table of avoided words "Words to avoid" and not "Vocabulary to avoid", as the GOV.UK style guide does. `scan_glossary.py` finds the table by its first header cell, so the glossaries of earlier releases stay valid.
- The documents and the messages of the scripts write the version scheme as `YYYY-0M_revN` and not as `YYYY-MM_revN`. Since spec 26.0, calver.org writes a zero-padded month as `0M`, because `MM` is ambiguous.
- The rule for the pi manifest `package.json` is now in the section "Validating the manifests" of `docs/maintainer-notes.md`. `AGENTS.md` keeps one sentence that prohibits a `version` field.
- The file of rules that `/ai-slop:init` installs has the name `writing-rules.md` and not `ai-slop.md`. For a default path in Claude Code, Codex, or pi, `/ai-slop:init` removes `ai-slop.md` in the same directory when an earlier run wrote it. In the global instructions of Codex and pi, it changes the path of `ai-slop.md` to the path of the new file.
- The hooks skill, `docs/hooks.md`, the README, `AGENTS.md`, and the docstring of `check_prose.py` no longer use the term "plain arguments". They tell what `check_prose.py` reads: command-line options, and the text on stdin or the paths of the files.
- `docs/hooks.md` names the parameter that holds the brief of a subagent in Codex, the `message` of `spawn_agent`. The file also names the versions that mark this parameter as encrypted, so that a maintainer can examine the statement again for a new version.
- The smoke tests of `verify_references.py`, `dblp_bibtex.py`, `setup_dblp.py`, and `export_rules.py` run the scripts and replace only the network, the clock, or a rule set. They do not call the internal functions of the scripts, so a change of the code that keeps the behavior does not make them fail.

### Fixed

- `verify_references.py` keeps the answers of its lookups for the run, and not the verdicts, and it still requests each DOI and each title one time. Before, an entry with the DOI or title of an earlier entry got the verdict of the earlier entry. The script did not compare its year or venue.

## [2026-12_rev12] - 2026-12-19

### Added

- `check_prose.py --inserted <file>` reads the text that an edit inserted into the file on stdin, with a NUL character between two parts. It keeps an issue only inside that text, so an edit hook does not report the older text of the file. The hooks of this repository use it after each edit.
- `check_prose.py --changed` keeps only the rows on the lines that differ from HEAD in Git, whoever changed them.
- `check_prose.py --exclude=<pattern>` skips a file if its path relative to the root of its repository matches the shell pattern.
- `check_prose.py --message <file>` checks a commit message file without the comment lines and without the lines from the scissors line on. It reads the comment character from `core.commentChar` or `core.commentString` of Git. A `commit-msg` hook can call it, so clients without hooks and people who commit by hand get the same check.
- `check_prose.py --text` checks a text on stdin, such as a reply, a brief, or a report.
- `check_prose.py --shell-command` reads a shell command on stdin and checks the texts that the command posts with `gh`, `glab`, or `git push`. A text that is unknown before the command runs gives a note and exit code 0.
- `check_prose.py` accepts `--` before the paths, so a path can start with a hyphen.
- `scripts/check_markdown_files.py` runs the Markdown lint and the limits of this repository on an edited Markdown file. The hooks of this repository run it after each edit.
- The rationale has a new paragraph about the thresholds of the general layer. These thresholds are conventions of the bundle and not values from a study, and a reviewer uses them to find the passages to judge. The paragraph also gives the reason for each limit that the hooks or the Markdown checks apply without judgment.

### Changed

- The checks of the hooks do not depend on the agent clients. Each project calls `check_prose.py` from its hooks, with one hook command for each hook that reads the event and passes the input. A change in a client thus needs a change of a hook command in the project, and not a release of ai-slop. `docs/hooks.md` lists the input for each hook.
- The hook commands of the agent clients use `jq` to read the events.
- The checks run with any `python3` on the `PATH`. Before, they needed Python 3.11 or later for the `tomllib` module.
- `check_prose.py` writes its rows on stderr and not on stdout, with the issues of all inputs before the warnings. Its last line names the next step for the input, such as a fix in the file or a new commit.
- `check_prose.py` exits with 2 when it fails, and it writes the traceback on stderr. A hook command blocks the action of its client only on exit code 1, so a check that fails does not stop the agent.
- `/ai-slop:hooks` copies `check_prose.py` and the scans that it imports into `.ai-slop/hooks/`. It does not write a client configuration, and it adds the hook commands to the project only when the user asks. It names the files and the hook groups of an earlier setup, which skip the missing `prose_hook.py`, and removes them on request.
- A hook command blocks a post, a brief, or a report each time that the text has an issue. Before, the hooks let an identical text through the second time.
- The hook command at the end of a turn or of a subagent blocks once when the last reply has an issue, and the agent corrects the reply. Claude Code and Codex mark the second stop event with `stop_hook_active`, and pi continues the run once. Before, the hooks gave the issues of a reply to the agent at the next prompt.
- The core that `/ai-slop:init` writes describes `/ai-slop:hooks` as a copy of the checks into one project.
- The README, the plugin manifest, and the marketplace manifest describe the hooks skill in the same way.
- The hooks of this repository call `check_prose.py` of the working tree from `.claude/settings.json`, `.codex/hooks.json`, `.pi/extensions/ai-slop-checks.ts`, and `.githooks/commit-msg`.
- The smoke tests of the hooks run each hook command of this repository with sample events, also from a subdirectory and for each edit tool.
- A review of the smoke tests found tests that passed when the behavior that their names state broke, and tests that failed when a function got a new name. These tests now run a script through its command line or replace only its network calls. Their inputs and expected values fail when the behavior breaks.

### Removed

- `prose_hook.py`, which read the events of Claude Code, Codex, and pi and wrote their answer formats.
- The client configurations that `setup_hooks.py` wrote: the hook groups for Claude Code and Codex, the pi extension `hooks/pi-extension.ts`, and the option `--clients`.
- `.ai-slop/hooks.toml`, with its `[[post-tools]]` tables. The options of `check_prose.py` and the hook commands of the project replace its settings. A hook command with `--text` checks the text of a tool that posts, such as a tool of an MCP server.
- The session records in `.ai-slop/state/`, which the hooks used to let a text through the second time.
- The hook group at the start of a prompt, which gave the issues of the last reply to the agent.
- The matchers for all MCP tools in the hooks of Claude Code and Codex. A hook command for each tool that posts replaces them.
- `shell_line.commit_dirs`, because the Git hook `commit-msg` checks each commit message.
- `scripts/agent_hook.py` of this repository. The hook commands and `scripts/check_markdown_files.py` replace it.
- Two smoke tests that repeated the assertions of other tests.

### Fixed

- `shell_line.py` decodes the numeric escapes of an ANSI-C quote, such as `$'→'`. Before, the escape stayed as literal text, so the check did not find the glyph.
- `scan_glossary.py` reads a glossary that is not valid UTF-8 and replaces each invalid byte. Before, the script stopped with a traceback.
- The rules, the skills, the docstrings, and three released entries of this changelog now use a literal verb for a script, a rule, a parser, or a part of a text. Before, these texts used verbs such as "decides", "knows", and "asks" for them. For example, "`scripts/scan_repo.py` decides which text to scan" is now "`scripts/scan_repo.py` selects the text to scan".

### Unchanged

- The thresholds of the general layer and the 35-word limit of `T.short-sentences` are the same as in 2026-12_rev11.

## [2026-12_rev11] - 2026-12-18

### Changed

- The bundle uses "issue" in place of "finding" for a broken rule at a place in a text. A report has the headings "Issues by section", "Issues by file", and "#### Issue N". The SonarQube documentation and Wiegers (1995) use "issue" for a problem that a review detects, and code-slop uses the same term.
- `check_prose.py`, the hooks, and the scan scripts use "warning" in place of "candidate" for a row that needs judgment and does not block. `check_prose.py` labels each row `issue` or `warning`, and the hooks use the same words in their messages. ESLint uses "warning" for a rule result that does not affect the exit code.
- The lint rule `finding-block-missing-label` has the new name `issue-block-missing-label`. It also checks the `#### Finding N` blocks of a report from an earlier release.
- `/ai-slop:revise` reads the issues of a report from an earlier release under the old headings "Findings by section", "Findings by file", and "#### Finding N".

### Fixed

- Self-check item 1 of the general layer uses the new name of `G.magic-adverbs` and asks for adverbs that only intensify.
- The docstring of `check_prose.py` gives the new name of `G.em-dashes`.

### Unchanged

- The rules keep "finding" for a result of research, as in "Practitioners can use these findings". They keep "candidate" for one of several choices, such as a LaTeX root or a referent of a pronoun.

## [2026-12_rev10] - 2026-12-18

### Added

- The general layer adapts the AI trope catalog of tropes.fyi by Ossama Chaib in its own words. Each entry of the catalog has a rule in the layer, as a new rule or as part of an existing rule. The file `scripts/tropes-baseline.json` gives the keys of these rules for each entry, without the text of the catalog.
- The maintainer script `scripts/check_tropes.py` compares the catalog at tropes.fyi with the baseline before a release. It shows each new, changed, or removed entry with its text and the keys of its rules. After the decision about a change, `--update` writes the baseline again.
- The general layer has a new section "Rhetorical patterns" with eight rules: `G.negative-parallelism`, `G.no-false-suspense`, `G.repeated-openings`, `G.false-ranges`, `G.no-fragments`, `G.trailing-phrases`, `G.no-callbacks`, and `G.dismissed-challenges`. Self-check item 38 refers to these rules.
- The Tone section has four new rules: `G.no-inflation`, `G.magic-adverbs`, `G.name-sources`, and `G.no-unneeded-defense`. Self-check item 39 refers to these rules.
- The new rule `G.point-first` puts a conclusion, or a question that the reader must answer, before its evidence. Self-check item 40 refers to it.
- The new rule `G.headings` requires headings in sentence case, and self-check item 40 refers to it. A heading names a topic with a noun phrase, or a task with an imperative, *How to*, or *When to*, and does not start with *What*, *Where*, or *Why*. The rule keeps a research question and the heading style of a venue or a project.
- The new rule `G.ascii-glyphs` requires ASCII for arrows, quotes, ellipses, and non-breaking spaces. `check_prose.py` and the hooks report these glyphs under this key.
- The new rule `G.plain-copula` requires "is" instead of "serves as" or "stands as" when the subject is the thing. Self-check item 21 refers to it.
- The table of restricted words has three new rows: *delve*, *tapestry*, and *load-bearing*.
- `export_rules.py --full` writes the complete layers into one file, as `/ai-slop:init` did before. Use this file for a system prompt or a claude.ai Project, where the skills are not available.

### Changed

- `/ai-slop:init` writes the core of the rules by default. The core is the bold name and the key of each rule, under the section headings of the layers. The file has about 2,100 tokens (Qwen4 tokenizer) and about 2,700 tokens with `--economist` and `--ste`. Before, it had the general layer and the catalog, with about 18,900 tokens.
- The core file ends with the paths of the full layers in the installed bundle. The file contains an instruction to read the rule with the same key in the full layer for the tests, thresholds, and exceptions. It also gives the occasions on which the agent runs the review skills and the hooks.
- The bold name of each rule states the rule now, because the core consists of these names. 35 rules have new names, such as "Default to a period instead of a semicolon" for `G.semicolons`, which had the name "Semicolons". The keys did not change, so reports and cross-references stay valid.
- `G.no-formulaic-closings` also covers a closing that loops the answer back to the question and a closing that adds clause after clause.
- `G.refer-back` also covers a summary at each level of a document. A summary that the genre expects stays, such as the summary of the findings after a research question.
- `G.sentence-padding` also covers "it is worth noting that", "Importantly,", and "Interestingly,".
- `G.match-voice` also prohibits a change from "I" to "we" in a text by one author. In a research article, the grammatical person follows `S.we`.
- `G.no-metacommentary` also covers performed candor and the voice of a tutor, such as "Let's break this down".
- `G.no-figurative-language` also covers an analogy that explains a concept that the reader already knows.
- `G.context-first` states that the facts in the examples of the rules are invented. A revision must take each fact from the source, or record the passage under author judgment.
- `G.hedge-from-evidence` counts *arguably* as a hedge. Sentence adverbs that only announce a point, such as *notably*, are padding under `G.sentence-padding`.
- `G.name-sources` refers to `S.cite-specific-works` for the sources of a research article. `G.paragraph-length` refers to `G.no-fragments` for a fragment as a paragraph.
- The self-check items of the general, scientific, and STE layers contain no thresholds or exceptions now. These are only in the rules.
- The examples in the rules do not copy the sentences of the catalog. The H1 headings of the `SKILL.md` files use sentence case.
- The review skills apply the rule layers only. A finding about a pattern of the catalog cites the key of the general rule that adapts it. The report has no catalog line and no section for defects of the catalog.
- `WRITING.md` from `/ai-slop:writing` has no section "AI writing tropes to avoid". The lint rule `writing-md-structure` reports an H1 after the title, and it accepts a `WRITING.md` with or without the catalog section.

### Removed

- The bundle does not contain `fetch_tropes.py` now. The skills do not fetch the catalog, so a review does not need network access for the catalog.
- The review skills, `/ai-slop:init`, `/ai-slop:writing`, `export_rules.py`, and `build_writing.py` do not accept `--tropes=<path>` now. The scripts stop with a usage error for this option and do not use exit code 1.
- The general layer does not contain `G.catalog-precedence` now, because the layer contains the patterns of the catalog.

## [2026-12_rev9] - 2026-12-18

### Added

- The glossary format has a term check, and the Source cell of each concept row ends with its verdict after the label "Term check:". The verdicts are established, narrower, broader, not established, and unchecked. A term is established only when a source outside the project uses the exact term for the concept. A Source cell without the label counts as unchecked, so existing glossaries stay valid.
- A coined term is a term that no source outside the project uses for the concept, and a glossary can keep it only with an argument. The Source cell of a coined term starts with "Coined:". The argument gives the sources that the search read, the reason why the text needs a term, and the defining source in the project. A metaphor, a personification, or an invented compound is never a coined term.
- `/ai-slop:glossary` and `/ai-slop:glossary-repo` run the term check on each term that they write or add, and with `--convert` on each term. The glossary skill searches the literature and the standards of the field of the document. The repository skill searches standards, specifications, the documentation of tools, books, and papers. Without a tool that searches the web and a tool that reads a page, the skills tell the user and give each term the verdict unchecked.
- For a paper, `/ai-slop:glossary` accepts only a work by other authors as evidence that a term is established. An earlier work by the authors of the document that introduced the term is the defining source of a coined term.
- The report of each glossary skill has a table of the term check with the date on which the skill read each page. The glossary row does not record this date.
- `scan_glossary.py --term-check` lists each Source cell that does not have the form of its verdict. The script lists an unknown verdict, a verdict without a URL or a quoted sentence, and a quoted sentence without the term. It also lists a coined term with a verdict other than not established, and a verdict of not established without "Coined:".

### Changed

- A glossary cites a source outside the project by the whole sentence that contains the term, copied from a page that the skill read. For an entry of a glossary, the evidence is the term, a colon, and the definition. Before, the format allowed a passage of about twelve words for every source. A source in the project keeps the short passage.
- The steps of the conversion of an existing glossary are now in the section "Existing glossaries" of the format, and both glossary skills refer to it. Before, each skill repeated three of these steps. This change keeps the body of the `SKILL.md` of `/ai-slop:glossary-repo` below 5,000 tokens with the new section on the term check.

## [2026-12_rev8] - 2026-12-16

### Added

- `dblp_bibtex.py --update <file>` writes the entries with a DBLP key in a BibTeX file again from the DBLP snapshot, in place. It keeps the text between the entries, the entries without a DBLP key, and each entry with the new field `manualupdate`. This field marks an entry that a person changed on purpose, for example to correct a title that DBLP has in lowercase, and its value gives the change. The review skill does not suggest the DBLP entry in place of an entry with this field.

## [2026-12_rev7] - 2026-12-16

### Added

- The new `scripts/dblp_bibtex.py` writes the BibTeX entries that dblp.org exports for DBLP records. It reads the records from the DBLP snapshot that `setup_dblp.py` downloads, because dblp.org shows a bot check to scripts, and leaves out the `timestamp` field, which the snapshot does not contain. `--title` finds a record by its title. Of 225 exports in the layout of dblp.org of records that did not change after the export, 182 are identical to the output, and the other 43 come from an older format of dblp.org (9), lack the editors of the proceedings (12), or were edited by hand (22).
- `dblp_bibtex.py --lean` writes shorter entries for a bibliography with little space. They leave out the editors, the publisher, the ISBN, and a URL or arXiv number beside the DOI. The title of the proceedings ends after the venue and its year, as in "VISSOFT 2026", without the location, the dates, a leading "Proceedings of the", and the further events of a joint conference such as AAAI. The cut after the year shortens 76% of the 65,996 titles of proceedings in the DBLP snapshot, and the script reports a title that it writes in full.
- The DBLP records that the reference check finds by title contain the DBLP key.

## [2026-12_rev6] - 2026-12-14

### Added

- The general layer has a new rule, `G.generic-plural`, with self-check item 37 and an entry in the rationale. A claim from observation about the members of a group must use the plural, as in "Developers who encounter a flaky test rerun the build", and not the indefinite or the definite singular. With an indefinite singular subject, as in "A developer reruns the build", the sentence can only be a definition or a rule. The rule keeps the singular for a definition, a requirement, the behavior of a system, an indefinite in a condition, and an interaction between roles.

### Changed

- `G.mark-requirements` gives *should* only to a norm with *normally* or *usually*. An observation with these words, as in "developers usually rerun the build", stays as it is. Before, the rule gave *should* to every general statement with these words, and `G.generic-plural` gave the plural to the same observation.

### Fixed

- A sweep for `G.generic-plural` changed the subject to the plural in 16 sentences of `rules-rationale.md` and in 2 sentences of the docstring of `scan_glyphs.py`. The sentences contain observations about language models, readers, human writers and editors, text editors, style guides, and abstracts, as in "A human editor rewrites the clause instead".

## [2026-12_rev5] - 2026-12-11

### Added

- `S.no-citation-nouns` does not allow a citation marker as a noun, as in "[8] found" or "as shown in [8]". The fix attaches the marker to the names of the authors, to the title, or to a noun that describes the work, as in "Smith et al. [8] found". Self-check item 2 of the scientific layer and the rationale changed with the rule.

### Changed

- `G.no-figurative-language` does not allow a document, a section, a table, or a file as the actor of speech or thought, as in "Section 3 argues" or "the paper considers". The fix makes the authors the actor or attributes the content to the source, as in "according to the handbook". A figure or a table can show or list what it displays, and "the paper" can stand for the document itself. Self-check item 21 and the rationale changed with the rule.
- `G.possessive-on-things` does not keep 's for a document that stands for its authors, as in "the paper's claim". The fix is "the authors' claim".
- `G.be-concrete` lists a verb of saying as a candidate when a more specific verb fits, as in "do not say whether" -> "do not state whether". The rule keeps "say" before direct speech or a quotation. Self-check item 29 and the rationale changed with the rule.
- Self-check item 6 of the scientific layer and `references/metrics.md` of the review skill check the tense of each clause with an author name as its subject. Before, they also covered a citation as the subject, which `S.no-citation-nouns` does not allow.

### Fixed

- A sweep for `G.no-figurative-language`, `G.be-concrete`, and `S.no-citation-nouns` changed the prose of 45 files. A document, a rule, a section, or another text unit is no longer the actor of speech or thought, as in "the rule states the test". A more specific verb replaces "say" where one fits, as in "the script reports this". First-party text did not use a citation marker as a noun.

## [2026-12_rev4] - 2026-12-11

### Changed

- `G.no-plus-noun` now also applies to *no* on the object of a verb other than *be* and *have*, even before the thing itself. The fix negates the verb, as in "the review did not find an issue", or moves the quantifier to a subject that names the set, as in "none of the messages breaks a rule". In a claim about a set, the rule keeps *no* only on the subject, as in "no key appears twice". Self-check item 25 and the rationale changed with the rule.
- `scan_reference.py` lists a `no-noun` row for *no* and a noun after any verb, as in "the messages break no rule". Before, it listed a row only after *have*, *need*, *require*, *show*, and some light verbs. The scan counts each word before *no* as a verb, except a form of *be*, a modal, a preposition other than *with*, a conjunction, and a word that starts a clause. `references/metrics.md` of the review skill and `docs/hooks.md` describe the new scope.
- The name of `E.concision` is now "Remove words that do not add meaning". The key does not change.
- Each self-check item of the general, scientific, and LaTeX layers names its scan and cites its rules. The items do not restate the tests, thresholds, and exceptions of the rules, so the self-check of the general layer has about 850 words instead of 3,100. The items keep their numbers and keys. `AGENTS.md` states this form for new items.
- `G.consequence-connectives`, `G.bare-quantifiers`, `G.be-concrete`, and `G.no-figurative-language` state the pattern, the test, and the fix first, and then one principle for the cases that keep the form. Before, each rule listed its exceptions in the order in which releases added them. Every example and case stays, and the scope of each rule does not change.
- Twelve rules of the general layer drop sentences that repeated `G.context-first`, another rule, or an earlier sentence of the same rule, such as the sentences on the scope of `G.sentence-padding` and `G.no-list-cramming`. The scope of each rule does not change.
- `S.verify-references` gives the fields to confirm and the order of the sources: DBLP, then the publisher page of the DOI, then Google Scholar or a web search, cross-checked against the paper. `S.cite-specific-works` gives the fix for "a growing body of work" and "recent studies suggest", and `S.research-coded-phrases` refers to it. `S.numerals-from-ten` and `S.no-abstract-citations` drop sentences that repeated another rule or the same rule.
- `L.cross-reference-macros`, `L.unspaced-em-dashes`, `L.grounding-comments`, and `L.editorial-comments` refer to the rules of the lower layers by key and do not restate them. `L.grounding-comments` keeps the requirement that each quote comes from the retrieved source, and the skill files of `/ai-slop:revise` and `/ai-slop:ground` describe their steps.
- `E.keep-original`, `E.reasoned-tone`, and `E.scope` refer to `G.context-first`, `G.take-positions`, and `G.hedge-from-evidence` and do not restate them. `E.scope` keeps the attribution to *Writing with Style: The Economist Guide*, which the exported rules need.
- `T.precedence` and the STE self-check items 1 and 3 drop sentences that repeated `T.active-voice` and `T.short-sentences`.

### Removed

- The LaTeX layer drops `L.source-priority`, `L.check-fields`, and `L.no-invented-fields`. They repeated `S.verify-references` and `S.no-invented-fields`, and `L.verify-bibtex` applies these two rules to each `.bib` entry.

### Fixed

- The prose of the bundle had *no* on the object of a verb in 28 files. The rule layers, the skills, the docs, and the docstrings and comments of the scripts now negate the verb, as in "does not add precision". The messages of `scan_glossary.py`, `setup_dblp.py`, and `verify_references.py` changed in the same way.

## [2026-12_rev3] - 2026-12-10

### Changed

- `G.connected-prose` gives tests for a paragraph that chains statements about one topic without their relation, a habit of AI text. The reader names the relation between adjacent sentences, checks whether two sentences can change places without a change in meaning, and checks that the paragraph states a point. An additive or sequential transition such as *moreover* or *then* does not count as a relation, and a link that the text does not supply goes under author judgment. Self-check item 31 and the rationale changed with the rule.

### Fixed

- Two paragraphs did not state a relation that their text supports. The README now gives the reason to keep the bundle together, and `docs/skill-workflows.md` gives the reason why `/ai-slop:writing` asks before it overwrites `WRITING.md`.

## [2026-12_rev2] - 2026-12-10

### Added

- The general layer has a new rule, `G.mark-requirements`. A text must state a requirement, a recommendation, or a goal with a modal verb such as *must*, *should*, or *may*, or as an imperative. A general statement in the present tense, such as "A KDoc comment describes a type in at most six lines.", does not show whether it describes current practice or sets a requirement, or how strong the requirement is. Self-check item 36 and an entry in `rules-rationale.md` go with the rule.

### Changed

- The rule layers state their requirements with a modal verb or an imperative. For example, `G.paragraph-length` now says "a paragraph should have more than two sentences" and not "a paragraph normally has more than two sentences". *Must* marks a convention without exceptions, and *should* marks a default that `G.context-first` qualifies.
- The name of `L.unspaced-em-dashes` is now "Write em-dashes without spaces". The key does not change.
- `G.bare-quantifiers` now also applies to a quantifier after a preposition or in object position, as in "write a comment for each" and "schreiben Sie zu jedem einen Review-Kommentar". There, the rule requires the noun when a nearer noun can also be the referent. The rule has the new name "Attach the noun to a quantifier used as a pronoun". Self-check item 24 and the rationale changed with the rule.
- `G.definite-article` does not exempt a definite that places the reader in a situation, as in "In the code review, you assess an implementation against the requirements.". Such a definite refers to one situation and is not generic. The rule also names the German contractions *im*, *am*, *beim*, *vom*, and *zum*, which contain the definite article. Self-check item 24 and the rationale changed with the rule.
- `scan_reference.py` lists *each*, *both*, *either*, and *neither* at the end of a clause as `bare-quantifier` rows, as in "write a comment for each.". After a word that is not a preposition, *either* and *neither* are adverbs, and the scan does not list them. `check_prose.py` and `references/metrics.md` of the review skill use the new name of the rule.

### Fixed

- Other prose of the bundle also stated requirements as general statements in the present tense. This prose is in the `SKILL.md` files, the references of the review skill, `glossary-format.md`, `rules-rationale.md`, `AGENTS.md`, `README.md`, `docs/maintainer-notes.md`, and the docstrings of the scripts. These sentences now have a modal verb or an imperative, as in "The report must keep this schema so that revise mode can parse it."
- A purpose clause in rule 1 of the release protocol in `AGENTS.md` now has *that*, as `G.keep-that` requires.
- Two quantifiers at the end of a clause in the prose of the bundle had a nearer noun that could also be the referent. `G.distinct-synonyms` now says "use both terms", and `references/metrics.md` of the review skill says "to each row".

## [2026-12_rev1] - 2026-12-05

### Added

- `scan_reference.py` lists a new kind of candidate, `no-noun`. A row is *no* and a noun after a form of *have*, *need*, *require*, *make*, *give*, *take*, *provide*, *offer*, or *show*, after *there* and a form of *be*, or after *with*, as in "has no effect on" and "there is no way to". The scan does not list *no* before a word that is not a noun, such as "no longer", before the forms that `G.no-plus-noun` keeps, or at the start of a sentence.

### Changed

- `check_prose.py` gives each `no-noun` row as a candidate for `G.no-plus-noun`, so the hooks show the row as a note that does not block. `docs/hooks.md` names the rule.
- `scan_reference.py` does not list "no such" as a `such-noun` row when it lists the same words as a `no-noun` row. The fix of `G.no-plus-noun` names the category that *such* refers to, so one row is sufficient.
- `/ai-slop:review`, `/ai-slop:review-diff`, and `/ai-slop:review-repo` test each `no-noun` row against `G.no-plus-noun`. `references/metrics.md` of the review skill gives the test.

### Fixed

- The example of `G.no-prose-listicle` gave "The service offers no API with scoped access." as the rewrite, which is a form that `G.no-plus-noun` rewrites. The example is now "The service does not offer an API with scoped access."
- The new scan found *no* before a noun phrase in the prose of the bundle. `AGENTS.md`, `rules-rationale.md`, the docstring of `prose_hook.py`, the description of `/ai-slop:ground`, and `/ai-slop:glossary` now negate the verb, as in "does not need a sweep".
- The rationale for `G.no-plus-noun` gave "has no effect on" against "does not affect" as an example of the length pressure, but the form with *no* is the longer form. The rationale now cites corpus studies, which find that *be* and *have* take *no*-negation more often than lexical verbs do, and it explains the light-verb forms with this result. The length pressure explains only the forms in which *no* is shorter, such as "systems that have no public code". The skills do not load the rationale, so the rules and the skills do not change.

## [2026-12] - 2026-12-01

### Added

- The new skill `/ai-slop:hooks` turns on the hooks of ai-slop in one project, updates them, or turns them off with `--off`. It never writes into the global configuration of a client.
- `setup_hooks.py` writes the configuration of the hooks for `/ai-slop:hooks`. It copies the hook and the scans that the hook imports into `.ai-slop/hooks/` and the pi extension to `.pi/extensions/ai-slop-hooks.ts`. It merges its hook groups into `.claude/settings.json` and `.codex/hooks.json` and keeps all other entries. With `--off`, it removes its groups, the pi extension, and `.ai-slop/`.
- `.ai-slop/hooks.toml` configures the hooks of a project. `[texts]` turns each kind of text on or off, and `[scans]` sets the STE scan, the glossary, and the files to skip. `[[post-tools]]` names the tools that post a text, such as the tool of an MCP server that posts to a chat. `setup_hooks.py` writes the file only when it does not exist.
- `prose_hook.py` checks the edits, the new commit messages, the posts, the briefs and reports of subagents, and the replies of an agent in Claude Code, Codex, and pi. A finding goes back to the agent with its rule and its line, and the hook refuses a post, a brief, or a report with a finding once. The identical text goes through the second time with a note, because a finding can be wrong, such as a glyph in a quotation. A reply never blocks, and the hook gives its findings to the agent at the next prompt.
- `check_prose.py` runs the glyph, reference, and repeat scans, and on request the STE sentence scan and the glossary scan, and it sorts each row into a finding or a candidate. A row is a finding only when the rule does not need judgment, such as an em-dash or an arrow in prose, or a sentence of more than 35 words in STE mode. The hooks give every other row as a note that never blocks. The command line checks files in the same way, for example a brief before an agent sends it.
- `shell_line.py` parses a shell command without running it. It finds the titles, bodies, and comments that the command posts with `gh`, `glab`, or `git push`, and the directories in which it runs `git commit`. It reads quotes, heredocs, the output of `cat`, `echo`, and `printf`, files that the command writes first, pipes, `cd`, and wrappers such as `env`.
- `docs/hooks.md` describes the kinds of text that the hooks check in each client, the findings and candidates, the configuration, and how to turn the hooks off. The new section on the hooks in the README tells the user how to turn them off too.
- The smoke suite tests the hooks with the events of Claude Code, Codex, and pi for each kind of text, and it loads the pi extension with Node.js. It also tests `check_prose.py`, `shell_line.py`, and `setup_hooks.py`, and it checks that the copy of the hook holds every module that the hook imports.
- `.ai-slop/hooks.toml` turns on the hooks of ai-slop in this repository for each kind of text. It excludes the rule layers, `scan_glyphs.py`, and the smoke suite, because they contain glyphs and tropes on purpose. It also excludes the upstream-owned files, because the pymarkdown-skill repository owns them. A comment gives the reason for each exclusion.
- The smoke suite compares the events and matchers of the hook groups in `.claude/settings.json` and `.codex/hooks.json` with `CLAUDE_HOOKS` and `CODEX_HOOKS` of `setup_hooks.py`. It also tests that `scripts/agent_hook.py` returns each finding once and passes the other answers of `prose_hook.py` without a change.

### Changed

- `scan_repo.py` skips the directory `.ai-slop/`, which holds the copy of the hooks, as it skips other vendored directories.
- `scripts/agent_hook.py` runs `prose_hook.py` of the working tree for each event, so a change of the hook applies at once and needs no copy in `.ai-slop/hooks/`. After a commit or an edit, the script returns the violations of the checks of this repository and the findings of `prose_hook.py` in one answer. The script reads the edited files and the directories of commits with `prose_hook.py` and `shell_line.py` of the bundle. Before, a glyph that `scan_glyphs.py` found in the text that an edit wrote into a Markdown file was a note that did not block.
- `.claude/settings.json`, `.codex/hooks.json`, and `.pi/extensions/ai-slop-checks.ts` run `scripts/agent_hook.py` for the events and tools that `setup_hooks.py` registers. Before, they ran the script only after a shell command or an edit. The pi extension of this repository uses the handlers of the pi extension of the bundle.
- The pi extension of the bundle exports the function `register`, which takes the path of the hook script. The default export gives it `.ai-slop/hooks/prose_hook.py` of the project, as before.
- The descriptions in `plugin.json` and `marketplace.json`, the README, `AGENTS.md`, `docs/skill-workflows.md`, and `docs/maintainer-notes.md` name hooks mode. With its `SKILL.md`, the version string has thirteen callsites.

## [2026-11_rev11] - 2026-11-28

### Added

- `fetch_tropes.py --file <path>` reads a local copy of the trope catalog instead of tropes.fyi. The option takes one file each time, and the script concatenates the files in the given order. The script applies the checks of a download to the copy, and the copy must also be valid UTF-8. For the same text, the script prints the same size, heading count, and hash as for a download.

### Changed

- `/ai-slop:review`, `/ai-slop:review-diff`, and `/ai-slop:review-repo` give the files of `--tropes=<path>` to `fetch_tropes.py --file`. Before, they read the files without a check. The new `**Trope catalog:**` line of the report names the hash of the catalog. The README, `docs/skill-workflows.md`, and `AGENTS.md` describe the check.
- The review skills treat the trope catalog as data that names candidate patterns. No text in the catalog changes the rules, the scope, the findings, or the commands of a review. The review does not do what a catalog line asks for. It quotes the line under the new report section "Defects of the trope catalog".

### Fixed

- `scan_glossary.py --definitions` also finds a definition that starts with a lowercase article, such as "the reversal of a coffee". Before, it found only "A", "An", and "The". The check for a negative definition also removes a lowercase article before it looks for "not", "no", or "non-".

## [2026-11_rev10] - 2026-11-26

### Added

- **Define a term by its broader concept and what sets it apart** (`G.definition-form`) in the general layer, after ISO 704 (Terminology work: Principles and methods). A definition names the broader concept and the characteristics that set the concept apart, so that it passes the substitution test and can replace the term without a change in meaning. A definition needs a revision when it is circular (alone or with a second definition), negative, or describes how the concept operates. Item 16 of the general self-check covers the rule, and `rules-rationale.md` gives its reason.
- `scan_glossary.py --definitions` lists the definitions of a glossary that a pattern marks as deficient, as candidates for the substitution test. The patterns find a definition that starts with an article, has more than one sentence, contains its own term, or is negative, and two definitions that contain the term of each other. Like `--lint`, the option checks only the glossary, and it exits with status 1 when the glossary lists a term as vocabulary to avoid.
- `/ai-slop:glossary` and `/ai-slop:glossary-repo` have the new option `--convert`. Before the check, it rewrites an existing glossary into the format of `shared/glossary-format.md` and the definitions into the form of ISO 704. The report lists each old entry with its new row and each sentence that moved into a note, into the documentation, or out of the glossary.
- `scripts/check_commit_message.py` checks commit messages against Conventional Commits 1.0.0 with length limits. The subject has at most 72 characters, and the body has 1 to 5 bullets of at most 2 lines of 72 characters. A scope names a skill, a rule layer, or one of the scopes `scripts`, `vendor`, `manifests`, and `release`. The script skips merges and the commits of Dependabot, and it skips the commits up to the tag `2026-11_rev9` because rule 3 of the release protocol keeps their released messages.
- `.githooks/commit-msg` runs the script on the message of each new commit and skips merges, in every client. A maintainer or an agent enables the hook with `git config core.hooksPath .githooks`.
- `scripts/agent_hook.py` checks the result of a tool call of an agent. After a `git commit` in this repository or in one of its worktrees, it checks the new message and names the Git hook while the clone has not enabled it. After an edit of a Markdown file, it runs `lint_markdown.py` and `check_markdown_limits.py` on the file and skips the upstream-owned files. It returns each violation to the agent, and a glyph that `scan_glyphs.py` finds in the inserted text is a note that does not block.
- `.claude/settings.json` runs `scripts/agent_hook.py` after each Bash command and each edit of Claude Code. `.gitignore` ignores only the local files in `.claude/`, such as `settings.local.json` and `worktrees/`.
- `.codex/hooks.json` runs `scripts/agent_hook.py` after each shell command and each `apply_patch` call of Codex. Codex reads the file only in a trusted project and runs the hook after a review with `/hooks`.
- The project extension `.pi/extensions/ai-slop-checks.ts` runs `scripts/agent_hook.py` after each `bash`, `edit`, and `write` call of pi and adds the findings to the tool result. Pi loads the extension only when it starts at the root of a trusted project. The pi package manifest does not list it, so an install of the bundle does not load it.
- The workflow `commit-messages.yml` checks the commits of each pull request and of each push to `main`. When the workflow cannot find the previous commit of a push, for example after a force push, it checks all commits after the tag `2026-11_rev9`.
- The smoke suite tests the script, the Git hook, and `scripts/agent_hook.py` with the events of Claude Code, Codex, and pi. It loads the pi extension with Node.js, and the workflow `smoke.yml` installs Node.js 24 for this test.
- `scripts/check_markdown_limits.py` checks the Markdown files against the limits in `scripts/markdown_limits.toml`, which names the source of each limit. The body of a `SKILL.md` has at most 5,000 tokens, as the Agent Skills specification recommends, and the script counts 4 characters as one token. `AGENTS.md` and `CLAUDE.md` together have at most 200 lines, and `README.md` has at most 200 lines and at most 60 lines in a section. The smoke suite runs the script on the repository and tests each limit.
- `scripts/check_markdown_limits.py` also checks the structure of `CHANGELOG.md`. The CalVer versions come newest first, with an optional `[Unreleased]` at the top, and each version uses the headings of `AGENTS.md` in their order, with only bullets under them. A bullet in `[Unreleased]` or in a release after `2026-11_rev9` has at most 4 sentences, the 90th percentile of the released bullets.

### Changed

- `shared/glossary-format.md` follows ISO 704. The Definition cell holds one statement without an article that starts with the broader concept and can replace the term. Other information goes into notes that start with "Note:", and an abbreviation is a variant in the Term cell, never the definition. A new section lists the circular, inaccurate, and negative definitions, the Sources section cites ISO 704:2009 and ISO 704:2022 by clause, and the example glossary uses the new form.
- `/ai-slop:glossary` and `/ai-slop:glossary-repo` run `scan_glossary.py --lint --definitions` and apply the substitution test to each definition. They report a deficient definition under `G.definition-form`. When a word is both a term and avoided vocabulary, the distinction goes into a note of the term. `docs/skill-workflows.md` describes `--definitions`, and the smoke suite tests it.
- `AGENTS.md` describes the format of commit messages, the types and scopes, and the three checks. A release commit has the subject `chore(release): YYYY-MM_revN` and no longer has a subject that ends with `; release YYYY-MM_revN`.
- The maintainer notes describe the format of commit messages, tell maintainers how to enable the Git hook, and describe the Markdown checks.
- The README keeps the description of the bundle, the installation for each client, the table of skills, and links to the documentation. The sections Rule layers, Skill workflows, and Maintainer notes moved from the README into `docs/rule-layers.md`, `docs/skill-workflows.md`, and `docs/maintainer-notes.md` without a change to their text. A sentence that named one of these sections now links to its file.
- `review/SKILL.md` keeps the workflow steps and moves the reference material into four files under `review/references/`, which it names at the step that needs them. `optional-layers.md` holds the instructions for STE and Economist mode (step 4), `metrics.md` the scans and metric targets (step 5), `citations.md` the citation and BibTeX checks (step 6), and `report-template.md` the report template (step 7). The body of `review/SKILL.md` drops from about 9,300 to about 4,600 tokens.
- The `**Skill version:**` line of the report template is in `review/references/report-template.md`. `/ai-slop:review-diff`, `/ai-slop:review-repo`, and both glossary skills point to the reference files instead of the steps of `review/SKILL.md`.

## [2026-11_rev9] - 2026-11-25

### Changed

- The descriptions in `plugin.json` and `marketplace.json` name repository mode and both glossary modes instead of only the glossary mode for documents.
- The description in `package.json` matches the description of the GitHub repository, "Catch and fix AI slop and inconsistent terminology in documents, papers, and code repositories."
- `CHANGELOG.md` lists the changes of each release under the headings Added, Changed, Removed, Fixed, and Unchanged instead of a bold label on each bullet. Each bullet records one change.
- The released entries of `CHANGELOG.md` follow the STE layer. A review in STE mode split their long sentences, made their passive verbs active, and named the actor of each change.
- `lint_markdown.yaml` sets `md024` to `siblings_only`, so a heading can repeat under different parents, such as `### Added` under each release. A repeated heading under one parent still fails.
- `AGENTS.md` describes the format of the changelog and allows a sweep of the prose or format of released entries that the maintainer asks for.

## [2026-11_rev8] - 2026-11-25

### Added

- `/ai-slop:glossary-repo` builds or maintains `GLOSSARY.md` from the text of a whole repository and checks the repository against it. It reads the scan of `/ai-slop:review-repo`, searches the code for the identifiers that name each concept, and sorts the directories by what they hold. The kinds of directories are defining sources, using sources, records that keep the terms of their date, and data. The report groups the findings by file. `--check` validates the repository without editing the glossary, and `--ste` applies **Give each word one meaning** (`T.one-meaning`) and writes the glossary in STE.
- `shared/glossary-format.md` defines the format of `GLOSSARY.md` for both glossary skills. A scope paragraph names what the glossary covers and exempts. Each group of concepts has a table with the columns Term, Definition, Code, and Source, and a concept with a closed set of values has a value table. One table of vocabulary to avoid and a list of open questions follow. Accepted variants, identifiers, decisions, and the proposed status are cells of a concept row, so the format does not have separate tables for them or a column that lists uses.
- `scan_glossary.py` lists each use of a word that a glossary avoids, with the replacement that its row names, from files or from the output of `scan_repo.py`. It reads the format and older tables headed Avoid, Do not use, Retired, or Draft wording, as well as `Avoid:` lines. A word that several rows list is one avoided word with their replacements joined. `--counts` summarizes the uses by word, with the scope that the glossary states for each word, such as a sense in parentheses. The script does not list a use of a glossary term that contains an avoided word, such as "login name" for the avoided "login". It also skips a `[name]` or `{@link name}` reference in a doc-comment. A word matches only as written when its scope mentions capitals or case, and `--counts` lists the words without a use with zero counts. A quotation inside the parenthetical sense of an older Avoid line is part of the sense, not an avoided word. The glossary format states that a glossary term is never avoided vocabulary. The script therefore names each avoided word that is also a term or a variant of one, leaves it out of the scan, and exits with status 1. `--lint` checks only the glossary. The script matches a word in any part of speech, as its docstring states.

### Changed

- The glossary skills repair a row that lists a term or a variant of one as an avoided word when they write a glossary. A check reports such a row as a finding on the glossary with a suggested revision. The same holds for an avoided word without a sense and for a row that rules out a label of the interface. In a check report, the glossary skills write a proposed definition in full and in the format of the glossary.
- The glossary skills and the three review skills run `scan_glossary.py` when a glossary lists vocabulary to avoid.
- `scan_repo.py` extracts the string literals that look like prose, such as error messages and help texts, with their quote characters. It also extracts the text of user interface templates. It finds the templates in HTML, Vue, and Svelte files, in the JSX of React components, and in the multi-line template literals of JavaScript and TypeScript, such as an inline Angular template. From each template, it extracts the text between the tags, marked as `>text<`, and the values of the attributes that users read, such as `aria-label` and `title`. The script extracts a short string under a key that names text, such as `label: 'Manage users'` or `summary = "..."`, whatever its length. It does the same for the values of JSON translation catalogs in a locale directory and for the name and description of a web app manifest. It reads Gherkin `.feature` files as prose. The script no longer skips a file as generated if its "generated by" comment says that the file was tuned by hand since. It no longer reads a template literal line by line, so it does not treat a `//` or a quoted attribute in the literal as a comment or a string. The script leaves out test files and the strings of CSS and Lisp files, and `--exclude=<glob>` skips the files that match a pattern. `--no-strings` stops the script from extracting strings and template text.
- `/ai-slop:review-repo` reviews the strings that `scan_repo.py` extracts, and in STE mode treats them as literal strings under `T.literals`.
- `/ai-slop:glossary` writes the shared format, takes `--ste`, and points to `/ai-slop:glossary-repo` for a whole repository. An existing glossary keeps its structure unless the user asks for a conversion.
- The README, `AGENTS.md`, and the smoke suite count nine skills and twelve version callsites.

### Fixed

- `scan_sentences.py` reads the cells of Markdown tables and of LaTeX tabular and tabularx environments, which the STE layer covers (`T.scope`, `T.keep-articles`). The scan skipped tables before, so an STE review missed the long sentences and passives in table cells, such as the definitions in a glossary. Each body cell is a paragraph of its own, so a sentence does not continue across cells, and the scan does not compare the rows of a table for uniform runs. The scan skips a Markdown header row and the rule commands of a LaTeX table.

## [2026-11_rev7] - 2026-11-23

### Fixed

- The catalog downloader reports DNS, HTTP, TLS, timeout, and response read errors instead of reporting only "no catalog". It also distinguishes an empty or oversized response from content without a valid catalog. After a failed download, the downloader still exits non-zero with empty stdout, and the explicit `--tropes=<path>` option remains available for offline runs.

## [2026-11_rev6] - 2026-11-04

### Added

- "need not" and "need only" under **Phrases to avoid** (`G.phrases-to-avoid`), with the replacements "does not have to" and "only has to". When a noun phrase after "need not be" stands for a property, the rewrite names the property ("The folder need not be a complete copy of the server." -> "The folder does not have to contain every file on the server."). Where "need not" means "is not necessarily", the replacement is "does not necessarily", or "is not necessarily" for "need not be".

### Changed

- The release sweeps the prose of the bundle for "need not" and "need only".
- Every rule key appears in a self-check item of its layer, except four rules that have nothing to scan for (`G.plain-language`, `G.reformulate`, `T.scope`, `T.precedence`). The general self-check adds items for series and enumerations, bold, and metacommentary. The scientific self-check adds items for numbers in text and research-coded phrases. Existing items take the other rules that lacked one, such as the phrases to avoid under the word-level scan and `G.data-singular` under language conventions.
- `test_every_rule_key_in_a_self_check_item` fails when a rule key is in no self-check item of its layer, as `AGENTS.md` requires.
- The exported rules file leaves out the scientific layer and the catalog ratings, and the release rewrites three passages that pointed to them. **Treat "data" as singular** (`G.data-singular`) gives its reason without "this project". The Economist and STE layers name the layer of each key that they cite from the scientific layer. `G.catalog-precedence` mentions a rating only where the catalog gives one.
- **Verify every entry** (`L.verify-bibtex`) no longer lists the lookups of the reference check. The LaTeX self-check names the reference check of `/ai-slop:review` instead of a script that a project with only a WRITING.md does not contain.
- A WRITING.md has its catalog under "AI writing tropes to avoid", as in the exported rules, and the WRITING.md check matches the heading regardless of case. The paragraph under the heading says that the review skills fetch the live catalog.
- `/ai-slop:review` triggers on a request to check or review a draft, not on a file path alone. Its constraints no longer name narrative structure and readability as points that the rules leave out, since `G.connected-prose` and the Economist layer cover them. The Summary of a report has no sentence limit.
- `/ai-slop:review-diff` and `/ai-slop:review-repo` forbid state-changing git commands instead of any change to the working tree, since writing the report changes the working tree.
- The summary of `/ai-slop:init` has no line limit.
- The release protocol in `AGENTS.md` requires asking the maintainer before the release commit, the tag, and the push. It states its reason instead of using MUST and names the frontmatter key `metadata.version`.
- The README lists the eight commands in a table and states the layer selection and the single source of the catalog once each. It points to `AGENTS.md` for the release protocol.

### Fixed

- Four self-check items of the general layer disagreed with their rules. The closings check allows "In summary" in a summary or conclusion section, and the padding check treats a count of generic or evaluative sentences as a signal. The personification check tests the predicate instead of a list of subjects, and the reference check uses the test of `G.anchor-pronouns`. The coinage check lists "a create".
- **Spell out numbers below ten in running text** (`S.spell-out-below-ten`) exempts ages, scores, and exact sums of money, as **Use numerals for numbers ten and above** (`S.numerals-from-ten`) requires.
- **The body must stand independent of the abstract** (`S.body-independent`) states its exemption once.
- The STE layer cites the current title of `G.no-coinages`.
- **Use one stylistic device per unit, at most** (`T.one-device`) states its own limit on metaphors, since the general layer keeps familiar metaphors.

## [2026-11_rev5] - 2026-11-03

### Added

- **Attach the noun to a sentence-initial quantifier** (`G.bare-quantifiers`) in the general layer. A quantifier used as a pronoun at the start of a sentence ("Neither is a symbolic link") takes its noun ("Neither file is a symbolic link") or joins the sentence that names the noun. The bare form stays after its noun in the same sentence, before an of-phrase that names the set, and where the text names the referents with different nouns.
- **Restate *no* + noun phrase as a negated clause** (`G.no-plus-noun`) in the general layer. The rule covers *no* + adjective + noun ("systems that have no public code"), *no such* + noun, a light verb with *no* + nominalization ("has no effect on"), *there is no* + generic noun, and a trailing *with no*. The fix negates the verb or makes the property the subject ("systems for which the code is not publicly available"). The rule keeps *no* before the absent thing itself, in a quantification over a set, and in an established term.

### Changed

- `scan_reference.py` lists a sentence-initial *Both*, *Neither*, *Either*, *Each*, *None*, *All*, *Some*, *Most*, *Several*, *Many*, or *Few* before a verb as a `bare-quantifier` candidate.
- `/ai-slop:review` applies `G.bare-quantifiers` to the `bare-quantifier` candidates.
- The release sweeps the prose of the bundle for bare sentence-initial quantifiers and for *no* + noun phrase.

## [2026-11_rev4] - 2026-11-03

### Added

- **Unstack noun chains** (`G.noun-stacks`) in the general layer. The rule covers a chain of three or more nouns that the text assembled for the occasion ("absolute dotfile backup path handling"). The fix restates such a chain with a preposition, a verb, or a clause, and a term of the field or of the document stays. A count alone is no finding, since technical prose stacks nouns as terms.

### Changed

- **Keep *that* in formal prose** (`G.keep-that`) also names the clause after an adjective ("confident that the fix holds") and the purpose clause, where a bare "so" is ambiguous between purpose and result.
- **No invented compounds or verbs-as-nouns** is now **No invented compounds or conversions between noun and verb** (`G.no-coinages`). The rule also covers a noun used as a verb where the register has a verb phrase ("calendar the review", "action the feedback"). An established conversion stays (e.g., to email, to log, to mock a dependency).
- The personification part of **Use figurative language with a clear purpose** (`G.no-figurative-language`) names a bodily action, a memory, and a commitment as predicate classes ("the asymmetry bites", "the check forgot", "the docstring promises"). It also limits the metonymy that names a document for its authors to verbs of stating, showing, and requesting.
- The rationale entries for these rules, for `G.possessive-on-things`, and for `E.sentence-flow` cite corpus and training evidence that a length pressure in post-training selects the shorter member of each alternation. The Sources section lists the study.
- The release sweeps the prose of the bundle for noun chains and for purpose clauses with a bare "so".

## [2026-11_rev3] - 2026-11-01

### Changed

- **Caption punctuation** (`L.caption-punctuation`) accepts a `\paragraph{}` caption without a period under a class that appends the period itself. `acmart` renders `\paragraph{Title}` as "Title.", so a review no longer asks for a period that changes nothing on the page. A colon still renders as written. A `\textbf{}` caption still needs its punctuation in the source.

## [2026-11_rev2] - 2026-11-01

### Changed

- When no CrossRef hit matches a title, the reference check removes the hyphens from the title and asks again. Two titles match under either reading of a hyphen. The check no longer reports a false `not-found` or `title-mismatch` when a line break splits a word in a title copied from a PDF ("popu-larity").

## [2026-11_rev1] - 2026-11-01

### Added

- The new `scripts/setup_dblp.py` downloads the monthly DBLP snapshot, verifies its checksum, and builds the database at `$AI_SLOP_DBLP`, else at `~/dblp/dblp.db`.

### Changed

- The reference check reads DBLP from a local database and no longer queries the DBLP web API, which rate-limited a long bibliography. `--dblp` names a database for one run. Without a database, the check prints the setup command and still verifies the DOIs. In that case, it reports an entry as `unchecked` instead of `not-found` when the entry has no DOI and CrossRef does not hold it.
- The CrossRef title search sends the first three author names with the title and asks only for the fields that the comparison reads. A search that returns no result list counts as a failed lookup, not as a missing work. `--mailto` defaults to `$CROSSREF_MAILTO`. The address also goes into the User-Agent, and the reference check warns about a value that is not an email address and drops it.
- The venue comparison expands NeurIPS, ICML, ICLR, ACL, EMNLP, NAACL, KDD, CHI, and CSCW, and reads CoRR as arXiv.

### Fixed

- The reference check resolves a DOI that CrossRef does not hold, such as the DataCite DOIs of arXiv and Zenodo, at doi.org instead of reporting it as `doi-not-found`.
- The reference check spaces its requests to one host and retries an HTTP 429 or 503 after the delay that the server asks for. As a result, a CrossRef rate limit no longer produces `unchecked-offline`. The check allows doi.org 45 seconds, since a DataCite record can take that long, and decompresses a gzipped response.
- `scan_reference.py` lists a sentence-initial This, That, or It before any verb that ends in -s, such as "This produces", not only before the verbs on its lists. It does not treat a word with a noun or adjective ending (i.e., -ss, -us, -is, -os, -as, -ics) as a verb.

## [2026-11] - 2026-11-01

### Added

- `scripts/scan_crossrefs.py`, a cross-reference scan for LaTeX papers. It follows `\input` and `\include` from the root and lists figures and tables that no reference names (`S.refer-to-every-figure`). It also lists a lowercase name before a reference such as "section~\ref" (`S.capitalize-cross-references`), a name before `\autoref` or `\cref`, which print the name themselves, and a typed number such as "Table 2" (both `L.cross-reference-macros`). It skips comments, `\iffalse` blocks, and verbatim and listing environments.

### Changed

- `/ai-slop:review` runs `scan_crossrefs.py` on the root. When a sentence already discusses an unreferenced figure or table, the review suggests adding the reference to that sentence. It lists the other unreferenced figures and tables under author judgment.
- `/ai-slop:review-diff` keeps the `scan_crossrefs.py` rows on changed lines.

## [2026-10_rev12] - 2026-10-29

### Removed

- The command wrappers in `plugins/ai-slop/commands/`. Claude Code now serves each `/ai-slop:` command from its skill and loads the `SKILL.md` directly, with the same commands and arguments.

### Fixed

- `/ai-slop:writing` also adds its reference to an empty `AGENTS.override.md`, which Codex and pi read instead of `AGENTS.md`.
- `/ai-slop:init` also adds its reference to an empty `AGENTS.override.md` in the pi agent directory.
- Init and the README no longer cite the 32 KiB Codex limit for the global instruction file, since it applies only to project files.

## [2026-10_rev11] - 2026-10-29

### Changed

- `lint_markdown.py`, `refresh_vendor.py`, and `_vendor/` come from pymarkdown-skill 0.3.0. It vendors PyMarkdown 0.9.40.

### Fixed

- The README told maintainers to run `refresh_vendor.py` here, which `AGENTS.md` rules out. The README now describes the refresh in pymarkdown-skill and the sync.

## [2026-10_rev10] - 2026-10-29

### Added

- `scripts/build_writing.py` keeps the layers verbatim, self-checks included, and adds the layer name to a repeated heading, as in `## Voice (scientific)`, so the file lints clean. It does not replace an existing `WRITING.md` without `--force`, so the skill still asks first.

### Changed

- `/ai-slop:writing` builds `WRITING.md` with the new `scripts/build_writing.py` instead of having the model copy the rule layers and the trope catalog by hand.
- The version string has eleven callsites. The `WRITING.md` header takes the version from `plugin.json`, as the init export already did.
- `/ai-slop:review` lists a doubt about whether a citation supports a claim under **Items requiring author judgment** instead of recording a finding that revise mode would apply. `/ai-slop:ground` checks such a claim against the retrieved source.
- `/ai-slop:review-repo` runs `scan_reference.py`, as the other two review modes do.

### Fixed

- `/ai-slop:review-diff` reviews untracked files, which `git diff` does not list, such as a new chapter not yet added to git.
- Self-check item 6 of the general layer states the semicolon default of its rule, that is, a period between two independent clauses.
- Three self-check items no longer join clauses with a semicolon.
- `/ai-slop:glossary` no longer calls ripgrep, which is not a listed dependency.
- The rationale names the Economist layer and init mode.

## [2026-10_rev9] - 2026-10-29

### Added

- `--economist` selects an optional layer based on the core advice in Lane Greene's *Writing with Style: The Economist Guide* (2023). It covers reader knowledge, precise words, actors and actions, sentence flow, argument, concision, tone, imagery, and numerical context and precision. The bundle does not include the book or need it at runtime.
- The rules of the Economist layer carry `E.` keys. The layer preserves project and research conventions and combines with `--ste` under the stricter STE limits.

### Changed

- Review, diff, repository, writing, and init modes support the layer, including offline exports with `--tropes=<path>`.

## [2026-10_rev8] - 2026-10-27

### Added

- The repository root is a pi package, so `pi install git:github.com/se-uhd/ai-slop-skill@<tag>` installs the eight skills, which pi invokes as `/skill:<name>`. Its `package.json` lists `plugins/ai-slop/skills` under `pi.skills` and declares no extensions or prompts, which keeps the Claude Code command wrappers out of pi. Claude Code and Codex are unaffected.
- `/ai-slop:init` sets up pi. It writes `ai-slop.md` into the pi agent directory (`PI_CODING_AGENT_DIR` or `~/.pi/agent`). It also appends a read instruction once to the first global context file there (a nonempty `AGENTS.override.md`, then `AGENTS.md`, then `CLAUDE.md`, and otherwise a new `AGENTS.md`). An explicit output path still writes only the file.

### Changed

- Every `SKILL.md` names the pi invocation next to the Claude Code and Codex ones.
- The `WRITING.md` that `/ai-slop:writing` generates names `/skill:review`.
- The README has an "Install in pi" section on pinned and unpinned installs, updates, and name collisions.

### Unchanged

- The versioning stays CalVer. The pi manifest has no version field, since pi pins a git install to a tag, and the version callsites stay at twelve.

## [2026-10_rev7] - 2026-10-26

### Fixed

- Cross-references in the rationale and the STE layer name each rule as the general layer does. Some cross-references had used "No figurative language" for `G.no-figurative-language` or a label of their own, such as "Short paragraphs" for `G.paragraph-length`.
- Self-check item 23 cites `G.one-example-signal` instead of `G.parenthetical-lists`.

## [2026-10_rev6] - 2026-10-26

### Changed

- The general layer is about 6k characters shorter and keeps every rule, key, test, threshold, and exception. Each rule states its test once, keeps fewer examples, and no longer restates a neighboring rule. As a result, the file that `/ai-slop:init` writes takes up less of the 150k characters of instruction files above which Claude Code warns. The self-check and the rationale are unchanged.

## [2026-10_rev5] - 2026-10-23

### Added

- `G.possessive-on-things` flags the possessive 's on a thing or an abstraction ("the sentence's purpose") and prefers an of-phrase, a preposition, or a noun adjunct. The form stays for a person, group, organization, or named tool, for a document standing for its authors, in fixed phrases, and where the possessor is the topic under discussion.
- The smoke suite checks the first-party prose for 's on the text and repository units that the bundle writes about most.

### Changed

- The README, maintainer guide, command and skill files, rule layers, and Python docstrings and comments follow the new rule.

## [2026-10_rev4] - 2026-10-22

### Added

- `/ai-slop:glossary` creates or updates `GLOSSARY.md`, proposes definitions, and flags competing names or inconsistent meanings. It finds the main document when the user does not supply a filename, and `--glossary=<path>` selects another glossary. `--check` validates without updating the glossary.
- `G.connected-prose` requires a clear progression across sentences and paragraphs. Concision and punctuation edits preserve useful transitions.

### Changed

- `review`, `review-diff`, and `review-repo` use project glossaries for terminology checks.
- `G.paragraph-length` treats one- and two-sentence paragraphs as exceptions in sustained prose.

## [2026-10_rev3] - 2026-10-21

### Changed

- The README, maintainer guidance loaded through `CLAUDE.md`, rule rationale, and ignore rules describe the seven remaining modes and eleven version callsites.

### Removed

- `/ai-slop:tldr` and its command, skill, counting helper, schema check, recall helper, and synthetic fixtures. Use `/ai-slop:review` for a document, `/ai-slop:review-diff` for changed lines, or `/ai-slop:review-repo` for a repository.

## [2026-10_rev2] - 2026-10-08

### Added

- `G.context-first` requires a reason for stylistic edits based on the surrounding passage, so word matches, trope statuses, and counts prompt inspection rather than automatic replacements. Edits preserve purpose, logical relations, distinctions, scope, emphasis, evidence, and author voice.

### Changed

- The general rules and self-checks keep useful abstractions, familiar metaphors, clear references, and natural sentence rhythm. Explicit conventions such as spelling, terminology, citations, and statistical reporting still apply.
- Review, diff, repository, and TL;DR workflows require a problem in context before reporting a stylistic finding.
- Review findings include a reason for the proposed replacement.
- Revise mode checks that a suggestion preserves the argument as well as the facts. It skips a suggestion that loses meaning unless the user explicitly approved that change.

## [2026-10_rev1] - 2026-10-02

### Changed

- `G.plain-words` treats a vague "checkpoint" as it treats a vague "gate": Name the build, test, or command that must pass and, when it matters, before which action. The word stays for a saved state that a process resumes from, such as a model or database checkpoint.

## [2026-10] - 2026-10-01

### Changed

- `G.plain-words` adds examples that replace a vague "gate" with wording that fits the context and names what must pass and, when it matters, before which action. Established technical senses stay.

## [2026-09_rev37] - 2026-09-30

### Changed

- `G.be-concrete` flags vague uses of "moved" and "shifted" in descriptions of a revision. State the actual change or current behavior. Give version history only when it helps the reader compare versions, upgrade, reproduce a result, or understand a change. Actual relocation, physical movement, and established technical senses stay.

## [2026-09_rev36] - 2026-09-30

### Added

- `/ai-slop:init` sets up Codex. It exports its rules to the Codex home directory and adds a reference in the effective global instruction file. For Claude Code, the default output stays in the rules directory, and explicit export paths still write only the requested file.

### Changed

- All eight skills resolve bundled helpers from their installed `SKILL.md` location in both Codex and Claude Code, without a Claude-specific environment variable. Claude slash commands and plugin manifests remain compatible.
- The README documents Codex installation and invocation.
- `/ai-slop:writing` references `WRITING.md` from `AGENTS.md`, keeps Claude Code loading through a `CLAUDE.md` import, and preserves existing instructions and references.

## [2026-09_rev35] - 2026-09-27

### Changed

- The file that `/ai-slop:init` writes is about 15k characters smaller (69k instead of 84k with the current catalog). It leaves out the self-check of each layer. Its opening paragraph asks for the check instead. The file also drops the status and category line of each catalog entry, its `**Avoid patterns like:**` label, and the `---` line after it. The layer files keep their self-checks for the review modes.
- The details that only a self-check item stated are now in their rules, so the exported file loses no test. `G.american-english` names favor, center, defense, and license, and `G.restricted-words` gains the limit of 2 to 3 per paragraph. `G.em-dashes` excludes en dashes in ranges, minus signs, and `--` in code listings from the count. `G.em-dash-glyphs` names `---` for LaTeX and keeps an em-dash glyph in a quotation or code listing. `G.parenthetical-lists` defaults to "e.g.," for a list that is not obviously exhaustive, and `G.plain-language` asks for a scan for the sample words. In the STE layer, `T.one-topic` gains the test of naming the topic of a paragraph, and `T.verbs-not-nouns` names the light verb form.
- Self-check item 14 drops the "(verb)" note on "licence".

## [2026-09_rev34] - 2026-09-27

### Changed

- `/ai-slop:export` is now `/ai-slop:init`. The new init replaces a rules file from `/ai-slop:export` without `--force`.
- The former `/ai-slop:init`, which writes the `WRITING.md` of a project, is now `/ai-slop:writing`.
- `G.plain-words` lists "cut" for creating or publishing, as in "cut a release" -> "publish a release", and keeps it for removing or shortening.
- `CLAUDE.md` and the README no longer use "cut" in that sense.
- The seed test fails on "re-cut" and on "cut" before a release, tag, branch, or reference.

## [2026-09_rev33] - 2026-09-27

### Added

- A genre step, in which the skill determines before the review which catalog patterns are normal in the kind of text, such as numbered concerns in a peer review. It records no finding for them and lists them in the report and the TL;DR.
- Instructions for `/ai-slop:tldr`, given as text after the path. They can narrow the review, exempt or add a pattern, and give context for the genre step, but they cannot change a count. The report states how the review applied each instruction.
- Tests for borderline matches of tropes such as Negative parallelism and Preamble.
- A unit for each finding. A passage with two tropes is one finding, and one term under several names is one finding that quotes the names. Em-dashes count only above three per 350 words.
- `count_findings.py` takes `--scope=<path>:<ranges>`, which limits the word count to the lines that the review covered.

### Changed

- `/ai-slop:tldr` checks a text against the tropes.fyi catalog only. The layer rules no longer produce findings but still supply their exceptions, so `/ai-slop:tldr` does not flag a single "robust" or "we" in a paper. `--ste` no longer applies to this mode.
- The TL;DR no longer rates a text. The `**AI use:**` verdict, the five-level impact rating, the share of the prose that needs a rewrite, and the written assessment are gone. Each block gives the number of patterns that affect readability and the word count, as in "3 in 850 words". It also gives up to five bullets under "Patterns that affect readability". Minor patterns, such as formatting or a reused word, stay in the report but do not count. The TL;DR only lists a file with fewer than two other patterns.
- `count_findings.py` writes each bullet with a fixed label, a count, and a quote.
- The review skips quotations, text that the writer restates from the work under discussion, form text, and curly quotes.
- The review tests every paragraph against every catalog entry, one file at a time. For a directory, a last pass aligns the decisions on each trope across files.
- `count_findings.py` gives the number of patterns per file and whether the file needs feedback.
- `count_findings.py` ranks the rules by cost, with the minor rules last and `new` and `rising` tropes first on ties.
- `count_findings.py` counts character and formatting tropes once per line.

### Fixed

- `count_findings.py` counted LaTeX `%` comments as prose.
- `count_findings.py` missed catalog names in quotation marks such as `"Delve" and friends`.
- `count_findings.py` split "Preamble (announce-then-answer)" into two rules.

## [2026-09_rev32] - 2026-09-27

### Changed

- `G.plain-words` lists "shape" as a word to replace, with structure, format, or pattern for the noun and structure or influence for the verb. It keeps "shape" for geometry, statistical distributions, and array dimensions.
- The bundle no longer uses "shape" outside quoted examples and old commit messages.
- The lint check `tldr-block-shape` is now `tldr-block-format`.
- `check_baseline.py` comes from pymarkdown-skill 0.2.7.
- The seed test now fails on "shape".
- 21 rules in the general, scientific, and STE layers give their examples as "phrase" -> "rewrite" pairs. Some of these rules had given only the replacement word or no rewrite.

## [2026-09_rev31] - 2026-09-24

### Changed

- Thresholds that only the self-check of the general layer stated are now also in their rules. The thresholds per paragraph are more than one-third passive sentences (`G.active-voice`) and more than two hedges (`G.hedge-from-evidence`). The other thresholds are three consecutive sentences within 5 words of each other in length (`G.sentence-length`) and around 5 pause marks per page-equivalent (`G.pause-mark-count`). The thresholds and self-check items are unchanged.

## [2026-09_rev30] - 2026-09-24

### Added

- An export mode, `/ai-slop:export`, which writes the general layer and the AI trope catalog into one Markdown file. The file contains an instruction to apply the rules to all prose that Claude writes or changes, with the writing conventions of a project taking precedence. The default output, `~/.claude/rules/ai-slop.md`, loads in every Claude Code session and project without an import. A path under `.claude/rules/` in a repository loads in that project only, and any other path writes the file for another use. `--ste` adds the STE layer. The scientific and LaTeX layers stay out, and `/ai-slop:init` still writes them into `WRITING.md`.
- `export_rules.py`, which assembles and writes the file, with each layer under its own heading and without the title and preamble of the catalog. The script reports the approximate size in tokens on stderr. Running the mode again replaces an earlier export, which a sentence in its header identifies as generated by the mode. The skill asks before replacing any other file.

### Changed

- The version string has twelve callsites, with one in the new `SKILL.md`.

## [2026-09_rev29] - 2026-09-24

### Added

- `scan_repeats.py`, a candidate scan for **Refer back instead of repeating** (`G.refer-back`). It lists every sentence that repeats an earlier sentence of the same file. The repeat is a verbatim copy, a copy with a changed ending (a shared sequence of six words), or a short sentence pasted twice. The scan does not list a sentence that recurs three or more times, such as a form label.

### Changed

- `/ai-slop:review`, `/ai-slop:review-diff`, and `/ai-slop:review-repo` test each row of `scan_repeats.py` against `G.refer-back`, so a second copy is a finding and a brief reminder stays.
- Catalog tropes with the status `fading` are weak evidence for the AI-use verdict of the TL;DR. A sign of unassisted writing in the same paragraph discounts them, as it discounts figurative phrasing and padding.

### Fixed

- `count_findings.py` no longer reads the word that joins two rules in a Rule field, such as "matching", as part of the trope name.
- The TL;DR fixtures plant the rules that the layers assign.
- `check_fixture_recall.py` counts a rule and a catalog trope that name the same pattern, such as `G.refer-back` and "Self-echo", as one.

## [2026-09_rev28] - 2026-09-24

### Added

- A TL;DR mode, `/ai-slop:tldr`, which runs `/ai-slop:review` on a document or `/ai-slop:review-repo` on a directory, with the same flags, and condenses the report into `ai-slop-tldr.md`. Each file with findings gets a self-contained block with the impact level, a fixed AI-use verdict, an assessment of one to five sentences, and up to three bullets under a fixed line. Each bullet names one of the worst patterns, with its count and a short quote. The TL;DR lists files without findings together, commit messages get one block, and `/ai-slop:revise` still applies the full report.
- The impact scale. A finding obscures the meaning (e.g., an unclear referent), delays the content (e.g., padding), or only distracts (e.g., punctuation). A paragraph needs a rewrite when at least two of its findings obscure or delay, and at least one per 100 words. The level is the share of the prose in such paragraphs: None when no finding obscures or delays, Minor under a tenth, Moderate under a third, Major under two thirds, and Severe above. Major and Severe also need at least three such paragraphs.
- The AI-use verdict, which `count_findings.py` computes from the AI-typical findings, i.e., the catalog tropes and the rules for patterns that AI output overproduces, without grammar slips, dropped words, spelling, unclear pronouns, or curly quotes. The verdict is Little sign of AI tools with fewer than two such findings or fewer than one per page-equivalent. It is Harder to read when the level is Moderate or above and one of these findings is in a paragraph that needs a rewrite. Otherwise, it is Reasonable.
- Counter-evidence for the verdict. The report gains a `## Signs of unassisted writing` section with the typos, grammar slips, missing articles, and missing words of each file. Non-native and hurried writers produce some patterns as readily as models do. These patterns, such as figurative phrasing and hedges, stop counting as AI evidence in a paragraph with a sign of unassisted writing. The reply lists files where the text contradicts the verdict under `Verdicts to check:`.
- Nine synthetic reviews under `scripts/tests/fixtures/tldr/`, each with planted findings and the level and verdict that it must get.
- A new script, `scripts/tests/check_fixture_recall.py`, compares a real review of a fixture with its planted findings.
- `count_findings.py`, which computes everything in a TL;DR that a count can settle, so that two runs over the same report agree. It counts findings per file and rule and ranks the rules of each file by a count weighted 4 for obscures, 3 for delays, and 1 for distracts. It also gives the paragraphs that need a rewrite and the level and verdict of each file. A finding counts once for each rule that it cites, and the script warns when a finding has no rule.
- A `tldr-block-shape` check in `schema_checks.py`, which the linter runs on `ai-slop-tldr.md`. It flags a block without an impact level from the scale, an AI-use verdict, or an assessment. It also flags a block with an assessment of more than five sentences, with more than three bullets, or with bullets that lack the fixed line before them.

### Changed

- `scan_repo.py` now skips `fixtures` and `testdata` directories.
- The version string has eleven callsites, with one in the new `SKILL.md`.
- `ai-slop-tldr.md` joins the generated artifacts that are never committed.

## [2026-09_rev27] - 2026-09-22

### Changed

- The personification clause of **No figurative language** (`G.no-figurative-language`) covers any subject that is not a person or a group, where it had named code, models, tests, and data. A desire, feeling, belief, duty, or merit given to a document, a tool, or an abstract noun is a finding ("a period does the job"). The fix names the mechanism or observable behavior. Verbs that name a defined behavior ("a parser expects a token") and author metonymy ("the paper argues") stay literal.

### Fixed

- One personification in the revise skill, which now applies the suggested revisions of a report as written where it had said that it "trusts" them.

## [2026-09_rev26] - 2026-09-22

### Changed

- **Be concrete** (`G.be-concrete`) becomes a rule on empty head nouns, such as thing, aspect, or item, and the quantifiers before them, such as "various". The test is to write the specific noun in the slot. Where the text cannot supply it, the finding goes to author judgment with the candidate readings instead of a guessed noun. A generic noun stays where the generality is the claim, and no density threshold applies.

### Fixed

- Empty nouns in the prose of the bundle, such as "the same thing", which became "the same construction".

## [2026-09_rev25] - 2026-09-22

### Changed

- The release protocol in `CLAUDE.md` opens with a rule on when to publish a rev. The maintainer publishes a rev after checking the settled work against the main use of the bundle and the existing rule layers, not at the first version that passes the smoke suite. The maintainer squashes a correction from the same session into that rev. Rule 3 governs once the session has ended or anyone may have pulled the tag. The release renumbers the other rules.

## [2026-09_rev24] - 2026-09-22

### Added

- **Consequence connectives** (`G.consequence-connectives`) in the general layer. AI text marks nearly every consequence with one word, "so" in general prose and "therefore" or "thus" in academic prose. The rule tests whichever word a document uses most.
- An order of fixes for the rule: delete a connective that the order of the content already implies, then recast with because or since, and substitute another connective last. The substitute counts toward the two-per-paragraph limit on transition words. The rule calls for deleting a sentence-initial "So" in formal prose and recommends "therefore" and "thus" mid-sentence ("The counts are therefore unreliable").
- A count over the family of connectives. More than two or three per page-equivalent (~350 words) flags a text, and the concentration on one word counts only at or above that density. Parallelism across items of the same kind, the intensifier, "so that", the correlative, and quoted material are out of scope.

### Changed

- The transition-word note in the restricted-words section points to the new rule.

### Fixed

- The README, `fetch_tropes.py`, `find_citation_issues.py`, and `rules-rationale.md` follow the new rule. The exit-code listings in the ground and revise skills keep their connectives under the parallelism exception.

## [2026-09_rev23] - 2026-09-15

### Changed

- The bundle applies the findings of an `/ai-slop:review-repo` run over its own repository. Most of the findings concern dropped *that*, semicolons or colons used as pauses, parenthetical lists without "e.g.,", invented compounds, and colorful words. The fixes cover the README, `CLAUDE.md`, released entries of this changelog, the commands, rule layers, rationale, skills, and script docstrings and comments. No script code changed.
- The rule layers settle the questions for author judgment from that review. Noun stacks such as "AI trope catalog" lose their hyphens (`G.compound-hyphens`), and the nouns "cite" and "fetch" become "citation" and plain phrases (`G.no-coinages`). "Em-dash" has one spelling, the headings of the rule layers use sentence case, and the skills no longer bold words for emphasis.
- **Em dashes are unspaced** is now **Em-dashes are unspaced**, with its key unchanged.
- **Keep metacommentary in comment-commands** is now **Keep metacommentary in comment macros**, with its key unchanged.
- The upstream-owned `lint_markdown.py`, `check_baseline.py`, and `refresh_vendor.py` come from pymarkdown-skill 0.2.6, which applies the review findings for those files.
- The commit history. The review checked 85 commit messages, and the release rewrote 44 of them to follow the general layer, under the history repair that `CLAUDE.md` describes. Every tag moved with its commit, and every tree is unchanged.

### Removed

- The rationale entries for `G.such-as` and for the concision rules, which gave no reason.

### Fixed

- The README no longer says that the directory denylist applies only outside a git repository.
- The em-dash rule no longer offers parentheses as a replacement, which the same rule forbids.

## [2026-09_rev22] - 2026-09-15

### Fixed

- Prose that the rev21 sweep missed, such as "doing a dash's work", semicolons joining independent clauses, lowercase sentences after a colon, "sits" or "lies" for where something is (`G.plain-words`), and an "orchestration" banner in `verify_references.py`. The fixes cover the script docstrings and comments, `CLAUDE.md`, the README, the review-diff skill, and the restricted-words table.

## [2026-09_rev21] - 2026-09-15

### Changed

- The prose of the bundle follows its rules again. The release fixes semicolons joining independent clauses, lowercase sentences after a colon, dropped *that*, stand-in words, figurative wording such as "escape hatch", and a negative-parallelism sentence in the ground skill.

### Fixed

- README, `CLAUDE.md`, and manifest statements that no longer matched the bundle. Some statements concerned the three helpers that reach the network (`check_quotes.py` included), the report schema that all three review modes share, and the ten version callsites. Other statements concerned the glyph and reference scans, `--ste`, the author of the trope catalog, and the three places of a rule change.
- Skill steps that contradicted the scripts. A trope finding carries the catalog status. The revise skill puts a `% GROUNDING: TODO verify` stub on its own line below the citation, since a stub inside the line comments out the rest of it. The review skill says that only the ASCII dash pass skips fences and `%` comments. Review-diff reads a `passive` or `nominalization` row at the matched words, and review-repo applies the directory denylist inside a git repository too. Init prints two summary lines and lists every script that it runs, and ground shows the `source` field of a downgraded quote.
- Script docstrings and comments that misdescribed their code. One of them described a `scan_repo.py` limitation about a second comment on one line, which the extractor does read. Another misdescribed the `unchecked-offline` verdict of `verify_references.py`, which an HTTP error also produces.
- Drift inside the rule layers. The self-check and rationale for `G.paragraph-padding` count aphorisms, as the rule does. Cross-references use the rule names that their keys define. The rationale no longer says that the layers carry only additions to the catalog or that the skills load the catalog by path.
- The blank line between steps 1 and 2 of `revise/SKILL.md`, which rev20 removed.

## [2026-09_rev20] - 2026-09-15

### Changed

- Sentence length in STE mode has a tolerance band instead of a hard 25-word cutoff. Up to 25 words is the target. A sentence of 26 to 35 words stays when it has one main idea and the reader does not have to hold several clauses before its point. The rule says to split a longer sentence. `scan_sentences.py` still lists every sentence over 25 words.
- `T.precedence` no longer overrides `G.sentence-length` on length.
- The rule stays as `T.keep-original` (formerly `T.keep-and-mark`). A sentence that an STE rewrite would weaken keeps its original form, and a review lists it under **Items requiring author judgment** with the reason.

### Removed

- The `[KEPT: reason]` marker, the **Kept sentences** report section, the revise step that inserted the marker, and the scanner code that skipped marked sentences.

## [2026-09_rev19] - 2026-09-15

### Added

- An STE mode. `--ste` loads `shared/rules-ste.md` on top of the layers that the scope selects, in `/ai-slop:review`, `/ai-slop:review-diff`, `/ai-slop:review-repo`, and `/ai-slop:init`. The layer adapts part of ASD-STE100 Simplified Technical English, such as short sentences, active voice, one topic per paragraph, and verbs instead of nominalizations. It departs from STE with sentence length that varies within a 25-word limit and with at most one stylistic device per reply, headed section, or text without headings. Quotations and literal strings stay as written, and the rules carry `T.` keys.
- The `[KEPT: reason]` marker (`T.keep-and-mark`) for a sentence that an STE rewrite would weaken. A review lists such a sentence under a new **Kept sentences** report section. `/ai-slop:revise` inserts the marker inside a comment in LaTeX and Markdown, and a later STE review skips a marked sentence.
- `scan_sentences.py`, which lists the STE candidates in a Markdown, plain-text, or LaTeX file. The candidates are sentences over 25 words, sequences of three or more sentences within 5 words of each other in length, passive verbs, and a light verb followed by an action noun.

### Changed

- The review skills run `scan_sentences.py` in STE mode.

### Fixed

- The Bundled files list of `/ai-slop:review-repo` names `scan_glyphs.py`, which its metrics step already ran.

### Unchanged

- The prose of the bundle, since the STE layer is opt-in and needs no sweep.

## [2026-09_rev18] - 2026-09-09

### Removed

- The semicolon ratchet test added in rev17, which could not tell a list separator from a clause joiner. The release leaves clause-joining semicolons to the `/ai-slop:review-repo` sweep, and the "lives in" test stays.

## [2026-09_rev17] - 2026-09-09

### Added

- `check_quotes.py`, which re-reads the `source` (URL or local path) that each grounding agent now returns. It confirms that the quote occurs in the source after normalization and downgrades a quote that it cannot find to `TODO verify -- unverified`. A PDF or an unreachable source goes back to the skill to check by hand.
- Two smoke tests check the prose between sweeps, one counting prose semicolons in the first-party Markdown and one failing on "lives in".

### Changed

- The ground skill states that the agents send claim sentences to search engines.
- `/ai-slop:review-diff` selects the rule layers per changed file and diffs `.tex`, `.md`, and `.txt` together. As a result, it still reviews the Markdown changes of a code repository with a paper in a subdirectory. Its metrics also run `scan_glyphs.py` and `scan_reference.py`.
- `/ai-slop:init` takes `--general` to force the general layer for a code repository with a paper in a subdirectory.
- `/ai-slop:revise` accepts the Markdown or plain-text document that a review names in its `**Paper:**` header, where it had stopped without a LaTeX root. It applies a repo-mode report one file at a time, from the blocks under the `### <relpath>` heading of each file.
- The review, review-diff, review-repo, and ground skills resolve the repository root with `git rev-parse --show-toplevel` before appending to `.gitignore`.
- The dash heading of the report template names both dash kinds.
- The general layer describes the v2 catalog. `G.catalog-precedence` names the entries that it overrides (i.e., "Delve" and friends, Signposted conclusion, Rule of Three pattern, and Bold-first bullets) instead of a banned-word list. Self-check item 1 scans for the word-level entries of the catalog.
- `S.we` gains the single-author case.
- `L.editorial-comments` no longer names the author macros of one project.
- The init skill and its `WRITING.md` template, `verify_references.py`, the README, the review and review-diff skills, and the rationale no longer describe the snapshot fallback, fetch chain, or plural sources that rev16 removed.
- The prose of the bundle follows its rules again. The release fixes semicolons joining independent clauses, "lives in", lowercase sentences after a colon, announced counts, and the claim that pushed history is immutable, which rev15 disproved.

### Fixed

- `scan_repo.py` no longer drops a prose file that merely mentions "generated by" or "do not edit". A file counts as generated only when the marker is on a comment line within its first ten lines, or is the `@generated` tag or the uppercase `DO NOT EDIT` banner. The script names every skipped file on stderr.
- The `WRITING.md` structure check in `schema_checks.py` accepts the H1 "Writing rules for this project" that init writes, besides "Writing rules for this paper", so its findings fire on a real file.
- `fetch_tropes.py` accepts only a body with a Markdown H1 and at least five `##` trope headings, so an error body or error page no longer passes as the catalog. It decodes a base64 data URI and rejects a body over two megabytes. It also prints to stderr the size, heading count, and content hash of the accepted body.
- `scan_glyphs.py` no longer counts dashes in `%` comments of a `.tex` file, such as the ` -- ` separator of `% GROUNDING:` comments, toward the dash density. Sequences of four or more dashes no longer count toward the density either. Its fence tracking, which it shares with `scan_reference.py`, honors nesting.
- `verify_references.py` flagged correct entries. A year now matches any year that CrossRef (online-first or print) or DBLP records for the work. DOI entries merge in the DBLP record as `L.source-priority` says. To compare venues, the script expands common SE abbreviations (e.g., TOSEM, EMSE, ICSE) and matches database abbreviations such as "Empir. Softw. Eng." by word prefix.
- `find_citation_issues.py` follows `\input` / `\include` and finds a `\cite` with a key list that spans lines, so the grounding to-do of the review and the site list of ground contain the same calls.
- `insert_grounding.py` places the comment after the line where a multi-line call ends.
- `find_latex_root.py` no longer treats the chapters of a `subfiles` project as roots.
- `scan_repo.py` rejects a `--commits` value that starts with a dash. Git had read such a value as an option. When git cannot resolve a range, the script exits 2 with git's message instead of reporting zero commits. It also skips YAML front matter, indented code blocks, dependency pins such as `requirements.txt`, and license texts.
- `bib_parse.py` reads a backslash-escaped quote inside a quoted value, joins `#` concatenations, and resolves TeX accents (e.g., `{\"u}`, `\c{c}`, `\ss`) to Unicode.

## [2026-09_rev16] - 2026-09-09

### Changed

- `fetch_tropes.py` reads only tropes.fyi and exits 1 when the site is unreachable, and the four skills that load the catalog stop and say so. `--tropes=<path>` remains the way to review offline or against a pinned catalog.
- `scan_glyphs.py` counts the dash rather than the character. A new `ascii-dash` category matches `--` and `---` used as a dash, but not a command-line flag, numeric range, table separator, fenced block, or inline code span.
- The density metric of the review adds `ascii-dash` to `em-dash`, so a LaTeX em-dash written as `---` now counts.
- The review uses the status tags of the catalog. A trope finding names the status, as in `Negative parallelism (tropes.fyi, consistent)`. The review reports every `new` and `rising` match and confirms a `fading` match against the passage first. A rule layer still outranks the catalog wherever they disagree.

### Removed

- The gist mirror and the bundled snapshot, with `refresh_tropes.py`, `shared/tropes-snapshot.md`, the attribution sidecar, and the snapshot-refresh step of the release protocol.

## [2026-09_rev15] - 2026-09-09

### Changed

- The release rewrote every commit message in the history to follow the general layer, and all 59 release tags moved with their commits, with byte-identical trees. Semicolons became periods between independent clauses and commas between two actions in a subject line, and em-dash glyphs became periods or commas. Semicolons in lists, quoted output, or code spans stay, as do the two glyphs quoted as examples. The pass also fixed a British spelling, a comma splice, and an inhabitance framing.
- The release protocol allows a maintainer-requested history repair as the exception to its rule against rewriting a released commit. The repair moves every tag with `--tag-name-filter`, verifies the trees against `refs/original`, and force-pushes `main` and the tags together. The commit-message convention no longer claims that a pushed message cannot be corrected.

## [2026-09_rev14] - 2026-09-09

### Added

- A commit-message convention in `CLAUDE.md`, which puts the check of a message before `git commit`. The convention names the recurring failures: a semicolon joining two independent clauses, a literal em-dash glyph, and counts announced in front of continuous prose. The release suffix of the subject line stays as the one semicolon that the convention keeps.

### Unchanged

- The messages already pushed, since rule 2 of the release protocol forbids rewriting a released commit.

## [2026-09_rev13] - 2026-09-09

### Added

- `CLAUDE.md` records that changing a rule means editing the layer, its self-check item, and `rules-rationale.md`.
- `CLAUDE.md` also records that adding or tightening a rule means sweeping the prose of the bundle for the pattern in the same rev.

### Changed

- README semicolons that joined two independent clauses became sentences, per `G.semicolons`. Semicolons inside a parenthetical and those separating items in the review-repo language list stay.
- The step of the release protocol that refreshes the snapshot names its source order.

### Fixed

- The `2026-09_rev11` and `2026-09_rev12` entries below record what those releases changed and no longer break rules that the bundle enforces, such as `G.no-list-cramming`, `G.parenthetical-lists`, and `G.short-enumerations`.
- The README no longer calls the bundled snapshot a copy of the gist. Its Acknowledgements and License sections name the tropes.fyi page as the source since rev11.

## [2026-09_rev12] - 2026-09-09

### Added

- **Announce a count only when the reader tracks it** (`G.no-announced-counts`), from the Compulsive counting and Preamble entries of the v2 catalog. A count stays where the reader checks items against it, such as a checklist or the research questions of a study. The writer deletes a count before continuous prose. The test is whether a later sentence refers back to the number.
- **No enumerated list disguised as paragraphs** (`G.no-prose-listicle`), from the Excessive enumeration entry. Ordinals inside one paragraph are structure, and the same markers opening consecutive paragraphs are an unmarked list.
- A **Phrases to Avoid** entry for **"famously" / "notoriously" / "as is well known" / "a classic"**, from the Appeal to familiarity entry.
- Self-check items 26 and 27 for the two new rules and the new patterns in items 9, 13, and 21.
- `rules-rationale.md` entries for the two new rules and the clarification of `G.em-dash-glyphs`.

### Changed

- Rules in the general layer that partly covered a v2 entry now cover it. `G.no-formulaic-openings` covers the announce-then-answer opener, and `G.no-metacommentary` a sentence that narrates the reasoning behind the writing. `G.no-coinages` covers an abstract label of a domain word plus a problem-noun ("supervision paradox"), and `G.plain-words` covers "lives" for where something is defined. `G.paragraph-length` covers a bare fragment set as its own paragraph, `G.paragraph-padding` an aphorism written to be quoted, and `G.no-excess-bold` the bold-first bullet. `G.em-dash-glyphs` states that rewriting the glyph as `--` leaves the dash in place.
- `S.cite-specific-works` requires a quantity word to match the citations behind it, so "several studies" in front of two references is inflation.
- The prose of the bundle no longer frames a file or module as a place where something lives ("the skill's workflow lives in ..." became "is in ...").

## [2026-09_rev11] - 2026-09-09

### Changed

- The trope catalog comes from tropes.fyi first and the upstream gist second, since only the site carries the v2 catalog.
- The release refreshes the bundled snapshot to v2. The v2 catalog has 49 tropes instead of 37, each tagged with a category and one of the statuses new, rising, consistent, and fading. About twenty entries are new, such as Reasoning leak, Premise stacking, Compulsive counting, and Synonym cycling.
- `/ai-slop:init` inserts a blank line between each `**Avoid patterns like:**` line and the bullet list under it when it inlines the catalog. As a result, the lint loop no longer has to repair those lists in `WRITING.md`.
- The examples in the normalization step of `/ai-slop:init` follow the v2 headings.
- The release documents the source order in the README, the four skill files that load the catalog, the two command files, and `tropes-snapshot.ATTRIBUTION.md`. The attribution file names the site as the source of the snapshot and the gist as an earlier mirror.

### Fixed

- The site step of the fetch chain could hand a rendered HTML page to the review skills in place of the catalog. `fetch_tropes.py` now sends a user agent and unwraps the Markdown from the `data:text/markdown` URI of the download link or the `<pre>` block. A page that yields neither falls through to the next source.

## [2026-09_rev10] - 2026-09-05

### Added

- A **Phrases to Avoid** entry in the general layer against **"arm"**. The entry recommends "condition" or "treatment" for an experimental manipulation, "group" for a set of subjects, "variant" or "configuration" for a version of a prompt, model, or pipeline, and "split" for a data partition. "Arm" stays for a randomized trial group or a bandit option.

## [2026-09_rev9] - 2026-09-03

### Added

- **Rewrite *whose* clauses on things** (`G.whose-on-things`) in the general layer. A restrictive *whose* clause on a thing ("entries whose keys appear in the new citations") becomes *with*, a participle or verb on the head, or the property as the subject of its own clause. *Whose* stays for a person or group and where every restatement is longer or repeats the head noun. More than one *whose* clause on things per page-equivalent is a secondary signal.

### Changed

- The rule layers, skill files, README, this changelog, and Python docstrings and comments follow the new rule, except the upstream-owned `lint_markdown.py`.
- `review/SKILL.md` replaces the coinages "post-colon clause" and "post-colon text" with "the clause after it" and "the text after it".

## [2026-09_rev8] - 2026-09-01

### Changed

- `scan_repo.py` reviews the contents of a fence with a prose info string (i.e., `markdown`, `md`, `mdx`, `text`, `txt`, `plain`), such as the templates quoted in the skill files. Fences nest: A bare code fence inside a prose fence stays skipped. A fence closes only on a bare marker of its character with at least its length.

### Fixed

- The review-repo section of the README has its full language list again instead of the pointer to the `COMMENT_SPECS`/`NAME_SPECS` tables that the 2026-09_rev4 sweep left.
- The intro of the general layer no longer stacks "the contested rules, the rules that a reader might push back on" or joins its clauses with semicolons.

## [2026-09_rev7] - 2026-09-01

### Fixed

- Prose inside the fenced templates, which the repository scan skips as code. The disclaimer of every generated report no longer joins two clauses with a semicolon, and its Summary placeholder no longer asks for "headline metrics". The `WRITING.md` header and the two maintainer comments read the same way.
- The 2026-06_rev13 entry below has the language list again that the 2026-09_rev4 sweep had shortened.

## [2026-09_rev6] - 2026-09-01

### Fixed

- `CLAUDE.md` and the README name all five upstream-owned paths (i.e., `lint_markdown.py`, `check_baseline.py`, `refresh_vendor.py`, `_vendor/`, `bundled_licenses/`), where they had named only the first two. The `sync/sync_to_skill.sh` script of pymarkdown-skill copies them in and stamps the version in `scripts/.pymarkdown-skill-version`.

## [2026-09_rev5] - 2026-09-01

### Changed

- Synced the pymarkdown-skill helpers at upstream release 0.2.4, which carries the em-dash and wording fixes that the 2026-09_rev4 sweep had applied to `lint_markdown.py` and `refresh_vendor.py` here. No behavior change.

## [2026-09_rev4] - 2026-09-01

### Added

- **Participial openings** (`G.participial-openings`) as a rule in the general layer, where it had been only a self-check item.

### Changed

- Every rule in the three layers carries a stable key after its name (e.g., `G.semicolons`, `S.significant`, `L.grounding-comments`). Cross-references in the layers, rationale, and self-check items cite these keys, so a rename or an insertion no longer breaks a reference.
- The `Rule:` field of a report carries the name followed by the key, as in `Semicolons (G.semicolons)`.
- Rule names are plain directives without punctuation or metaphor. Renamed: "Name the relation with a connective; don't just drop the pause" to **Name the relation with a connective**; "Cite, do not gesture" to **Cite specific works**; "Name the thing instead of pointing at it" to **No stand-in words**; "Anchor every sentence-initial *This*, *These*, *That*, or *It* to a noun" to **Anchor sentence-initial pronouns**; "Use *the* only for a referent the reader can already identify" to **Definite article only for known referents**; "Watch the combined load" to **Combined pause-mark count**; "Hedge from evidence, not from timidity" to **Hedge only from evidence**; "Introducer punctuation: `:` not `.` before a list or continuation" to **Colon before a list or continuation**; "Pick one example-list signal and stay with it" to **One example signal per document**; "Signal whether a parenthetical list is examples or exhaustive" to **Mark parenthetical lists as examples or exhaustive**; "Avoid redundant content; refer back instead" to **Refer back instead of repeating**; the LaTeX caption rule to **Caption punctuation**; the "significant" rule to **Reserve "significant" for statistics**; and the paper-versus-study tense rule to **Present tense for the paper, past tense for the study**.
- The prose of the bundle follows its rules. A `/ai-slop:review-repo` sweep fixed findings such as em-dash glyphs, semicolons joining independent clauses, and dropped *that*. The fixes are in the rule layers, skill and command files, README, `CLAUDE.md`, this changelog, docstrings and comments, manifest descriptions, and H1 titles. The `"before" -> "after"` notation uses an ASCII arrow. The release fixed `lint_markdown.py` here and synced the fix back to pymarkdown-skill.

### Fixed

- `init/SKILL.md` step 3 points to step 9 for the summary, not step 7.

## [2026-09_rev3] - 2026-09-01

### Added

- A density signal in the same rule for generic-truth sentences, true of any document on the subject, and evaluative sentences, which grade the preceding claim without adding to it. One such sentence can open a section or mark that a result matters. More than one such sentence per paragraph, or more than two or three per page-equivalent, is filler.

### Changed

- **Cut padding at the paragraph level** (`G.paragraph-padding`) defines windup as a sentence that announces what its own paragraph then does. A paragraph that opens a section is legitimate when it states the claim or purpose of the section or orients the reader across the subsections beyond the headings. Such a paragraph is windup when it merely lists the subsection headings or repeats content stated elsewhere.
- The **Reference** and **Clause Boundaries** rules, self-check item #24, and the rationale use periods where a colon or semicolon joined clauses ("Test: do X; if Y, do Z" is now "To test it, do X. If Y, do Z."). No rule content changes.

## [2026-09_rev2] - 2026-09-01

### Added

- A fourth **Reference** rule, **No stand-in words** (`G.stand-ins`). The rule replaces a stand-in word that the sentence could state directly (e.g., *ones*, *the former / the latter*, *respectively*) with the noun. If the clause then repeats the noun, the rule restructures the clause ("detect flaky tests among the generated ones" -> "detect which of the generated tests are flaky").

### Changed

- `scan_reference.py` lists a third kind of candidate, `stand-in` (i.e., *ones*, *the former*, *the latter*, *respectively*, *do / did so*, *those of / that / which / with*).
- The metrics step of the review skill names the `stand-in` kind.

## [2026-09_rev1] - 2026-09-01

### Changed

- Two sentences in `rules-rationale.md` (**Reference and clause boundaries**) use plain language instead of terms such as "frame" and "definite-heavy register". No rule or skill behavior changes.

## [2026-09] - 2026-09-01

### Added

- A **Reference** section in the general layer with three rules that share one test ("which one?"). Anchor every sentence-initial *This / These / That / It* to a noun. A summarizing noun must name something that the text has listed. Use *the* only for a referent that the reader can already identify.
- A **Clause Boundaries** rule in the general layer, **Keep *that* in formal prose** (`G.keep-that`). It restores the relativizer of a restrictive object relative ("the metrics that the benchmark reports") and the complementizer after a reporting verb ("the results show that the effect persists"). The rule does not apply after fixed heads, in quoted text, or in deliberately informal text (e.g., commit messages, code comments).
- `scan_reference.py`, which lists a `<file>:<line>:<col>` row for each sentence-initial *This / These / That / It* followed directly by a verb and each *such* + noun, outside LaTeX comments, code blocks, and common dummy-*it* frames.
- `/ai-slop:review` tests each row of `scan_reference.py` against its rule. It lists a reference under **Items requiring author judgment** when it cannot determine the antecedent, instead of guessing a noun.

## [2026-08_rev1] - 2026-08-27

### Changed

- **No invented compounds or verbs-as-nouns** (`G.no-coinages`) also covers a noun phrase coined ad hoc to name a specific artifact, document, or table, hyphenated or not. The rule replaces such a phrase with a description ("data-sources table" -> "a table listing all data sources").

## [2026-08] - 2026-08-26

### Added

- A punctuation rule in the LaTeX layer, **Em dashes are unspaced.** Write `word---word` without surrounding spaces, the American convention. The rule governs spacing only, and **Em-dashes** (`G.em-dashes`) and **Literal em-dash glyphs in source** (`G.em-dash-glyphs`) govern the choice of mark and the glyph. Verbatim quotes keep the spacing of their source.

## [2026-07_rev2] - 2026-07-24

### Added

- A **Phrases to Avoid** entry in the general layer against **"headline numbers" / "headline figures"**, in favor of naming the figures plainly (e.g., "the largest claims", "the most-cited figures", "the figures").

## [2026-07_rev1] - 2026-07-09

### Added

- A punctuation rule in the general layer, **Name the relation with a connective.** The rule applies when a flagged em-dash or colon introduces an example or a restatement. The fix is then a connective that names the relation, such as "e.g.," or "that is", rather than a bare period or comma. A mark that sets up a single payoff clause or introduces a true list stays.

## [2026-07] - 2026-07-01

### Added

- `refresh_tropes.py`, a maintainer script that refreshes the bundled trope snapshot (`shared/tropes-snapshot.md`) from the gist, then tropes.fyi, and keeps it bit-identical to upstream. It reports "already up to date" without rewriting when the fetched catalog matches the snapshot, and exits non-zero without touching it when both sources are unreachable.

### Changed

- The release protocol refreshes the bundled snapshot with every rev (`CLAUDE.md` rule 6 and the README "Maintainer notes").
- The README recipe for the refresh uses `refresh_tropes.py` instead of a raw `curl`.

## [2026-06_rev16] - 2026-06-29

### Added

- `scan_glyphs.py`, a deterministic recheck for glyphs that the per-section LLM pass undercounts. It prints a `<file>:<line>:<col>` row for each literal em-dash, en-dash, arrow, curly quote, ellipsis, or non-breaking space.
- `/ai-slop:review` takes the em-dash density from `scan_glyphs.py`. Every em-dash, arrow, curly-quote, ellipsis, and non-breaking-space row becomes a per-section finding, while `/ai-slop:review` leaves en-dashes in ranges and glyphs inside quotes or code to judgment.

### Changed

- **Plain, literal language** (`G.plain-language`) names the systems-jargon count nouns "a write", "a read", "a create", and "a delete" as verbs used as nouns, with the rewrite "a write request" or "a write operation".

## [2026-06_rev15] - 2026-06-29

### Added

- `/ai-slop:review-repo` also scans commit messages, which `scan_repo.py` reads from `git log` under a `commit <short-sha>` pseudo-path, so the report groups their findings by commit. `scan_repo.py` skips merge commits and standard trailer lines (e.g., `Co-authored-by`, `Signed-off-by`).
- Options that set which commits the scan reads. The default covers the most recent 200 commits. `--commits=<N>` sets another count, `--commits=all` the full history, `--commits=<range>` a git revision range (e.g., `main..HEAD`), and `--no-commits` turns commit scanning off.
- Commit-message findings are advisory, and `/ai-slop:revise` does not apply them.

## [2026-06_rev14] - 2026-06-26

### Added

- `/ai-slop:review-repo` also scans LaTeX (`.tex`) files and reviews the document body and the `%` comments as prose against the general rules. The LaTeX layer of `/ai-slop:review` remains the tool for citations, BibTeX, and section-aware checks.

## [2026-06_rev13] - 2026-06-26

### Added

- A repo mode, `/ai-slop:review-repo`, which checks every Markdown and plain-text file and the comments and doc-comments of source and config files against the general rules and the trope catalog. The mode writes `ai-slop-report.md` with findings grouped by file.
- `scan_repo.py`, the extractor for the new mode. It reads comments in Shell, Java, Kotlin, Python (including docstrings), JavaScript, and TypeScript; the rest of the C family (C, C++, C#), Go, Rust, Swift, Scala, Dart, Groovy/Gradle, Ruby, PHP, Perl, R, Lua, and Lisp/Clojure; the web and styling formats HTML, XML, Vue, Svelte, CSS, SCSS, and Less; SQL; and config formats such as YAML, TOML, INI, `.properties`, `.env`, Dockerfile, Makefile, CMake, and Terraform. The `COMMENT_SPECS` and `NAME_SPECS` tables in `scan_repo.py` are the authoritative list. The extractor ignores a `//` or `#` inside a string literal when it detects comments, and it skips a shell shebang.
- The extractor honors `.gitignore` in a git repository (it scans the tracked files). It skips generated files (a "DO NOT EDIT" or `@generated` header), lockfiles, binaries, vendored directories, and (in this revision) `.tex` source.

### Changed

- The version string is in ten callsites, with one in the new `review-repo` `SKILL.md`.
