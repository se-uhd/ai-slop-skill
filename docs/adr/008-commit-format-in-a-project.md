# How does a project check the format of its commit messages?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

Up to 2026-12_rev17, only the ai-slop repository checked its commit messages, with `scripts/check_commit_format.py` in the Git hook `commit-msg`, and the script held the scopes of ai-slop. Other projects also have a format for commit messages. The message of a commit exists as a file only in the Git hook. A hook of an agentic coding tool before `git commit` would have to read the message from the shell command, and a hook after `git commit` runs when the commit already exists, which a chained `git push` may already have pushed.

## Considered Options

* A hook of the agentic coding tool before `git commit`, which reads the message from the command.
* A hook of the agentic coding tool after `git commit`, which checks the message of `HEAD`.
* The Git hook `commit-msg`, which runs a copy of the check in the project.
* A check of the commits of a revision range in the CI of the project, such as the commits of a pull request.

## Decision(s)

The third option, because Git passes the message as a file before it records the commit.

* `plugins/ai-slop/scripts/check_commit_format.py` reads its settings from `.ai-slop/commit-format.json`: the types, the scopes, the length of the subject and of the lines, a body of bullets or of free text, and the pattern of the subject of a release. Every key is optional, and the defaults are the format of ai-slop.
* `/ai-slop:install-lint-hooks` copies the script to `.ai-slop/check_commit_format.py`, since Git cannot find the installed plugin, and adds its call to the Git hook `commit-msg`.
* The ai-slop repository runs the script of its working tree with its own `.ai-slop/commit-format.json`, which lists the skills as scopes.

The CI of a project can add the fourth option, because a clone without `core.hooksPath` commits without the Git hook. `plugins/ai-slop/scripts/check_commit_range.py` checks the commits of a pull request with the same settings, and `/ai-slop:install-lint-hooks` copies it next to `.ai-slop/check_commit_format.py` and proposes the step for the CI. Unlike the Git hook, the range check rejects a subject for a fixup, a squash, or an amend, because the author must squash such a commit before a merge. The range check also skips the commits of bots.

## Consequences

* The Git hook checks the commits of people as well, since the project chose the format for all commits.
* Each clone must run `git config core.hooksPath .githooks` once.
* The copy does not change with an update of the plugin. A new run of `/ai-slop:install-lint-hooks` replaces it.
