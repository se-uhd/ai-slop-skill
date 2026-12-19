# Hooks

The hooks of ai-slop check the prose that an agent writes while it works in a project. They apply the deterministic scans of the plugin, which the review skills run before their reading pass, so an issue reaches the agent at the moment it writes the text. The rules that need judgment stay with `/ai-slop:review` and its variants.

The checks do not depend on the agent clients that call them. `check_prose.py` reads its input from files or stdin, takes its settings as command-line options, prints its rows on stderr, and exits with a code. Each project calls it from the hooks of its clients and from its Git hooks. A hook command reads the event of the client and passes the text or the path that the check needs, so a new field or tool name in a release of a client needs a change of a hook command in the project, not a release of ai-slop.

## Copy the checks into a project

`/ai-slop:hooks` runs `scripts/setup_hooks.py`, which copies `check_prose.py` and the scans that it imports into `.ai-slop/hooks/` of the project, with the version of the plugin in `VERSION`. When the project commits the copy, its collaborators can run the checks without installing ai-slop. A later run replaces the copy with the scripts of the installed release, and `/ai-slop:hooks --off` removes it. The script does not write a configuration of a client or of Git. The checks need `python3` on the `PATH`, and the hook commands of the agent clients also need `jq`.

## Inputs and exit codes

| Call | Input |
|---|---|
| `check_prose.py <file>...` | Prose files as a whole, and the comments of source files |
| `check_prose.py --inserted <file>` | The text that an edit inserted into the file, on stdin, with a NUL character between two parts |
| `check_prose.py --changed <file>...` | The same files as without an option, with only the rows on the lines that differ from HEAD in Git |
| `check_prose.py --message <file>` | A commit message file without the comment lines and without the lines from the scissors line on |
| `check_prose.py --text` | A text on stdin, such as a reply, a brief, or a report |
| `check_prose.py --shell-command` | The titles, bodies, and comments that a shell command on stdin posts with `gh`, `glab`, or `git push` |

With `--inserted`, the script scans the whole file and keeps an issue only inside the inserted text, so the hook after an edit checks what the agent wrote and not the older text of the file, which a person may have written. With `--changed`, a row counts on every line that differs from HEAD, whoever changed it. Every line counts in a file that is not in HEAD and in a file outside Git, and no line counts in a file that Git ignores. `--exclude=<pattern>` skips a file if its path relative to the root of its repository matches the shell pattern, such as a file that lists glyphs on purpose. `--ste` adds the sentence scan of the STE rule set, and `--glossary=<file>` adds a scan for each word that the glossary avoids.

The script exits with 0 without an issue and with 1 when it finds at least one issue. It exits with 2 on a usage error, when it could not read any input, and when it fails, with the traceback on stderr. A hook command must block the action of its client on exit code 1 and let the action proceed on every other code, so that a check that cannot run never stops the agent. A shell command whose text is unknown before it runs, such as a body from a variable, gives a note and exit code 0.

## Issues and warnings

`check_prose.py` sorts each row of a scan into an issue or a warning, with the rule name and key that a review uses:

| Scan | Issue | Warning |
|---|---|---|
| `scan_glyphs.py` | An em-dash (`G.em-dash-glyphs`), or an arrow, a curly quote, an ellipsis, or a non-breaking space (`G.ascii-glyphs`) in prose | The same glyph in a quotation, a block quote, or a `% GROUNDING` comment, an en-dash outside a range, and an ASCII dash (`G.em-dashes`) |
| `scan_reference.py` | None | Every row, under the **Reference** rule of its kind, or under `G.no-plus-noun` for *no* + noun after a verb such as *has*, *needs*, or *found*, after *there is*, or after *with* |
| `scan_repeats.py` | None | Every row (`G.refer-back`) |
| `scan_sentences.py`, with `--ste` | A sentence of more than 35 words (`T.short-sentences`) | The other rows of the STE rule set |
| `scan_glossary.py`, with `--glossary` | None | Each use of a word that the glossary avoids (`G.one-term`) |

