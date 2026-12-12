"""Generate every SVG used by README.md into ../assets/, in a dark and a light variant.

GitHub renders README SVGs as <img>, which blocks external requests, so fonts
(Onest, JetBrains Mono; OFL, see scripts/fonts/) are subset per file and
embedded as WOFF2, and screenshots are embedded as JPEG data URIs.

    uv run --with fonttools --with brotli --with pillow python scripts/build_assets.py

Edit the data blocks (HEADER, WORK, CHATORBIT, STACK, SECTIONS) and re-run.
Screenshots live in assets/src/ as 1440x900 PNGs of the live sites.
"""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass
from functools import cache
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
SRC = ROOT / "assets" / "src"
OUT = ROOT / "assets"
W = 1200


# ─────────────────────────────── themes ───────────────────────────────
@dataclass(frozen=True)
class Theme:
    name: str
    bg: str  # card surface
    fg: str
    muted: str
    faint: str
    line: str
    accent: str


DARK = Theme("dark", bg="#08090c", fg="#f6f5f1", muted="#8b8a84", faint="#55544f", line="#24262c", accent="#7ee787")
LIGHT = Theme("light", bg="#f6f5f1", fg="#08090c", muted="#66655f", faint="#a3a199", line="#d8d6ce", accent="#1a7f37")
THEMES = (DARK, LIGHT)


# ──────────────────────────────── data ────────────────────────────────
HEADER = {
    "handle": "@thefarrukhdev",
    "where": "TASHKENT, UZ  ·  UTC+5",
    "status": "OPEN TO REMOTE & FREELANCE",
    "name": "Farrukh Jumayev",
    "tagline": (
        "Full-stack engineer, frontend first. I build and ship",
        "production web apps with Next.js, NestJS and TypeScript.",
    ),
    "cells": (
        ("NOW", "INTELLEX GROUP", "company site, Next.js 16"),
        ("SHIPPED", "kualumni.uz", "careerhub · safaar"),
        ("STACK", "Next.js · NestJS", "TypeScript · PostgreSQL"),
        ("SCHOOL", "School 21", "42 Network · 2025–26"),
    ),
}

SECTIONS = {
    "work": ("01", "SELECTED WORK"),
    "oss": ("02", "OPEN SOURCE"),
    "stack": ("03", "STACK"),
    "contact": ("04", "CONTACT"),
}

WORK = (
    {
        "id": "intellex",
        "layout": "wide",
        "meta": "NOW  ·  2026",
        "title": "INTELLEX GROUP",
        "desc": (
            "Site for an engineering studio",
            "in Samarkand. Three locales,",
            "server-rendered, on Vercel.",
        ),
        "stack": ("Next.js 16", "React 19", "Tailwind CSS v4", "next-intl · uz / ru / en"),
        "domain": "intellexgroup-uz.vercel.app",
        "crop": (0, 0, 1440, 900),
    },
    {
        "id": "kualumni",
        "layout": "half",
        "meta": "2025  ·  KOKAND UNIVERSITY",
        "title": "Alumni & careers portal",
        "desc": ("Alumni directory, vacancy board", "and an admin CRM for the university."),
        "stack": "React · TypeScript · TanStack Query",
        "domain": "kualumni.uz",
        "crop": (0, 0, 1440, 900),
    },
    {
        "id": "careerhub",
        "layout": "half",
        "meta": "2025  ·  SCHOOL 21",
        "title": "CareerHub21",
        "desc": ("Connects School 21 graduates", "with verified hiring partners."),
        "stack": "Next.js · Django REST · shadcn/ui",
        "domain": "careerhub.21-school.uz",
        "crop": (0, 0, 1440, 900),
    },
)

CHATORBIT = {
    "meta": "PYTHON  ·  CLI + TUI",
    "title": "ChatOrbit",
    "desc": (
        "Find and resume AI coding chats",
        "from the terminal: agyhub for",
        "Antigravity, claudehub for Claude",
        "Code. Interface in en / ru / uz.",
    ),
    "domain": "github.com/thefarrukhdev/chatorbit",
    "commands": (
        ("claudehub", "Claude Code chats, all projects"),
        ('claudehub -s "vercel"', "search everything you typed"),
        ("claudehub 3", "resume in its own folder"),
        ("agyhub", "Antigravity chats"),
        ('agyhub -t "deploy" 3', "name a session"),
        ("agyhub --pin 3", "keep it on top"),
        ("agyhub --limits", "quotas across saved accounts"),
    ),
}

