#!/usr/bin/env python3
"""Reads the stacked bars of the chart on page 11 of Ofgem's Data Centre Queue Analysis (7 December 2026).

Usage: python3 read_stage_chart.py            reads ofgem_page_11_chart.png, writes stages_national_network.csv
Each bar is a connection year, each colour a stage that the project reported. Ofgem prints no numbers inside the bars.
One project is 5 picture points high. The reading is accepted only if it meets every total that Ofgem prints:
171 projects in all, 58 of them in 2037, and 7 in construction (8 in the whole queue, 1 of them on a local network).
Needs Python 3 and nothing else. The chart: Crown copyright 2026, Open Government Licence.
"""
import csv, pathlib, struct, sys, zlib
HERE = pathlib.Path(__file__).resolve().parent
COLOURS = {"construction_started": (21, 96, 130), "design_works_submitted": (233, 113, 50), "land_rights_secured": (25, 107, 36),
           "commitment": (15, 158, 213), "not_known": (160, 43, 147)}


def picture(path):
    """an 8-bit PNG without interlacing as rows of (red, green, blue)"""
    b = path.read_bytes(); at, data, palette = 8, b"", []
    while at < len(b):
        n, kind = struct.unpack(">I4s", b[at:at + 8]); body = b[at + 8:at + 8 + n]; at += 12 + n
        if kind == b"IHDR": w, h, depth, colour, _, _, lace = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE": palette = [tuple(body[i:i + 3]) for i in range(0, n, 3)]
        elif kind == b"IDAT": data += body
    if depth != 8 or lace or colour not in (2, 3): sys.exit("another kind of PNG than expected")
    step = 3 if colour == 2 else 1; raw = zlib.decompress(data); size = w * step; rows, old = [], bytearray(size)
    for y in range(h):
        kind, line = raw[y * (size + 1)], bytearray(raw[y * (size + 1) + 1:(y + 1) * (size + 1)])
        for x in range(size):
            left, up, corner = line[x - step] if x >= step else 0, old[x], old[x - step] if x >= step else 0
            if kind == 1: add = left
            elif kind == 2: add = up
            elif kind == 3: add = (left + up) // 2
            elif kind == 4: p = left + up - corner; add = min((abs(p - left), 0, left), (abs(p - up), 1, up), (abs(p - corner), 2, corner))[2]
            else: add = 0
            line[x] = (line[x] + add) & 255
        rows.append([palette[v] for v in line] if colour == 3 else [tuple(line[x:x + 3]) for x in range(0, size, 3)]); old = line
    return w, h, rows


def main():
    w, h, rows = picture(HERE / "ofgem_page_11_chart.png"); foot, top = int(h * 0.80), int(h * 0.14)      # the legend stands below, a long arrow above
    stage = lambda p: next((k for k, c in COLOURS.items() if sum(abs(a - b) for a, b in zip(p, c)) < 40), "")
    grid = [[stage(p) for p in row] for row in rows[:foot]]; bars, x = [], 0
    while x < w:
        x0 = x
        while x < w and sum(1 for y in range(top, foot) if grid[y][x]) > 3: x += 1
        if 15 < x - x0 < 30: bars.append((x0 + x) // 2)
        x = max(x, x0 + 1)
    out = []
    for year, m in zip(range(2026, 2040), bars):
        y = foot - 1; n = dict.fromkeys(COLOURS, 0); gap = 0
        while not grid[y][m]: y -= 1
        while y >= 0 and gap < 3:                                                                       # up from the foot of the bar to its end
            if grid[y][m]: n[grid[y][m]] += 1; gap = 0
            else: gap += 1
            y -= 1
        out.append({"connection_year": year, **{k: round(v / 5) for k, v in n.items()}})
    total = {k: sum(r[k] for r in out) for k in COLOURS}; in_2037 = sum(v for k, v in out[11].items() if k != "connection_year")
    print("bars", len(bars), "| projects", sum(total.values()), "| in 2037", in_2037, "|", total)
    if len(bars) != 14 or sum(total.values()) != 171 or in_2037 != 58 or total["construction_started"] != 7: sys.exit("The reading does not meet Ofgem's printed totals.")
    with open(HERE / "stages_national_network.csv", "w", newline="", encoding="utf-8") as f:
        c = csv.DictWriter(f, ["connection_year", *COLOURS], lineterminator="\n"); c.writeheader(); c.writerows(out)
    print("The reading meets every total that Ofgem prints.")


if __name__ == "__main__": main()
