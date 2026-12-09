# -*- coding: utf-8 -*-
"""把 tools/art-data.json 嵌入 extensions/header/index.ts 的 ART 数据段。

运行前提：先执行 tools/gen_art.py 生成新的 art-data.json。
脚本按标记定位 header 文件中的数据段（GROUND/SPRITES 数组）做原位替换，
保留文件其余部分（渲染逻辑、命令、动画）不动。
"""
import io, json, re, sys
sys.stdout.reconfigure(encoding="utf-8")

HEADER = r"D:\Desktop\vibeCodingProjects\pi-dragonite-tui\extensions\header\index.ts"
DATA = r"D:\Desktop\vibeCodingProjects\pi-dragonite-tui\tools\art-data.json"


def fmt_cells(row):
    parts = []
    for c in row:
        if c == [" ", "", ""]:
            parts.append('[" ", "", ""]')
        else:
            parts.append('["▀", "%s", "%s"]' % (c[1], c[2]))
    return "\t\t[" + ", ".join(parts) + "],"


def main():
    data = json.load(open(DATA, encoding="utf-8"))
    ground_ts = "\n".join(fmt_cells(r) for r in data["ground"])
    sprites_ts = ",\n".join(
        "\t{ col: %d, cells: [\n%s\n\t] }" % (s["col"], "\n".join(fmt_cells(r) for r in s["cells"]))
        for s in data["sprites"]
    )

    s = io.open(HEADER, encoding="utf-8").read()
    s = re.sub(r"const ART_W = \d+;", "const ART_W = %d;" % data["width"], s)
    s = re.sub(r"const BODY_ROWS = \d+;", "const BODY_ROWS = %d;" % data["bodyRows"], s)
    s = re.sub(
        r"const GROUND: readonly \(readonly ArtCell\[\]\)\[\] = \[.*?\n\];",
        "const GROUND: readonly (readonly ArtCell[])[] = [\n%s\n];" % ground_ts,
        s,
        flags=re.S,
    )
    s = re.sub(
        r"const SPRITES: readonly SpriteLayer\[\] = \[.*?\n\];",
        "const SPRITES: readonly SpriteLayer[] = [\n%s\n];" % sprites_ts,
        s,
        flags=re.S,
    )
    io.open(HEADER, "w", encoding="utf-8", newline="\n").write(s)
    print("embedded: width=%d bodyRows=%d sprites=%d" % (data["width"], data["bodyRows"], len(data["sprites"])))


if __name__ == "__main__":
    main()
