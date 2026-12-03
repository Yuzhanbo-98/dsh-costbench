"""Draw the README results chart from plugin/data/leaderboard.json.

One dot per plugin and task group: the mean cost change against default dsh, with its
95% interval as a line. Colour says how sure: blue = cheaper (interval below 0),
red = more expensive (interval above 0), grey = within run-to-run noise (interval crosses 0).

Writes four SVGs (English/Chinese x light/dark) to docs/chart/, for a <picture> element.
Usage: python3 scripts/plot_results.py [--data plugin/data/leaderboard.json] [--out docs/chart]
"""
import argparse, json, os
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

THEMES = {
    # Colours checked with the dataviz palette validator (CVD separation, contrast) on these surfaces.
    "light": {"surface": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e7e7e7", "zero": "#8a8a8a",
              "cheaper": "#257de0", "noise": "#888888", "costlier": "#ec4647"},
    "dark": {"surface": "#0d1117", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#30363d", "zero": "#7d8590",
             "cheaper": "#338ced", "noise": "#8a8a8a", "costlier": "#eb6263"},
}

TEXT = {
    "en": {
        "title": "Cost per task vs default dsh",
        "subtitle": "{runs} runs · {model} · dsh {dsh} · {date}",
        "groups": ["All {tasks} tasks", "{single} single-turn tasks", "{sessions} five-turn sessions"],
        "legend": [("cheaper", "Cheaper than default"), ("noise", "Within run-to-run noise"), ("costlier", "More expensive")],
        "how": "dot = mean change · line = 95% interval",
        "zero": "default dsh",
        "correct": "{passed}/{runs} correct",
        "foot": "Left of 0 = cheaper than default dsh. Intervals resample the 4 repeats of every task (bootstrap).",
    },
    "zh": {
        "title": "每个任务的花费，对比默认 dsh",
        "subtitle": "{runs} 次运行 · {model} · dsh {dsh} · {date}",
        "groups": ["全部 {tasks} 个任务", "{single} 个单轮任务", "{sessions} 个五轮对话"],
        "legend": [("cheaper", "比默认便宜"), ("noise", "在正常波动范围内"), ("costlier", "比默认贵")],
        "how": "点 = 平均变化 · 线 = 95% 区间",
        "zero": "默认 dsh",
        "correct": "答对 {passed}/{runs}",
        "foot": "0 的左边 = 比默认 dsh 便宜。区间由每个任务的 4 次重复运行自助抽样得出。",
    },
}

FONT = "system-ui,-apple-system,'Segoe UI','PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif"
W = 880
LABEL_W = 262      # left column for plugin names
RIGHT = 14
GAP = 18           # between the three panels
ROW_H = 48


def n(v):
    """Coordinate with one decimal, no trailing .0."""
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def pct(x):
    v = round(x * 100)
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v)}%"


def verdict(ci):
    lo, hi = ci
    return "cheaper" if hi < 0 else "costlier" if lo > 0 else "noise"


def text_w(s, size):
    """Rough rendered width, enough to space the legend: CJK ~1em, Latin ~0.56em."""
    return sum(size if ord(ch) > 0x2e80 else size * 0.56 for ch in s)


