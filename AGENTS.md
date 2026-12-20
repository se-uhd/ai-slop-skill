# AGENTS.md

Maintainer guidance for the `ai-slop` plugin. (This file is the
development guide for the repo itself, not the `WRITING.md` that
`/ai-slop:install-project-writing-rules` generates for project repositories.)

## Release protocol (read before bumping the version)

Releases use CalVer and number the releases of a month: `YYYY-0M` for the first
release of a month (implicit `rev0`), then `YYYY-0M_rev1`, `_rev2`, ... (see README
"Versioning"). Every release must follow these rules, because each release is
a pushed tag that others can pull:

1. **Release once the change is settled, not once per iteration.** Each release is
   published, so make one only when the work is finished and has been
   checked against the main use of the plugin (academic writing) and against the
   existing rule sets, rather than at the first version that passes the smoke
   suite. Ask the maintainer before the release commit, the tag, and the push.
   A correction to a release made in the same session, such as a fix to
   the design of a rule that shipped minutes earlier, must be a squash into
   that release, not a new release. Soft-reset to the previous release, fold the work
   into one commit, restore the version strings and merge the CHANGELOG entries
   so that the record contains the settled change rather than the route to it,
   delete the extra tag locally and on the remote, and force-push `main` and the
   retargeted tag. Once the session has ended, or anyone may have pulled the tag,
   rule 3 governs instead and the fix must be a new release.
2. **Every version bump must be its own commit AND have a matching git tag.** After
   bumping the version, create `git tag YYYY-0M_revN` on that commit and push
   it. A release without its tag is not done. List the current month's tags
   with `git tag -l "$(date +%Y-%m)*"`. The next release takes the highest current
   number + 1 (the bare `YYYY-0M` tag is `rev0`, so the release after it is `_rev1`).
3. **Never amend, rebase, or rewrite a commit that is already tagged, released,
   or pushed as part of ordinary work.** If more work is needed after a release,
   it must be a NEW release with a NEW commit and tag. Amending a released commit
   orphans its tag and breaks the linear release history. A history repair that
   the maintainer asks for is an exception, and so is the same-session squash
   in rule 1, which uses its own procedure. For a repair, rewrite with `git filter-branch
   --tag-name-filter cat -- --branches --tags` so every tag points to its corresponding rewritten
   commit. Verify against `refs/original` that the trees are unchanged and that
   no tag is left off `main`. Force-push `main` and `--tags` together, because a
   forced branch push alone leaves every tag on a commit that the branch no
   longer reaches. Record the repair in the CHANGELOG entry of the release that
   includes it, as the 2026-09_rev15 entry does.
4. **Keep the 19 version strings in sync.** The version string is in
   `plugins/ai-slop/.claude-plugin/plugin.json` (canonical),
   `.claude-plugin/marketplace.json`, the `metadata.version` frontmatter of
   each `SKILL.md`, and the `**Skill version:**` line in the report template
   `review-document/references/report-template.md`. `write_global_writing_rules.py`
   and `write_project_writing_rules.py` read it from `plugin.json`. `test_version_strings_in_sync` in the smoke suite enforces
   this. Do not add a `version` field to the pi manifest `package.json`.
5. **Run the smoke suite before every commit:**
   `python3 plugins/ai-slop/scripts/tests/run_smoke_suite.py`. It must be green.
   Before a release, also run `python3 scripts/check_trope_catalog.py`, which
   reports the entries of the trope catalog that changed since the baseline.
6. **Release tags must be ancestors of `main`.** The release history is linear:
   `... revN -> revN+1 -> ...`. If a tag is not reachable from `main`, the history is
   broken and must be repaired before the next release.

## Other conventions

- First-party Python helpers must be stdlib-only. The only vendored code is
  PyMarkdown (plus its pure-Python deps) under `scripts/_vendor/`. Only
  `lint_markdown.py` and `check_baseline.py` may import from the vendored
  code. Six paths are owned by the upstream pymarkdown-skill repo and
  copied in by its `sync/sync-linter.sh`, which stamps the upstream
  version in `scripts/.pymarkdown-skill-version`: `lint_markdown.py`,
  `fix_markdown.py`, `check_baseline.py`, `refresh_vendored_code.py`,
  `_vendor/`, and `bundled_licenses/`. Do not edit any of them here. Fix them upstream,
  release there, and re-sync. Do not add pip-installed runtime deps.