STACK = (
    ("FRONTEND", ("Next.js · App Router", "React", "TypeScript", "Tailwind CSS", "shadcn/ui · Radix", "TanStack Query · Zustand", "React Hook Form + Zod")),
    ("BACKEND", ("NestJS", "Node.js · Express", "PostgreSQL", "Prisma", "Python · FastAPI", "Telegram bots")),
    ("INFRA", ("Linux · Hyprland", "Docker", "Vercel", "Cloudflare", "Railway · Render", "GitHub Actions")),
)


# ─────────────────────────────── fonts ────────────────────────────────
@cache
def _font_bytes(file: str, weight: int | None) -> bytes:
    font = TTFont(FONTS / file)
    if weight is not None and "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": weight})
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


def _woff2(file: str, weight: int | None, text: str) -> str:
    font = TTFont(io.BytesIO(_font_bytes(file, weight)))
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    opts.name_IDs = []
    opts.notdef_outline = True
    opts.drop_tables += ["DSIG"]
    sub = subset.Subsetter(opts)
    sub.populate(text=text + " ")
    sub.subset(font)
    font.flavor = "woff2"
    out = io.BytesIO()
    font.save(out)
    return base64.b64encode(out.getvalue()).decode("ascii")


def font_css(sans: str, mono: str) -> str:
    faces = []
    for weight in (400, 600):
        if sans:
            faces.append(
                f'@font-face{{font-family:"S";font-weight:{weight};'
                f'src:url(data:font/woff2;base64,{_woff2("Onest.ttf", weight, sans)}) format("woff2")}}'
            )
    if mono:
        faces.append(
            f'@font-face{{font-family:"M";src:url(data:font/woff2;base64,{_woff2("JetBrainsMono.ttf", 400, mono)}) format("woff2")}}'
        )
    return "\n".join(faces)


# ───────────────────────────── svg helpers ─────────────────────────────
class Svg:
    """Collects text per font family so each file embeds only the glyphs it uses."""

    def __init__(self, w: int, h: int, title: str, t: Theme) -> None:
        self.w, self.h, self.title, self.t = w, h, title, t
        self.parts: list[str] = []
        self.sans: list[str] = []
        self.mono: list[str] = []

    def add(self, raw: str) -> None:
        self.parts.append(raw)

    def text(self, x: float, y: float, s: str, cls: str, anchor: str = "start") -> None:
        (self.mono if cls.startswith("m") else self.sans).append(s)
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        self.parts.append(f'<text x="{x:g}" y="{y:g}" class="{cls}"{a}>{escape(s)}</text>')

    def line(self, x1: float, y1: float, x2: float, y2: float, color: str | None = None) -> None:
        self.parts.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color or self.t.line}"/>')

    def card(self) -> None:
        self.parts.insert(
            0,
            f'<rect x="0.5" y="0.5" width="{self.w - 1}" height="{self.h - 1}" rx="6" fill="{self.t.bg}" stroke="{self.t.line}"/>',
        )

    def render(self) -> str:
        t = self.t
        css = font_css("".join(self.sans), "".join(self.mono))
        styles = f"""
.s{{font-family:"S",Onest,Inter,"Segoe UI",system-ui,sans-serif}}
.m,.mt,.ml,.ms,.mc,.mx{{font-family:"M","JetBrains Mono",ui-monospace,Menlo,monospace}}
.s-name{{font-family:"S",sans-serif;font-size:92px;font-weight:600;letter-spacing:-3.2px;fill:{t.fg}}}
.s-h1{{font-family:"S",sans-serif;font-size:44px;font-weight:600;letter-spacing:-1.4px;fill:{t.fg}}}
.s-h2{{font-family:"S",sans-serif;font-size:34px;font-weight:600;letter-spacing:-0.9px;fill:{t.fg}}}
.s-tag{{font-family:"S",sans-serif;font-size:26px;letter-spacing:-0.3px;fill:{t.muted}}}
.s-body{{font-family:"S",sans-serif;font-size:23px;letter-spacing:-0.2px;fill:{t.muted}}}
.s-val{{font-family:"S",sans-serif;font-size:22px;font-weight:600;letter-spacing:-0.4px;fill:{t.fg}}}
.mt{{font-size:15px;letter-spacing:1.4px;fill:{t.muted}}}
.ml{{font-size:15px;letter-spacing:1.8px;fill:{t.muted}}}
.ms{{font-size:16px;fill:{t.muted}}}
.mx{{font-size:18px;fill:{t.fg}}}
.mc{{font-size:18px;fill:{t.faint}}}
.m-sec{{font-family:"M",monospace;font-size:17px;letter-spacing:2.4px;fill:{t.fg}}}
.m-num{{font-family:"M",monospace;font-size:17px;letter-spacing:2.4px;fill:{t.faint}}}
"""
        body = "\n".join(self.parts)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">\n'
            f"<title>{escape(self.title)}</title>\n<style>\n{css}\n{styles}</style>\n{body}\n</svg>\n"
        )


