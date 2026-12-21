# Hooks

The hooks of ai-slop pass the prose that an agent writes in a project to a runner while the agent works. The runner scans the text with the deterministic detectors of the plugin, which the review skills run before their reading pass, so the agent gets each error when it writes the text. The rules for which a reviewer decides each case stay with `/ai-slop:review-document` and its variants.

The runners do not depend on an agentic coding tool. A runner reads the text from files or stdin, takes its settings as command-line options, prints its findings on stderr, and exits with a code. Each project calls the runners from the hooks of its agentic coding tools and from its Git hooks. A hook command reads the hook event and passes the text or the path to the runner, so a new field or tool name in a release of an agentic coding tool requires a change of a hook command in the project, not a release of ai-slop.

## Install the hooks in a project

`/ai-slop:install-hooks` runs `scripts/copy_runners.py`, which copies the runners and the detectors that they import into `.ai-slop/hooks/` of the project, with the version of the plugin in `VERSION`. The agent then writes the hook commands that call the runners for the agentic coding tools that the user names. Once the copy is committed, the collaborators of the project can run the hooks without installing ai-slop. A later run of the skill replaces the copy with the scripts of the installed release and keeps the hook commands. `/ai-slop:remove-hooks` removes the hook commands and then the copy, with `scripts/remove_runners.py`. The scripts do not write a configuration of an agentic coding tool or of Git, since only the skills write the hook commands. The runners need `python3` on the `PATH`, and the hook commands of the agentic coding tools also need `jq`.

## Runners and exit codes

| Call | Text |
|---|---|
| `scan_files.py <file>...` | Prose files as a whole, and the comments of source files |
| `scan_files.py --changed <file>...` | The same files, with only the findings on the lines that differ from HEAD in Git |
| `scan_inserted_text.py <file>` | The text that an edit inserted into the file, on stdin, with a NUL character between two parts |
| `scan_commit_message.py <file>` | A commit message file without the comment lines and without the lines from the scissors line on |
| `scan_text.py` | A text on stdin, such as a reply, a brief, or a report |
| `scan_posted_texts.py` | The titles, bodies, and comments that a shell command on stdin posts with `gh`, `glab`, or `git push` |

`scan_inserted_text.py` scans the whole file and keeps an error only inside the inserted text, so that after an edit the agent gets only the errors of the text that it wrote and not the errors of the older text of the file, which a person may have written. With `--changed`, a finding counts on every line that differs from HEAD, whoever changed it. Every line counts in a file that is not in HEAD and in a file outside Git, and the lines of a file that Git ignores do not count. In `scan_files.py` and `scan_inserted_text.py`, `--exclude=<pattern>` skips a file if its path relative to the root of its repository matches the shell pattern, such as a file with a list of glyphs. Every runner takes `--ste`, which adds the sentence detectors of the STE rule set, and `--glossary=<file>`, which adds the detector for the deprecated terms of the glossary.

A runner exits with 0 without an error and with 1 when it finds at least one error. It exits with 2 for invalid arguments, when it cannot read any of the text, and when an exception stops it, with the traceback on stderr. A hook command must block the action of its agentic coding tool on exit code 1 and let the action proceed on every other code, so that the agent can continue when the runner cannot scan the text. For a shell command with a text that is unknown before the command runs, such as a body from a variable, the runner prints a note and exits with 0.

## Errors and warnings

`run_scans.py`, the code that the runners share, sorts each finding of a detector into an error or a warning, with the rule name and the rule ID:

| Detectors | Error | Warning |
|---|---|---|
| `find_em_dash_glyphs.py`, `find_non_ascii_glyphs.py` | An em-dash (`G.em-dash-glyphs`), or an arrow, a curly quote, an ellipsis, or a non-breaking space (`G.ascii-glyphs`) in prose | The same glyph in a quotation, a block quote, or a `% GROUNDING` comment |
| `find_em_dashes.py` | None | An en-dash outside a range, and hyphens in place of a dash (`G.em-dashes`) |
| `find_sentence_initial_pronouns.py`, `find_quantifiers_used_as_pronouns.py`, `find_summarizing_nouns.py`, `find_stand_ins.py`, `find_no_plus_noun_phrases.py` | None | Every finding, under the **Reference** rule of its detector, or under `G.no-plus-noun` for *no* + noun after a verb such as *has*, *needs*, or *found*, after *there is*, or after *with* |
| `find_repeated_sentences.py` | None | Every finding (`G.refer-back`) |
| `find_long_sentences.py`, `find_consecutive_sentences_of_similar_length.py`, `find_passive_verbs.py`, `find_nominalizations.py`, with `--ste` | A sentence of more than 35 words (`T.short-sentences`) | The other findings of the STE detectors |
| `find_deprecated_terms.py`, with `--glossary` | None | Each use of a deprecated term of the glossary (`G.one-term`) |