- All first-party Markdown must lint clean:
  `python3 plugins/ai-slop/scripts/lint_markdown.py <file>`.
- **Changing the rules is an edit in three places.** A new or reworded rule in
  `shared/rules-general.md`, `shared/rules-scientific.md`,
  `shared/rules-latex.md`, `shared/rules-economist.md`, or
  `shared/rules-ste.md` also needs a self-check item of that rule set with its
  key, either a new item or an existing one, and an entry in
  `shared/rules-rationale.md` whenever a reader could push back on it. The
  bold name of a rule must state the rule as an imperative or a short claim,
  since `/ai-slop:install-global-writing-rules` exports the names as the core, which must stay below
  3,000 tokens. A self-check item must contain the name of the check and the key, and
  the test, the thresholds, and the exceptions must be only in the rule. Every
  rule must carry a stable key (`G.`/`S.`/`L.`/`E.`/`T.` plus a slug) that
  reports and cross-references use. `test_rule_keys_unique_and_resolvable` in
  the smoke suite enforces the key invariants: one key per rule bullet, unique
  across the rule sets, a key in every self-check item, and no dangling key in the
  rule sets, the rationale, or a `SKILL.md`.
  `test_every_rule_key_in_a_self_check_item` fails when a key is in no
  self-check item of its rule set. Its exempt list contains the rules that have
  nothing to scan for, such as the scope of a rule set.
- **Commit messages must follow Conventional Commits with length limits.** The
  subject must have the form `type(scope)!: description`, at most 72
  characters, and no final period. The description must be an imperative,
  such as `add a rule for noun chains`. The type must be `feat`, `fix`,
  `docs`, `refactor`, `test`, `build`, `ci`, `chore`, `perf`, or `revert`, and
  `!` marks a breaking change. A change to a rule set or a `SKILL.md`
  changes what the skills do, so it must be `feat` or `fix`, and `docs` is for
  the README, the files under `docs/`, this file, and the changelog. The scope
  is optional. It must be the name of a skill, the name of a rule set (i.e.,
  `general`, `scientific`, `latex`, `economist`, or `ste`), `scripts` for the
  helpers in `plugins/ai-slop/scripts/`, `vendor` for the synced linter,
  `manifests` for the three manifests, or `release`. A blank line and 1 to 5
  bullets must follow the subject. Each bullet must start with a hyphen and a
  space and have at most 2 lines of at most 72 characters, with continuation
  lines indented by two spaces. The trailers, such as `Co-Authored-By:`, must
  come last, after a blank line. A release commit must have the subject
  `chore(release): YYYY-0M_revN` and bullets that summarize the release.
- **`scripts/check_commit_format.py` enforces the format.** Its Git hook in
  `.githooks/` checks each commit in every client. Enable it once per clone
  with `git config core.hooksPath .githooks`, and as an agent, run this
  command before your first commit when `git config core.hooksPath` does not
  print `.githooks`. The workflow `check-commit-messages.yml` runs
  `scripts/check_commit_range.py` on the commits of a pull request and of a
  push to `main`. It skips the commits up to the tag `2026-11_rev9`, since
  rule 3 keeps their released messages.
- **The runners of the scans must not depend on the agent clients.** Each
  runner, such as `scan_text.py`, reads files or stdin, takes its settings as
  command-line options, prints its rows on stderr, and exits with 1 for an
  issue, 2 when it cannot scan the input, and 0 otherwise. Only the hook
  commands in the configuration of a project read the event of a client, so no
  script of the plugin may parse an event, write an answer format of a client,
  or write a client configuration. `copy_scans.py` copies the runners and the
  modules in its `MODULES` into `.ai-slop/hooks/` of a project, and
  `test_copy_scans_and_remove_scans` fails when a module that the copy imports
  is missing. Only a row that does not need judgment, such as a glyph in prose,
  is an issue. Without `--ste`, the runners may apply only the rules of the
  core that `/ai-slop:install-global-writing-rules` writes, and
  `test_runners_apply_only_the_rules_of_the_core` fails on any other rule.
- **The client configurations of this repository call the runners of its
  working tree,** as `docs/maintainer-notes.md` describes. Do not run
  `/ai-slop:copy-scans` here, since it would add a copy.
