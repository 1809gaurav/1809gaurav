#!/usr/bin/env python3
"""Render the profile README cards into cards/.  STATIC=1 renders final frames into cards-static/."""
import base64, datetime as dt, io, json, os
from bisect import bisect_left
from html import escape
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

# ---- edit these -------------------------------------------------------------
NAME = "Gaurav Kaushik"
LINE = "Final-year B.Tech CS student building AI, ML and full-stack products."
TILES = [("linkedin", "LinkedIn", "Connect with me"),
         ("email", "Email", "kaushikgaurav1809@gmail.com"),
         ("code", "Repositories", "See everything I build")]
REPOS = [  # (file name, title, description, stack)
    ("mindmitra", "MindMitra", "Mental health platform with mood tracking, emotion analysis, journaling and SOS alerts.", "Python, TypeScript"),
    ("orthosense", "OrthoSense AI", "AI-assisted early detection of osteoarthritis using wearables, gait and multimodal data.", "Python, TypeScript"),
    ("trace", "Trace", "Recovers files from damaged DVR and disk images, with confidence scores and a hash-chained custody log.", "Python, TypeScript"),
    ("node-tree", "Recursive Node Tree", "Create, expand and delete nodes nested to any depth.", "React, TypeScript, Express, PostgreSQL"),
    ("roboway", "ROBOWAY", "A coordination arena for simulated warehouse robots, built for NexHack 2.0.", "Python"),
]
BG, EDGE, DIM, DEEP, BRAND, LIGHT, INK, MUTED = (
    "#0D0221", "#2D1B4E", "#4A2C87", "#6A11CB", "#8E2DE2", "#C08BFF", "#F6F1FF", "#B9A8DC")
# -----------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
STATIC = os.environ.get("STATIC") == "1"
OUT = ROOT / ("cards-static" if STATIC else "cards")
FONTS = {"c": ROOT / "fonts/FiraCode-SemiBold.ttf", "s": ROOT / "fonts/FiraSans-Regular.ttf"}
METRICS = {k: TTFont(p) for k, p in FONTS.items()}
W = 850


def width(s, fam, size):
    f = METRICS[fam]
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    return sum(hmtx[cmap.get(ord(ch), ".notdef")][0] for ch in s) * size / f["head"].unitsPerEm


def wrap(s, fam, size, max_w):
    lines = [""]
    for word in s.split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and width(trial, fam, size) > max_w:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


class Card:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.body, self.chars = [], {"c": set(), "s": set()}

    def add(self, markup):
        self.body.append(markup)

    def text(self, x, y, s, size, fam="s", fill=INK, delay=None, anchor="start"):
        self.chars[fam].update(s)
        self.add(f'<text x="{x}" y="{y}" class="{fam}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}"{anim("up", delay)}>{escape(s)}</text>')

    def font_css(self):
        css = ""
        for fam, chars in self.chars.items():
            if not chars:
                continue
            opts = subset.Options(flavor="woff", layout_features=["kern"])
            font = subset.load_font(str(FONTS[fam]), opts)
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)))
            sub.subset(font)
            font["head"].modified = font["head"].created  # stable bytes, so no daily churn
            font.recalcTimestamp = False
            buf = io.BytesIO()
            subset.save_font(font, buf, opts)
            data = base64.b64encode(buf.getvalue()).decode()
            css += (f"@font-face{{font-family:'{fam}';src:url(data:font/woff;base64,{data}) format('woff')}}"
                    f".{fam}{{font-family:'{fam}',{'monospace' if fam == 'c' else 'sans-serif'}}}")
        return css

    def save(self, name):
        css = self.font_css() + ".s-only{display:none}"
        if not STATIC:
            # Elements are drawn in their final state; keyframes only describe where they start.
            css += ("@keyframes up{from{opacity:0;transform:translateY(8px)}}"
                    "@keyframes fade{from{opacity:0}}"
                    "@keyframes grow{from{transform:scaleY(0)}}"
                    ".grow{transform-box:fill-box;transform-origin:bottom}"
                    "@media (prefers-reduced-motion:reduce){*{animation:none!important}"
                    ".m-only{display:none}.s-only{display:inline}}")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.label)}">'
               f"<title>{escape(self.label)}</title><style>{css}</style>"
               f'<rect x=".5" y=".5" width="{self.w-1}" height="{self.h-1}" rx="14" fill="{BG}" stroke="{EDGE}"/>'
               f'{"".join(self.body)}</svg>')
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")


