/**
 * Runs the hook of ai-slop in pi, as .claude/settings.json and .codex/hooks.json do for Claude Code and Codex.
 * /ai-slop:hooks copies this file to .pi/extensions/ai-slop-hooks.ts of a project, and the hook is
 * .ai-slop/hooks/prose_hook.py of the same project. The extension passes each event in the form of Claude Code.
 *
 * - Input of the user: UserPromptSubmit. The note of the hook about the last reply goes to the agent as a message
 *   before the run starts.
 * - Before a bash or powershell call, a call of a subagent tool, and a call of any tool that pi does not build in:
 *   PreToolUse. A refusal ({"permissionDecision": "deny"}) blocks the call with its reason. A note
 *   (additionalContext) is appended to the result of the call, and a systemMessage goes to the user.
 * - After a bash, powershell, edit, or write call: PostToolUse. Findings (exit code 2) are appended to the tool
 *   result, which is then marked as an error. Notes (additionalContext on stdout) are appended without the mark.
 * - At the end of a run: Stop, with the last reply of the agent, which the hook checks for the next prompt.
 *
 * The hook exits 1 when it cannot check, such as without Python 3.11. Its stderr then goes to the user. Pi loads this
 * file from .pi/extensions/ once you trust the project. `register` passes the events to another hook script, such as
 * scripts/agent_hook.py of the ai-slop repository, which runs the hook of its working tree.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HOOK = join(dirname(fileURLToPath(import.meta.url)), "..", "..", ".ai-slop", "hooks", "prose_hook.py");
// The limit of a run of the hook, the same as the timeout of 120 seconds in .codex/hooks.json.
const TIMEOUT_MS = 120_000;
const AFTER = new Set(["bash", "powershell", "edit", "write"]);
// The tools of pi that do not post a text or hand a brief to a subagent.
const BUILT_IN = new Set(["read", "edit", "write", "grep", "find", "ls"]);

interface HookResult {
	code: number | null;
	stdout: string;
	stderr: string;
}

function runHook(hook: string, event: object, cwd: string, signal?: AbortSignal): Promise<HookResult> {
	if (!existsSync(hook)) return Promise.resolve({ code: 0, stdout: "", stderr: "" });
	return new Promise((resolve) => {
		const child = spawn("python3", [hook], { cwd, signal });
		let stdout = "";
		let stderr = "";
		child.stdout.on("data", (chunk) => {
			stdout += chunk;
		});
		child.stderr.on("data", (chunk) => {
			stderr += chunk;
		});
		const timer = setTimeout(() => {
			child.kill("SIGKILL");
			resolve({ code: null, stdout, stderr: `the hook ran longer than ${TIMEOUT_MS} ms` });
		}, TIMEOUT_MS);
		child.on("error", (error) => {
			clearTimeout(timer);
			resolve({ code: null, stdout, stderr: String(error) });
		});
		child.on("close", (code) => {
			clearTimeout(timer);
			resolve({ code, stdout, stderr });
		});
		child.stdin.on("error", () => {});
		child.stdin.end(JSON.stringify({ ...event, client: "pi" }));
	});
}

function json(text: string): Record<string, any> | undefined {
	try {
		const value = JSON.parse(text);
		return value && typeof value === "object" ? value : undefined;
	} catch {
		return undefined;
	}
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

interface Notifier {
	hasUI: boolean;
	ui: { notify(message: string, level: "info" | "warning" | "error"): void };
}

/** Shows the user the stderr of a run that could not check. */
function warnOnFailure(result: HookResult, ctx: Notifier): void {
	const stderr = result.stderr.trim();
	if (result.code === 0 || result.code === 2 || !stderr || !ctx.hasUI) return;
	ctx.ui.notify(stderr.startsWith("ai-slop") ? stderr : `ai-slop hook: ${stderr}`, "warning");
}

function context(result: HookResult): string {
	const value = json(result.stdout)?.hookSpecificOutput?.additionalContext;
	return result.code === 0 && typeof value === "string" ? value.trim() : "";
}

/** Registers the handlers that pass the events of pi to the hook script `hook`. */
export function register(pi: ExtensionAPI, hook: string): void {
	let lastReply: string | undefined;
	let replyNote: string | undefined;
	const notes = new Map<string, string>();

	pi.on("input", async (_event, ctx) => {
		const hookEvent = {
			hook_event_name: "UserPromptSubmit",
			session_id: ctx.sessionManager.getSessionId(),
			cwd: ctx.cwd,
		};
		const result = await runHook(hook, hookEvent, ctx.cwd, ctx.signal);
		warnOnFailure(result, ctx);
		replyNote = context(result) || undefined;
		return { action: "continue" as const };
	});

	pi.on("before_agent_start", async () => {
		const content = replyNote;
		replyNote = undefined;
		if (!content) return undefined;
		return { message: { customType: "ai-slop", content, display: false } };
	});

	pi.on("message_end", async (event) => {
		if (event.message?.role === "assistant") {
			const reply = text(event.message);
			if (reply.trim()) lastReply = reply;
		}
		return undefined;
	});

	pi.on("tool_call", async (event, ctx) => {
		if (BUILT_IN.has(event.toolName)) return undefined;
		const hookEvent = {
			hook_event_name: "PreToolUse",
			session_id: ctx.sessionManager.getSessionId(),
			tool_name: event.toolName,
			tool_input: event.input,
			tool_use_id: event.toolCallId,
			cwd: ctx.cwd,
		};
		const result = await runHook(hook, hookEvent, ctx.cwd, ctx.signal);
		warnOnFailure(result, ctx);
		const output = json(result.stdout);
		const specific = output?.hookSpecificOutput;
		if (typeof output?.systemMessage === "string" && ctx.hasUI) ctx.ui.notify(output.systemMessage, "warning");
		if (specific?.permissionDecision === "deny") {
			return { block: true, reason: String(specific.permissionDecisionReason ?? "") };
		}
		const note = context(result);
		if (note) notes.set(event.toolCallId, note);
		return undefined;
	});

	pi.on("tool_result", async (event, ctx) => {
		const before = notes.get(event.toolCallId) ?? "";
		notes.delete(event.toolCallId);
		let after = "";
		let failed = false;
		if (AFTER.has(event.toolName)) {
			const hookEvent = {
				hook_event_name: "PostToolUse",
				session_id: ctx.sessionManager.getSessionId(),
				tool_name: event.toolName,
				tool_input: event.input,
				tool_use_id: event.toolCallId,
				cwd: ctx.cwd,
			};
			const result = await runHook(hook, hookEvent, ctx.cwd, ctx.signal);
			warnOnFailure(result, ctx);
			failed = result.code === 2;
			after = failed ? result.stderr.trim() : context(result);
		}
		const added = [before, after].filter(Boolean);
		if (added.length === 0) return undefined;
		return {
			content: [...event.content, ...added.map((part) => ({ type: "text" as const, text: part }))],
			structuredContent: event.structuredContent,
			isError: event.isError || failed,
		};
	});

	pi.on("agent_before_settle", async (event, ctx) => {
		if (event.outcome !== "completed") return undefined;
		const hookEvent = {
			hook_event_name: "Stop",
			session_id: ctx.sessionManager.getSessionId(),
			last_assistant_message: lastReply,
			cwd: ctx.cwd,
		};
		warnOnFailure(await runHook(hook, hookEvent, ctx.cwd, ctx.signal), ctx);
		return undefined;
	});
}

export default function (pi: ExtensionAPI) {
	register(pi, HOOK);
}
