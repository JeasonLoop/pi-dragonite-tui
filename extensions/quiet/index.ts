/**
 * Quiet mode — 紧凑单行工具渲染（移植自 Wing900/pi-quiet，MIT）。
 *
 * `/zentui quiet enable`（或配置 features.quietMode: true）后生效：
 *  1. 工具调用压成一行：✓/✗ + 极简摘要，Ctrl+E 展开完整输出（终端宽度内不换行）。
 *     通过 registerTool 覆盖内置工具（execute 委托原实现，行为不变）。
 *  2. 思考折叠：自动写入 hideThinkingBlock: true（Pi 原生设置，首次需重启 /reload）。
 *     隐藏思考的标签由 zentui 的 thinking-message 统一设为 "✦ Thought"。
 *
 * 卡片渐变框由 zentui 的 tool-execution 钩子负责：quietMode 开启时它自动透传
 * （shouldFrame 返回 false），因此这里注册的单行不会被渐变框包裹。
 */

import type {
	BashToolDetails,
	EditToolDetails,
	ExtensionAPI,
	ExtensionContext,
} from "@earendil-works/pi-coding-agent";
import {
	createBashTool,
	createEditTool,
	createFindTool,
	createGrepTool,
	createLsTool,
	createReadTool,
	createWriteTool,
	getAgentDir,
} from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { homedir } from "node:os";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { loadConfig, getConfigPath } from "../zentui/config";

const SETTINGS_FILE = join(getAgentDir(), "settings.json");
const NAME_WIDTH = 5; // 工具名列对齐宽度

// ---------- 小工具 ----------
function shortenPath(p: string): string {
	const home = homedir();
	return p.startsWith(home) ? `~${p.slice(home.length)}` : p;
}

function truncate(s: string, max = 70): string {
	if (s.length <= max) return s;
	return `${s.slice(0, max - 1)}…`;
}

/** 终端可见宽度（TUI 渲染时 process.stdout.columns 通常可用，兜底 100） */
function termWidth(): number {
	return process.stdout.columns || 100;
}

function textOf(result: { content: Array<{ type: string; text?: string }> }): string {
	const c = result.content.find((c) => c.type === "text" && c.text);
	return c?.text ?? "";
}

function parseBashExit(output: string): number | null {
	const m = output.match(/exit code: (\d+)/);
	return m ? Number.parseInt(m[1], 10) : null;
}

function firstErrorLine(result: { content: Array<{ type: string; text?: string }> }): string {
	return truncate(textOf(result).split("\n").find((l) => l.trim()) || "error", 60);
}

// ---------- 原始工具缓存（execute 委托原实现） ----------
type BuiltInTools = ReturnType<typeof createBuiltInTools>;
const toolCache = new Map<string, BuiltInTools>();

function createBuiltInTools(cwd: string) {
	return {
		bash: createBashTool(cwd),
		edit: createEditTool(cwd),
		write: createWriteTool(cwd),
		find: createFindTool(cwd),
		grep: createGrepTool(cwd),
		ls: createLsTool(cwd),
		read: createReadTool(cwd),
	};
}

function getBuiltInTools(cwd: string): BuiltInTools {
	let tools = toolCache.get(cwd);
	if (!tools) {
		tools = createBuiltInTools(cwd);
		toolCache.set(cwd, tools);
	}
	return tools;
}

// ---------- 思考折叠：hideThinkingBlock 一次性写入 ----------
async function ensureHideThinkingBlock(ctx: ExtensionContext): Promise<boolean> {
	try {
		let raw = "{}";
		try {
			raw = await readFile(SETTINGS_FILE, "utf-8");
		} catch {
			// 文件不存在，用空对象起步
		}
		let config: Record<string, unknown> = {};
		try {
			config = raw.trim() ? (JSON.parse(raw) as Record<string, unknown>) : {};
		} catch {
			return false; // 解析失败就别动用户文件
		}
		if (config.hideThinkingBlock !== true) {
			config.hideThinkingBlock = true;
			await writeFile(SETTINGS_FILE, `${JSON.stringify(config, null, 2)}\n`, "utf-8");
			return true;
		}
	} catch {
		// 读写失败静默跳过
	}
	return false;
}