def anim(kind, delay, dur=0.6):
    if STATIC or delay is None:
        return ""
    return f' style="animation:{kind} {dur}s ease-out {delay:.2f}s both"'


def portrait_uri():
    for p in sorted((ROOT / "assets").glob("portrait.*")):
        from PIL import Image, ImageOps
        im = ImageOps.fit(ImageOps.exif_transpose(Image.open(p)).convert("RGB"), (320, 320))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def hero():
    c = Card(W, 270, f"{NAME}. {LINE}")
    pic = portrait_uri()
    text_w = 540 if pic else 770
    size = min(54, int(54 * text_w / width(NAME, "c", 54)))
    c.text(40, 90, NAME, size, "c", delay=0.1)
    for i, line in enumerate(wrap(LINE, "s", 21, text_w)):
        c.text(40, 132 + i * 29, line, 21, fill=MUTED, delay=0.35 + i * 0.1)
    if pic:
        c.add(f'<g{anim("fade", 0.5)}><clipPath id="p"><circle cx="716" cy="103" r="72"/></clipPath>'
              f'<image href="{pic}" x="644" y="31" width="144" height="144" clip-path="url(#p)"/>'
              f'<circle cx="716" cy="103" r="75" fill="none" stroke="{BRAND}" stroke-width="3"/></g>')
    # The waving banner from the old README, redrawn.
    for i, (color, a, b) in enumerate([(DEEP, 196, 244), (BRAND, 232, 204)]):
        def d(p, q):
            return f"M1 {p+8}C220 {p-30} 380 {q+30} 560 {q}S780 {p-20} 849 {p}V255Q849 269 835 269H15Q1 269 1 255Z"
        look = f'fill="{color}" opacity="{0.75 - i * 0.2}"'
        if STATIC:
            c.add(f'<path d="{d(a, b)}" {look}/>')
        else:
            c.add(f'<path class="s-only" d="{d(a, b)}" {look}/>'
                  f'<path class="m-only" d="{d(a, b)}" {look}><animate attributeName="d" dur="{9 + i * 3}s" '
                  f'repeatCount="indefinite" values="{d(a, b)};{d(b, a)};{d(a, b)}"/></path>')
    c.save("hero")


def tiles():
    for i, (name, title, sub) in enumerate(TILES):
        c = Card(276, 96, f"{title}: {sub}")
        c.add(f'<rect x="20" y="24" width="5" height="48" rx="2.5" fill="{BRAND}" class="grow"{anim("grow", 0.8 + i * 0.15)}/>')
        c.text(40, 46, title, 20, "c", delay=0.8 + i * 0.15)
        c.text(40, 70, sub, min(14, 14 * 220 / width(sub, "s", 14)), fill=MUTED, delay=0.9 + i * 0.15)
        c.save(f"tile-{name}")


