/**
 * Runs scripts/agent_hook.py for the events of pi, as .claude/settings.json and .codex/hooks.json do for Claude Code
 * and Codex. The handlers are those of the pi extension of the bundle, plugins/ai-slop/hooks/pi-extension.ts, with
 * scripts/agent_hook.py in place of the copy of the hook in .ai-slop/hooks/. The script runs prose_hook.py of this
 * working tree and the checks of this repository, so a change of either applies at once.
 *
 * Pi loads this file from .pi/extensions/ when it starts at the root of the repository and you trust the project.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { register } from "../../plugins/ai-slop/hooks/pi-extension.ts";

const HOOK = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "scripts", "agent_hook.py");

export default function (pi: ExtensionAPI) {
	register(pi, HOOK);
}
