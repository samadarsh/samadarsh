"""Render the profile README images as SVGs, in a light and a dark version each:

- forward.svg: the header. A small neural network whose inputs are the four areas of work
  (agents, retrieval, speech, vision) and whose one output is "production". Signals pulse
  through it layer by layer, on a 5-second beat.
- hz-*.svg: the Portfolio, LinkedIn and Email links on a teal hairline with node dots, like
  one more layer of the network.
- city.svg: "Still building." The last 52 weeks of commits as an isometric city, one tower
  per day, height set by that day's commits. Towers rise once, then a few light up on each
  beat, as if the pulse from the header just arrived.

All three share one teal, mixed into GitHub's own page colour for each theme, so the profile
reads as one page. Stats come from the GitHub REST API. Only the standard library is used.
"""

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_USER", "samadarsh")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

NAME = "Adarsh"
SUBTITLE = "AI Engineer, from research to production"
INPUTS = ["agents", "retrieval", "speech", "vision"]
CITY_LINE = "Still building."
CITY_SUB = "what reached production, one day at a time"
IST = timezone(timedelta(hours=5, minutes=30))

# One accent for both themes. Each theme mixes it into GitHub's page colour, so the busiest
# tower, the pulses and the output node are the same teal in light and dark.
ACCENT = (26, 168, 134)
HOT = "#5fe8c2"
THEMES = {
    "light": {"bg": "#ffffff", "ink": "#1f2328", "soft": "#656d76", "edge": "#b4bcc6", "empty": "#eef1f3",
              "steps": (.3, .5, .72, 1)},
    "dark": {"bg": "#0d1117", "ink": "#e6edf3", "soft": "#7d8590", "edge": "#3d444d", "empty": "#1b222c",
             "steps": (.42, .6, .8, 1)},
}
BEAT = 5  # seconds; the header's pulse and the city's flashes share it
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SERIF = "'Instrument Serif', Georgia, 'Times New Roman', serif"
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}")
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        # 409: empty repository. 404: a repo renamed or made private; skip it rather than
        # failing the whole render.
        if err.code in (404, 409):
            return []
        raise


def svg(width, height, label, body, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">'
        f"<style>.mono{{font-family:{MONO}}}{css}</style>{body}</svg>"
    )


def font_face(family, file, style):
    """Embed a font as a data URI: images on GitHub can't load external fonts."""
    data = base64.b64encode((FONT_DIR / file).read_bytes()).decode()
    return f"@font-face{{font-family:'{family}';font-style:{style};src:url(data:font/woff;base64,{data}) format('woff')}}"


SERIF_FONTS = (font_face("Instrument Serif", "InstrumentSerif-Regular.woff", "normal")
               + font_face("Instrument Serif", "InstrumentSerif-Italic.woff", "italic"))
SERIF_ITALIC = font_face("Instrument Serif", "InstrumentSerif-Italic.woff", "italic")


def rng(seed):
    """Small deterministic generator, so the same data always draws the same picture."""
    state = seed & 0xFFFFFFFF

    def next_value():
        nonlocal state
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        return state / 4294967296

    return next_value


def mix(a, b, t):
    return [round(x + (y - x) * t) for x, y in zip(a, b)]


def hexc(c):
    return "#%02x%02x%02x" % tuple(c)


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def palette(theme):
    c = dict(THEMES[theme])
    c["acc"] = hexc(ACCENT)
    c["ramp"] = [hexc(mix(rgb(c["bg"]), ACCENT, t)) for t in c["steps"]]
    return c


def level(v):
    return 0 if v <= 0 else 1 if v <= 2 else 2 if v <= 5 else 3 if v <= 9 else 4


def f1(n):
    return f"{n:.1f}"


# ---------------------------------------------------------------- header: the forward pass