Without `--ste`, every row names a rule of the general rule set, and the core that `/ai-slop:init` installs lists each of these rules. A hook command must not pass `--ste`, so that the hooks apply only the rules of the core, and `--ste` stays for a check by hand of a text that follows the STE rule set.

A warning needs judgment, and an issue does not. A glyph in code, such as fenced code, a code span, or a LaTeX verbatim environment, does not give a row. The issues come first in the output, followed by the warnings, which do not change the exit code. The last line names the next step for the input, such as fixing the file or sending the text again.

## Call the checks from Git

A `commit-msg` hook checks each commit message, in every client and for a person who commits by hand:

```sh
#!/bin/sh
python3 .ai-slop/hooks/check_prose.py --message "$1"
[ $? -ne 1 ]
```

Git stops the commit on an issue and keeps the message in `.git/COMMIT_EDITMSG` for the next attempt. The comment character comes from `core.commentChar` or `core.commentString`. A project that has other checks of its messages runs them from the same hook file, as `.githooks/commit-msg` of this repository does.

## Call the checks from an agent client

Each hook command reads the event with `jq` and calls `check_prose.py`:

| Hook | Input | From the event |
|---|---|---|
| Before a shell command | `--shell-command` | The command, on stdin |
| Before a call that posts a text, such as a tool of an MCP server | `--text` | The fields of the text, on stdin |
| Before a call that hands a brief to a subagent | `--text` | The brief, on stdin |
| After an edit | `--inserted` | The path of the edited file as the argument, and the inserted text on stdin |
| At the end of a subagent or of a turn | `--text` | The last reply, on stdin |

After an edit, the file already contains the change, so exit code 2 shows the issues to the agent, which fixes them in the file. A hook command at the end of a turn must block only once, so that the agent does not loop on an issue that it cannot fix, such as a glyph that the text must quote. Claude Code and Codex mark the second Stop event of a turn with `stop_hook_active`. This hook command of Claude Code checks the text that an `Edit`, a `Write`, or a `MultiEdit` inserts:

```sh
e=$(cat); f=$(printf '%s' "$e" | jq -r '.tool_input.file_path // empty'); [ -z "$f" ] || printf '%s' "$e" | jq -j '[.tool_input.content, .tool_input.new_string, .tool_input.edits[]?.new_string] | map(strings) | join("\u0000")' | python3 "$CLAUDE_PROJECT_DIR/.ai-slop/hooks/check_prose.py" --inserted "$f"; [ $? -ne 1 ] || exit 2
```

This hook command checks the text of a tool that posts to a chat, with the matcher of that tool, such as `mcp__slack__post_message`, and the name of its text field:

```sh
jq -r '.tool_input.text // empty' | python3 "$CLAUDE_PROJECT_DIR/.ai-slop/hooks/check_prose.py" --text; [ $? -ne 1 ] || exit 2
```

The configurations of this repository have a hook command for each hook: `.claude/settings.json` for Claude Code, and `.codex/hooks.json` for Codex, which reads the paths and the inserted lines of an `apply_patch` patch. Pi does not run shell commands as hooks, so `.pi/extensions/ai-slop-checks.ts` makes the same calls from an extension. The extension appends the issues of an edit to the result of the tool, and before the end of a run, it continues the run once with the issues of the last reply. The configurations call the scripts of the working tree instead of a copy, and they add the Markdown checks of this repository. To use them in another project, call `.ai-slop/hooks/check_prose.py` in place of `plugins/ai-slop/scripts/check_prose.py`, and leave out `scripts/check_markdown_files.py` and the `--exclude` option.

Claude Code loads the hooks of a project at the start of a session. Codex runs the hooks of `.codex/hooks.json` only in a trusted project, after a review with `/hooks`. Pi loads an extension when it starts at the root of a trusted project. Codex marks the brief of a subagent, the `message` of `spawn_agent`, as an encrypted parameter (in 0.177 to 0.179), and pi does not pass the report of a subagent to an extension, so the hooks cannot check these texts there.
