# -*- coding: utf-8 -*-
"""从宝可梦参考图生成 pi 头部像素画（终端半块字符 ▀）。

流程：
1. 540x191 JPG -> 54x19 逻辑像素网格，逐块对 100 个原始像素做多数表决分类
   （背景渐变/紫色光晕/描边优先/最近调色板色），边界混色块归入占多数的一侧，
   根除 JPG 压缩带来的边缘噪点。
2. 洪水填充：只有从图像边缘连通可达的背景/光晕块才算背景（保护被描边包裹的
   浅色身体）；封闭的"背景色"块重新映射到最近的精灵色。
3. 连通域过滤：丢弃 <3 格的漂浮噪点。
4. 间距重排：按三只精灵的包围盒均匀分布间隙。
5. 分层导出：地面阴影层（静止）+ 3 个精灵身体层（可上下浮动做动画）。

输出：art-data.json（分层 TS 数据）+ art-preview.png + art.txt + ASCII 地图
"""
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
from collections import deque, Counter

SRC = r"C:\Users\jeffriesvan\xwechat_files\wxid_lzdjsg0cm81g12_2bf5\temp\RWTemp\2026-12\9e20f478899dc29eb19741386f9343c8\9a4e4ce1926f30e758f2d526fd5851bd.jpg"
S = 10  # 逻辑像素大小
GW, GH = 54, 19

# 终端画调色板：背景为透明（终端自带深色底），精灵色取自原图实测
PALETTE = {
    "outline":   (62, 66, 61),
    "cream":     (244, 243, 209),   # 腹部奶油白
    "orange":    (228, 172, 65),    # 快龙身体
    "periwinkle":(181, 180, 246),   # 迷你龙身体（淡紫蓝）
    "skyblue":   (157, 192, 248),   # 哈克龙身体（淡天蓝）
    "navy":      (72, 78, 114),     # 哈克龙斑纹/眼睛深蓝
    "mark":      (108, 120, 199),   # 哈克龙腰间环纹（中调蓝紫）
    "red":       (179, 99, 84),     # 眼睛/嘴红
    "teal":      (88, 152, 128),    # 快龙龙翼青绿
    "pink":      (216, 140, 226),   # 腮红
    "lavender":  (222, 218, 240),   # 高光淡白紫
}
BG_TOP = (144, 192, 215)   # #90C0D7 顶部实测
BG_BOT = (167, 170, 215)   # #A7AAD7 底部实测
BG_TOL2 = 3600             # 与背景渐变的颜色距离平方阈值
HALO = (118, 106, 190)     # 精灵上方的紫色光晕
HALO_TOL2 = 3600
OUTLINE_TOL2 = 2600        # 暗色像素优先归描边的阈值
MIN_COMPONENT = 3         # 连通域小于该格数的视为噪点丢弃
GAP_LEFT = 4              # 迷你龙与哈克龙的间隙
GAP_RIGHT = 6             # 哈克龙与快龙的间隙（快龙整体右移，视觉平衡）


def dist2(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3))


def row_bg(gy):
    t = gy / max(1, GH - 1)
    return tuple(round(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3))


def classify_pixel(p, gy):
    """原始像素 -> 类别名（bg/halo 或调色板色名）"""
    if dist2(p, row_bg(gy)) < BG_TOL2:
        return "bg"
    if dist2(p, HALO) < HALO_TOL2:
        return "halo"
    if dist2(p, PALETTE["outline"]) < OUTLINE_TOL2:
        return "outline"
    rest = {n: c for n, c in PALETTE.items() if n != "outline"}
    return min(rest, key=lambda n: dist2(p, rest[n]))


# 块级判定阈值：非背景像素占比 ≥ NON_BG_SHARE 时整块归入最高票精灵色；
# 否则为背景候选（还需通过洪水填充可达性检验）。
# 这样边界块永远取纯色（不产生混色噪点），细特征（耳朵/触角/细轮廓）占比达标即可存活。
NON_BG_SHARE = 0.25


def classify_block(votes):
    """块内像素类别票数 -> 类别名。非背景票 ≥ NON_BG_SHARE 时归入最高票精灵色；
    否则为背景候选（还需通过洪水填充可达性检验）。永不取混色，杜绝边缘噪点。"""
    total = sum(votes.values())
    rest = {n: c for n, c in votes.items() if n not in ("bg", "halo")}
    non_bg = sum(rest.values())
    if non_bg >= NON_BG_SHARE * total:
        return max(rest, key=lambda n: rest[n])
    return "bg"