- **Commit messages must also follow the general rule set.** They are prose, and
  `/ai-slop:review-repo` scans them with every other file. Correcting a pushed
  message means rewriting history, which rule 3 above allows only as a
  deliberate repair. Run `scripts/check_commit_format.py` and the scan
  `plugins/ai-slop/scripts/scan_commit_message.py --glossary=GLOSSARY.md` on
  the message file in a command of its own, judge each warning, and commit
  and tag in a later command. A warning does not stop a chained `git commit`.
  `docs/maintainer-notes.md` lists the recurring failures.
- **The general rule set adapts the trope catalog of tropes.fyi.** The skills
  do not load the catalog, and the plugin must not contain a copy of it. When
  `scripts/check_trope_catalog.py` reports a new or changed entry, decide
  whether a rule must change, write the change in the words of the plugin, and
  then run `scripts/update_trope_catalog_baseline.py` and record the keys of
  the rules in `scripts/trope-catalog-baseline.json`.
- **The plugin must follow its own rules.** When a rule is added or tightened,
  revise the prose of the repository itself for the pattern in the same release: the
  Markdown files, the skill files, and the Python docstrings and
  comments. The opt-in STE rule set is an exception. Only the changelog follows
  it, so a change to an STE rule does not need this revision. Between such revisions,
  `test_first_party_prose_avoids_the_plain_words_seeds` runs `extract_repo_text.py` over
  the repository and fails when "lives in", "shape", or "cut" before a release,
  tag, branch, or reference appears outside a quoted example, and
  `test_first_party_prose_avoids_possessives_on_text_units` fails when 's follows
  a text or repository unit such as "report" or "sentence" outside a quoted
  example or code span.
  `/ai-slop:review-repo` finds clause-joining semicolons in its next run,
  since a count cannot tell them from list separators. Released `CHANGELOG.md`
  entries may be edited only to correct or complete the record, or in a revision
  of their prose or format that the maintainer asks for, and never to change
  what they record. Leave upstream-owned files to their own repo.
- **The changelog must have one bullet per change.** Each release in
  `CHANGELOG.md` must list its changes under the headings `### Added`,
  `### Changed`, `### Removed`, `### Fixed`, and `### Unchanged`, in this order
  and only where they apply. A bullet must record one change, which is a change
  to one component or one behavior, with its details and reasons. Unlike the
  rest of the prose of the repository, the changelog must follow the STE rule set.
- **`scripts/check_markdown_limits.py` checks the length and structure of the
  Markdown files.** `scripts/markdown_limits.toml` sets each limit with its
  source: the structure of the changelog, at most 4 sentences per bullet in
  `[Unreleased]` and later releases, at most 5,000 tokens in the body of a
  `SKILL.md`, at most 200 lines in `AGENTS.md` and `CLAUDE.md` together, and
  at most 200 lines and 60 lines per section in `README.md`. To meet a limit,
  move text instead of cutting it. Move reference material of a skill into its
  `references/` directory, with a pointer at the step that needs it, and a
  README section into `docs/`. The smoke suite runs the check.
- **`GLOSSARY.md` defines the terms of the repository.** Use its terms in all
  prose, commit messages included. Each of its deprecated terms is deprecated
  in every sense, so list a phrase where the word alone has correct uses, and
  give a new concept a row with a term check before the prose uses its term.
  `test_first_party_prose_follows_the_glossary` fails on each deprecated term.
- **The glossary format and the text extraction are shared.**
  `shared/glossary-format.md` defines the `GLOSSARY.md` format for the six
  glossary skills, and no `SKILL.md` may repeat it. `parse_glossary.py` parses
  the table of deprecated terms in that format and in the other formats that
  its docstring lists, and the term-check scans read the verdicts of the term
  check in the Source cells. A change to the column Deprecated term or to the
  form of a verdict must therefore change the parser, the scans, and their
  smoke tests in the same release. A glossary term must never also be a
  deprecated term. `find_terms_listed_as_deprecated.py` lists each one that a
  glossary lists as deprecated, every glossary skill runs it, and
  `test_find_terms_listed_as_deprecated` covers it.
  `extract_repo_text.py` extracts the text for `/ai-slop:review-repo` and the
  repository glossary skills, and `find_deprecated_terms.py` imports its
  `extract_file` to read files in the same way.
- Generated artifacts (`ai-slop-report.md`, `grounding-cites.json`,
  `grounding-quotes.json`) must never be committed. The skills add them to the
  `.gitignore` of the target repo.
