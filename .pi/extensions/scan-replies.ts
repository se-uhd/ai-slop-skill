/**
 * Runs scan_text.py of this repository before the end of a run of pi, with the last reply on stdin, as the hook at the
 * end of a turn in .claude/settings.json and .codex/hooks.json does. On exit code 1, which marks an error, the handler
 * adds the output to the session as a custom entry and continues the run once, so that the agent can correct the reply. Every other exit code, such as exit code
 * 2 when the runner could not scan the reply, lets the run end. Pi loads this file from .pi/extensions/ when it starts
 * at the root of the repository and you trust the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { found, run, runner } from "./shared/run-python-script.ts";

const SCAN = runner("scan_text.py");

/** The text of the parts of a reply of pi. */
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
	// Whether the handler has continued the current run once. A second continuation could loop on an error that the
	// agent cannot fix.
	let continued = false;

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
		const content = found(await run([SCAN], reply, ctx.cwd, ctx.signal));
		if (!content) return undefined;
		continued = true;
		const message = `Your last reply has errors. Send the reply again without them:\n${content}`;
		return { entries: [{ type: "custom_message", customType: "ai-slop", content: message, display: false }], continue: true };
	});

	pi.on("before_agent_start", async () => {
		continued = false;
		return undefined;
	});
}