Without `--ste`, every finding names a rule of the general rule set, and the core that `/ai-slop:install-global-writing-rules` installs lists each of these rules. A hook command must not pass `--ste`, so that the runners that the hooks call apply only the rules of the core, and `--ste` is for a person who checks a text in STE with a runner.

An error is a finding for text that breaks its rule in every context. For a warning, the agent must read the context to decide whether the text breaks the rule. A glyph in code, such as fenced code, a code span, or a LaTeX verbatim environment, does not give a finding. The errors come first in the output, followed by the warnings, which do not change the exit code. The last line names the next step for the text, such as fixing the file or sending the text again.

## Call the runners from Git

A `commit-msg` hook passes each commit message to `scan_commit_message.py`, whether an agentic coding tool or a person makes the commit:

```sh
#!/bin/sh
python3 .ai-slop/hooks/scan_commit_message.py "$1"
[ $? -ne 1 ]
```

Git stops the commit on an error and keeps the message in `.git/COMMIT_EDITMSG` for the next attempt. The comment character comes from `core.commentChar` or `core.commentString`. A project with other checks of its commit messages can run them from the same hook file, as `.githooks/commit-msg` of this repository does.

## Call the runners from an agentic coding tool

Each hook command reads the hook event with `jq` and calls a runner:

| Hook | Runner | From the hook event |
|---|---|---|
| Before a shell command | `scan_posted_texts.py` | The command, on stdin |
| Before a tool call that posts a text, such as a message to a chat through an MCP server | `scan_text.py` | The fields of the text, on stdin |
| Before a tool call that hands a brief to a subagent | `scan_text.py` | The brief, on stdin |
| After an edit | `scan_inserted_text.py` | The path of the edited file as the argument, and the inserted text on stdin |
| At the end of a subagent or of a turn | `scan_text.py` | The last reply, on stdin |

After an edit, the file already contains the change, so the hook command exits with 2, and the agent gets the errors and fixes them in the file. A hook command at the end of a turn must block only once, so that the agent does not loop on an error that it cannot fix, such as a glyph that the text must quote. Claude Code and Codex mark the second Stop event of a turn with `stop_hook_active`. This hook command of Claude Code passes the text that a tool call of `Edit`, `Write`, or `MultiEdit` inserts to `scan_inserted_text.py`:

```sh
e=$(cat); f=$(printf '%s' "$e" | jq -r '.tool_input.file_path // empty'); [ -z "$f" ] || printf '%s' "$e" | jq -j '[.tool_input.content, .tool_input.new_string, .tool_input.edits[]?.new_string] | map(strings) | join("\u0000")' | python3 "$CLAUDE_PROJECT_DIR/.ai-slop/hooks/scan_inserted_text.py" "$f"; [ $? -ne 1 ] || exit 2
```

This hook command passes the text of a tool call that posts to a chat to `scan_text.py`, with the matcher for these tool calls, such as `mcp__slack__post_message`, and the name of the field with the text:

```sh
jq -r '.tool_input.text // empty' | python3 "$CLAUDE_PROJECT_DIR/.ai-slop/hooks/scan_text.py"; [ $? -ne 1 ] || exit 2
```

The configurations of this repository have a hook command for each hook: `.claude/settings.json` for Claude Code, and `.codex/hooks.json` for Codex, which reads the paths and the inserted lines of an `apply_patch` patch. Pi does not run shell commands as hooks, so one extension in `.pi/extensions/` per hook makes the same calls: `scan-posted-texts.ts`, `scan-briefs.ts`, `scan-inserted-text.ts`, and `scan-replies.ts`, with the code that they share in `shared/run-python-script.ts`. The extension after an edit appends the errors to the result of the tool call, and before the agent ends its run, the extension for replies continues the run once with the errors of the last reply. The configurations call the runners of the working tree instead of a copy, and they add the Markdown checks of this repository. To use them in another project, call `.ai-slop/hooks/<runner>` in place of `plugins/ai-slop/scripts/<runner>`, and leave out `scripts/lint_markdown_files.py` and `lint-markdown-files.ts`, as `/ai-slop:install-hooks` does.

Claude Code loads the hooks of a project at the start of a session. Codex runs the hooks of `.codex/hooks.json` only in a trusted project, after a review with `/hooks`. Pi loads an extension when it starts at the root of a trusted project. Codex marks the brief of a subagent, the `message` of `spawn_agent`, as an encrypted parameter (in 0.177 to 0.179), and pi does not pass the report of a subagent to an extension, so the hooks cannot pass these texts to a runner there.