def forward(c):
    w, h = 860, 300
    xs = [470, 590, 710, 800]
    layers = []
    for k, n in enumerate([4, 6, 6, 1]):
        gap = 36 if n > 4 else 46 if n > 1 else 0
        layers.append([(xs[k], 150 + (i - (n - 1) / 2) * gap) for i in range(n)])
    r = rng(77)
    starts = [6 + 22 * k for k in range(3)]  # % of the beat when each layer's pulses leave

    edges, pulses, nodes = [], [], []
    for k in range(3):
        for x1, y1 in layers[k]:
            for x2, y2 in layers[k + 1]:
                wt = r()
                d = f"M{x1} {f1(y1)}L{x2} {f1(y2)}"
                edges.append(f'<path d="{d}" stroke="{c["edge"]}" stroke-width="{.5 + wt * 1.3:.2f}" opacity="{.45 + wt * .5:.2f}"/>')
                if wt > .45:
                    pulses.append(f'<path class="p{k}" d="{d}" pathLength="100" stroke="{c["acc"]}" stroke-width="2" '
                                  f'stroke-linecap="round" stroke-dasharray="12 120" stroke-dashoffset="12"/>')
    for k, layer in enumerate(layers):
        out = k == 3
        for i, (x, y) in enumerate(layer):
            nodes.append(f'<circle class="n{k}" cx="{x}" cy="{f1(y)}" r="{12 if out else 7}" fill="{c["bg"]}" '
                         f'stroke="{c["acc"] if out else c["ink"]}" stroke-width="{2 if out else 1.4}"/>')
            if k == 0:
                nodes.append(f'<text class="mono" x="{x - 14}" y="{f1(y + 4)}" text-anchor="end" font-size="11" '
                             f'fill="{c["ink"]}">{INPUTS[i]}</text>')
    ox, oy = layers[3][0]
    drop_d = f"M{ox} {oy + 40}L{ox} {h}"
    drop = (f'<path d="{drop_d}" stroke="{c["acc"]}" stroke-dasharray="2 4" opacity=".55"/>'
            f'<path class="dr" d="{drop_d}" pathLength="100" stroke="{c["acc"]}" stroke-width="2" '
            f'stroke-linecap="round" stroke-dasharray="9 200" stroke-dashoffset="9"/>')
    body = (
        f'<g fill="none">{"".join(edges)}{"".join(pulses)}{drop}</g>{"".join(nodes)}'
        f'<text x="{ox}" y="{oy + 32}" text-anchor="middle" font-family="{SERIF}" font-style="italic" '
        f'font-size="17" fill="{c["ink"]}">production</text>'
        f'<text x="40" y="104" font-family="{SERIF}" font-size="66" fill="{c["ink"]}" letter-spacing="-.5">{escape(NAME)}</text>'
        f'<text x="41" y="132" font-family="{SERIF}" font-style="italic" font-size="18" fill="{c["ink"]}" '
        f'opacity=".85">{escape(SUBTITLE)}</text>'
        f'<g class="mono" font-size="10.5" fill="{c["soft"]}"><text x="41" y="240">forward pass · 4 → 6 → 6 → 1</text>'
        f'<text x="41" y="257">inputs: what he builds · output: where it goes</text></g>'
    )

    css = [SERIF_FONTS]
    for k, s in enumerate(starts):
        css.append(f".p{k}{{animation:p{k} {BEAT}s linear infinite}}"
                   f"@keyframes p{k}{{0%,{s}%{{stroke-dashoffset:12}}{s + 20}%,100%{{stroke-dashoffset:-100}}}}")
    # each layer's nodes light as its incoming pulses arrive
    for k, a in enumerate([2] + [s + 20 for s in starts]):
        css.append(f".n{k}{{animation:n{k} {BEAT}s linear infinite}}"
                   f"@keyframes n{k}{{0%,{a}%{{fill:{c['bg']}}}{a + 4}%{{fill:{c['acc']}}}{a + 16}%,100%{{fill:{c['bg']}}}}}")
    fire = starts[2] + 20
    css.append(f".dr{{animation:dr {BEAT}s linear infinite}}"
               f"@keyframes dr{{0%,{fire}%{{stroke-dashoffset:9}}{fire + 12}%,100%{{stroke-dashoffset:-100}}}}")
    css.append(REDUCED)
    label = f"{NAME}, {SUBTITLE}. A small neural network: agents, retrieval, speech and vision flow through to production."
    return svg(w, h, label, body, "".join(css))


# ---------------------------------------------------------------- links

# One row of three images (42% + 14% + 42% of the README width), so they scale together and
# never wrap. Label widths are measured from the embedded italic font at 21px.
HZ_SIDE, HZ_MID, HZ_H, HZ_GAP = 361, 120, 40, 16
HZ_WIDTH = {"Portfolio": 66.2, "LinkedIn": 68.5, "Email": 46.2}
HZ_LINKS = [("portfolio", "Portfolio", "left"), ("linkedin", "LinkedIn", "mid"), ("email", "Email", "right")]
# Where the header's output line comes down, inside the right-hand image: x = 800 of 860 in
# the header, with the row centred (1% margins) so the right image starts at 57%.
HZ_DROP_X = round((800 / 860 - 0.57) / 0.42 * HZ_SIDE)