def draw(board, lang, theme):
    t, c = TEXT[lang], THEMES[theme]
    rows = [e for e in board["entries"] if e.get("install")]
    keys = ["all", "single", "sessions"]
    groups = [g.format(tasks=board["tasks"], single=board["single_turn_tasks"], sessions=board["session_tasks"])
              for g in t["groups"]]
    lo = min(e[k]["ci95"][0] for e in rows for k in keys)
    hi = max(e[k]["ci95"][1] for e in rows for k in keys)
    step = 0.2
    dmin = min(-0.4, step * int(lo / step - 0.999))
    dmax = max(0.4, step * int(hi / step + 0.999))
    ticks = [round(dmin + i * step, 2) for i in range(int(round((dmax - dmin) / step)) + 1)]
    panel_w = (W - LABEL_W - RIGHT - 2 * GAP) / 3
    top = 118                                  # first row's top edge
    bottom = top + len(rows) * ROW_H
    H = bottom + 76
    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">')
    a(f'<title id="t">{escape(t["title"])}</title>')
    desc = "; ".join(e["install"]["package"] + ": " + ", ".join(
        f'{groups[i]} {pct(e[k]["change"])} ({pct(e[k]["ci95"][0])}~{pct(e[k]["ci95"][1])})' for i, k in enumerate(keys))
        for e in rows)
    a(f'<desc id="d">{escape(desc)}</desc>')
    a(f'<style>text{{font-family:{FONT}}}.i{{fill:{c["ink"]}}}.s{{fill:{c["ink2"]}}}.b{{font-weight:600}}'
      f'.c{{text-anchor:middle}}.k{{font-size:11.5px;font-variant-numeric:tabular-nums}}'
      f'.g{{stroke:{c["grid"]};stroke-width:1;fill:none}}.z{{stroke:{c["zero"]};stroke-width:1.5}}'
      f'.w{{stroke-width:2;stroke-linecap:round;fill:none}}</style>')
    a(f'<rect width="{W}" height="{H}" fill="{c["surface"]}"/>')

    # Title, subtitle, legend
    a(f'<text x="0" y="24" font-size="18" class="i b">{escape(t["title"])}</text>')
    sub = t["subtitle"].format(runs=board["runs"], model=board["model"], dsh=board["dsh"], date=board["date"])
    a(f'<text x="0" y="46" font-size="13" class="s">{escape(sub)}</text>')
    x = 0
    for key, label in t["legend"]:
        a(f'<circle cx="{n(x + 6)}" cy="71" r="5" fill="{c[key]}"/>'
          f'<text x="{n(x + 17)}" y="75.5" font-size="13" class="i">{escape(label)}</text>')
        x += 17 + text_w(label, 13) + 22
    a(f'<text x="{n(x)}" y="75.5" font-size="12.5" class="s">{escape(t["how"])}</text>')

    # Row names and separators
    for r, e in enumerate(rows):
        cy = top + r * ROW_H + ROW_H / 2
        meta = f'{e["install"]["version"]} · ' + t["correct"].format(passed=e["passed"], runs=e["runs"])
        a(f'<text x="0" y="{n(cy - 2)}" font-size="13.5" class="i b">{escape(e["install"]["package"])}</text>'
          f'<text x="0" y="{n(cy + 15)}" font-size="12" class="s">{escape(meta)}</text>')
    if len(rows) > 1:
        a('<path class="g" d="' + "".join(f'M0 {top + r * ROW_H}H{W - RIGHT}' for r in range(1, len(rows))) + '"/>')

    # Three panels
    for p, k in enumerate(keys):
        px = LABEL_W + p * (panel_w + GAP)
        sx = lambda v: px + (v - dmin) / (dmax - dmin) * panel_w
        a(f'<text x="{n(px + panel_w / 2)}" y="{top - 12}" font-size="13" class="i b c">{escape(groups[p])}</text>')
        a('<path class="g" d="' + "".join(f'M{n(sx(v))} {top}V{bottom}' for v in ticks if abs(v) > 1e-9) + '"/>')
        a(f'<path class="z" d="M{n(sx(0))} {top - 2}V{bottom}"/>')
        for v in ticks[1:-1]:   # panel edges stay unlabelled: neighbouring panels' labels would collide
            a(f'<text x="{n(sx(v))}" y="{bottom + 18}" class="s c k">{"0" if abs(v) < 1e-9 else pct(v)}</text>')
        a(f'<text x="{n(sx(0))}" y="{bottom + 34}" font-size="11.5" class="s c">{escape(t["zero"])}</text>')
        for r, e in enumerate(rows):
            cy = top + r * ROW_H + ROW_H / 2
            g = e[k]
            col = c[verdict(g["ci95"])]
            x0, x1, xm = n(sx(g["ci95"][0])), n(sx(g["ci95"][1])), n(sx(g["change"]))
            a(f'<path class="w" stroke="{col}" d="M{x0} {n(cy)}H{x1}M{x0} {n(cy - 4)}V{n(cy + 4)}M{x1} {n(cy - 4)}V{n(cy + 4)}"/>'
              f'<circle cx="{xm}" cy="{n(cy)}" r="5.5" fill="{col}" stroke="{c["surface"]}" stroke-width="2"/>')
            if verdict(g["ci95"]) != "noise":   # label only the clear results; the README table has the rest
                a(f'<text x="{xm}" y="{n(cy - 10)}" font-size="12" class="i b c">{pct(g["change"])}</text>')

    a(f'<text x="0" y="{H - 10}" font-size="12" class="s">{escape(t["foot"])}</text>')
    a('</svg>')
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "plugin", "data", "leaderboard.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "chart"))
    a = ap.parse_args()
    board = json.load(open(a.data, encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    for lang in TEXT:
        for theme in THEMES:
            path = os.path.join(a.out, f"results-{lang}-{theme}.svg")
            with open(path, "w", encoding="utf-8") as f:
                f.write(draw(board, lang, theme))
            print(path)


if __name__ == "__main__":
    main()