// ---------- 工具 spec ----------
interface ToolSpec {
	name: string;
	/** 关键参数：显示在工具名后面，如 path / $ command / pattern */
	arg: (args: any) => string;
	/** 最终摘要：✓/✗ 后面那段，如 "12 lines" / "exit 0 · 3 lines" */
	summary: (result: any, ctx: any) => string;
	/** 展开时显示的完整内容；返回空字符串则不追加 */
	expanded?: (result: any) => string;
	/** 是否成功；默认取 ctx.isError，bash 需按 exit code 判断 */
	ok?: (result: any, ctx: any) => boolean;
}

const SPECS: ToolSpec[] = [
	{
		name: "bash",
		arg: (a) => `$ ${a.command || ""}`,
		summary: (r, _ctx) => {
			const out = textOf(r);
			const exit = parseBashExit(out);
			const n = out.split("\n").filter((l) => l.trim()).length;
			const d = r.details as BashToolDetails | undefined;
			let s = `exit ${exit ?? "?"} · ${n} lines`;
			if (d?.truncation?.truncated) s += " [truncated]";
			return s;
		},
		expanded: (r) => textOf(r).split("\n").slice(0, 20).join("\n"),
		ok: (r, ctx) => {
			if (ctx.isError) return false;
			const exit = parseBashExit(textOf(r));
			return exit === null || exit === 0;
		},
	},
	{
		name: "read",
		arg: (a) => shortenPath(a.path || ""),
		summary: (r, ctx) => {
			if (ctx.isError) return firstErrorLine(r);
			if (r.content.some((c: { type: string }) => c.type === "image")) return "image";
			const n = textOf(r).split("\n").filter((l) => l.trim()).length;
			return `${n} lines`;
		},
		expanded: (r) => textOf(r),
	},
	{
		name: "edit",
		arg: (a) => shortenPath(a.path || ""),
		summary: (r, ctx) => {
			if (ctx.isError) return firstErrorLine(r);
			const d = r.details as EditToolDetails | undefined;
			if (!d?.diff) return "applied";
			let add = 0;
			let del = 0;
			for (const line of d.diff.split("\n")) {
				if (line.startsWith("+") && !line.startsWith("+++")) add++;
				if (line.startsWith("-") && !line.startsWith("---")) del++;
			}
			return `+${add}/-${del}`;
		},
		expanded: (r) => {
			const d = r.details as EditToolDetails | undefined;
			return d?.diff ?? textOf(r);
		},
	},
	{
		name: "write",
		arg: (a) => shortenPath(a.path || ""),
		summary: (r, ctx) => (ctx.isError ? firstErrorLine(r) : "written"),
	},
	{
		name: "find",
		arg: (a) => `${a.pattern || ""} in ${shortenPath(a.path || ".")}`,
		summary: (r, ctx) => (ctx.isError ? firstErrorLine(r) : `${textOf(r).trim().split("\n").filter(Boolean).length} files`),
		expanded: (r) => textOf(r),
	},
	{
		name: "grep",
		arg: (a) => `/${a.pattern || ""}/ in ${shortenPath(a.path || ".")}`,
		summary: (r, ctx) => (ctx.isError ? firstErrorLine(r) : `${textOf(r).trim().split("\n").filter(Boolean).length} matches`),
		expanded: (r) => textOf(r),
	},
	{
		name: "ls",
		arg: (a) => shortenPath(a.path || "."),
		summary: (r, ctx) => (ctx.isError ? firstErrorLine(r) : `${textOf(r).trim().split("\n").filter(Boolean).length} entries`),
		expanded: (r) => textOf(r),
	},
];