def horizon_link(c, label, part):
    """A serif link on a teal hairline, with a node dot on either side of each label."""
    y = 26
    text = f'font-family="{SERIF}" font-style="italic" font-size="21" fill="{c["ink"]}"'
    lw = HZ_WIDTH[label]

    def node(x):
        return f'<circle cx="{f1(x)}" cy="{y - 6}" r="3.5" fill="{c["bg"]}" stroke="{c["acc"]}" stroke-width="1.5"/>'

    def rule(x0, x1, fill, extra=""):
        return f'<rect x="{f1(x0)}" y="{y - 6.5}" width="{f1(x1 - x0)}" height="1" fill="{fill}"{extra}/>'

    css = SERIF_ITALIC
    if part == "mid":
        w = HZ_MID
        a, b = (w - lw) / 2 - 10, (w + lw) / 2 + 10
        body = (rule(0, a - 4, c["acc"], ' opacity=".55"') + rule(b + 4, w, c["acc"], ' opacity=".55"')
                + node(a) + node(b) + f'<text x="{w / 2}" y="{y}" text-anchor="middle" {text}>{escape(label)}</text>')
    else:
        w = HZ_SIDE
        if part == "left":
            x0, x1, tx, anchor, fade = 0, w - 8 - lw - HZ_GAP, w - 8, "end", ("0", ".55")
            nx = x1 + 4
        else:
            x0, x1, tx, anchor, fade = 8 + lw + HZ_GAP, w, 8, "start", (".55", "0")
            nx = x0 - 4
        body = (f'<defs><linearGradient id="f" x1="0" x2="1"><stop offset="0" stop-color="{c["acc"]}" stop-opacity="{fade[0]}"/>'
                f'<stop offset="1" stop-color="{c["acc"]}" stop-opacity="{fade[1]}"/></linearGradient></defs>'
                + rule(x0, x1, "url(#f)") + node(nx)
                + f'<text x="{f1(tx)}" y="{y}" text-anchor="{anchor}" {text}>{escape(label)}</text>')
        if part == "right":
            # where the header's output line lands; it lights on the beat as the pulse arrives
            body += (f'<path d="M{HZ_DROP_X} 0V{y - 10}" stroke="{c["acc"]}" stroke-dasharray="2 4" opacity=".55"/>'
                     f'<circle class="hit" cx="{HZ_DROP_X}" cy="{y - 6}" r="4.5" fill="{c["acc"]}" opacity=".35"/>')
            css += (f".hit{{animation:hit {BEAT}s linear infinite}}"
                    f"@keyframes hit{{0%,80%{{opacity:.35}}82%{{opacity:1}}95%,100%{{opacity:.35}}}}" + REDUCED)
    return svg(w, HZ_H, label, body, css)


# ---------------------------------------------------------------- bottom: the city

