# /// script
# requires-python = ">=3.9"
# dependencies = ["fonttools", "brotli", "uharfbuzz"]
# ///
"""Builds assets/*.svg for the profile README.

Run:   uv run scripts/build_assets.py
Fonts: Kanit 400/500/700 and Caveat (latin woff2, OFL, from Google Fonts) in
       scripts/fonts/. They are git-ignored.

Text is drawn as outlines: GitHub serves repo SVGs with a CSP that blocks web
fonts, so real <text> would fall back to a system face.
"""
import io
import math
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
PURPLE, GOLD, INK, WHITE = "#8670ef", "#fcd966", "#121212", "#ffffff"
MUTED = "#c9c4e4"  # secondary text on ink, tinted toward the purple

PHRASES = [
    "I build fast, reliable web apps.",
    "I build cross-platform mobile apps.",
    "I lead the team that ships them.",
]
JOBS = [  # (years, company, role lines), oldest first
    ("2015 – 2018", "RCTI", ["Web Developer"]),
    ("2018 – 2020", "Fazz", ["Frontend Engineer"]),
    ("2020", "Uang Teman", ["Frontend Engineer"]),
    ("2020 – 2021", "Batumbu", ["Frontend Engineer"]),
    ("2021 – 2023", "Catalyst", ["Frontend Engineer"]),
    ("2023 – 2025", "Broom", ["Senior Frontend", "Engineer"]),
    ("2025 – now", "Andreideas", ["Freelance Software", "Engineer"]),
    ("2025 – now", "LMESH", ["Frontend Engineer", "& Team Lead"]),
]


def load(file, weight=None):
    tt = TTFont(ROOT / "scripts/fonts" / file)
    tt.flavor = None  # HarfBuzz needs plain sfnt data, not woff2
    data = io.BytesIO()
    tt.save(data)
    font = hb.Font(hb.Face(data.getvalue()))
    location = {"wght": weight} if "fvar" in tt else None
    if location:
        font.set_variations(location)
    return tt.getGlyphSet(location=location), tt.getGlyphOrder(), font, tt["head"].unitsPerEm


FONTS = {
    "regular": load("kanit-400-latin.woff2"),
    "medium": load("kanit-500-latin.woff2"),
    "bold": load("kanit-700-latin.woff2"),
    "hand": load("caveat-700-latin.woff2", 700),
}


def num(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def glyphs(font, string, size):
    """Shape a string. Returns one (path data, right edge x) pair per glyph."""
    glyph_set, order, hb_font, upem = FONTS[font]
    buffer = hb.Buffer()
    buffer.add_str(string)
    buffer.guess_segment_properties()
    hb.shape(hb_font, buffer)
    scale, x, out = size / upem, 0.0, []
    for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions):
        assert info.codepoint, f"{font} has no glyph for a character in {string!r}"
        pen = SVGPathPen(glyph_set, ntos=num)
        offset = (scale, 0, 0, -scale, x + pos.x_offset * scale, -pos.y_offset * scale)
        glyph_set[order[info.codepoint]].draw(TransformPen(pen, offset))
        x += pos.x_advance * scale
        out.append((pen.getCommands(), x))
    return out


def text(font, string, size, x, y, fill, anchor="start"):
    shaped = glyphs(font, string, size)
    width = shaped[-1][1]
    left = x - {"start": 0, "middle": width / 2, "end": width}[anchor]
    data = "".join(d for d, _ in shaped)
    return f'<path transform="translate({num(left)} {num(y)})" fill="{fill}" d="{data}"/>'


def burst(cx, cy, radius, colour, css_class, spokes=12):
    """The asterisk ornament from andrepangestu.com."""
    lines = ""
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        cos, sin = math.cos(a), math.sin(a)
        lines += (
            f'<line x1="{num(radius * 0.22 * cos)}" y1="{num(radius * 0.22 * sin)}" '
            f'x2="{num(radius * cos)}" y2="{num(radius * sin)}"/>'
        )
    return (
        f'<g transform="translate({cx} {cy})"><g class="{css_class}" stroke="{colour}" '
        f'stroke-width="{num(radius * 0.085)}" stroke-linecap="round">{lines}</g></g>'
    )


