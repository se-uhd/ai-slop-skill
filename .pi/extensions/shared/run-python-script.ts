/**
 * Runs a Python script of this repository for the extensions of pi in .pi/extensions/, which call the runners of the
 * scans and scripts/lint_markdown_files.py as .claude/settings.json and .codex/hooks.json do for Claude Code and Codex.
 * Pi does not load this file as an extension, since it discovers only the files of .pi/extensions/ and the index.ts of
 * each directory there.
 */
import { spawn } from "node:child_process";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
// The limit of a run of a script, the same as the timeout of 120 seconds in .codex/hooks.json.
const TIMEOUT_MS = 120_000;

/** The path of a runner of the scans in plugins/ai-slop/scripts/. */
export function runner(name: string): string {
	return join(ROOT, "plugins", "ai-slop", "scripts", name);
}

/** The path of a script in scripts/ of this repository. */
export function script(name: string): string {
	return join(ROOT, "scripts", name);
}

export interface Run {
	code: number | null;
	stderr: string;
}

export function run(args: string[], input: string, cwd: string, signal?: AbortSignal): Promise<Run> {
	return new Promise((done) => {
		const child = spawn("python3", args, { cwd, signal });
		let stderr = "";
		child.stdout.on("data", () => {});
		child.stderr.on("data", (chunk) => {
			stderr += chunk;
		});
		const timer = setTimeout(() => {
			child.kill("SIGKILL");
			done({ code: null, stderr: `the script ran longer than ${TIMEOUT_MS} ms` });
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
export function found(result: Run): string {
	return result.code === 1 ? result.stderr.trim() : "";
}

/** The texts that an edit or a write inserts, with a NUL character between two of them. */
export function inserted(tool: string, input: Record<string, any>): string {
	if (tool === "write") return typeof input.content === "string" ? input.content : "";
	const edits = Array.isArray(input.edits) ? input.edits : [input];
	return edits
		.map((edit: any) => edit?.newText)
		.filter((item: unknown) => typeof item === "string")
		.join("\0");
}

/** The absolute path of a path argument of pi, which can start with `@` or `~`. */
export function absolute(cwd: string, path: string): string {
	const name = path.startsWith("@") ? path.slice(1) : path;
	if (name === "~" || name.startsWith("~/")) return join(homedir(), name.slice(1));
	return resolve(cwd, name);
}
