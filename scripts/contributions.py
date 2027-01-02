"""Draw this year's GitHub contributions as a neural network.

Months feed weekdays and weekdays feed the year, so every connection is a real
number: August -> Sunday is what was contributed on Sundays in August.

usage: contributions.py days.json out.svg
days.json is the GraphQL answer requested in .github/workflows/contributions.yml
"""
import datetime as dt
import json
import math
import sys

WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
INK, MUTED, FAINT = "#eaf4f1", "#8fa9a8", "#54716f"
PAPER, PANEL, LINE = "#0d1b1e", "#13292d", "#2b464b"
TEAL, PINK = "#39c5bb", "#ff5c7a"
W, H, TOP, STEP = 1200, 600, 122, 38
MONTH_X, DAY_X, DAY_W, ORB = 128, 560, 124, (985, 331, 104)

STYLE = f"""
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace;fill:{INK}}}
.link{{fill:none;stroke-linecap:round}}
.flow{{fill:none;stroke:#fff;stroke-linecap:round;stroke-dasharray:1 59;animation:flow 2.4s linear infinite}}
.spin{{transform-origin:{ORB[0]}px {ORB[1]}px;animation:spin 60s linear infinite}}
@keyframes flow{{to{{stroke-dashoffset:-60}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def squared_paper(w, h):
    """Background like a maths notebook."""
    lines = "".join(f"M{x} 0V{h}" for x in range(20, w, 20)) + "".join(f"M0 {y}H{w}" for y in range(20, h, 20))
    return f'<rect width="{w}" height="{h}" fill="{PAPER}"/><path d="{lines}" stroke="#15282c"/>'


def curve(x0, y0, x1, y1):
    bend = (x1 - x0) * .5
    return f"M{x0} {y0:.1f}C{x0 + bend:.0f} {y0:.1f} {x1 - bend:.0f} {y1:.1f} {x1} {y1:.1f}"


def label(x, y, s, size, color=INK, anchor="start", weight=400, spacing=0):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}" '
            f'text-anchor="{anchor}" style="fill:{color}">{s}</text>')


def draw(counts, year, today):
    weight = [[0] * 7 for _ in range(12)]
    for d, n in counts.items():
        if d.year == year and d <= today:
            weight[d.month - 1][(d.weekday() + 1) % 7] += n
    months, days = [sum(r) for r in weight], [sum(c) for c in zip(*weight)]
    total, ox, oy, radius = sum(days), *ORB
    length = (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days
    day_no = (today - dt.date(year, 1, 1)).days + 1
    month_y = [TOP + i * STEP for i in range(12)]
    day_y = [oy + (i - 3) * 66 for i in range(7)]

    # each connection lands on its own port, so lines stay apart instead of piling up
    links = []
    for m in range(12):
        for d in range(7):
            path = curve(MONTH_X + 12, month_y[m] + (d - 3) * 1.6, DAY_X, day_y[d] + (m - 5.5) * 2.6)
            links.append((weight[m][d], max(map(max, weight)), path))
    for d in range(7):
        angle = math.radians(180 + (d - 3) * 15)
        end = ox + (radius + 4) * math.cos(angle), oy - (radius + 4) * math.sin(angle)
        links.append((days[d], max(days), curve(DAY_X + DAY_W, day_y[d], round(end[0]), end[1])))

    idle, lines, flow = "", "", ""
    for n, most, path in sorted(links, key=lambda k: k[0] / max(k[1], 1)):
        if not n:
            idle += path
            continue
        share = n / most
        paint = PINK if share == 1 else TEAL
        width = 1.2 + 4.3 * share
        lines += f'<path class="link" d="{path}" stroke="{paint}" stroke-width="{width:.1f}" opacity="{.35 + .65 * share:.2f}"/>'
        if share >= .3:
            flow += f'<path class="flow" d="{path}" stroke-width="{width * .8 + .8:.1f}" style="animation-delay:-{len(flow) % 23 / 10}s"/>'

    # the README wire enters above January and leaves from the total
    wires = (f"M{MONTH_X} 0V{month_y[-1]}", f"M{ox + radius} {oy}C{ox + radius + 46} {oy} 1130 {oy + 70} 1130 {H}")
    nodes = "".join(f'<path class="link" d="{w}" stroke="{TEAL}" stroke-width="3.5"/><path class="flow" d="{w}" stroke-width="4"/>' for w in wires)
    for m, y in enumerate(month_y):
        begun, share = dt.date(year, m + 1, 1) <= today, months[m] / max(1, max(months))
        nodes += label(MONTH_X - 24, y + 7, dt.date(year, m + 1, 1).strftime("%b"), 21, INK if months[m] else MUTED if begun else FAINT, "end")
        nodes += f'<circle cx="{MONTH_X}" cy="{y}" r="11" fill="{PAPER}" stroke="{TEAL if months[m] else FAINT}" stroke-width="1.5"/>'
        if months[m]:
            nodes += f'<circle cx="{MONTH_X}" cy="{y}" r="{3.5 + 4 * share:.1f}" fill="{PINK if share == 1 else TEAL}"/>'
    for d, y in enumerate(day_y):
        on, best = days[d] > 0, days[d] == max(days) > 0
        nodes += (f'<rect x="{DAY_X}" y="{y - 22}" width="{DAY_W}" height="44" rx="22" fill="{PANEL}" '
                  f'stroke="{PINK if best else TEAL if on else FAINT}" stroke-width="1.5" stroke-opacity="{1 if on else .7}"/>')
        nodes += label(DAY_X + 20, y + 7, WEEKDAYS[d], 20, INK if on else MUTED)
        nodes += label(DAY_X + DAY_W - 20, y + 7, days[d], 20, PINK if best else TEAL if on else FAINT, "end", 600)

    around = 2 * math.pi * (radius + 1)
    orb = (f'<circle class="spin" cx="{ox}" cy="{oy}" r="{radius + 16}" fill="none" stroke="{TEAL}" stroke-opacity=".45" stroke-width="1.5" stroke-dasharray="2 9"/>'
           f'<circle cx="{ox}" cy="{oy}" r="{radius}" fill="{PANEL}"/>'
           f'<circle cx="{ox}" cy="{oy}" r="{radius + 1}" fill="none" stroke="{FAINT}" stroke-opacity=".6" stroke-width="4"/>'
           f'<circle cx="{ox}" cy="{oy}" r="{radius + 1}" fill="none" stroke="{PINK}" stroke-width="4" stroke-linecap="round" '
           f'stroke-dasharray="{around * day_no / length:.1f} {around:.1f}" transform="rotate(-90 {ox} {oy})"/>'
           + label(ox, oy + 16, total, 76, INK, "middle", 300) + label(ox, oy + 48, "contribution" + "s" * (total != 1), 19, MUTED, "middle")
           + label(ox, oy + radius + 64, f"day {day_no} of {length}", 19, MUTED, "middle"))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{total} contribution{'s' * (total != 1)} in {year}, drawn as a neural network from months to weekdays to the year">
<defs><clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>
<style>{STYLE}</style>
<g clip-path="url(#card)">{squared_paper(W, H)}
{label(164, 62, year, 38, INK, weight=300, spacing=2)}
<path class="link" d="{idle}" stroke="{LINE}" stroke-width="1" opacity=".6"/>
{lines}{flow}{nodes}{orb}</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="none" stroke="{LINE}" stroke-width="2"/>
</svg>"""


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = {dt.date.fromisoformat(d["date"]): d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    today = dt.datetime.now(dt.timezone.utc).date()
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
        f.write(draw(counts, today.year, today))
