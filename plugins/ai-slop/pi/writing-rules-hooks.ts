/**
 * The hooks of ai-slop in pi, which the pi package of ai-slop loads as an extension. After an edit or a write, the
 * handler adds the prompt of hooks/reminder.json to the tool result. Before a bash call that posts or commits a text,
 * it blocks the call with the same prompt, and the next such call within `reminderMinutes` passes, so that the agent can
 * send the call again after its check. The prompt names the WRITING.md at the root of the project, or else the global
 * rules file writing-rules.md in PI_CODING_AGENT_DIR, which is ~/.pi/agent when the variable is unset. When neither
 * file exists, the handlers do nothing. A project with .ai-slop/markdown-lint.json
 * also gets the findings of lint_markdown.py after each edit or write of a Markdown file, as in
 * scripts/lint_markdown_after_edit.py for Claude Code and Codex.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const PLUGIN = join(dirname(fileURLToPath(import.meta.url)), "..");
const CONFIG = JSON.parse(readFileSync(join(PLUGIN, "hooks", "reminder.json"), "utf8"));
const COMMANDS: RegExp[] = (CONFIG.commands as string[]).map((pattern) => new RegExp(pattern));
const LINTER = join(PLUGIN, "scripts", "lint_markdown.py");
const LINT_CONFIG = join(".ai-slop", "markdown-lint.json");

/** The root of the Git repository of the directory, or undefined outside Git. */
function projectRoot(dir: string): string | undefined {
	const result = spawnSync("git", ["-C", dir, "rev-parse", "--show-toplevel"], { encoding: "utf8" });
	return result.status === 0 ? result.stdout.trim() : undefined;
}

/** The installed writing rules: the WRITING.md of the project, else the global rules file of pi. */
function rulesFile(cwd: string): string | undefined {
	const project = join(projectRoot(cwd) ?? cwd, CONFIG.projectRules);
	if (existsSync(project)) return project;
	const global = join(process.env.PI_CODING_AGENT_DIR || join(homedir(), ".pi", "agent"), "writing-rules.md");
	return existsSync(global) ? global : undefined;
}

/** The absolute path of a path argument of pi, which can start with `@` or `~`. */
function absolute(cwd: string, path: string): string {
	const name = path.startsWith("@") ? path.slice(1) : path;
	if (name === "~" || name.startsWith("~/")) return join(homedir(), name.slice(1));
	return resolve(cwd, name);
}

/** The findings of the Markdown linter for a file of a project that turned the linter on, or "". */
function lintFindings(path: string): string {
	if (!/\.(md|markdown)$/i.test(path) || !existsSync(path)) return "";
	const root = projectRoot(dirname(path));
	if (!root || !existsSync(join(root, LINT_CONFIG))) return "";
	const result = spawnSync("python3", [LINTER, "--config", join(root, LINT_CONFIG), path], {
		encoding: "utf8",
		timeout: 120_000,
	});
	return result.status === 1 ? result.stdout.trim() : "";
}

export default function (pi: ExtensionAPI) {
	// The time of the last block of a bash call, or 0 when the next call that posts a text gets the prompt.
	let reminded = 0;

	pi.on("tool_result", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		if ((event.toolName !== "edit" && event.toolName !== "write") || typeof input.path !== "string") {
			return undefined;
		}
		const rules = rulesFile(ctx.cwd);
		const findings = lintFindings(absolute(ctx.cwd, input.path));
		const parts: string[] = [];
		if (rules) parts.push(CONFIG.prompt.replace("{rules}", rules));
		if (findings) parts.push(findings, "Fix each finding of the Markdown linter in the file.");
		if (parts.length === 0) return undefined;
		return {
			content: [...event.content, ...parts.map((text) => ({ type: "text" as const, text }))],
			structuredContent: event.structuredContent,
			isError: findings ? true : event.isError,
		};
	});

	pi.on("tool_call", async (event, ctx) => {
		const input = (event.input ?? {}) as Record<string, any>;
		if (event.toolName !== "bash" || typeof input.command !== "string") return undefined;
		if (!COMMANDS.some((pattern) => pattern.test(input.command))) return undefined;
		const rules = rulesFile(ctx.cwd);
		if (!rules) return undefined;
		if (Date.now() - reminded < CONFIG.reminderMinutes * 60_000) {
			reminded = 0;
			return undefined;
		}
		reminded = Date.now();
		return { block: true, reason: CONFIG.prompt.replace("{rules}", rules) };
	});
}
