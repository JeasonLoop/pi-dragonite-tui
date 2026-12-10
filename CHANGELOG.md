# Changelog

## 1.0.1

* Quiet 模式（`/zentui quiet enable`，移植自 Wing900/pi-quiet）：工具压成单行 ✓/✗ + 极简摘要（Ctrl+E 展开完整输出），思考自动折叠为 ✦ Thought 标签；渐变卡片模式默认保留。
* 头部像素画支持左键点击触发 5 秒龙鳞雨预览。

## 1.0.0

* 首个版本。
* 主题 `dragonite-deck`：深海夜色背景 + 快龙橙/龙翼青绿/天空蓝/奶油白调色板。
* 头部：迷你龙 → 哈克龙 → 快龙进化线像素画（真彩 ANSI 逐格上色，宽度自适应裁切，NO_COLOR 安全）；三只精灵等间距排布，边缘噪点经多数表决分类与连通域过滤清除。
* Zentui：编辑器边框、Starship 风格页脚（上下文仪表渐变）、工具/消息卡片龙鳞渐变边框、思考轨迹。
* Claude 风格工作行：橙→青绿微光扫过，effort 与 token HUD。
* 龙鳞雨：可选彩色雨动画，默认关闭（`/dragonite-rain on`）；左键点击头部像素画可触发 5 秒预览。
* `/dragonite-changelog`：包更新日志查看器。
* Quiet 模式（`/zentui quiet enable`，移植自 Wing900/pi-quiet）：单行工具行 ✓/✗ + 极简摘要（Ctrl+E 展开完整输出），思考自动折叠为 ✦ Thought；默认关闭，保留渐变卡片外观。