def stats(days):
    counts = {dt.date.fromisoformat(d["date"]): d["count"] for d in days}
    today = max(counts)
    y, m = today.year, today.month
    months = [((y * 12 + m - 1 - k) // 12, (y * 12 + m - 1 - k) % 12 + 1) for k in range(11, -1, -1)]
    start = dt.date(*months[0], 1)
    window = {d: n for d, n in counts.items() if d >= start}
    per_month = [sum(n for d, n in window.items() if (d.year, d.month) == ym) for ym in months]
    # A day with nothing yet does not break the streak until it is over.
    d = today if counts[today] else today - dt.timedelta(1)
    streak = 0
    while counts.get(d, 0):
        streak, d = streak + 1, d - dt.timedelta(1)
    busiest = max(window, key=lambda k: (window[k], k))
    return counts, today, months, per_month, streak, sum(1 for n in window.values() if n), busiest, window[busiest]


def activity(days):
    _, today, months, per_month, streak, active, busiest, best = stats(days)
    total = sum(per_month)
    c = Card(W, 310, f"{total} contributions in 12 months, {streak}-day streak, {active} active days, "
                     f"busiest day {busiest:%d %b %Y} with {best}")
    c.text(30, 42, "Contributions per month", 20, "c", delay=1.4)
    c.text(820, 42, f"{total:,} in the last 12 months", 14, fill=MUTED, delay=1.4, anchor="end")
    top = max(per_month) or 1
    for i, ((y, m), n) in enumerate(zip(months, per_month)):
        x, h, t = 34 + i * 66, max(3, round(130 * n / top)), 1.5 + i * 0.06
        c.add(f'<rect x="{x}" y="{200 - h}" width="50" height="{h}" rx="4" class="grow" '
              f'fill="{BRAND if n else EDGE}"{anim("grow", t)}/>')
        c.text(x + 25, 192 - h, str(n), 12, fill=INK, delay=t + 0.3, anchor="middle")
        c.text(x + 25, 219, dt.date(y, m, 1).strftime("%b"), 12, fill=MUTED, delay=t, anchor="middle")
    facts = [(f"{streak} day{'s' * (streak != 1)}", "current streak"), (f"{active}", "active days"),
             (f"{busiest:%d %b}" if best else "none yet", f"busiest day, {best} contributions")]
    for i, (value, label) in enumerate(facts):
        x = 34 + i * 270
        c.text(x, 264, value, 27, "c", LIGHT, 2.1 + i * 0.12)
        c.text(x, 287, label, 14, fill=MUTED, delay=2.2 + i * 0.12)
    c.save("activity")


def repos():
    for i, (name, title, desc, stack) in enumerate(REPOS):
        t = 2.5 + i * 0.18
        c = Card(W, 128, f"{title}: {desc} Built with {stack}.")
        c.add(f'<rect x="1" y="20" width="5" height="88" fill="{DEEP}" class="grow"{anim("grow", t)}/>')
        c.text(30, 40, title, 21, "c", delay=t)
        for j, line in enumerate(wrap(desc, "s", 15, 790)[:2]):
            c.text(30, 66 + j * 21, line, 15, fill=MUTED, delay=t + 0.1)
        c.text(30, 112, stack, 13, fill=LIGHT, delay=t + 0.2)
        c.save(f"repo-{name}")


def graph(days):
    counts, today, *_ = stats(days)
    first = min(counts)
    origin = first - dt.timedelta((first.weekday() + 1) % 7)  # Sunday
    ranked = sorted(n for n in counts.values() if n)  # quartiles, so one huge day cannot flatten the rest
    c = Card(W, 170, "Contribution graph for the past year")
    c.text(27, 33, "Past year, day by day", 16, "c", delay=3.5)
    for day, n in sorted(counts.items()):
        week, row = divmod((day - origin).days, 7)
        level = 0 if not n else 1 + min(3, 4 * bisect_left(ranked, n) // len(ranked))
        c.add(f'<rect x="{27 + week * 15}" y="{50 + row * 15}" width="12" height="12" rx="3" '
              f'fill="{[EDGE, DIM, DEEP, BRAND, LIGHT][level]}"{anim("fade", 3.6 + week * 0.025, 0.4)}>'
              f"<title>{day}: {n}</title></rect>")
    c.save("graph")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = json.loads((ROOT / "data/contributions.json").read_text())["days"]
    hero(); tiles(); activity(data); repos(); graph(data)
    print(f"Rendered {len(list(OUT.glob('*.svg')))} cards into {OUT.name}/")
