/**
 * Runs scan_inserted_text.py of this repository after an edit or a write of pi, with the path of the file and the
 * inserted text on stdin, as the hook after an edit in .claude/settings.json and .codex/hooks.json does. On exit code
 * 1, which marks an error, the handler appends the output to the tool result, sets `isError` on it, and adds a note that
 * the file is saved with the change. Every other code, such as exit code 2 when the script could not run, leaves the
 * tool result as it is. Pi loads this file from .pi/extensions/ when it starts at the root of the repository and you trust
 * the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { absolute, found, inserted, run, runner } from "./shared/run-python-script.ts";

const SCAN = runner("scan_inserted_text.py");

export default function (pi: ExtensionAPI) {
	pi.on("tool_result", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		if ((event.toolName !== "edit" && event.toolName !== "write") || typeof input.path !== "string") {
			return undefined;
		}
		const path = absolute(ctx.cwd, input.path);
		const output = found(await run([SCAN, path], inserted(event.toolName, input), ctx.cwd, ctx.signal));
		if (!output) return undefined;
		const note = "The file is saved with the change. These are the findings of the scan of the inserted text:";
		return {
			content: [...event.content, ...[note, output].map((part) => ({ type: "text" as const, text: part }))],
			structuredContent: event.structuredContent,
			isError: true,
		};
	});
}
