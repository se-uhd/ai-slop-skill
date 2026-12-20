# Hooks

The hooks of ai-slop scan the prose that an agent writes while it works in a project. They apply the deterministic scans of the plugin, which the review skills run before their reading pass, so an issue reaches the agent at the moment it writes the text. The rules that need judgment stay with `/ai-slop:review-document` and its variants.

The runners of the scans do not depend on the agent clients that call them. A runner reads its input from files or stdin, takes its settings as command-line options, prints its rows on stderr, and exits with a code. Each project calls the runners from the hooks of its clients and from its Git hooks. A hook command reads the event of the client and passes the text or the path that the runner needs, so a new field or tool name in a release of a client needs a change of a hook command in the project, not a release of ai-slop.

## Copy the scans into a project

`/ai-slop:copy-scans` runs `scripts/copy_scans.py`, which copies the runners and the scans that they import into `.ai-slop/hooks/` of the project, with the version of the plugin in `VERSION`. When the project commits the copy, its collaborators can run the scans without installing ai-slop. A later run replaces the copy with the scripts of the installed release. `/ai-slop:write-hook-commands` writes the hook commands that call the runners, and `/ai-slop:remove-scans` removes the copy with `scripts/remove_scans.py`. The scripts do not write a configuration of a client or of Git. The runners need `python3` on the `PATH`, and the hook commands of the agent clients also need `jq`.

## Runners and exit codes

| Call | Input |
|---|---|
| `scan_files.py <file>...` | Prose files as a whole, and the comments of source files |
| `scan_files.py --changed <file>...` | The same files, with only the rows on the lines that differ from HEAD in Git |
| `scan_inserted_text.py <file>` | The text that an edit inserted into the file, on stdin, with a NUL character between two parts |
| `scan_commit_message.py <file>` | A commit message file without the comment lines and without the lines from the scissors line on |
| `scan_text.py` | A text on stdin, such as a reply, a brief, or a report |
| `scan_posted_texts.py` | The titles, bodies, and comments that a shell command on stdin posts with `gh`, `glab`, or `git push` |

`scan_inserted_text.py` scans the whole file and keeps an issue only inside the inserted text, so the hook after an edit scans what the agent wrote and not the older text of the file, which a person may have written. With `--changed`, a row counts on every line that differs from HEAD, whoever changed it. Every line counts in a file that is not in HEAD and in a file outside Git, and no line counts in a file that Git ignores. In `scan_files.py` and `scan_inserted_text.py`, `--exclude=<pattern>` skips a file if its path relative to the root of its repository matches the shell pattern, such as a file that lists glyphs on purpose. Every runner takes `--ste`, which adds the sentence scans of the STE rule set, and `--glossary=<file>`, which adds the scan for each deprecated term of the glossary.

A runner exits with 0 without an issue and with 1 when it finds at least one issue. It exits with 2 on a usage error, when it could not read any input, and when it fails, with the traceback on stderr. A hook command must block the action of its client on exit code 1 and let the action proceed on every other code, so that a runner that cannot run never stops the agent. A shell command whose text is unknown before it runs, such as a body from a variable, gives a note and exit code 0.

## Issues and warnings

`run_scans.py`, the code that the runners share, sorts each row of a scan into an issue or a warning, with the rule name and key that a review uses:

| Scans | Issue | Warning |
|---|---|---|
| `find_em_dash_glyphs.py`, `find_non_ascii_glyphs.py` | An em-dash (`G.em-dash-glyphs`), or an arrow, a curly quote, an ellipsis, or a non-breaking space (`G.ascii-glyphs`) in prose | The same glyph in a quotation, a block quote, or a `% GROUNDING` comment |
| `find_em_dashes.py` | None | An en-dash outside a range, and hyphens in place of a dash (`G.em-dashes`) |
| `find_sentence_initial_pronouns.py`, `find_quantifiers_used_as_pronouns.py`, `find_summarizing_nouns.py`, `find_stand_ins.py`, `find_no_plus_noun_phrases.py` | None | Every row, under the **Reference** rule of its scan, or under `G.no-plus-noun` for *no* + noun after a verb such as *has*, *needs*, or *found*, after *there is*, or after *with* |
| `find_repeated_sentences.py` | None | Every row (`G.refer-back`) |
| `find_long_sentences.py`, `find_consecutive_sentences_of_similar_length.py`, `find_passive_verbs.py`, `find_nominalizations.py`, with `--ste` | A sentence of more than 35 words (`T.short-sentences`) | The other rows of the STE rule set |
| `find_deprecated_terms.py`, with `--glossary` | None | Each use of a deprecated term of the glossary (`G.one-term`) |

