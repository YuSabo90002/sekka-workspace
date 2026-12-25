"""trace.json（record.py の記録）から、公開4リポジトリの README のデモ docs/demo.svg を作る。

使い方（リポジトリの根から。fontTools が要る）:

    python3 tools/readme_demo/build.py <NotoSansCJK-VF.otf.ttc>

GitHub の README は SVG のスクリプトを動かさず、外のフォントも読まないので、動きは CSS だけで付け、
文字は図形にして埋め込む。4つのリポジトリには同じ中身を置く（tools/tests/test_docs_pairs.py が見る）。

ガイドは、打とうとしている語の途中の形だけを出す（実物では `Ne` で [値] なども一瞬出るが、ちらつくので省く）。
"""

import json
import math
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
SUBTREES = ["libsekka", "fcitx5-sekka", "windows-sekka", "ibus-sekka"]
TRIGGER = "Ctrl-J"

WIDTH, HEIGHT = 760, 280
LEFT, BASELINE, SIZE, KEYS_TOP = 48, 112, 46, 206
RED, WHITE, BLACK = "#ff2a2a", "#f4f4f4", "#1b1d1f"
# 秒: 始まりの間、1打鍵、Ctrl-J の前の間、変換した後の間、終わりの間
START, KEY, DWELL, AFTER, END = 0.5, 0.14, 0.55, 0.62, 2.6
STAR = "M0 -7 L1.8 -1.8 L7 0 L1.8 1.8 L0 7 L-1.8 1.8 L-7 0 L-1.8 -1.8Z"


class Glyphs:
    """使った文字の輪郭を集める。"""

    def __init__(self, path: str) -> None:
        fonts = TTCollection(path).fonts
        font = next(f for f in fonts if f["name"].getDebugName(1).startswith("Noto Sans CJK JP"))
        font = instantiateVariableFont(font, {"wght": 500})
        self.cmap, self.glyphs = font.getBestCmap(), font.getGlyphSet()
        self.used: dict[str, tuple[str, str, float]] = {}

    def get(self, char: str) -> tuple[str, str, float]:
        if char not in self.used:
            glyph = self.glyphs[self.cmap[ord(char)]]
            pen = SVGPathPen(self.glyphs, ntos=lambda v: str(int(round(v))))
            glyph.draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
            self.used[char] = (f"g{len(self.used)}", pen.getCommands(), glyph.width)
        return self.used[char]

    def width(self, text: str, size: int) -> float:
        return sum(self.get(c)[2] for c in text) * size / 1000

    def draw(self, text: str, x: float, y: float, size: int, fill: str) -> str:
        out, advance = "", 0
        for char in text:
            name, path, width = self.get(char)
            if path:
                out += f'<use href="#{name}" x="{advance}"/>'
            advance += width
        return f'<g transform="translate({x:.1f} {y}) scale({size / 1000:g})" fill="{fill}">{out}</g>'

    def defs(self) -> str:
        return "".join(f'<path id="{n}" d="{d}"/>' for n, d, _ in self.used.values() if d)


def timeline(trace: list[dict]) -> list[dict]:
    """記録に時間を割り当てる。"""
    frames = [{"start": 0, "end": START, "commit": "", "pre": "", "guide": "", "keys": [], "trigger": False}]
    now, keys = START, []
    for i, step in enumerate(trace):
        goal = next(s["pre"] for s in trace[i:] if s["key"] == TRIGGER)
        trigger = step["key"] == TRIGGER
        last = not trigger and trace[i + 1]["key"] == TRIGGER
        if step["first"]:
            keys = []
        if not trigger:
            keys = [*keys, step["key"]]
        guide = step["settled"] if last else step["live"]
        if not (guide[1:-1] and goal.startswith(guide[1:-1])):
            guide = ""
        if trigger:
            length = END if i == len(trace) - 1 else AFTER
        else:
            length = KEY + (DWELL if last else 0)
        frames.append({"start": now, "end": now + length, "commit": step["commit"], "pre": step["pre"],
                       "guide": guide, "keys": keys, "trigger": trigger})
        now += length
    return frames


def cap(glyphs: Glyphs, x: float, label: str, kind: str) -> str:
    """キー1つ。kind は plain（灰）・upper（漢字と送り仮名の始まりの大文字、赤）・pressed（Ctrl-J、白）。"""
    face, edge, ink = {"plain": ("#33373a", BLACK, "#fff"), "upper": (RED, "#a80f0f", "#fff"),
                       "pressed": (WHITE, "#9a9da0", BLACK)}[kind]
    width, size = (42, 20) if len(label) == 1 else (62, 16)
    y = KEYS_TOP + (3 if kind == "pressed" else 0)
    return (f'<rect x="{x}" y="{KEYS_TOP + 4}" width="{width}" height="40" rx="8" fill="{edge}"/>'
            f'<rect x="{x}" y="{y}" width="{width}" height="40" rx="8" fill="{face}"/>'
            + glyphs.draw(label, x + (width - glyphs.width(label, size)) / 2, y + 27, size, ink))