def main():
    global GW
    im = Image.open(SRC).convert("RGB")

    # 1) 逐块判定：对块内 100 个像素逐个分类，非背景票 ≥25% 时整块归入
    # 最高票的精灵色（纯调色板色，永不混色 -> 无边缘噪点）；否则为背景候选
    cls = []      # cls[gy][gx] = 类别名（"bg" 或精灵色名）
    medians = []  # medians[gy][gx] = 该块全体像素的中位色（封闭背景区重映射参照）
    for gy in range(GH):
        row, mrow = [], []
        for gx in range(GW):
            pixels = []
            votes = Counter()
            for yy in range(gy * S, (gy + 1) * S):
                for xx in range(gx * S, (gx + 1) * S):
                    p = im.getpixel((xx, yy))
                    pixels.append(p)
                    votes[classify_pixel(p, gy)] += 1
            pixels.sort(key=lambda c: sum(c))
            mrow.append(pixels[len(pixels) // 2])
            row.append(classify_block(votes))
        medians.append(mrow)
        cls.append(row)

    # 2) 洪水填充：从边缘可达的 bg/halo 块才算背景
    is_bg = [[cls[gy][gx] in ("bg", "halo") for gx in range(GW)] for gy in range(GH)]
    reachable = [[False] * GW for _ in range(GH)]
    queue = deque()
    for gx in range(GW):
        for gy in (0, GH - 1):
            if is_bg[gy][gx] and not reachable[gy][gx]:
                reachable[gy][gx] = True
                queue.append((gy, gx))
    for gy in range(GH):
        for gx in (0, GW - 1):
            if is_bg[gy][gx] and not reachable[gy][gx]:
                reachable[gy][gx] = True
                queue.append((gy, gx))
    while queue:
        gy, gx = queue.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = gy + dy, gx + dx
            if 0 <= ny < GH and 0 <= nx < GW and is_bg[ny][nx] and not reachable[ny][nx]:
                reachable[ny][nx] = True
                queue.append((ny, nx))
    # 封闭的“背景色”块（被描边包裹的浅色身体/环纹）用块中位色重新映射到最近的
    # 精灵色。全调色板最近匹配即可：淡色混色自然命中淡色系，紫环纹混色命中 mark，
    # 深色混色命中 navy/outline，无需按亮度分支。
    for gy in range(GH):
        for gx in range(GW):
            if is_bg[gy][gx] and not reachable[gy][gx]:
                med = medians[gy][gx]
                cls[gy][gx] = min(PALETTE, key=lambda n: dist2(med, PALETTE[n]))

    # 3) 生成透明格标记（可达背景 = 透明）
    transparent = [[reachable[gy][gx] for gx in range(GW)] for gy in range(GH)]
    # 丢弃第 0 行：原图顶边裁平的碎片（耳朵/触角/龙角的顶端横条）与身体只有
    # 细线相连，渲染成悬浮噪条；整行置为背景，精灵顶端从第 1 行开始。
    cls[0] = ["bg"] * GW
    transparent[0] = [True] * GW

    # 4) 连通域过滤：丢弃 <MIN_COMPONENT 格的漂浮噪点
    comp = [[0] * GW for _ in range(GH)]  # 0=未访问
    sizes = {}
    next_id = 1
    for gy in range(GH):
        for gx in range(GW):
            if transparent[gy][gx] or comp[gy][gx]:
                continue
            cid = next_id
            next_id += 1
            stack = [(gy, gx)]
            comp[gy][gx] = cid
            cells = []
            while stack:
                y, x = stack.pop()
                cells.append((y, x))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < GH and 0 <= nx < GW and not transparent[ny][nx] and not comp[ny][nx]:
                        comp[ny][nx] = cid
                        stack.append((ny, nx))
            sizes[cid] = len(cells)
    dropped = 0
    for gy in range(GH):
        for gx in range(GW):
            if not transparent[gy][gx] and sizes[comp[gy][gx]] < MIN_COMPONENT:
                transparent[gy][gx] = True
                dropped += 1
    print(f"连通域过滤丢弃 {dropped} 格噪点")

    # 5) 间距重排：按精灵包围盒（含投影）均匀分布
    cols_used = [any(not transparent[gy][gx] for gy in range(GH)) for gx in range(GW)]
    # 按连续非空列段划分三只精灵
    spans = []
    start = None
    for gx in range(GW + 1):
        used = gx < GW and cols_used[gx]
        if used and start is None:
            start = gx
        elif not used and start is not None:
            spans.append((start, gx - 1))
            start = None
    print("精灵列区间:", spans)
    assert len(spans) == 3, f"期望 3 只精灵，识别到 {len(spans)} 段"
    widths = [b - a + 1 for a, b in spans]
    total = sum(widths)
    print(f"宽度 {widths} 总 {total}")
    # 重新排布：画布加宽，前两只等间隙，快龙侧间隙更大（视觉右移）
    CANVAS = total + GAP_LEFT + GAP_RIGHT
    new_cls = [[None] * CANVAS for _ in range(GH)]
    pos = 0
    placements = []
    for i, (a, b) in enumerate(spans):
        w = widths[i]
        placements.append(pos)
        for gy in range(GH):
            for j in range(w):
                if not transparent[gy][a + j]:
                    new_cls[gy][pos + j] = cls[gy][a + j]
        pos += w + (GAP_LEFT if i == 0 else GAP_RIGHT)
    print(f"画布宽 {CANVAS}，放置位置 {placements}，间隙 {GAP_LEFT}+{GAP_RIGHT}")
    GW = CANVAS  # 后续步骤统一使用新画布宽度
    cls = new_cls
    transparent = [[cls[gy][gx] is None for gx in range(GW)] for gy in range(GH)]

    # 6) 分层：地面（最后两行投影）+ 三个精灵身体层（行 0..16）
    GROUND_ROWS = 2
    body_rows = GH - GROUND_ROWS
    sprites = []
    for a, b in spans:
        pa, pb = placements[len(sprites)], placements[len(sprites)] + widths[len(sprites)] - 1
        cells = []
        for gy in range(body_rows):
            row = []
            for gx in range(pa, pb + 1):
                name = cls[gy][gx]
                row.append([" ", "", ""] if name is None else ["▀", hexOf(name), hexOf(name)])
            cells.append(row)
        # 精灵身位裁剪到实际内容的列包围盒（重新收紧，避免多余空白列）
        sprites.append({"col": pa, "cells": cells})
    ground = []
    for gy in range(body_rows, GH):
        row = []
        for gx in range(GW):
            name = cls[gy][gx]
            row.append([" ", "", ""] if name is None else ["▀", hexOf(name), hexOf(name)])
        ground.append(row)

    data = {"width": GW, "rows": GH, "bodyRows": body_rows,
            "ground": ground, "sprites": sprites}
    with open("art-data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

    # 7) 预览 PNG：放大 12 倍，深色底
    SCALE = 12
    img = Image.new("RGB", (GW * SCALE, GH * SCALE), (16, 24, 32))
    d = ImageDraw.Draw(img)
    for gy in range(GH):
        for gx in range(GW):
            name = cls[gy][gx]
            if name is None:
                continue
            c = PALETTE[name]
            d.rectangle([gx * SCALE, gy * SCALE, (gx + 1) * SCALE - 1, (gy + 1) * SCALE - 1], fill=c)
    img.save("art-preview.png")

    # 8) 终端渲染样例 + ASCII 地图
    abbrev = {"outline": "o", "cream": "c", "orange": "O", "periwinkle": "p",
              "skyblue": "s", "navy": "n", "mark": "m", "red": "r", "teal": "t", "pink": "k", "lavender": "l"}
    out = []
    for gy in range(0, GH, 2):
        line = []
        for gx in range(GW):
            top = cls[gy][gx]
            bot = cls[gy + 1][gx] if gy + 1 < GH else None
            if top is None and bot is None:
                line.append(" ")
                continue
            def ansi(n, code):
                if n is None:
                    return f"\x1b[{code}m" if code in ("39", "49") else ""
                c = PALETTE[n]
                base = 38 if code == "39" else 48
                return f"\x1b[{base};2;{c[0]};{c[1]};{c[2]}m" if code in ("39", "49") else ""
            line.append(ansi(top, "39") + ansi(bot, "49") + "▀" + "\x1b[0m")
        out.append("".join(line))
    with open("art.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    for row in cls:
        print("".join(abbrev.get(n, ".") if n else "." for n in row))
    cnt = Counter(n for row in cls for n in row if n)
    print("color usage:", dict(cnt))


def hexOf(name):
    c = PALETTE[name]
    return "#%02X%02X%02X" % c


if __name__ == "__main__":
    main()
