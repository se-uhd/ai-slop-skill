# AI Slop Review Skill

A plugin of [Agent Skills](https://agentskills.io/home) that catches AI slop in prose and enforces conventions for clear writing. It works on any text, such as a Markdown draft, documentation, or a blog post, and on the text of a whole repository, including code comments and the messages that a program shows. A glossary of one term for each concept keeps the terminology of a document or a repository consistent. The plugin adds a scientific rule set for empirical software engineering papers (e.g., voice and tense, statistical reporting per APA/IEEE/ACM, citations) and a LaTeX rule set for LaTeX source (e.g., BibTeX, `\citeauthor`, `% GROUNDING`). Both rule sets load automatically for `.tex` source, and `--scientific` opts a non-LaTeX manuscript into the scientific rule set. Optional rule sets apply rules based on ASD-STE100 Simplified Technical English (`--ste`) and core advice from *Writing with Style: The Economist Guide* (`--economist`) to any input. Agent Skills is an open standard originally developed by Anthropic and now read by Claude Code, Cursor, GitHub Copilot, OpenAI Codex, and pi, among others. The rest are in the [list of the agentic coding tools that support Agent Skills](https://agentskills.io/clients).

The writing rules are in rule sets (see [Rule sets](docs/rule-sets.md)). The general rule set adapts the patterns of the AI trope catalog at [tropes.fyi](https://tropes.fyi) by Ossama Chaib, such as negative parallelism, em-dash addiction, and rule-of-three groupings, in the words of this plugin and with its exceptions. The skills read the rules from the plugin and do not fetch the trope catalog.

Stylistic checks require a problem in context and a replacement that preserves the argument, including purpose, distinctions, emphasis, and voice. Word matches and counts prompt inspection but do not require rewriting a passage that already works. Explicit conventions such as spelling and citation syntax still apply, and reviews identify those corrections separately from clarity problems.

## Versioning

The plugin uses CalVer and numbers the releases of a month: `YYYY-0M` for the first release of a calendar month (the implicit `rev0`), then `YYYY-0M_rev1`, `YYYY-0M_rev2`, ... for subsequent releases that month. The version string appears in eighteen places, and the smoke suite checks that they agree: `plugins/ai-slop/.claude-plugin/plugin.json` (canonical), `.claude-plugin/marketplace.json`, the `metadata.version` field of each of the fifteen `SKILL.md` files, and the `**Skill version:**` line in the report template `review-document/references/report-template.md`. `write_global_writing_rules.py` and `write_project_writing_rules.py` read the version from `plugin.json` when they write a file. Git tags follow the same scheme. The pi package manifest (`package.json`) does not have a version field, because pi pins a git install to a tag.

## Dependencies

The skills call small Python 3 helper scripts under `plugins/ai-slop/scripts/` for their deterministic steps, such as LaTeX root detection, reference verification, and Markdown linting. Requirements:

- `python3` (latest stable, and CI pins to 3.14). The first-party helper scripts use only the Python standard library. The Markdown linter is [PyMarkdown](https://github.com/jackdewinter/pymarkdown), vendored pure-Python with its dependencies under `plugins/ai-slop/scripts/_vendor/`. `lint_markdown.py`, `fix_markdown.py`, and the maintainer-side `check_baseline.py` run against that vendored copy. These three scripts, `refresh_vendored_code.py`, the vendored copy, and `bundled_licenses/` are synced from the upstream [pymarkdown-skill](https://github.com/se-uhd/pymarkdown-skill) repo and must not be edited here. Users do not need to `pip install` anything.

The helper scripts do not have other runtime dependencies. Apart from the DBLP setup below, two of them reach the network: reference verification (`verify_references.py`, CrossRef and doi.org) and the grounding quote check (`check_quotes.py` and `mark_quotes_unverified.py`, for a quote with a URL as its source). Offline, reference verification reports each lookup as `unchecked-offline`, and the review still completes.

Reference verification reads DBLP from a local database, since the DBLP web API rate-limits a long bibliography. Build the database once with `python3 plugins/ai-slop/scripts/build_dblp_database.py`. It downloads the newest monthly DBLP dump (about 1.1 GB, checksum verified) and builds a SQLite database with a full-text title index (about 4 GB, five to ten minutes). The database is at `$AI_SLOP_DBLP`, else at `~/dblp/dblp.db`, and `update_dblp_database.py` replaces it with the newest dump. A database with the same schema that another tool built works as well, so point `AI_SLOP_DBLP` at it instead of building a second one. Because dblp.org shows a bot check to scripts, `python3 plugins/ai-slop/scripts/export_dblp_records.py <key>` writes the BibTeX entry that dblp.org exports for a DBLP record from the dump beside the database. The script leaves out the `timestamp` field, because the dump does not record it, and `--title` finds a record by its title. `--lean` writes shorter entries without the editors, the publisher, a URL beside the DOI, and the location, the dates, a leading "Proceedings of the", and the further events of a joint conference in the title of the proceedings. `update_bib_entries.py references.bib` writes the entries with a DBLP key in a bibliography again and keeps each entry with the field `manualupdate`, which marks a change by hand, such as a corrected title. Without a database, the check names the command that builds it, still verifies the DOIs, and reports an entry without a DOI that CrossRef does not hold as `unchecked`. Set `CROSSREF_MAILTO` to your email address, or pass `--mailto`, so that CrossRef serves the check from its polite pool, which allows more requests than the public one.

## Install as a Claude Code plugin

```text
/plugin marketplace add se-uhd/ai-slop-skill
/plugin install ai-slop
```

Fifteen slash commands become available:

| Command | What it does |
|---|---|
| `/ai-slop:review-document` | Reviews one document against the rules and writes `ai-slop-report.md`. |
| `/ai-slop:review-diff` | Reviews only the lines that changed against a git base (default `HEAD`). |
| `/ai-slop:review-repo` | Reviews the files, code comments, user-facing strings, and commit messages of a whole repository. |
| `/ai-slop:apply-review-report` | Applies the suggested changes of a report to the source. |
| `/ai-slop:ground-citations` | Fills the missing `% GROUNDING` comments of a LaTeX paper with quotes from the cited sources. |
| `/ai-slop:write-glossary` | Writes or updates `GLOSSARY.md` for one document, checks each term against the literature of its field, and checks the document for competing terms. |
| `/ai-slop:check-glossary` | Checks one document and its glossary against each other without changing either. |
| `/ai-slop:convert-glossary` | Converts the glossary of one document to the format of the plugin and its definitions to the form of ISO 704, and then checks the document. |
| `/ai-slop:write-repo-glossary` | Writes or updates `GLOSSARY.md` for a whole repository, checks each term against sources outside the repository, and checks its files for competing terms. |
| `/ai-slop:check-repo-glossary` | Checks a whole repository and its glossary against each other without changing either. |
| `/ai-slop:convert-repo-glossary` | Converts the glossary of a repository to the format of the plugin and its definitions to the form of ISO 704, and then checks the repository. |
| `/ai-slop:install-project-writing-rules` | Copies the rules into a project-local `WRITING.md` and references it from `AGENTS.md`. |
| `/ai-slop:install-global-writing-rules` | Sets up the core of the general rules, with pointers to the full rule sets, for the current agentic coding tool across projects. |
| `/ai-slop:install-hooks` | Copies the runners and the detectors into one project and writes the hook commands of its agentic coding tools and its Git hook, which pass the prose that agents write to the runners. |
| `/ai-slop:remove-hooks` | Removes these hook commands and the copy from a project. |

`review-document`, `review-diff`, and `install-project-writing-rules` choose the rule sets by the table under [Rule sets](docs/rule-sets.md). `review-repo` loads the general rule set, adds the scientific rule set with `--scientific`, and never loads the LaTeX rule set, since it reviews the prose and code comments of a repository rather than a single paper. `--ste` and `--economist` add their optional rule sets in `review-document`, `review-diff`, `review-repo`, `install-project-writing-rules`, and `install-global-writing-rules`, and `--ste` also in the six glossary skills.

Run the commands from your project directory. An explicit path as an argument overrides the input that a command detects there. The sections under [Skill workflows](docs/skill-workflows.md) cover each command. The skills also trigger on matching requests (e.g., "audit this draft for AI slop", "check my edits before I commit", "apply the review report", "ground the citations", "set up writing rules in this repo").

To pick up a new release, refresh the plugin marketplace and reload plugins:

```text
/plugin marketplace update ai-slop
/reload-plugins
```

The marketplace update reports `(1 plugin bumped)` when a new version is found and installs it. `/reload-plugins` activates the new skills in the running session. To skip the manual refresh, enable auto-update for the marketplace: run `/plugin`, open the **Marketplaces** tab, select `ai-slop`, and choose **Enable auto-update**. Claude Code then refreshes the marketplace and installs the latest plugin version at startup.

## Install in Codex

Codex accepts the existing Claude-compatible plugin and marketplace manifests, so Claude Code and Codex install the same plugin. With a Codex CLI that provides `codex plugin`:

```bash
codex plugin marketplace add se-uhd/ai-slop-skill
codex plugin add ai-slop@ai-slop
```

For a local checkout, pass its absolute path instead of `se-uhd/ai-slop-skill` to the marketplace command. In Codex, use `/skills` or type `$` to select one of the fifteen `ai-slop:` skills, then provide the path and flags. For example, select `ai-slop:review-document` and add `draft.md --ste`. The `/ai-slop:` examples throughout this README and the files under `docs/` are Claude Code slash commands. In Codex they refer to the corresponding skill. Natural-language requests can activate the skills in both agentic coding tools.

See the official [plugin installation guidance](https://developers.openai.com/plugins/build/plugins) and [Codex skill invocation guidance](https://learn.chatgpt.com/docs/build-skills). Python 3 and the network requirements listed above apply to Codex as well.

## Install in pi

The repository root is a [pi package](https://pi.dev), with the paths of the fifteen skills in its `package.json`. Install it from a release tag, replacing `<tag>` with a tag from the [tag list](https://github.com/se-uhd/ai-slop-skill/tags):

```bash
pi install git:github.com/se-uhd/ai-slop-skill@<tag>
```

Without `@<tag>`, pi follows the default branch instead of a release. `pi -e git:github.com/se-uhd/ai-slop-skill` loads the package for one session without adding it to your settings. For a local checkout, pass its absolute path to `pi install`.

Pi names the skills after their directories, so invoke them with `/skill:<name>` followed by the path and flags, for example `/skill:review-document draft.md --ste`. The `/ai-slop:<name>` examples throughout this README and the files under `docs/` correspond to `/skill:<name>` in pi. Natural-language requests can activate the skills as well.

A tag pins the install, and `pi update` does not move it. To pick up a new release, run `pi install` again with the new tag. Pi identifies a git package by its URL without the ref, so the new tag replaces the old one. `pi update git:github.com/se-uhd/ai-slop-skill` updates an install without a tag.

If another installed package provides a skill with the same name, such as `review-document`, pi keeps the skill that it discovers first and shows a warning at startup. Run `pi config` to disable one of the two. Python 3 and the network requirements listed above apply to pi as well. `/skill:ground-citations` fetches the cited sources, so pi needs a way to read web pages, such as a web-fetch extension or shell access to a tool such as `curl`.

## Use in other agentic coding tools

The skills follow the [Agent Skills specification](https://agentskills.io/specification). The `plugins/ai-slop/` plugin contains fifteen workflows under `skills/`, with shared content in `shared/` and helper scripts in `scripts/`. Keep the whole plugin together, because copying a single skill directory omits its shared dependencies. Each workflow resolves the paths of the plugin from the location of its own `SKILL.md` supplied by the agentic coding tool, and runs helper scripts by absolute path while keeping the user's project as the working directory, so no Claude-specific environment variable is needed.

For Claude Code, Codex, and pi, use the installation instructions above. For another agentic coding tool, register the fifteen skill directories while preserving their relative paths to `shared/` and `scripts/`. The [list of the agentic coding tools that support Agent Skills](https://agentskills.io/clients) links to the installation instructions of each tool.

## Hooks

The hooks pass the prose that an agent writes in one project to a runner while the agent works. A runner scans one of these texts with the deterministic detectors of the plugin: the text that an edit inserts, a commit message, the texts that a shell command posts with `gh` or `glab`, a brief or a report of a subagent, or a reply. An error, such as an em-dash or an arrow in prose, sets exit code 1, and the runner prints it with its rule and its line. For a warning, the agent must read the context to decide whether the text breaks the rule, so a warning does not change the exit code.

The runners do not depend on an agentic coding tool: a hook command of the project reads the hook event and passes the text or the path to a runner, such as `scan_text.py`. By default, the runners apply only the rules of the core that `/ai-slop:install-global-writing-rules` installs. To set up the hooks in a project:

1. Run `/ai-slop:install-hooks` (`$ai-slop:install-hooks` in Codex, `/skill:install-hooks` in pi) and name the agentic coding tools. The skill copies the runners and the detectors that they import into `.ai-slop/hooks/`. It then adds the hook commands to the configuration of each agentic coding tool, such as `.claude/settings.json` for Claude Code, and to the Git hook `commit-msg`. Run it again after an update of the plugin to update the copy.
2. Make sure that `python3` is on the `PATH`, and for Claude Code and Codex also `jq`, which their hook commands use to read the events.
3. In Codex, trust the project and review its hooks with `/hooks`. Pi loads an extension only when it starts at the root of a trusted project.
4. Start a new session. Commit `.ai-slop/hooks/` and the configurations, so that collaborators get the same hooks.

`/ai-slop:remove-hooks` removes the hook commands and the copy. [Hooks](docs/hooks.md) lists the runners, their inputs and exit codes, and the hook commands of this repository for Claude Code, Codex, and pi.

## Use as a system prompt

For chat UIs or LLM APIs without Agent Skills support, paste the contents of the rule sets (`rules-general.md`, plus `rules-scientific.md`, `rules-latex.md`, `rules-economist.md`, and `rules-ste.md` for the kind of your text) into the system prompt. `/ai-slop:install-global-writing-rules --full <path>` writes the general rule set into one file at `<path>`, ready to paste or to add to a claude.ai Project as knowledge. Without `--full`, the agent writes the core of the rules for an agent that can run the review skills: the name and the rule ID of each rule, below 3,000 tokens ([details](docs/skill-workflows.md#ai-slopinstall-global-writing-rules)).

## Documentation

- [Rule sets](docs/rule-sets.md) covers the five rule sets and the flags that select them.
- [Skill workflows](docs/skill-workflows.md) covers the steps, options, and output of each skill.
- [Hooks](docs/hooks.md) covers the runners that the hooks of a project call, their inputs and exit codes, and the hook commands for each agentic coding tool.
- [Maintainer notes](docs/maintainer-notes.md) covers how to refresh the vendored linter, release, write commit messages, check the Markdown files, and validate the manifests.
- [`AGENTS.md`](AGENTS.md) is the development guide for this repository, with the release protocol and the conventions.
- [`CHANGELOG.md`](CHANGELOG.md) lists the changes of each release.

## Repository layout

The plugin is under `plugins/ai-slop/`: `skills/` holds the fifteen `SKILL.md` workflows, which Claude Code offers as the `/ai-slop:` slash commands, and `shared/` the five rule sets, the rationale doc, and the glossary format. `scripts/` holds the vendored Markdown linter under `_vendor/` and the helper scripts, which use only the Python standard library: one detector per rule (`find_*.py`), the runners that the hooks call (`scan_*.py`, with their shared code in `run_scans.py`) and the scripts that copy and remove them (`copy_runners.py`, `remove_runners.py`), the extraction of the text of a repository (`extract_repo_text.py`), the glossary scripts (`parse_glossary.py`, `find_terms_listed_as_deprecated.py`), the writers of the rules (`write_global_writing_rules.py`, `write_project_writing_rules.py`), and the scripts for citations, BibTeX, reference verification, DBLP, and grounding comments. The marketplace manifest is at `.claude-plugin/marketplace.json` and the plugin manifest at `plugins/ai-slop/.claude-plugin/plugin.json`. The root `package.json` is the pi package manifest, which lists `plugins/ai-slop/skills` under its `pi.skills` key.

## Acknowledgements

The AI trope catalog is the work of [Ossama Chaib](https://ossama.is) at [tropes.fyi](https://tropes.fyi). The general rule set adapts the patterns of the trope catalog in the words of this plugin, and all credit for the trope catalog goes to its author. The rule sets (`rules-general.md`, `rules-scientific.md`, `rules-latex.md`, `rules-economist.md`, `rules-ste.md`) are maintained by the [Software Engineering Group at Heidelberg University](https://github.com/se-uhd). The STE rule set adapts writing rules from the ASD-STE100 Simplified Technical English standard, which ASD maintains, and reproduces neither the standard nor its dictionary. The Economist rule set distills core advice from Lane Greene's *Writing with Style: The Economist Guide* (2023), chiefly the introduction and chapters 1 through 5, into rules and examples written for this plugin. The book is not distributed or needed at runtime.

## License

First-party content is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [`LICENSE`](LICENSE).

Third-party software in `plugins/ai-slop/scripts/_vendor/` is distributed verbatim under its own licenses (MIT, BSD-3-Clause, PSF-2.0). See [`plugins/ai-slop/scripts/_vendor/NOTICE`](plugins/ai-slop/scripts/_vendor/NOTICE) for per-package attribution and full license texts.

The AI trope catalog is third-party content by [Ossama Chaib](https://ossama.is) at [tropes.fyi](https://tropes.fyi), and it does not declare an explicit license. No copy of it is distributed here, and the baseline of `scripts/check_trope_catalog.py` holds only the name, the status line, and a hash of each entry. All rights to the trope catalog remain with the original author.
