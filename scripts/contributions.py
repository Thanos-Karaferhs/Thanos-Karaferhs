"""Draw this year's GitHub contributions as a pixel-art calendar.

usage: contributions.py days.json out.svg
days.json is the GraphQL answer requested in .github/workflows/snake.yml
"""
import datetime as dt
import json
import sys

# classic 5x7 bitmap font: one byte per column, lowest bit on top
FONT = dict(zip(map(chr, range(32, 127)), """
0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0008070300 001C224100 0041221C00
2A1C7F1C2A 08083E0808 0080703000 0808080808 0000606000 2010080402 3E5149453E 00427F4000 7249494946 2141494D33
1814127F10 2745454539 3C4A494931 4121110907 3649494936 464949291E 0000140000 0040340000 0008142241 1414141414
0041221408 0201590906 3E415D594E 7C1211127C 7F49494936 3E41414122 7F4141413E 7F49494941 7F09090901 3E41415173
7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F 7F0408107F 3E4141413E 7F09090906 3E4151215E
7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F 6314081463 0304780403 6159494D43 007F414141
0204081020 004141417F 0402010204 4040404040 0003070800 2054547840 7F28444438 3844444428 384444287F 3854545418
00087E0902 18A4A49C78 7F08040478 00447D4000 2040403D00 7F10284400 00417F4000 7C04780478 7C08040478 3844444438
FC18242418 18242418FC 7C08040408 4854545424 04043F4424 3C4040207C 1C2040201C 3C4030403C 4428102844 4C9090907C
4464544C44 0008364100 0000770000 0041360800 0201020402""".split()))
FONT["∑"], FONT["∫"], FONT["∂"] = "6355494141", "20407E0102", "324949493E"


def cells(points):
    """Merge (x, y) pixels into one SVG path, a run at a time."""
    rows = {}
    for x, y in set(points):
        rows.setdefault(y, []).append(x)
    path = ""
    for y, xs in sorted(rows.items()):
        xs.sort()
        start = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is None or x != prev + 1:
                path += f"M{start} {y}h{prev - start + 1}v1H{start}z"
                start = x
            prev = x
    return path


def text(s, x, y, color, extra=""):
    pts = [(x + i * 6 + c, y + r) for i, ch in enumerate(s) for c in range(5) for r in range(8)
           if int(FONT[ch][c * 2:c * 2 + 2], 16) >> r & 1]
    return f'<path fill="{color}" d="{cells(pts)}"{extra}/>' if pts else ""


def box(x, y, w, h, fill, edge):
    """Panel with a one pixel border and clipped corners."""
    return (f'<path fill="{edge}" d="M{x+1} {y}h{w-2}v1h1v{h-2}h-1v1h-{w-2}v-1h-1v-{h-2}h1z"/>'
            f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h-2}" fill="{fill}"/>')


NIGHT, EDGE, EMPTY, FUTURE = "#1a1c2c", "#566c86", "#333c57", "#232840"
WHITE, GREY, GOLD = "#f4f4f4", "#94b0c2", "#ffcd75"
LEVELS = [(10, "#ffcd75"), (6, "#a7f070"), (3, "#38b764"), (1, "#257179")]


def draw(counts, year, today):
    first = dt.date(year, 1, 1)
    days = (dt.date(year + 1, 1, 1) - first).days
    shift = (first.weekday() + 1) % 7  # weeks start on Sunday, like GitHub
    total = sum(n for d, n in counts.items() if d.year == year and d <= today)
    out, groups = [box(0, 0, 300, 76, NIGHT, EDGE)], {}
    out.append(text(str(year), 10, 8, GOLD))
    out.append(text(f"{total} contribution{'' if total == 1 else 's'}", 40, 8, WHITE))
    day_no = f"day {(today - first).days + 1}/{days}"
    out.append(text(day_no, 291 - len(day_no) * 6, 8, GREY))
    for i in range(days):
        d = first + dt.timedelta(i)
        x, y = 14 + (i + shift) // 7 * 5 + 3, 33 + (i + shift) % 7 * 5
        if d.day == 1:
            out.append(text(d.strftime("%b"), x, 22, GREY))
        n = counts.get(d, 0)
        color = FUTURE if d > today else next((c for least, c in LEVELS if n >= least), EMPTY)
        groups.setdefault(color, []).append(f"M{x} {y}h4v4h-4z")
        if d == today:
            out.append(f'<path class="now" fill="{WHITE}" d="M{x-1} {y-1}h6v6h-6zM{x} {y}v4h4v-4z" fill-rule="evenodd"/>')
    out += [f'<path fill="{c}" d="{"".join(p)}"/>' for c, p in groups.items()]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 76" shape-rendering="crispEdges" role="img" '
            f'aria-label="{total} contributions in {year}"><style>.now{{animation:b 1.2s steps(1) infinite}}'
            "@keyframes b{50%{opacity:0}}@media (prefers-reduced-motion:reduce){.now{animation:none}}</style>"
            + "".join(out) + "</svg>")


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = {dt.date.fromisoformat(d["date"]): d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    today = dt.datetime.now(dt.timezone.utc).date()
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
        f.write(draw(counts, today.year, today))
