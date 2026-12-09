// 头部渲染预览：直接调用 renderHeader 输出 ANSI 到 stdout
// 用法：node --experimental-strip-types tools/preview_header.mjs <width> [tick]
// 首次运行会把 header 与 shared 模块复制到 tools/.preview，补上 .ts 扩展名，
// 并桩掉宿主包依赖（Node ESM 需要显式扩展名，Pi 宿主则不需要——预览用临时副本）。
import { cpSync, mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const previewDir = join(root, "tools", ".preview");
mkdirSync(previewDir, { recursive: true });

// 以源文件 mtime 判断是否需要重新复制（源文件改动后自动刷新副本）
const srcHeader = join(root, "extensions/header/index.ts");
const dstHeader = join(previewDir, "header.ts");
const needsCopy =
  !existsSync(dstHeader) ||
  cpSync.mtimeHack === undefined; // 简化：每次运行都重新复制（文件很小）
for (const name of ["color.ts", "tui-context.ts", "config-file.ts"]) {
  cpSync(join(root, "extensions/shared", name), join(previewDir, name));
}
cpSync(srcHeader, dstHeader);
let header = readFileSync(dstHeader, "utf8");
header = header
  .replaceAll('from "../shared/color"', 'from "./color.ts"')
  .replaceAll('from "../shared/tui-context"', 'from "./tui-context.ts"')
  .replaceAll('from "../shared/config-file"', 'from "./config-file.ts"')
  .replaceAll('from "@earendil-works/pi-coding-agent"', 'from "./pi-stub.ts"');
writeFileSync(dstHeader, header);
writeFileSync(
  join(previewDir, "pi-stub.ts"),
  'export function getAgentDir(): string { return process.cwd(); }\n',
);

const { renderHeader } = await import("./.preview/header.ts");
const { setColorMode } = await import("./.preview/color.ts");

const width = Number(process.argv[2] ?? 100);
const tick = Number(process.argv[3] ?? 0);
setColorMode(process.env.PI_TRUE_COLOR === "0" ? "256color" : "truecolor");
const lines = renderHeader(width, tick);
process.stdout.write(lines.join("\n") + "\n");
