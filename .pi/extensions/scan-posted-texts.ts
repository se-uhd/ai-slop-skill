/**
 * Runs scan_posted_texts.py of this repository before a bash call of pi, with the command on stdin, as the hook before
 * a Bash call in .claude/settings.json and .codex/hooks.json does. An issue in a text that the command posts blocks the
 * call. On exit code 1, the handler blocks the action of pi. On every other code, such as exit code 2 when the runner
 * could not scan the text, the action proceeds. Pi loads this file from .pi/extensions/ when it starts at the root of
 * the repository and you trust the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { found, run, runner } from "./shared/run-python-script.ts";

const SCAN = runner("scan_posted_texts.py");

export default function (pi: ExtensionAPI) {
	pi.on("tool_call", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		if (event.toolName !== "bash" || typeof input.command !== "string") return undefined;
		const reason = found(await run([SCAN], input.command, ctx.cwd, ctx.signal));
		return reason ? { block: true, reason } : undefined;
	});
}
