/**
 * Runs the checks of this repository in pi, as .claude/settings.json and .codex/hooks.json do for Claude Code and
 * Codex. Each handler calls check_prose.py of this repository, or scripts/check_markdown_files.py, with
 * command-line options and the text to check on stdin or the path of the file. On exit code 1, the handler blocks the action of pi. On every other code, such as
 * exit code 2 when the check could not run, the action proceeds.
 *
 * - Before a bash call: `check_prose.py --shell-command` with the command. An issue in a text that the command posts
 *   blocks the call.
 * - Before a call that hands a brief to a subagent: `check_prose.py --text` with the brief. An issue blocks the call.
 * - After an edit or a write: `check_prose.py --inserted` with the path and the inserted text, and
 *   `check_markdown_files.py` with the path. Their output is appended to the tool result, which is then marked as an
 *   error, with a note that the file is saved with the change.
 * - Before the end of a run: `check_prose.py --text` with the last reply. On an issue, the handler adds the output as
 *   a message and continues the run once, so that the agent can correct the reply.
 *
 * Pi loads this file from .pi/extensions/ when it starts at the root of the repository and you trust the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { spawn } from "node:child_process";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const CHECK = join(ROOT, "plugins", "ai-slop", "scripts", "check_prose.py");
const MARKDOWN = join(ROOT, "scripts", "check_markdown_files.py");
// The file whose docstring lists the glyphs that the glyph scan finds.
const EXCLUDE = "--exclude=plugins/ai-slop/scripts/scan_glyphs.py";
// The limit of a run of a check, the same as the timeout of 120 seconds in .codex/hooks.json.
const TIMEOUT_MS = 120_000;

interface Run {
	code: number | null;
	stderr: string;
}

function run(args: string[], input: string, cwd: string, signal?: AbortSignal): Promise<Run> {
	return new Promise((done) => {
		const child = spawn("python3", args, { cwd, signal });
		let stderr = "";
		child.stdout.on("data", () => {});
		child.stderr.on("data", (chunk) => {
			stderr += chunk;
		});
		const timer = setTimeout(() => {
			child.kill("SIGKILL");
			done({ code: null, stderr: `the check ran longer than ${TIMEOUT_MS} ms` });
		}, TIMEOUT_MS);
		child.on("error", (error) => {
			clearTimeout(timer);
			done({ code: null, stderr: String(error) });
		});
		child.on("close", (code) => {
			clearTimeout(timer);
			done({ code, stderr });
		});
		child.stdin.on("error", () => {});
		child.stdin.end(input);
	});
}

/** The output of a run that found an issue, or "". */
function found(result: Run): string {
	return result.code === 1 ? result.stderr.trim() : "";
}

/** The brief of a call that hands one to a subagent, or undefined. */
function brief(tool: string, input: Record<string, any>): string | undefined {
	const name = tool.toLowerCase();
	let items: unknown[] = [];
	if (name === "agent" || name === "task") items = [input.prompt];
	else if (name === "sendmessage" || name === "steer_subagent") items = [input.message ?? input.content];
	else if (name === "subagent") {
		items = [input.task];
		for (const key of ["tasks", "chain"]) {
			for (const item of Array.isArray(input[key]) ? input[key] : []) items.push(item?.task);
		}
	} else return undefined;
	const text = items.filter((item) => typeof item === "string").join("\n\n");
	return text.trim() ? text : undefined;
}

/** The texts that an edit or a write inserts, with a NUL character between two of them. */
function inserted(tool: string, input: Record<string, any>): string {
	if (tool === "write") return typeof input.content === "string" ? input.content : "";
	const edits = Array.isArray(input.edits) ? input.edits : [input];
	return edits
		.map((edit: any) => edit?.newText)
		.filter((item: unknown) => typeof item === "string")
		.join("\0");
}

/** The absolute path of a path argument of pi, which can start with `@` or `~`. */
function absolute(cwd: string, path: string): string {
	const name = path.startsWith("@") ? path.slice(1) : path;
	if (name === "~" || name.startsWith("~/")) return join(homedir(), name.slice(1));
	return resolve(cwd, name);
}

/** The text of the parts of a message of pi. */
function text(message: { content?: unknown }): string {
	const content = message.content;
	if (typeof content === "string") return content;
	if (!Array.isArray(content)) return "";
	return content
		.filter((part) => part && part.type === "text" && typeof part.text === "string")
		.map((part) => part.text)
		.join("\n");
}

export default function (pi: ExtensionAPI) {
	let lastReply = "";
	// Whether the handler has continued the current run once. A second continuation could loop on an issue that the
	// agent cannot fix.
	let continued = false;

	pi.on("tool_call", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		let result: Run | undefined;
		if (event.toolName === "bash" && typeof input.command === "string") {
			result = await run([CHECK, "--shell-command"], input.command, ctx.cwd, ctx.signal);
		} else {
			const text = brief(event.toolName, input);
			if (text !== undefined) result = await run([CHECK, "--text"], text, ctx.cwd, ctx.signal);
		}
		const reason = result ? found(result) : "";
		return reason ? { block: true, reason } : undefined;
	});

	pi.on("tool_result", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		if ((event.toolName !== "edit" && event.toolName !== "write") || typeof input.path !== "string") {
			return undefined;
		}
		const path = absolute(ctx.cwd, input.path);
		const added = [
			found(await run([CHECK, EXCLUDE, "--inserted", path], inserted(event.toolName, input), ctx.cwd, ctx.signal)),
			found(await run([MARKDOWN, path], "", ctx.cwd, ctx.signal)),
		].filter(Boolean);
		if (added.length === 0) return undefined;
		const note = "The file is saved with the change. The checks found these issues in the inserted text:";
		return {
			content: [...event.content, ...[note, ...added].map((part) => ({ type: "text" as const, text: part }))],
			structuredContent: event.structuredContent,
			isError: true,
		};
	});

	pi.on("message_end", async (event) => {
		if (event.message?.role === "assistant") {
			const reply = text(event.message);
			if (reply.trim()) lastReply = reply;
		}
		return undefined;
	});

	pi.on("agent_before_settle", async (event, ctx) => {
		const reply = lastReply;
		lastReply = "";
		if (event.outcome !== "completed" || continued || !reply.trim()) return undefined;
		const content = found(await run([CHECK, "--text"], reply, ctx.cwd, ctx.signal));
		if (!content) return undefined;
		continued = true;
		const message = `Your last reply has issues. Send the reply again without them:\n${content}`;
		return { entries: [{ type: "custom_message", customType: "ai-slop", content: message, display: false }], continue: true };
	});

	pi.on("before_agent_start", async () => {
		continued = false;
		return undefined;
	});
}