Without `--ste`, every row names a rule of the general rule set, and the core that `/ai-slop:install-global-writing-rules` installs lists each of these rules. A hook command must not pass `--ste`, so that the hooks apply only the rules of the core, and `--ste` stays for a scan by hand of a text that follows the STE rule set.

A warning needs judgment, and an issue does not. A glyph in code, such as fenced code, a code span, or a LaTeX verbatim environment, does not give a row. The issues come first in the output, followed by the warnings, which do not change the exit code. The last line names the next step for the input, such as fixing the file or sending the text again.

## Call the runners from Git

A `commit-msg` hook scans each commit message, in every client and for a person who commits by hand:

```sh
#!/bin/sh
python3 .ai-slop/hooks/scan_commit_message.py "$1"
[ $? -ne 1 ]
```

Git stops the commit on an issue and keeps the message in `.git/COMMIT_EDITMSG` for the next attempt. The comment character comes from `core.commentChar` or `core.commentString`. A project that has other checks of its messages runs them from the same hook file, as `.githooks/commit-msg` of this repository does.

## Call the runners from an agent client

Each hook command reads the event with `jq` and calls a runner:

| Hook | Runner | From the event |
|---|---|---|
| Before a shell command | `scan_posted_texts.py` | The command, on stdin |
| Before a call that posts a text, such as a tool of an MCP server | `scan_text.py` | The fields of the text, on stdin |
| Before a call that hands a brief to a subagent | `scan_text.py` | The brief, on stdin |
| After an edit | `scan_inserted_text.py` | The path of the edited file as the argument, and the inserted text on stdin |
| At the end of a subagent or of a turn | `scan_text.py` | The last reply, on stdin |

After an edit, the file already contains the change, so exit code 2 shows the issues to the agent, which fixes them in the file. A hook command at the end of a turn must block only once, so that the agent does not loop on an issue that it cannot fix, such as a glyph that the text must quote. Claude Code and Codex mark the second Stop event of a turn with `stop_hook_active`. This hook command of Claude Code scans the text that an `Edit`, a `Write`, or a `MultiEdit` inserts:

```sh
e=$(cat); f=$(printf '%s' "$e" | jq -r '.tool_input.file_path // empty'); [ -z "$f" ] || printf '%s' "$e" | jq -j '[.tool_input.content, .tool_input.new_string, .tool_input.edits[]?.new_string] | map(strings) | join("\u0000")' | python3 "$CLAUDE_PROJECT_DIR/.ai-slop/hooks/scan_inserted_text.py" "$f"; [ $? -ne 1 ] || exit 2
```

This hook command scans the text of a tool that posts to a chat, with the matcher of that tool, such as `mcp__slack__post_message`, and the name of its text field:

```sh
jq -r '.tool_input.text // empty' | python3 "$CLAUDE_PROJECT_DIR/.ai-slop/hooks/scan_text.py"; [ $? -ne 1 ] || exit 2
```

The configurations of this repository have a hook command for each hook: `.claude/settings.json` for Claude Code, and `.codex/hooks.json` for Codex, which reads the paths and the inserted lines of an `apply_patch` patch. Pi does not run shell commands as hooks, so one extension in `.pi/extensions/` per hook makes the same calls: `scan-posted-texts.ts`, `scan-briefs.ts`, `scan-inserted-text.ts`, and `scan-replies.ts`, with the code that they share in `shared/run-python-script.ts`. The extension after an edit appends the issues to the result of the tool, and before the end of a run, the extension for replies continues the run once with the issues of the last reply. The configurations call the runners of the working tree instead of a copy, and they add the Markdown checks of this repository. To use them in another project, call `.ai-slop/hooks/<runner>` in place of `plugins/ai-slop/scripts/<runner>`, and leave out `scripts/lint_markdown_files.py` and `lint-markdown-files.ts`, as `/ai-slop:write-hook-commands` does.

Claude Code loads the hooks of a project at the start of a session. Codex runs the hooks of `.codex/hooks.json` only in a trusted project, after a review with `/hooks`. Pi loads an extension when it starts at the root of a trusted project. Codex marks the brief of a subagent, the `message` of `spawn_agent`, as an encrypted parameter (in 0.177 to 0.179), and pi does not pass the report of a subagent to an extension, so the hooks cannot scan these texts there.