def draw_keys(glyphs: Glyphs, frame: dict) -> str:
    out, x = "", LEFT
    # 2文字続く大文字（PC）は変換しない英字なので赤くしない
    word = "".join(frame["keys"])
    english = word[:2].isupper() or word == "P"
    for key in frame["keys"]:
        out += cap(glyphs, x, key, "upper" if key.isupper() and not english else "plain")
        x += 48
    if frame["trigger"]:
        out += cap(glyphs, x + 10, "Ctrl", "pressed") + cap(glyphs, x + 78, "J", "pressed")
    return out


def draw_screen(glyphs: Glyphs, frame: dict) -> str:
    x = LEFT + glyphs.width(frame["commit"], SIZE)
    width = glyphs.width(frame["pre"], SIZE)
    out = glyphs.draw(frame["commit"], LEFT, BASELINE, SIZE, WHITE)
    if frame["pre"]:
        ink, line = ("#fff", RED) if frame["trigger"] else ("#ffd0c8", "#8a8f93")
        out += glyphs.draw(frame["pre"], x, BASELINE, SIZE, ink)
        out += f'<rect x="{x:.1f}" y="{BASELINE + 13}" width="{width:.1f}" height="3" fill="{line}"/>'
    if frame["guide"]:
        box = glyphs.width(frame["guide"], 22) + 24
        out += f'<rect x="{x:.1f}" y="{BASELINE + 28}" width="{box:.1f}" height="36" rx="6" fill="{WHITE}"/>'
        out += glyphs.draw(frame["guide"], x + 12, BASELINE + 54, 22, BLACK)
    return out + f'<rect class="c" x="{x + width + 3:.1f}" y="{BASELINE - 40}" width="2.5" height="50" fill="{WHITE}"/>'


def draw_sparks(glyphs: Glyphs, frame: dict, name: str) -> str:
    width = glyphs.width(frame["pre"], SIZE)
    x = LEFT + glyphs.width(frame["commit"], SIZE) + width / 2
    stars = ""
    for i in range(8):
        angle = math.radians(i * 45 + 22)
        stars += (f'<path d="{STAR}" transform="translate({math.cos(angle) * (width / 2 + 16):.1f} '
                  f'{math.sin(angle) * 38:.1f}) scale({1.25 if i % 2 else 0.8})"/>')
    return f'<g transform="translate({x:.1f} {BASELINE - 16})"><g class="s" id="{name}" fill="{RED}">{stars}</g></g>'


def build(trace: list[dict], font: str) -> str:
    glyphs = Glyphs(font)
    frames = timeline(trace)
    total = frames[-1]["end"]

    def at(seconds: float) -> str:
        return f"{seconds / total * 100:.3f}".rstrip("0").rstrip(".") + "%"

    css, sparks, body = "", "", ""
    for n, frame in enumerate(frames):
        final = n == len(frames) - 1
        body += f'<g id="f{n}" class="f{" z" if final else ""}">{draw_screen(glyphs, frame)}{draw_keys(glyphs, frame)}</g>\n'
        start, end = at(frame["start"]), at(frame["end"])
        shown = (f"0%{{visibility:hidden}}" if n else "") + f"{start}{{visibility:visible}}"
        shown += "100%{visibility:visible}" if final else f"{end},100%{{visibility:hidden}}"
        css += f"@keyframes f{n}{{{shown}}}#f{n}{{animation-name:f{n}}}\n"
        if frame["trigger"]:
            sparks += draw_sparks(glyphs, frame, f"s{n}")
            t = frame["start"]
            css += (f"@keyframes s{n}{{0%,{at(t - 0.001)}{{opacity:0;transform:scale(.55)}}"
                    f"{at(t)}{{opacity:1;transform:scale(.55)}}{at(t + 0.22)}{{opacity:1;transform:scale(1.05)}}"
                    f"{at(t + 0.5)},100%{{opacity:0;transform:scale(1.3)}}}}#s{n}{{animation-name:s{n}}}\n")
    typed = ", ".join("".join(f["keys"]) + " " + TRIGGER for f in frames if f["trigger"])
    result = frames[-1]["commit"] + frames[-1]["pre"]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!--
SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>

SPDX-License-Identifier: GPL-3.0-or-later

The demo in the README. Generated; do not edit by hand. The letters are outlines of
Noto Sans CJK JP (SIL Open Font License 1.1).
-->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="t">
<title id="t">{typed} → {result}</title>
<style>
.f{{visibility:hidden;animation:{total:.2f}s step-end infinite}}
.z{{visibility:visible}}
.s{{opacity:0;animation:{total:.2f}s ease-out infinite}}
.c{{animation:c 1s step-end infinite}}
@keyframes c{{50%{{opacity:0}}}}
{css}@media (prefers-reduced-motion:reduce){{.f,.s,.c{{animation:none!important}}}}
</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a3d3f"/><stop offset=".45" stop-color="#222426"/><stop offset="1" stop-color="#0c0d0e"/></linearGradient>{glyphs.defs()}</defs>
<rect width="{WIDTH}" height="{HEIGHT}" rx="18" fill="url(#bg)"/>
<rect y="184" width="{WIDTH}" height="1" fill="#fff" opacity=".08"/>
{sparks}
{body}</svg>
"""


def main() -> None:
    trace = json.loads(Path(__file__).with_name("trace.json").read_text(encoding="utf-8"))
    svg = build(trace, sys.argv[1])
    for subtree in SUBTREES:
        (ROOT / subtree / "docs" / "demo.svg").write_text(svg, encoding="utf-8")


main()