def hero():
    width, height, left = 1200, 520, 80
    cycle, slot, lead, step, hold = 15, 5, 0.4, 0.05, 4.65  # seconds

    typed, cursor = "", [(0, 0)]
    for k, phrase in enumerate(PHRASES):
        start = k * slot
        cursor.append((start, 0))
        paths = ""
        for i, (data, right) in enumerate(glyphs("regular", phrase, 36)):
            delay = start + lead + i * step
            cursor.append((delay, right))
            if data:  # a space has no outline
                paths += f'<path class="g" style="animation-delay:{delay:.2f}s" d="{data}"/>'
        cursor.append((start + hold, 0))
        typed += f'<g class="p p{k}" style="animation-delay:{start}s">{paths}</g>'
    cursor_frames = "".join(
        f"{100 * t / cycle:.3f}%{{transform:translateX({num(x)}px)}}" for t, x in cursor
    )

    fan = "".join(
        f'<line x1="1260" y1="-60" x2="{520 + i * 34}" y2="{height + 40}"/>' for i in range(20)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t">
<title id="t">Hi, I am Andre Pangestu, Senior Software Engineer</title>
<style>
.g{{opacity:0;animation:on {cycle}s step-end infinite}}
.p{{animation:out {cycle}s linear infinite}}
.cur{{animation:cur {cycle}s step-end infinite}}
.blink{{animation:blink 1s step-end infinite}}
.spin{{animation:spin 90s linear infinite}}
.back{{animation:spin 60s linear infinite reverse}}
@keyframes on{{0%{{opacity:1}}32%,100%{{opacity:0}}}}
@keyframes out{{0%,29%{{opacity:1}}31%,100%{{opacity:0}}}}
@keyframes cur{{{cursor_frames}100%{{transform:translateX(0)}}}}
@keyframes blink{{50%{{opacity:0}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@media (prefers-reduced-motion:reduce){{
.g,.p,.cur,.blink,.spin,.back{{animation:none}}
.p0 .g{{opacity:1}}
.cur{{display:none}}
}}
</style>
<clipPath id="card"><rect width="{width}" height="{height}" rx="32"/></clipPath>
<g clip-path="url(#card)">
<rect width="{width}" height="{height}" fill="{PURPLE}"/>
<g stroke="{WHITE}" stroke-opacity=".13" stroke-width="1.5">{fan}</g>
<path d="M740 452 Q980 440 1128 306" fill="none" stroke="{WHITE}" stroke-width="4" stroke-linecap="round"/>
{burst(972, 186, 124, GOLD, "spin")}
{burst(1096, 404, 46, INK, "back")}
{text("hand", "Hi, I am", 60, left, 108, WHITE)}
{text("bold", "ANDRE", 132, left - 6, 226, WHITE)}
{text("bold", "PANGESTU", 132, left - 6, 340, WHITE)}
{text("medium", "Senior Software Engineer", 36, left, 404, INK)}
<g transform="translate({left} 456)" fill="{INK}">{typed}
<g class="cur"><rect class="blink" x="6" y="-30" width="4" height="36" rx="2" fill="{GOLD}"/></g></g>
</g>
</svg>
"""


def journey():
    width, height = 1200, 560
    columns, rows, turn = [100, 370, 640, 910], [86, 346], 1010
    radius = (rows[1] - rows[0]) / 2
    line = (
        f"M{columns[0]} {rows[0]}H{turn}"
        f"A{num(radius)} {num(radius)} 0 0 1 {turn} {rows[1]}H{columns[0]}"
    )

    stops = ""
    for i, (years, company, role) in enumerate(JOBS):
        # The top row reads left to right, the bottom row comes back right to left.
        x, y = (columns[i], rows[0]) if i < 4 else (columns[7 - i], rows[1])
        current = years.endswith("now")
        stops += f'<circle cx="{x}" cy="{y}" r="11" fill="{GOLD if current else WHITE}" stroke="{INK}" stroke-width="5"/>'
        stops += text("medium", years, 24, x - 11, y + 54, GOLD)
        stops += text("bold", company, 38, x - 12, y + 98, WHITE)
        for n, role_line in enumerate(role):
            stops += text("regular", role_line, 22, x - 11, y + 132 + n * 28, MUTED)

    last_x, last_y = columns[0], rows[1]
    summary = "; ".join(f"{company}, {' '.join(role)}, {years}" for years, company, role in JOBS)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t">
<title id="t">Career path: {escape(summary)}</title>
<style>
.pulse{{animation:pulse 2.4s cubic-bezier(.16,1,.3,1) infinite}}
@keyframes pulse{{0%{{transform:scale(1);opacity:.9}}100%{{transform:scale(3.2);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.pulse,.runner{{display:none}}}}
</style>
<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="32" fill="{INK}" stroke="#34313f" stroke-width="1.5"/>
<path id="line" d="{line}" fill="none" stroke="{PURPLE}" stroke-width="5" stroke-linecap="round"/>
<circle class="runner" r="6" fill="{GOLD}"><animateMotion dur="11s" repeatCount="indefinite"><mpath xlink:href="#line"/></animateMotion></circle>
<g transform="translate({last_x} {last_y})"><circle class="pulse" r="11" fill="none" stroke="{GOLD}" stroke-width="2"/></g>
{stops}
</svg>
"""


def cta():
    width, height = 400, 76
    label = glyphs("bold", "LET’S WORK TOGETHER", 24)
    label_width, arrow = label[-1][1], 34
    left = (width - label_width - 14 - arrow) / 2
    ax = left + label_width + 14
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="t">
<title id="t">Let’s work together</title>
<rect width="{width}" height="{height}" rx="14" fill="{PURPLE}"/>
<path transform="translate({num(left)} 46.5)" fill="{WHITE}" d="{"".join(d for d, _ in label)}"/>
<path d="M{num(ax)} 38H{num(ax + arrow)}M{num(ax + arrow - 10)} 28l10 10-10 10" fill="none" stroke="{WHITE}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


if __name__ == "__main__":
    for name, build in {"hero": hero, "journey": journey, "cta": cta}.items():
        out = ROOT / "assets" / f"{name}.svg"
        out.write_text(build(), encoding="utf-8")
        print(f"{out.relative_to(ROOT)}  {out.stat().st_size / 1024:.1f} KB")
