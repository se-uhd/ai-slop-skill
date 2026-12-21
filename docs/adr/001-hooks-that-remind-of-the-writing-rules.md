# What should the hooks of ai-slop do with the text that an agent writes?

## Decision Metadata

### Status

Accepted

### Date

2026-12-21

### Involved

* Sebastian Baltes (decision)
* Claude Code (analysis and implementation)

## Context

Up to 2026-12_rev17, `/ai-slop:install-hooks` copied five runners and the detectors into `.ai-slop/hooks/` of a project, and the hooks passed each text of an agent to a runner: the text that an edit inserted, a commit message, the texts that a shell command posted, a brief, a report of a subagent, and a reply. A test in two teaching repositories on 2026-12-21 showed these problems:

* Only a glyph, such as an em-dash or an arrow, blocked an action. The rules that need judgment, which are most of the general rule set, did not reach the agent at all.
* A warning, such as a sentence that opens with *This*, reached the agent only together with an error.
* The Git hook `commit-msg` blocked the commits of the user for a glyph that the user typed.
* After an edit next to an arrow that the user had written, the hook blocked the agent for the arrow.
* The rules for source files applied to replies and briefs, which no renderer processes.
* A use of a deprecated term of the glossary was only a warning.
* Each project held a copy of the runners, and each hook command parsed the hook event with `jq`. The hook command for an `apply_patch` patch of Codex was a jq program of about 1,000 characters.

## Considered Options

* Keep the runners, and remove the overreach: check only the text that an edit adds, make a deprecated term an error, and stop printing warnings.
* Keep the runners, and make a use of a deprecated term the only finding that blocks.
* Replace the runners with hooks that remind the agent to check its text against the writing rules.

## Decision(s)

The third option, because the hooks should primarily remind the agent to apply the core of the writing rules, and a detector can check only a small part of them.

* The hooks give one prompt: "Check the text that you just wrote against the writing rules in `<path>`. Change only the sentences that break a rule."
* The hooks give the prompt after an edit ([ADR-003](003-a-note-after-an-edit.md)) and before a shell command that commits or posts a text ([ADR-004](004-a-block-before-a-commit-or-a-post.md)).
* The hooks do not give the prompt at the end of a turn, at the end of a subagent, before a brief, or with the prompt of the user. At the end of a turn, the user has already seen the reply, and a block repeats it. A brief and a report go to an agent, not to a person. A prompt with each message of the user adds the same text to every turn, which the installed writing rules already put into the context.
* The new rule `G.project-glossary` asks the agent to check its wording against the `GLOSSARY.md` of the working directory, so the deprecated terms reach the agent through the writing rules. `/ai-slop:check-glossary`, `/ai-slop:check-repo-glossary`, and the smoke suite of ai-slop still find each use of a deprecated term with `find_deprecated_terms.py`.

## Consequences

* The runners, `run_scans.py`, `parse_shell_command.py`, `copy_runners.py`, and `remove_runners.py` are removed. The detectors stay for the review skills.
* The agent checks its text against all rules of the core, including the rules that need judgment, but the hooks cannot show whether the agent checked its text.
* A project does not hold a copy of the runners, and the hooks come with the plugin ([ADR-005](005-hooks-in-the-plugin.md)).
* The rules for glyphs are removed as well ([ADR-002](002-no-rules-for-glyphs.md)).
