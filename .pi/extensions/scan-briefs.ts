/**
 * Runs scan_text.py of this repository before a call of pi that hands a brief to a subagent, with the brief on stdin,
 * as the hook before an Agent, Task, or SendMessage call in .claude/settings.json does. An issue in the brief blocks
 * the call. On exit code 1, the handler blocks the action of pi. On every other code, such as exit code 2 when the
 * runner could not scan the text, the action proceeds. Pi loads this file from .pi/extensions/ when it starts at the
 * root of the repository and you trust the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { found, run, runner } from "./shared/run-python-script.ts";

const SCAN = runner("scan_text.py");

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

export default function (pi: ExtensionAPI) {
	pi.on("tool_call", async (event, ctx) => {
		const text = brief(event.toolName, (event.input ?? {}) as Record<string, any>);
		if (text === undefined) return undefined;
		const reason = found(await run([SCAN], text, ctx.cwd, ctx.signal));
		return reason ? { block: true, reason } : undefined;
	});
}
