# -*- coding: utf-8 -*-
"""把 preview_header.mjs 的 ANSI 输出解析回 PNG，模拟终端显示效果做人工核对。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw

SRC = "header-ansi.txt"
SCALE = 10
BG_DEFAULT = (16, 24, 32)   # 主题 bg #101820
FG_DEFAULT = (245, 239, 225)

with open(SRC, encoding="utf-8") as f:
    lines = f.read().rstrip("\n").split("\n")

# 先数列数
width = 0
for line in lines:
    col = 0
    i = 0
    while i < len(line):
        if line[i] == "\x1b":
            m = re.match(r"\x1b\[[0-9;]*m", line[i:])
            i += m.end()
            continue
        col += 1
        i += 1
    width = max(width, col)

img = Image.new("RGB", (width * SCALE, len(lines) * SCALE), BG_DEFAULT)
d = ImageDraw.Draw(img)
fg = FG_DEFAULT
bg = BG_DEFAULT
for ly, line in enumerate(lines):
    col = 0
    i = 0
    while i < len(line):
        if line[i] == "\x1b":
            m = re.match(r"\x1b\[([0-9;]*)m", line[i:])
            params = m.group(1)
            nums = [int(x) for x in params.split(";")] if params else [0]
            j = 0
            while j < len(nums):
                n = nums[j]
                if n == 0:
                    fg = FG_DEFAULT; bg = BG_DEFAULT
                elif n == 39:
                    fg = FG_DEFAULT
                elif n == 49:
                    bg = BG_DEFAULT
                elif n == 38 and j + 2 < len(nums) and nums[j+1] == 2:
                    fg = (nums[j+2], nums[j+3], nums[j+4]); j += 4
                elif n == 48 and j + 2 < len(nums) and nums[j+1] == 2:
                    bg = (nums[j+2], nums[j+3], nums[j+4]); j += 4
                elif n == 38 and j + 1 < len(nums) and nums[j+1] == 5:
                    fg = (200, 200, 200); j += 1
                elif n == 48 and j + 1 < len(nums) and nums[j+1] == 5:
                    bg = (60, 60, 60); j += 1
                j += 1
            i += m.end()
            continue
        ch = line[i]
        x0, y0 = col * SCALE, ly * SCALE
        d.rectangle([x0, y0, x0 + SCALE - 1, y0 + SCALE - 1], fill=bg)
        if ch == "▀":
            d.rectangle([x0, y0, x0 + SCALE - 1, y0 + SCALE // 2 - 1], fill=fg)
        elif ch not in (" ", ""):
            # 普通字符（rail/label）：用前景色画一个小色块代表字形
            d.rectangle([x0, y0 + SCALE // 3, x0 + SCALE - 2, y0 + SCALE - 2], fill=fg)
        i += 1
        col += 1

img.save("header-preview.png")
print("saved header-preview.png", img.size)
