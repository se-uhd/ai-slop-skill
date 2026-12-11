# Hooks

The hooks of ai-slop check the prose that an agent writes while it works in a project. They apply the deterministic scans of the bundle, which the review skills run before their reading pass, so a finding reaches the agent at the moment it writes the text. The rules that need judgment stay with `/ai-slop:review` and its variants.

## Turn the hooks on and off

The hooks are off until a project turns them on. `/ai-slop:hooks` runs `scripts/setup_hooks.py` in the current project and writes these files:

| File | Content |
|---|---|
| `.ai-slop/hooks/` | A copy of `prose_hook.py` and of the scans that it imports, with the version of the bundle in `VERSION` |
| `.ai-slop/hooks.toml` | The configuration, written once and kept by later runs |
| `.claude/settings.json` | The hook groups of Claude Code, merged into the existing file |
| `.codex/hooks.json` | The hook groups of Codex, merged into the existing file |
| `.pi/extensions/ai-slop-hooks.ts` | The extension that passes the events of pi to the hook |

Nothing goes into the global configuration of a client, such as `~/.claude/settings.json`. When the project commits the files, its collaborators get the same hooks without an install of ai-slop. `--clients=claude,codex` limits the clients. A later run of `/ai-slop:hooks` replaces the copy with the scripts of the installed release.

To turn off one kind of text, set it to `false` in `[texts]` of `.ai-slop/hooks.toml`. To turn off all hooks, run `/ai-slop:hooks --off`. It removes the hook groups of ai-slop from `.claude/settings.json` and `.codex/hooks.json`, the pi extension, and `.ai-slop/` with the configuration, and it keeps every other entry of those files. Each client can also skip the hooks of a project without a change to its files: Claude Code with `"disableAllHooks": true` in `.claude/settings.local.json`, and Codex and pi when the project is not trusted.

Claude Code loads the hooks at the start of a session. Codex runs the hooks of `.codex/hooks.json` only in a trusted project, after a review with `/hooks`. Pi loads the extension when it starts at the root of a trusted project. The hooks need `python3` 3.11 or later on the `PATH`, for the `tomllib` module.

## What the hooks check

| Kind of text | Claude Code | Codex | pi | When |
|---|---|---|---|---|
| `edits` | Edit, Write, MultiEdit | apply_patch | edit, write | After the edit, on the text that the edit wrote |
| `commits` | Bash | Bash | bash | After a command that runs `git commit`, on each new commit |
| `posts` | Bash, post tools | Bash, post tools | bash, post tools | Before the call |
| `briefs` | Agent, Task, SendMessage | None | Agent, steer_subagent, subagent | Before the call |
| `reports` | SubagentHandback, SubagentStop | SubagentStop | None | Before the report goes back |
| `replies` | Stop | Stop | the end of a run | At the next prompt, as a note |

An edit counts for a prose file, such as Markdown, plain text, or LaTeX, and for the comments of a source file. The hook skips a file that Git ignores, a file of another repository, and a file that matches `exclude` in `[scans]`. A post is the title, the body, or the comment that `gh pr|issue create|edit|comment|review|close|reopen`, `glab mr|issue create|update|note`, `gh api` or `glab api` with text fields, or `git push -o merge_request.title=...` sends. `scripts/shell_line.py` reads them from the command without running it, also from a heredoc, a file that the command writes first, and the string of `bash -c`. Its docstring lists the forms that it does not follow. A post tool is a tool that a `[[post-tools]]` table defines, such as the tool of an MCP server that posts to a chat. Claude Code and pi pass the call of each such tool to the hook, and Codex passes it when the matcher `Bash|mcp__.*` matches the name of the tool. Codex sends the brief of a subagent encrypted, and pi does not pass the report of a subagent to an extension, so the hooks do not check these texts there.

## Findings and candidates

`scripts/check_prose.py` runs the scans and sorts each row into a finding or a candidate, with the rule name and key that a review uses:

| Scan | Finding | Candidate |
|---|---|---|
| `scan_glyphs.py` | An em-dash (`G.em-dash-glyphs`), an arrow, a curly quote, an ellipsis, or a non-breaking space ("Unicode decoration" of the trope catalog) in prose | The same glyph in a quotation, a block quote, or a `% GROUNDING` comment, an en-dash outside a range, and an ASCII dash (`G.em-dashes`) |
| `scan_reference.py` | None | Every row, under the **Reference** rule of its kind, or under `G.no-plus-noun` for *no* + noun after a verb such as *has*, *needs*, or *found*, after *there is*, or after *with* |
| `scan_repeats.py` | None | Every row (`G.refer-back`) |
| `scan_sentences.py`, with `ste` | A sentence of more than 35 words (`T.short-sentences`) | The other rows of the STE layer |
| `scan_glossary.py`, with a glossary | None | Each use of a word that the glossary avoids (`G.one-term`) |

A glyph in code, such as fenced code, a code span, or a LaTeX verbatim environment, is no row. A finding of an edit or a commit comes back to the agent at once: the hook exits with code 2, Claude Code shows the rows to the model, Codex puts them in place of the tool result, and pi appends them to the tool result. The hook refuses a post, a brief, or a report with a finding once, with the rows as the reason. A finding can be wrong, such as a glyph in a quotation, so the identical text goes through the second time, with the rows as a note for the agent and a message for the user. After three refusals of one kind of text, the texts of that kind go through in the same way until the next prompt. A candidate never blocks and comes back as a note. A reply never blocks: the hook records its findings at the end of the turn and gives them to the agent with the next prompt.

## Configuration

`.ai-slop/hooks.toml` has a comment on each setting:

- `[texts]` turns each kind of text on or off.
- `[scans]` sets `ste` (`true`, or a list of kinds such as `["briefs"]`), the `glossary` file (default `GLOSSARY.md`, and `""` turns it off), and `exclude`, the shell patterns of the files that the check of an edit skips, relative to the root of the repository.
- Each `[[post-tools]]` table defines a post tool with `name`, a regular expression for the whole name of the tool, and `fields`, the fields of its input that hold the text (default `["text"]`).

The hook keeps a record of each session in `.ai-slop/state/`, which ignores itself in Git. The record holds the hashes of the refused texts, the refusals of the current turn, the HEAD of each directory of a commit until the command ends, and the findings of the last reply. It does not hold a post, a brief, or a report, and a prompt deletes the records that nobody changed for 30 days.