def screenshot(name: str, crop: tuple[int, int, int, int], width: int, height: int) -> str:
    """Crop, cover-fit to width x height at 1.5x for retina, return a JPEG data URI."""
    path = SRC / f"{name}.png"
    if not path.is_file():
        raise SystemExit(f"missing screenshot: {path}")
    img = Image.open(path).convert("RGB").crop(crop)
    target_w, target_h = round(width * 1.5), round(height * 1.5)
    scale = max(target_w / img.width, target_h / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    img = img.crop((0, 0, target_w, target_h))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=74, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def image(svg: Svg, x: float, y: float, w: float, h: float, uri: str, clip_id: str) -> None:
    svg.add(f'<clipPath id="{clip_id}"><rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="3"/></clipPath>')
    svg.add(
        f'<image x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" href="{uri}" '
        f'preserveAspectRatio="xMidYMin slice" clip-path="url(#{clip_id})"/>'
    )
    svg.add(f'<rect x="{x + 0.5:g}" y="{y + 0.5:g}" width="{w - 1:g}" height="{h - 1:g}" rx="3" fill="none" stroke="{svg.t.line}"/>')


# ───────────────────────────── components ─────────────────────────────
def header(t: Theme) -> Svg:
    h = HEADER
    svg = Svg(W, 440, f'{h["name"]}: {" ".join(h["tagline"])}', t)
    svg.card()
    pad, rule, grid = 48, 64, 312
    svg.text(pad, rule - 25, h["handle"], "mt")
    # SVG collapses runs of whitespace, so measure the collapsed string
    right = " ".join(f'{h["status"]}  ·  {h["where"]}'.split())
    svg.text(W - pad, rule - 25, right, "mt", "end")
    # mono advance = 0.6em + letter-spacing (15px, 1.4px)
    sq_x = W - pad - len(right) * (15 * 0.6 + 1.4) - 14
    svg.add(f'<rect x="{sq_x:g}" y="{rule - 36}" width="8" height="8" fill="{t.accent}"/>')
    svg.line(0, rule, W, rule)
    svg.text(pad - 4, 176, h["name"], "s-name")
    for i, line in enumerate(h["tagline"]):
        svg.text(pad, 232 + i * 36, line, "s-tag")
    svg.line(pad, grid, W - pad, grid)
    cell_w = (W - 2 * pad) / len(h["cells"])
    for i, (label, value, sub) in enumerate(h["cells"]):
        x = pad + i * cell_w
        tx = x if i == 0 else x + 24
        if i:
            svg.line(x, grid, x, 440 - 28)
        lx = tx
        if label == "NOW":
            svg.add(f'<rect x="{tx:g}" y="{grid + 25}" width="8" height="8" fill="{t.accent}"/>')
            lx = tx + 16
        svg.text(lx, grid + 35, label, "ml")
        svg.text(tx, grid + 72, value, "s-val")
        svg.text(tx, grid + 100, sub, "ms")
    return svg


def section(t: Theme, key: str) -> Svg:
    num, label = SECTIONS[key]
    svg = Svg(W, 56, f"{num} {label}", t)
    svg.text(0, 34, num, "m-num")
    svg.text(44, 34, label, "m-sec")
    # monospace advance is 0.6em plus letter-spacing
    end = 44 + len(label) * (17 * 0.6 + 2.4) + 20
    svg.line(end, 28.5, W, 28.5)
    return svg


def work_wide(t: Theme, p: dict) -> Svg:
    svg = Svg(W, 520, f'{p["title"]}: {" ".join(p["desc"])}', t)
    svg.card()
    pad = 40
    ix, iy, iw, ih = 440, pad, W - 440 - pad, 520 - 2 * pad
    if p["meta"].startswith("NOW"):
        svg.add(f'<rect x="{pad}" y="{pad + 3}" width="8" height="8" fill="{t.accent}"/>')
        svg.text(pad + 16, pad + 13, p["meta"], "ml")
    else:
        svg.text(pad, pad + 13, p["meta"], "ml")
    svg.text(pad - 2, pad + 78, p["title"], "s-h1")
    for i, line in enumerate(p["desc"]):
        svg.text(pad, pad + 124 + i * 32, line, "s-body")
    top = pad + 124 + len(p["desc"]) * 32 + 12
    for i, item in enumerate(p["stack"]):
        y = top + i * 40
        svg.line(pad, y, ix - pad, y)
        svg.text(pad, y + 26, f"{i + 1:02d}", "mc")
        svg.text(pad + 44, y + 26, item, "mx")
    svg.line(pad, top + len(p["stack"]) * 40, ix - pad, top + len(p["stack"]) * 40)
    svg.text(pad, 520 - pad, f'{p["domain"]} ↗', "mx")
    image(svg, ix, iy, iw, ih, screenshot(p["id"], p["crop"], iw, ih), f'c-{p["id"]}')
    return svg


def work_half(t: Theme, p: dict) -> Svg:
    w, h, pad = 590, 600, 32
    svg = Svg(w, h, f'{p["title"]}: {" ".join(p["desc"])}', t)
    svg.card()
    iw, ih = w - 2 * pad, 300
    image(svg, pad, pad, iw, ih, screenshot(p["id"], p["crop"], iw, ih), f'c-{p["id"]}')
    y = pad + ih + 44
    svg.text(pad, y, p["meta"], "ml")
    svg.text(pad - 1, y + 50, p["title"], "s-h2")
    for i, line in enumerate(p["desc"]):
        svg.text(pad, y + 92 + i * 30, line, "s-body")
    svg.line(pad, h - pad - 40, w - pad, h - pad - 40)
    svg.text(pad, h - pad - 6, p["stack"], "ms")
    svg.text(w - pad, h - pad - 6, "↗", "mx", "end")
    return svg


def chatorbit(t: Theme) -> Svg:
    a = CHATORBIT
    h = 460
    svg = Svg(W, h, f'{a["title"]}: {" ".join(a["desc"])}', t)
    svg.card()
    pad = 40
    svg.text(pad, pad + 13, a["meta"], "ml")
    svg.text(pad - 2, pad + 78, a["title"], "s-h1")
    for i, line in enumerate(a["desc"]):
        svg.text(pad, pad + 124 + i * 32, line, "s-body")
    svg.text(pad, h - pad, a["domain"] + " ↗", "ms")

    tx, ty, tw_, th = 440, pad, W - 440 - pad, h - 2 * pad
    term_bg = "#0f1115" if t.name == "dark" else "#ecebe5"
    svg.add(f'<rect x="{tx + 0.5}" y="{ty + 0.5}" width="{tw_ - 1}" height="{th - 1}" rx="4" fill="{term_bg}" stroke="{t.line}"/>')
    svg.line(tx, ty + 44, tx + tw_, ty + 44)
    for i in range(3):
        svg.add(f'<rect x="{tx + 20 + i * 18}" y="{ty + 18}" width="8" height="8" fill="none" stroke="{t.faint}"/>')
    svg.text(tx + tw_ - 20, ty + 28, "zsh — chatorbit", "ms", "end")
    for i, (cmd, note) in enumerate(a["commands"]):
        y = ty + 92 + i * 44
        svg.text(tx + 24, y, "$", "mc")
        svg.text(tx + 48, y, cmd, "mx")
        svg.text(tx + 330, y, f"# {note}", "mc")
    return svg


def stack(t: Theme) -> Svg:
    rows = max(len(items) for _, items in STACK)
    pad, head, row = 40, 72, 44
    h = pad + head + rows * row + pad - 8
    svg = Svg(W, h, "Stack: " + "; ".join(f'{k}: {", ".join(v)}' for k, v in STACK), t)
    svg.card()
    col_w = (W - 2 * pad) / len(STACK)
    for c, (label, items) in enumerate(STACK):
        x = pad + c * col_w
        if c:
            svg.line(x - 0.5, pad, x - 0.5, h - pad + 8)
        tx = x + (0 if c == 0 else 28)
        svg.text(tx, pad + 22, label, "ml")
        right = x + col_w - (28 if c < len(STACK) - 1 else 0)
        for i, item in enumerate(items):
            y = pad + head + i * row
            svg.line(tx, y - row + 14, right, y - row + 14)
            svg.text(tx, y, f"{i + 1:02d}", "mc")
            svg.text(tx + 44, y, item, "mx")
    return svg


# ──────────────────────────────── main ────────────────────────────────
def write(name: str, svg: Svg) -> None:
    path = OUT / f"{name}-{svg.t.name}.svg"
    path.write_text(svg.render(), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KiB")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for t in THEMES:
        write("header", header(t))
        for key in SECTIONS:
            write(f"section-{key}", section(t, key))
        for p in WORK:
            write(f'work-{p["id"]}', work_wide(t, p) if p["layout"] == "wide" else work_half(t, p))
        write("oss-chatorbit", chatorbit(t))
        write("stack", stack(t))


if __name__ == "__main__":
    main()