// ---------- 共享渲染 ----------
function renderCallLine(spec: ToolSpec, args: any, theme: any): string {
	const name = spec.name.padEnd(NAME_WIDTH);
	// "  ⋯ name  arg" 可见固定开销 = 2 + 1 + 1 + NAME_WIDTH + 1 = 5 + NAME_WIDTH
	const argCap = Math.max(10, termWidth() - (5 + NAME_WIDTH));
	const argText = truncate(spec.arg(args), argCap);
	return `  ${theme.fg("warning", "⋯")} ${theme.fg("toolTitle", theme.bold(name))} ${theme.fg("accent", argText)}`;
}

function renderResultLine(spec: ToolSpec, args: any, result: any, ctx: any, theme: any, expanded: boolean): string {
	const isOk = spec.ok ? spec.ok(result, ctx) : !ctx.isError;
	const mark = isOk ? theme.fg("success", "✓") : theme.fg("error", "✗");
	const name = spec.name.padEnd(NAME_WIDTH);

	// 折叠态要保证一行不换行：按终端宽度给 arg / 摘要分配预算
	// 可见固定开销 = "  ✓ name · sum" = 8 + NAME_WIDTH
	const overhead = 8 + NAME_WIDTH;
	const budget = Math.max(20, termWidth() - overhead);
	const sumCap = Math.min(35, Math.floor(budget * 0.4));
	const sumRaw = truncate(spec.summary(result, ctx), sumCap);
	const argCap = Math.max(10, budget - sumRaw.length);
	const argText = truncate(spec.arg(args), argCap);

	let t = `  ${mark} ${theme.fg("toolTitle", theme.bold(name))} ${theme.fg("accent", argText)}`;
	t += ` ${theme.fg("dim", "· " + sumRaw)}`;

	if (expanded) {
		// 展开态：完整内容可多行（用户主动 ctrl+e 想看细节）
		const full = spec.expanded ? spec.expanded(result) : textOf(result);
		if (full && full.trim()) {
			t += "\n" + theme.fg("dim", full);
		}
	}
	return t;
}

// ---------- 注册 ----------
function registerCompactTool(pi: ExtensionAPI, spec: ToolSpec) {
	const original = (getBuiltInTools(process.cwd()) as Record<string, any>)[spec.name];
	pi.registerTool({
		name: spec.name,
		label: spec.name,
		description: original.description,
		parameters: original.parameters,
		renderShell: "self",

		async execute(toolCallId: string, params: any, signal: any, onUpdate: any, ctx: ExtensionContext) {
			return (getBuiltInTools(ctx.cwd) as Record<string, any>)[spec.name].execute(toolCallId, params, signal, onUpdate);
		},

		renderCall(args: any, theme: any, ctx: any) {
			// 结果回来后这一槽留空（0 行），只让 renderResult 那行显示
			if (!ctx.isPartial) return new Text("", 0, 0);
			return new Text(renderCallLine(spec, args, theme), 0, 0);
		},

		renderResult(result: any, { expanded, isPartial }: any, theme: any, ctx: any) {
			// 流式中：留空，由 renderCall 显示 ⋯ 运行行
			if (isPartial) return new Text("", 0, 0);
			return new Text(renderResultLine(spec, ctx.args, result, ctx, theme, expanded), 0, 0);
		},
	});
}

export default function (pi: ExtensionAPI) {
	// 配置门控：quietMode 关闭时不注册任何东西（保持渐变卡片外观）
	let quietMode = false;
	try {
		quietMode = loadConfig(getConfigPath()).features.quietMode === true;
	} catch {
		// 配置读取失败按关闭处理
	}
	if (!quietMode) return;

	// --- 紧凑工具列表 ---
	for (const spec of SPECS) {
		registerCompactTool(pi, spec);
	}

	// --- 思考折叠：hideThinkingBlock 一次性写入 ---
	pi.on("session_start", async (_event, ctx) => {
		if (!ctx.hasUI) return;
		try {
			const changed = await ensureHideThinkingBlock(ctx);
			if (changed) {
				ctx.ui.notify(
					"Quiet mode: hideThinkingBlock enabled (thinking collapses to ✦ Thought). Reload Pi or /reload to apply.",
					"info",
				);
			}
		} catch {
			// 非 TUI 或读写失败静默跳过
		}
	});
}