def city(c, days):
    w, h = 860, 330
    total = sum(days)
    peak_week = max(sum(days[i:i + 7]) for i in range(0, len(days), 7))
    peak_day = max(days)
    U, V = (8, 1.25), (-4.6, 5)  # one week along the street, one day across it
    UV = (U[0] + V[0], U[1] + V[1])
    O = (0, 0)
    ox, oy = 400 + 7 * 4.6, 186
    hk = min(4.2, 120 / peak_day) if peak_day else 4.2  # the tallest tower stays inside the image
    r = rng(303)

    def shade(col, k):
        return hexc([round(v * k) for v in rgb(col)])

    def face(x, y, corners):
        return " ".join(f"{f1(x + px)},{f1(y + py - lift)}" for (px, py), lift in corners)

    cells = sorted(((i // 7, i % 7, v) for i, v in enumerate(days)), key=lambda t: (t[0] + t[1], t[1]))
    peak_index = days.index(peak_day) if peak_day else -1
    out, peak_at = [], None
    for wk, d, v in cells:
        x, y = ox + wk * U[0] + d * V[0], oy + wk * U[1] + d * V[1]
        if not v:
            out.append(f'<polygon points="{face(x, y, [(p, 0) for p in (O, U, UV, V)])}" fill="{c["empty"]}" '
                       f'stroke="{c["bg"]}" stroke-width=".6"/>')
            continue
        hgt = v * hk
        col = c["ramp"][min(3, level(v) - 1)]
        if wk * 7 + d == peak_index:
            peak_at = (x + UV[0] / 2, y + UV[1] / 2 - hgt)
        top = face(x, y, [(p, hgt) for p in (O, U, UV, V)])
        tower = (f'<polygon points="{face(x, y, [(V, 0), (UV, 0), (UV, hgt), (V, hgt)])}" fill="{shade(col, .82)}"/>'
                 f'<polygon points="{face(x, y, [(U, 0), (UV, 0), (UV, hgt), (U, hgt)])}" fill="{shade(col, .66)}"/>'
                 f'<polygon points="{top}" fill="{col}"/>')
        if r() < .16:  # a few towers light on each beat, as if the header's pulse just arrived
            tower += f'<polygon class="fl" style="animation-delay:{-r() * BEAT:.2f}s" points="{top}" fill="{HOT}" opacity="0"/>'
        delay = 0.56 + wk / 52 * 5.6  # the city rises week by week, from the back
        out.append(f'<g class="tw" style="transform-origin:{f1(x)}px {f1(y + UV[1])}px;animation-delay:{delay:.2f}s">{tower}</g>')

    mark = ""
    if peak_at:
        px, py = peak_at
        mark = (f'<g class="pk"><path d="M{f1(px)} {f1(py - 4)}V{f1(py - 34)}" stroke="{c["acc"]}"/>'
                f'<circle cx="{f1(px)}" cy="{f1(py - 40)}" r="5" fill="{c["bg"]}" stroke="{c["acc"]}" stroke-width="1.6"/>'
                f'<text x="{f1(px + 11)}" y="{f1(py - 36)}" font-family="{SERIF}" font-style="italic" font-size="16" '
                f'fill="{c["ink"]}">busiest day</text></g>')
    body = (
        "".join(out) + mark
        + f'<text x="40" y="104" font-family="{SERIF}" font-size="60" fill="{c["ink"]}" letter-spacing="-.5">{escape(CITY_LINE)}</text>'
        + f'<text x="41" y="132" font-family="{SERIF}" font-style="italic" font-size="18" fill="{c["ink"]}" '
          f'opacity=".85">{escape(CITY_SUB)}</text>'
        + f'<g class="mono" font-size="10.5" fill="{c["soft"]}"><text x="41" y="240">one tower per day · height = commits</text>'
          f'<text x="41" y="257">{total} commits in 52 weeks · busiest week {peak_week}</text></g>'
    )
    css = (SERIF_FONTS
           + ".tw{animation:rise .9s cubic-bezier(.2,.8,.3,1) both}@keyframes rise{from{transform:scaleY(.02)}}"
           + f".fl{{animation:fl {BEAT}s linear infinite}}@keyframes fl{{0%,100%{{opacity:0}}2%{{opacity:1}}8%{{opacity:0}}}}"
           + ".pk{animation:pk .6s 6.2s both}@keyframes pk{from{opacity:0}}" + REDUCED)
    label = (f"{CITY_LINE} The last 52 weeks of commits as an isometric city, one tower per day: "
             f"{total} commits, {peak_week} in the busiest week.")
    return svg(w, h, label, body, css)


# ---------------------------------------------------------------- data

def first_week(now):
    """Start (Sunday, 00:00 UTC) of the oldest of the 52 weeks counted."""
    now = now.astimezone(timezone.utc)
    return (now - timedelta(days=(now.weekday() + 1) % 7, weeks=51)).replace(hour=0, minute=0, second=0, microsecond=0)


def collect_days():
    """The user's own commits per day on each default branch over the last 52 weeks (364 days,
    weeks starting Sunday, UTC), across their public, non-fork repositories."""
    first = first_week(datetime.now(timezone.utc))
    since = first.strftime("%Y-%m-%dT%H:%M:%SZ")
    days = [0] * 364

    repos = [r for r in api(f"/users/{USER}/repos?type=owner&per_page=100") or [] if not r["fork"]]
    for repo in repos:
        if not repo["size"]:
            continue
        for page in range(1, 11):
            commits = api(f"/repos/{repo['full_name']}/commits?author={USER}&since={since}&per_page=100&page={page}")
            for item in commits:
                date = datetime.fromisoformat(item["commit"]["author"]["date"].replace("Z", "+00:00"))
                index = (date - first).days
                if 0 <= index < 364:
                    days[index] += 1
            if len(commits) < 100:
                break
    return days


def render(days, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        c = palette(theme)
        suffix = "" if theme == "light" else "-dark"
        (out_dir / f"forward{suffix}.svg").write_text(forward(c))
        (out_dir / f"city{suffix}.svg").write_text(city(c, days))
        for slug, label, part in HZ_LINKS:
            (out_dir / f"hz-{slug}{suffix}.svg").write_text(horizon_link(c, label, part))


def main():
    days = collect_days()
    render(days, OUT_DIR)
    print(f"{sum(days)} commits in the last 52 weeks; drawn {datetime.now(IST):%d %b %Y %H:%M} IST")


if __name__ == "__main__":
    main()
