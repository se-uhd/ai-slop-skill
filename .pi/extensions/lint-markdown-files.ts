/**
 * Runs scripts/lint_markdown_files.py of this repository after an edit or a write of pi, with the path of the file, as
 * the hook after an edit in .claude/settings.json and .codex/hooks.json does. Its output is appended to the tool
 * result, which is then marked as an error, with a note that the file is saved with the change. Exit code 1 marks an
 * issue, and every other code, such as exit code 2 when the script could not run, leaves the tool result as it is. Pi
 * loads this file from .pi/extensions/ when it starts at the root of the repository and you trust the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { absolute, found, run, script } from "./shared/run-python-script.ts";

const LINT = script("lint_markdown_files.py");

export default function (pi: ExtensionAPI) {
	pi.on("tool_result", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		if ((event.toolName !== "edit" && event.toolName !== "write") || typeof input.path !== "string") {
			return undefined;
		}
		const path = absolute(ctx.cwd, input.path);
		const output = found(await run([LINT, path], "", ctx.cwd, ctx.signal));
		if (!output) return undefined;
		const note = "The file is saved with the change. The Markdown checks found these issues in the file:";
		return {
			content: [...event.content, ...[note, output].map((part) => ({ type: "text" as const, text: part }))],
			structuredContent: event.structuredContent,
			isError: true,
		};
	});
}
