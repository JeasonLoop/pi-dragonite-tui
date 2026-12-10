# pi-dragonite-tui

**v1.0.1** — 快龙主题的 [Pi](https://pi.dev) 视觉包：深海夜色主题、进化线像素画头部、Zentui 边框卡片、Claude 风格工作行与 Starship 风格页脚，无运行时依赖。

一个宝可梦快龙（Dragonite）主题的 Pi 视觉包，仿照 [pi-sakura-cyberdeck](https://github.com/beautifulrem/pi-sakura-cyberdeck) 的结构复刻：以"迷你龙 → 哈克龙 → 快龙"进化线像素画作为启动头部，配色取自快龙的橙、龙翼青绿与深海夜色。

![Dragonite deck header](docs/screenshots/header.png)

## 快速开始

```bash
# 从 GitHub 安装
pi install git:github.com/JeasonLoop/pi-dragonite-tui

# 或从 npm 安装（发布后可用）
pi install npm:pi-dragonite-tui

# 或本地路径安装
pi install /path/to/pi-dragonite-tui
```

> 国内网络提示：GitHub 直连不稳定时，先在本机代理（如 Clash 7890 端口）开启的情况下安装，
> 或带代理环境变量执行：`HTTPS_PROXY=http://127.0.0.1:7890 pi install git:github.com/JeasonLoop/pi-dragonite-tui`。

然后在 `/settings` 中选择主题 **dragonite-deck**，重启一次 Pi。

## 内容一览

| 组件 | 作用 |
| --- | --- |
| **主题** `dragonite-deck` | 深海夜色暗色配色（快龙橙 / 龙翼青绿 / 天空蓝 / 奶油白），含全屏滚动条与搜索颜色 |
| **Header** | 进化线像素画启动头部（终端半块字符渲染，真彩 ANSI 逐格上色，静态）；**左键点击像素画触发 5 秒龙鳞雨预览** |
| **Zentui** | 编辑器边框、Starship 风格页脚、工具/消息卡片边框 |
| **Claude shimmer** | 工作行动画，橙色→青绿微光扫过，含 effort 与 token HUD |
| **Quiet 模式** | `/zentui quiet enable`：工具压成单行 ✓/✗ + 摘要（Ctrl+E 展开），思考折叠为 ✦ Thought 标签 |
| **Matrix** | 工作时的龙鳞雨彩色小组件 — **默认关闭**，`/dragonite-rain on` |

无运行时依赖；除三处受保护的渲染补丁（用户消息、工具卡片边框、选择器边框）外全部使用 Pi 公开扩展 API。

## 页脚

```
◆  project  on ⎇ main   [███░░░░░░░] 4%/128k › ↑12k ↓1.4k › $0.06
```

> 终端中 `◆` 与 `⎇` 是 Nerd Font 图标。没有 Nerd Font 时设置 `icons.mode: "ascii"`。

## 命令

```
/dragonite-rain [status]          龙鳞雨当前设置
/dragonite-rain on|off            开启 / 关闭工作时雨动画
/dragonite-rain preview           预览 5 秒
/dragonite-rain fps N | density N | height N
/dragonite-changelog [version]    可滚动更新日志（q / Esc 关闭）
/zentui                           设置面板（编辑器、页脚、消息、图标、颜色…）
/zentui quiet enable|disable      极简模式：单行工具行 + 思考折叠（重载生效）
```

## 环境要求

* Pi **>= 0.87.1**
* 深色终端背景（主题不绘制背景色）
* 推荐真彩终端；256 色终端自动取最近调色板色，`NO_COLOR` 禁用本包自己的颜色
* 默认图标需要 Nerd Font（`icons.mode: "ascii"` 可以脱离 Nerd Font 使用）

## 配置

Zentui 配置文件：`~/.pi/agent/dragonite-zentui.json`（用 `/zentui` 编辑）。龙鳞雨设置：`~/.pi/agent/dragonite-rain.json`（用 `/dragonite-rain` 编辑）。

## 冲突

避免与 `pi-zentui`、`pi-powerline-footer`、原版 `pi-claude-shimmer` 或本包的第二份副本同时安装。它们共享页脚 / 工作行 / 编辑器界面。

## 制作说明

* 头部像素画由 `tools/gen_art.py` 从参考图生成：逐块多数表决分类（细特征 ≥25% 占比即保留，永不产生混色噪点）+ 洪水填充剔除背景渐变与精灵光晕 + 连通域过滤漂浮噪点 + 三只精灵包围盒等间距重排，映射到 11 色终端调色板（含哈克龙环纹蓝紫），以半块字符 `▀` 逐格上色输出。
* 渐变主题色（页脚、卡片、工作行）：快龙橙 `#F2A24E` → 金橙 `#F6C67E` → 奶油白 `#F5E9C8` → 龙翼青绿 `#5FC7A6` → 天空蓝 `#82C8EA`。

## 开发

```bash
npm run dev:setup     # 安装 Pi + TypeScript 到 .dev/（不随包发布）
npm run check         # 包结构校验
npm run typecheck     # 严格类型检查
npm run art           # 重新生成头部像素画（需要 Python + Pillow）
```

## 许可

MIT。Zentui 是 [pi-zentui](https://github.com/lmilojevicc/pi-zentui)（MIT）的修改版，见 NOTICE。

## 更新日志

### 1.0.1

* Quiet 模式（`/zentui quiet enable`，移植自 Wing900/pi-quiet）：工具压成单行 ✓/✗ + 极简摘要，思考折叠为 ✦ Thought；默认关闭。
* 头部像素画左键点击触发 5 秒龙鳞雨预览。

### 1.0.0

* 首个版本：深海夜色 `dragonite-deck` 主题、进化线像素画头部、龙鳞雨组件与完整 Zentui / shimmer 外观。
