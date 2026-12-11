#!/usr/bin/env python3
"""Render the profile README's cards as SVG, in light and dark, in the jeeva.website style.

    python3 scripts/build.py

Writes assets/<name>-light.svg and assets/<name>-dark.svg. Fonts (Instrument Serif, Inter,
JetBrains Mono, all SIL OFL) are downloaded to scripts/.fonts on first run, then subset to the
glyphs each card uses and embedded as WOFF2, so the type renders on GitHub without network
access. Content mirrors portfolio-website/src/lib/projects.ts: update it there first, then here.

Requires: fonttools, brotli, pillow.
"""
from __future__ import annotations

import base64
import html
import io
import math
import pathlib
import urllib.request
import zipfile
from collections import defaultdict

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
MEDIA = ROOT / "scripts" / "media"
CACHE = ROOT / "scripts" / ".fonts"
W = 880  # card width; GitHub's README column is ~830-900px wide

# ── content (from portfolio-website/src/lib/projects.ts) ──────────────────────────────────

RECENT = [
    ("Dec 2026", "Released prisma-v8-codemod on npm: 2,000+ downloads in its first week"),
    ("Dec 2026", "Docs PR merged into Apache Polaris"),
    ("Dec 2026", "Transcript import merged into ClickHouse Loom (+4,100 lines)"),
    ("Dec 2026", "Lekt grounding gate: 58% → 95% fully grounded cards"),
    ("Jul 2026", "Finished SDE internship at Zevaras (production RAG)"),
    ("Feb 2026", "First prize, HCLTech Embedded Systems Hackathon"),
]
HERO_STATS = [
    ("−43%", "agent cost with Kenwise"),
    ("95%", "grounded cards in Lekt"),
    ("9", "merged PRs upstream (Apache, ClickHouse…)"),
    ("1st", "prize · HCLTech hackathon"),
]
LEKT = dict(
    num="01", kind="Full-stack · Web + Android · LLM pipeline", name="Lekt", icon="lekt-icon.svg",
    tagline="A daily research-paper feed whose AI summaries are checked against the paper before you see them.",
    badges=["Live in production", "Daily ingest on GitHub Actions", "Android release"],
    metrics=[("58→95%", "cards fully grounded after the verifier gate"),
             ("34→0%", "malformed cards in the live feed"),
             ("4–5×", "faster reads on Redis cache hit"),
             ("1.5s→0.35s", "page load after region co-location")],
    stack=["Python", "FastAPI", "PostgreSQL", "pgvector", "Redis", "Next.js", "TypeScript", "Docker"],
    links="lekt.jeeva.website  ·  github.com/jeeva-m-21/lekt  ·  Android APK",
)
KENWISE = dict(
    num="02", kind="Developer tool · MCP server + CLI · npm", name="Kenwise", icon="kenwise-icon.svg",
    tagline="Know the code your AI wrote. Folder notes that are verified against the code and flagged when they go stale.",
    badges=["Published on npm", "MIT licensed", "Works with Claude Code"],
    metrics=[("−43%", "agent cost across 17 tasks (95% CI −54% to −22%)"),
             ("53→15", "tool calls per orientation question"),
             ("204", "passing tests across 31 files"),
             ("4,407→631", "get_map tokens versus v0.1")],
    stack=["TypeScript", "MCP", "SQLite", "Zod", "Vitest", "Node.js"],
    links="kenwise.jeeva.website  ·  github.com/jeeva-m-21/kenwise  ·  npm i kenwise",
)
CODEMOD = dict(
    num="03", kind="Author & maintainer · npm", name="prisma-v8-codemod",
    tagline="Migrates Prisma 7 queries to Prisma 8’s new fluent ORM API, safely.",
    metrics=[("80%", "of real queries auto-rewritten (64 of 80, 7 codebases)"),
             ("11", "npm releases, latest v0.3.6"),
             ("17", "Prisma 7 → 8 query patterns supported")],
    practices=["Dry-run diffs by default", "Output type-checked in CI against Prisma 8",
               "Flags what it can’t rewrite, with file:line:column"],
    before=["const users = await prisma.user.findMany({", "  where: { active: true, age: { gt: 18 } },",
            "  select: { id: true, email: true },", "  orderBy: { createdAt: 'desc' },", "  take: 10,", "});"],
    after=["const users = await db.orm.public.User", "  .where({ active: true })",
           "  .where((u) => u.age.gt(18))", "  .select('id', 'email')",
           "  .orderBy((u) => u.createdAt.desc())", "  .limit(10)", "  .all();"],
)
HACKATHON = dict(
    pitch="A governed multi-agent pipeline that turns one JSON spec into production-style embedded C/C++ "
          "firmware, unit tests, quality reports and build artifacts.",
    stats=[("5", "specialised agents"), ("6", "MCU families, STM32 to TI"),
           ("12", "embedded docs grounding every generation"), ("1", "JSON spec in, firmware out")],
)
PROJECTS = [
    dict(slug="shopfront", title="Shopfront", kind="PostGIS + MCP directory",
         summary="Chennai local-business directory with natural-language spatial search: PostGIS retrieval, an LLM "
                 "reranker with a fail-open circuit breaker, and a stateless MCP server on the official MCP Registry.",
         metrics=[("234", "Vitest tests"), ("22 ms", "p50 retrieval"), ("κ 0.864", "annotator agreement")],
         stack=["TypeScript", "Next.js", "PostgreSQL", "MCP"]),
    dict(slug="eskf", title="Path Finder ESKF", kind="C++17 inertial navigation",
         summary="Zero-allocation 15-state Error-State Kalman Filter for IMU-only dead-reckoning under heavy sensor "
                 "degradation, evaluated across 50 trajectories (drones and pedestrians).",
         metrics=[("−63.7%", "ATE vs baseline"), ("78×", "real-time"), ("272", "unit + fuzz tests")],
         stack=["C++17", "Python"]),
    dict(slug="heatscape", title="HeatScape GCC", kind="Geospatial ML planner",
         summary="Urban heat-risk map and intervention planner for Greater Chennai: 100 m analytical grid, XGBoost "
                 "thermal scoring with TreeSHAP explanations, and a MapLibre scenario planner.",
         metrics=[("15 / 200", "zones / wards"), ("100 m", "grid resolution"), ("91", "backend tests")],
         stack=["TypeScript", "Next.js", "FastAPI", "PostgreSQL"]),
    dict(slug="researchos", title="ResearchOS", kind="DDD backend platform",
         summary="ML engineering platform: experiment tracking, block notebooks and hybrid search (vector + BM25 + "
                 "trigram fused with RRF) on one PostgreSQL + pgvector store with row-level security.",
         metrics=[("75+", "tests passing"), ("<100 ms", "p99 search target"), ("RRF", "hybrid ranking")],
         stack=["Python", "FastAPI", "pgvector", "Redis", "Kubernetes"]),
]
OSS = [
    ("apache/polaris", "Apache Software Foundation", "apache", 2137,
     [(6309, "docs: troubleshooting page for credential vending and authorization", 92, 6)]),
    ("ClickHouse/loom", "ClickHouse", "clickhouse", 304,
     [(2121, "ingest-transcript imports Claude and ChatGPT data exports", 4100, 202),
      (2049, "CLI import commands print help text for --org and --namespace", 28, 11),
      (2050, "CLI tracker, decisions and knowledge commands print help for --org", 20, 12)]),
    ("neomjs/neo", "neo.mjs", "neomjs", 3313,
     [(23519, "refactor(css): modernize legacy Apps and Examples CSS", 107, 135),
      (23532, "fix(covid): map N. Korea flag alias to the right asset", 81, 29)]),
    ("git-cola/git-cola", "git-cola", "git-cola", 2596,
     [(1664, "Clamp saved dialog geometry within desktop bounds", 116, 11)]),
    ("Paca-AI/paca", "Paca", "paca-ai", 2174,
     [(864, "feat(plugins): allow CGNAT addresses for listed private hosts", 150, 17)]),
    ("optiland/optiland", "Optiland", "optiland", 1118,
     [(1269, "feat(analysis): add ThermalFocusShift analysis", 515, 0)]),
]
EXPERIENCE = [
    dict(period="May 2026 – Jul 2026", org="Zevaras", role="Software Development Engineer Intern",
         where="Chennai", stat=("4", "retrieval stages in production"),
         points=["Built and deployed a FastAPI RAG platform over an internal legal knowledge base.",
                 "Combined dense vectors, BM25, Reciprocal Rank Fusion and a BGE cross-encoder reranker.",
                 "Provider interface swaps Amazon Nova, Claude and DeepSeek without touching app logic."],
         stack=["FastAPI", "PostgreSQL", "pgvector", "AWS Bedrock"]),
    dict(period="May 2025 – Jun 2025", org="IISc Bangalore", role="AI/ML Engineering Intern · M.S. Bobji Lab",
         where="Bangalore", stat=("78 ms", "on-device inference"),
         points=["Trained a 3.1M-parameter YOLOv8 Nano segmentation model on 4,812 annotated leaf polygons.",
                 "Reached 0.674 mAP@0.5 and cut inference to 78 ms on a Snapdragon 855 for drone crop monitoring."],
         stack=["PyTorch", "YOLOv8", "OpenCV", "Edge AI"]),
    dict(period="Expected Jun 2028", org="VIT Chennai", role="Integrated M.Tech in Software Engineering",
         where="Chennai", stat=("9.07", "CGPA out of 10"),
         points=["Merit Student Award, twice (2024–25).",
                 "Coordinator, Frontend Kickstart · ACM VIT Chapter, mentored undergraduates (2024)."],
         stack=[]),
]
SKILLS = [
    ("Languages", ["Python", "TypeScript", "C++17", "Java", "SQL"]),
    ("Backend & AI", ["FastAPI", "Next.js", "PyTorch", "MCP", "RAG & reranking"]),
    ("Data & Infra", ["PostgreSQL", "pgvector", "PostGIS", "Redis", "Docker", "Kubernetes"]),
    ("Quality", ["Vitest", "Playwright", "pytest", "GitHub Actions", "CodeQL"]),
]

# ── design tokens (jeeva.website globals.css, plus a GitHub-dark counterpart) ──────────────

THEMES = {
    "light": dict(bg="#ffffff", soft="#f7f7f8", ink="#0c0c0e", ink2="#26262b", muted="#5f6368",
                  faint="#8b9098", line="#e6e7ea", strong="#d3d5da", accent="#e5484d", accentsoft="#fdecec",
                  green="#12a05c", greensoft="#e9f7ef", blue="#3b5bff", bluesoft="#eef1ff", amber="#e5a93c",
                  purple="#8250df", inv="#ffffff", shadow="rgba(12,12,14,.16)"),
    "dark": dict(bg="#0d1117", soft="#151b23", ink="#f0f2f5", ink2="#d1d7e0", muted="#9198a1",
                 faint="#6e7681", line="#262c36", strong="#3d444d", accent="#ff6b6f", accentsoft="#2b171b",
                 green="#3fb950", greensoft="#0f2119", blue="#7a93ff", bluesoft="#1a2140", amber="#e5a93c",
                 purple="#ab7df8", inv="#0d1117", shadow="rgba(0,0,0,.55)"),
}

FONT_SRC = {
    "serif": ("InstrumentSerif-Regular.ttf",
              "https://github.com/google/fonts/raw/main/ofl/instrumentserif/InstrumentSerif-Regular.ttf", None),
    "serif-i": ("InstrumentSerif-Italic.ttf",
                "https://github.com/google/fonts/raw/main/ofl/instrumentserif/InstrumentSerif-Italic.ttf", None),
    "sans": ("Inter-Regular.ttf", "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip",
             "extras/ttf/Inter-Regular.ttf"),
    "sans-m": ("Inter-Medium.ttf", "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip",
               "extras/ttf/Inter-Medium.ttf"),
    "sans-sb": ("Inter-SemiBold.ttf", "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip",
                "extras/ttf/Inter-SemiBold.ttf"),
    "mono": ("JetBrainsMono-Regular.ttf",
             "https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip",
             "fonts/ttf/JetBrainsMono-Regular.ttf"),
    "mono-m": ("JetBrainsMono-Medium.ttf",
               "https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip",
               "fonts/ttf/JetBrainsMono-Medium.ttf"),
}
FALLBACK = {
    "serif": "Georgia,'Times New Roman',serif", "serif-i": "Georgia,serif",
    "sans": "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif",
    "mono": "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace",
}


def fetch_fonts() -> dict[str, pathlib.Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    zips: dict[str, zipfile.ZipFile] = {}
    paths = {}
    for key, (name, url, member) in FONT_SRC.items():
        dest = CACHE / name
        if not dest.exists():
            if member is None:
                dest.write_bytes(urllib.request.urlopen(url).read())
            else:
                if url not in zips:
                    zips[url] = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url).read()))
                dest.write_bytes(zips[url].read(member))
        paths[key] = dest
    return paths


class Face:
    def __init__(self, path: pathlib.Path):
        self.path = path
        tt = TTFont(path)
        self.cmap = tt.getBestCmap()
        self.hmtx = tt["hmtx"]
        self.upm = tt["head"].unitsPerEm

    def width(self, s: str, size: float) -> float:
        sp = self.cmap[32]
        return sum(self.hmtx[self.cmap.get(ord(c), sp)][0] for c in s) * size / self.upm


FACES: dict[str, Face] = {}
_woff_cache: dict[tuple, str] = {}


def woff2_b64(key: str, chars: set[str]) -> str:
    ck = (key, "".join(sorted(chars)))
    if ck not in _woff_cache:
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "calt", "cv11", "ss01", "case"]
        opts.hinting = False
        opts.desubroutinize = True
        opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]  # keep copyright + OFL licence notices
        font = TTFont(FACES[key].path)
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(chars) + " ")
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        _woff_cache[ck] = base64.b64encode(buf.getvalue()).decode()
    return _woff_cache[ck]


def media_uri(name: str) -> str:
    data = (MEDIA / name).read_bytes()
    mime = {"svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg"}[name.rsplit(".", 1)[1]]
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


# ── tiny SVG toolkit ─────────────────────────────────────────────────────────────────────

class Doc:
    def __init__(self, name: str, title: str, w: int = W):
        self.name, self.title, self.w = name, title, w
        self.used: dict[str, set[str]] = defaultdict(set)
        self.defs: list[str] = []
        self.body: list[str] = []

    def add(self, *parts: str):
        self.body.extend(parts)

    def write(self, h: float):
        h = math.ceil(h)
        css_fonts = []
        for key, chars in sorted(self.used.items()):
            fam = FALLBACK.get(key, FALLBACK.get(key.split("-")[0]))
            css_fonts.append(f"@font-face{{font-family:'jv-{key}';src:url(data:font/woff2;base64,"
                             f"{woff2_b64(key, chars)}) format('woff2')}}"
                             f".{key}{{font-family:'jv-{key}',{fam}}}")
        for theme, tok in THEMES.items():
            root = ";".join(f"--{k}:{v}" for k, v in tok.items())
            style = (f":root{{{root}}}" + "".join(css_fonts) + BASE_CSS)
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{h}" '
                   f'viewBox="0 0 {self.w} {h}" role="img" aria-labelledby="title">'
                   f'<title id="title">{esc(self.title)}</title><style>{style}</style>'
                   f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')
            (OUT / f"{self.name}-{theme}.svg").write_text(svg, encoding="utf-8")
        print(f"  {self.name:<14} {self.w}x{h}")


BASE_CSS = """
text{white-space:pre}
.sans{font-feature-settings:'cv11','ss01'}
.mono,.mono-m{font-variant-ligatures:none}
.fu{animation:fu .9s cubic-bezier(.22,1,.36,1) both}
@keyframes fu{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.fi{animation:fi 1.2s ease both}@keyframes fi{from{opacity:0}to{opacity:1}}
.grow{transform-box:fill-box;transform-origin:0 50%;animation:grow 1.1s cubic-bezier(.22,1,.36,1) both}
@keyframes grow{from{transform:scaleX(0)}to{transform:none}}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.35;transform:scale(.7)}}
.ring{transform-box:fill-box;transform-origin:center;animation:ring 1.8s ease-out infinite}
@keyframes ring{from{opacity:.55;transform:scale(1)}to{opacity:0;transform:scale(2.8)}}
.blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.dash{stroke-dasharray:3 5;animation:dash 1s linear infinite}@keyframes dash{to{stroke-dashoffset:-16}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

DOC: Doc


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def width(f: str, s: str, size: float) -> float:
    return FACES[f].width(s, size)


def T(x, y, s, f="sans", size=14, c="ink", anchor="start", ls=0.0, op=None) -> str:
    DOC.used[f].update(s)
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    o = f' opacity="{op}"' if op is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{f}" font-size="{size}" '
            f'style="fill:var(--{c})"{a}{l}{o}>{esc(s)}</text>')


def wrap(s: str, f: str, size: float, maxw: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        cand = f"{cur} {word}".strip()
        if cur and width(f, cand, size) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    return lines + ([cur] if cur else [])


def P(x, y, s, f="sans", size=14, maxw=400, lh=None, c="ink", anchor="start") -> tuple[str, int]:
    lh = lh or size * 1.55
    lines = wrap(s, f, size, maxw)
    return "".join(T(x, y + i * lh, ln, f, size, c, anchor) for i, ln in enumerate(lines)), len(lines)


def R(x, y, w, h, rx=0, fill="bg", stroke=None, sw=1, extra="") -> str:
    st = f"fill:var(--{fill})" if fill else "fill:none"
    if stroke:
        st += f";stroke:var(--{stroke});stroke-width:{sw}"
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{st}"{extra}/>'


def L(x1, y1, x2, y2, c="line", sw=1, extra="") -> str:
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'style="stroke:var(--{c});stroke-width:{sw}"{extra}/>')


def C(cx, cy, r, fill="ink", extra="") -> str:
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" style="fill:var(--{fill})"{extra}/>'


def G(content: str, delay: float = 0, cls: str = "fu") -> str:
    return f'<g class="{cls}" style="animation-delay:{delay:.2f}s">{content}</g>'


def eyebrow(x, y, label, num=None, c="muted") -> str:
    out = ""
    if num:
        out += T(x, y, num, "mono", 12, "faint", ls=0.6)
        x += width("mono", num, 12) + 0.6 * len(num) + 12
    return out + T(x, y, label.upper(), "mono", 12, c, ls=0.6)


def live_dot(cx, cy, c="green") -> str:
    return C(cx, cy, 4, c, ' class="ring"') + C(cx, cy, 4, c)


def chip(x, y, s, h=24) -> tuple[str, float]:
    w = width("mono", s, 11.5) + 20
    return R(x, y, w, h, h / 2, "soft", "line") + T(x + 10, y + h / 2 + 4, s, "mono", 11.5, "muted"), w


def chips(x, y, maxw, items, gap=6, delay=0.0) -> tuple[str, float]:
    out, cx, cy = [], x, y
    for i, s in enumerate(items):
        w = width("mono", s, 11.5) + 20
        if cx + w > x + maxw:
            cx, cy = x, cy + 24 + gap
        svg, w = chip(cx, cy, s)
        out.append(G(svg, delay + i * 0.04))
        cx += w + gap
    return "".join(out), (cy - y + 24) if items else 0


def metrics(x, y, w, items, vsize=28, lsize=12.5, pad=20, delay=0.0) -> tuple[str, float]:
    n = len(items)
    cw = w / n
    lh = lsize * 1.45
    nl = max(len(wrap(lab, "sans", lsize, cw - 2 * pad)) for _, lab in items)
    h = pad + vsize + 14 + nl * lh + pad - 6
    out = [R(x + .5, y + .5, w - 1, h - 1, 12, "bg", "line")]
    for i, (val, lab) in enumerate(items):
        cx = x + i * cw
        if i:
            out.append(L(cx, y + 1, cx, y + h - 1))
        body = T(cx + pad, y + pad + vsize * .82, val, "sans-sb", vsize, "ink", ls=-0.02 * vsize)
        body += P(cx + pad, y + pad + vsize + 14 + lsize * .2, lab, "sans", lsize, cw - 2 * pad, lh, "muted")[0]
        out.append(G(body, delay + i * 0.08))
    return "".join(out), h


def card_shell(h) -> str:
    return R(.5, .5, W - 1, h - 1, 16, "bg", "line")


def shadow_filter(fid="sh") -> str:
    return (f'<filter id="{fid}" x="-10%" y="-10%" width="120%" height="140%">'
            f'<feDropShadow dx="0" dy="18" stdDeviation="16" style="flood-color:var(--shadow)"/></filter>')


# ── cards ────────────────────────────────────────────────────────────────────────────────

def hero():
    global DOC
    DOC = d = Doc("hero", "Hi, I’m Jeeva. Software engineer in Chennai, India.")
    lx, rx, rw = 8, 516, 356
    # hairline grid fading out from the headline, as on jeeva.website
    d.defs.append('<pattern id="grid" width="44" height="44" patternUnits="userSpaceOnUse">'
                  '<path d="M44 0H0V44" fill="none" style="stroke:var(--line)" stroke-width="1"/></pattern>'
                  '<radialGradient id="gm" cx=".28" cy=".3" r=".62"><stop offset="0" stop-color="#fff"/>'
                  '<stop offset=".5" stop-color="#fff" stop-opacity=".45"/>'
                  '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    body = []
    body.append(G(T(lx, 62, "Software engineer · Chennai, India", "mono", 13, "muted"), 0))
    title = "Hi, I’m Jeeva."
    body.append(G(T(lx - 3, 158, title, "serif", 96, "ink", ls=-1.5), .08))
    tw = width("serif", title, 96) - 1.5 * len(title)
    body.append(G(R(lx + tw + 6, 92, 4, 70, 1, "accent", extra=' class="blink"'), .08))
    bio = ("I build backend and AI systems, and I care most about the part that comes after the demo: "
           "tests, evals and numbers that show the thing actually works.")
    svg, n = P(lx, 214, bio, "sans", 17, 460, 28, "ink2")
    body.append(G(svg, .2))
    y = 214 + (n - 1) * 28 + 44
    lately = ("Lately I’ve shipped Lekt, a research feed that fact-checks its own AI summaries, and Kenwise, "
              "an MCP tool that cut a coding agent’s cost by 43%. I maintain prisma-v8-codemod on npm.")
    svg, n2 = P(lx, y, lately, "sans", 15, 460, 24, "muted")
    body.append(G(svg, .26))
    y += (n2 - 1) * 24 + 44
    body.append(G(L(lx, y - 26, lx + 460, y - 26, "line")
                  + T(lx, y, "M.Tech Software Engineering · VIT Chennai · 9.07 CGPA", "mono", 12.5, "muted"), .32))
    left_bottom = y

    # "Recently" panel
    py, pad = 30, 24
    items, iy = [], py + 74
    for i, (date, text) in enumerate(RECENT):
        lines = wrap(text, "sans", 13.5, rw - pad - 48)
        it = C(rx + pad + 4, iy - 4, 3.5, "ink" if i else "accent")
        it += T(rx + pad + 22, iy, date, "mono", 11, "faint")
        it += "".join(T(rx + pad + 22, iy + 20 + k * 19, ln, "sans", 13.5, "ink") for k, ln in enumerate(lines))
        items.append(G(it, .35 + i * .08))
        iy += 20 + len(lines) * 19 + 16
    ph = iy - py + 2
    body.append(G(R(rx + .5, py + .5, rw - 1, ph - 1, 16, "soft", "line"), .25, "fi"))
    body.append(G(L(rx + pad + 4, py + 70, rx + pad + 4, iy - 34, "strong"), .3, "fi"))
    body.append(G(live_dot(rx + pad + 4, py + 37) + eyebrow(rx + pad + 22, py + 41, "Recently")
                  + T(rx + rw - pad, py + 41, "updated Dec 2026", "mono", 11, "faint", "end"), .25))
    body.extend(items)
    h = max(left_bottom + 40, py + ph + 10)
    d.defs.append(f'<mask id="mk"><rect width="{W}" height="{h}" fill="url(#gm)"/></mask>')
    d.add(f'<rect width="{W}" height="{h}" fill="url(#grid)" mask="url(#mk)"/>', *body)
    d.write(h)


def stats():
    global DOC
    DOC = d = Doc("stats", "−43% agent cost with Kenwise · 95% grounded cards in Lekt · 9 merged PRs upstream · "
                           "1st prize, HCLTech hackathon")
    svg, h = metrics(0, 0, W, HERO_STATS, vsize=38, lsize=13.5, pad=24, delay=.1)
    d.add(svg)
    d.write(h)


def section(num, label, title, sub):
    global DOC
    DOC = d = Doc(f"section-{num}", f"{label}: {title}")
    lines = wrap(sub, "sans", 14, 330)  # right-aligned, bottom line on the title's baseline
    sub_svg = "".join(T(W, 100 - 21 * (len(lines) - 1 - i), ln, "sans", 14, "muted", "end")
                      for i, ln in enumerate(lines))
    d.add(L(0, .5, W, .5, "line"),
          G(eyebrow(0, 46, label, num), 0),
          G(T(-2, 100, title, "serif", 46, "ink", ls=-.5), .08),
          G(sub_svg, .15))
    d.write(118)


def feature_head(p, y0=40) -> tuple[list[str], float]:
    out = [G(eyebrow(32, y0, p["kind"], p["num"]), 0)]
    if p.get("icon"):
        out.append(G(f'<image href="{media_uri(p["icon"])}" x="32" y="{y0 + 22}" width="64" height="64" '
                     f'style="border-radius:14px"/>', .05))
        tx = 112
    else:
        tx = 32
    out.append(G(T(tx - 2, y0 + 72, p["name"], "serif", 58, "ink", ls=-.8), .08))
    svg, n = P(tx, y0 + 104, p["tagline"], "sans", 17, 640, 25, "ink2")
    out.append(G(svg, .14))
    y = y0 + 104 + (n - 1) * 25
    if p.get("badges"):
        bx, by = tx, y + 34
        row = []
        for b in p["badges"]:
            row.append(live_dot(bx + 4, by - 4) + T(bx + 16, by, b, "sans", 13, "muted"))
            bx += 16 + width("sans", b, 13) + 22
        out.append(G("".join(row), .2))
        y = by
    return out, y


def browser_frame(x, y, w, h, url, img, img_ratio, fid="clipf") -> str:
    DOC.defs.append(shadow_filter())
    DOC.defs.append(f'<clipPath id="{fid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/></clipPath>'
                    f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">'
                    f'<stop offset="0" style="stop-color:var(--bg);stop-opacity:0"/>'
                    f'<stop offset="1" style="stop-color:var(--bg);stop-opacity:1"/></linearGradient>')
    bar = 36
    out = R(x, y, w, h, 12, "soft", extra=' filter="url(#sh)"')
    out += f'<g clip-path="url(#{fid})">'
    out += (f'<image href="{img}" x="{x}" y="{y + bar}" width="{w}" height="{w * img_ratio:.1f}" '
            f'preserveAspectRatio="xMidYMin slice"/>')
    out += f'<rect x="{x}" y="{y + h - 90}" width="{w}" height="90" fill="url(#fade)"/>'
    out += R(x, y, w, bar, 0, "soft") + L(x, y + bar, x + w, y + bar, "line")
    out += "".join(C(x + 18 + i * 16, y + bar / 2, 5, "strong") for i in range(3))
    out += T(x + 74, y + bar / 2 + 4, url, "mono", 11.5, "faint")
    out += "</g>" + R(x + .5, y + .5, w - 1, h - 1, 12, None, "strong")
    return out


def lekt():
    global DOC
    DOC = d = Doc("lekt", "Lekt: a daily research-paper feed whose AI summaries are checked against the paper.")
    body, y = feature_head(LEKT)
    svg, mh = metrics(32, y + 30, W - 64, LEKT["metrics"], delay=.25)
    body.append(svg)
    y += 30 + mh + 28
    fh = 360
    body.append(G(browser_frame(32, y, W - 64, fh, "lekt.jeeva.website/feed", media_uri("lekt-feed.jpg"),
                                900 / 1440), .45))
    y += fh + 28
    svg, ch = chips(32, y, W - 64, LEKT["stack"], delay=.55)
    body.append(svg)
    y += ch + 30
    body.append(G(T(32, y, "↗  " + LEKT["links"], "mono", 12, "muted"), .7))
    h = y + 30
    d.add(card_shell(h), *body)
    d.write(h)


def kenwise_chart(x, y, w) -> tuple[str, float]:
    h = 262
    out = [R(x, y, w, h, 12, "soft", "line")]
    # left: cost forest plot (17 tasks, mean −43%, 95% CI −54% to −22%)
    x0, pw = x + 28, 330
    px = lambda v: x0 + (v + 60) / 80 * pw  # noqa: E731
    out.append(T(x0, y + 34, "Agent cost vs. no Kenwise", "sans-sb", 14, "ink"))
    out.append(T(x0, y + 54, "all 17 tasks · dot = mean, bar = 95% interval", "sans", 12, "muted"))
    top, bot = y + 76, y + 214
    out.append(R(px(-60), top, px(0) - px(-60), bot - top, 0, "greensoft"))
    out.append(T(px(-60) + 8, top + 18, "cheaper", "sans", 11.5, "green"))
    for v in (-40, -20):
        out.append(L(px(v), top, px(v), bot, "line"))
    out.append(L(px(0), top, px(0), bot, "faint", 1.2))
    out.append(T(px(0) + 7, top + 18, "no Kenwise", "sans", 11.5, "muted"))
    cy = top + 82
    out.append(G(L(px(-54), cy, px(-22), cy, "ink", 2.5, ' class="grow"'), .5, "fi"))
    out.append(G(L(px(-54), cy - 8, px(-54), cy + 8, "ink", 2.5) + L(px(-22), cy - 8, px(-22), cy + 8, "ink", 2.5)
                 + f'<circle cx="{px(-43):.1f}" cy="{cy}" r="6.5" style="fill:var(--ink);stroke:var(--soft);'
                   f'stroke-width:2.5"/>' + T(px(-43), cy - 18, "−43%", "sans-sb", 16, "ink", "middle"), .7))
    out.append(L(x0, bot, x0 + pw, bot, "strong"))
    for v in (-60, -40, -20, 0, 20):
        out.append(T(px(v), bot + 20, f"{'+' if v > 0 else ('−' if v < 0 else '')}{abs(v)}%" if v else "0",
                     "mono", 11, "faint", "middle"))
    # right: tool calls per orientation question (mean of 18 runs)
    x1 = x + 420
    out.append(T(x1, y + 34, "Tool calls per orientation question", "sans-sb", 14, "ink"))
    out.append(T(x1, y + 54, "53 → 15 calls per question, mean of 18 runs", "sans", 12, "muted"))
    rows = [("list_dir", 36.6, 6.6), ("read_file", 12.6, 4.9), ("glob + grep", 4.1, 1.8), ("kenwise", None, 1.9)]
    bx, scale = x1 + 92, 250 / 40
    for i, (lab, wo, wi) in enumerate(rows):
        ry = y + 80 + i * 34
        out.append(T(bx - 10, ry + 15, lab, "mono", 11.5, "muted", "end"))
        if wo is not None:
            out.append(G(R(bx, ry, wo * scale, 12, 2, "strong", extra=' class="grow"')
                         + T(bx + wo * scale + 6, ry + 10, f"{wo}", "mono", 11, "muted"), .5 + i * .1, "fi"))
        else:
            out.append(T(bx + 4, ry + 10, "n/a", "mono", 11, "faint"))
        out.append(G(R(bx, ry + 15, wi * scale, 12, 2, "blue", extra=' class="grow"')
                     + T(bx + wi * scale + 6, ry + 25, f"{wi}", "mono", 11, "ink"), .6 + i * .1, "fi"))
    ly = y + h - 24
    out.append(R(x1 + 92, ly - 9, 12, 10, 2, "strong") + T(x1 + 110, ly, "without Kenwise", "sans", 12, "muted"))
    out.append(R(x1 + 230, ly - 9, 12, 10, 2, "blue") + T(x1 + 248, ly, "with Kenwise", "sans", 12, "muted"))
    return "".join(out), h


def kenwise():
    global DOC
    DOC = d = Doc("kenwise", "Kenwise: verified folder notes for AI coding agents. −43% agent cost.")
    body, y = feature_head(KENWISE)
    svg, mh = metrics(32, y + 30, W - 64, KENWISE["metrics"], delay=.25)
    body.append(svg)
    y += 30 + mh + 20
    svg, kh = kenwise_chart(32, y, W - 64)
    body.append(G(svg, .4))
    y += kh + 10
    body.append(T(W - 32, y + 10, "A/B on the documenso repo, 17 tasks × 3 runs per condition · bench/RESULTS.md",
                  "sans", 11, "faint", "end"))
    y += 36
    svg, ch = chips(32, y, W - 64, KENWISE["stack"], delay=.55)
    body.append(svg)
    y += ch + 30
    body.append(G(T(32, y, "↗  " + KENWISE["links"], "mono", 12, "muted"), .7))
    h = y + 30
    d.add(card_shell(h), *body)
    d.write(h)


def code_pane(x, y, w, title, lines, kind, delay, rows) -> tuple[str, float]:
    lh, top = 22, 44
    h = top + rows * lh + 18
    c, soft, sign = ("accent", "accentsoft", "−") if kind == "del" else ("green", "greensoft", "+")
    out = [R(x, y, w, h, 12, "soft", "line"), C(x + 20, y + 22, 4, c),
           T(x + 32, y + 26, title, "mono", 12, "muted"), L(x, y + 38, x + w, y + 38, "line")]
    for i, ln in enumerate(lines):
        ly = y + top + i * lh
        row = R(x + 1, ly, w - 2, lh, 0, soft) + T(x + 14, ly + 15, sign, "mono", 12.5, c)
        row += T(x + 34, ly + 15, ln, "mono", 12.5, "ink2")
        out.append(G(row, delay + i * .09))
    return "".join(out), h


def codemod():
    global DOC
    DOC = d = Doc("codemod", "prisma-v8-codemod: migrates Prisma 7 queries to Prisma 8’s fluent ORM API.")
    body, y = feature_head(CODEMOD)
    svg, mh = metrics(32, y + 30, W - 64, CODEMOD["metrics"], delay=.2)
    body.append(svg)
    y += 30 + mh + 24
    pw = (W - 64 - 16) / 2
    a, ah = code_pane(32, y, pw, "Prisma 7 · before", CODEMOD["before"], "del", .35, len(CODEMOD["after"]))
    b, bh = code_pane(32 + pw + 16, y, pw, "Prisma 8 · after", CODEMOD["after"], "add", .8, len(CODEMOD["after"]))
    body.append(a + b)
    y += max(ah, bh) + 30
    px = 32
    row = []
    for i, s in enumerate(CODEMOD["practices"]):
        row.append(T(px, y, "✓", "sans-sb", 13, "green") + T(px + 18, y, s, "sans", 13, "muted"))
        px += 18 + width("sans", s, 13) + 26
    body.append(G("".join(row), 1.2))
    y += 34
    body.append(G(T(32, y, "↗  npx prisma-v8-codemod  ·  github.com/jeeva-m-21/prisma-v8-codemod", "mono", 12,
                    "muted"), 1.3))
    h = y + 30
    d.add(card_shell(h), *body)
    d.write(h)


def hackathon():
    global DOC
    DOC = d = Doc("hackathon", "First prize, HCLTech Embedded Systems Hackathon: ForgeMCU Studio.")
    body = []
    body.append(G(C(48, 51, 16, "amber") + T(48, 56.5, "1", "sans-sb", 15, "bg", "middle")
                  + eyebrow(76, 56, "First prize · February 2026", c="ink"), 0))
    body.append(G(T(30, 124, "HCLTech Embedded Systems Hackathon", "serif", 44, "ink", ls=-.4), .08))
    body.append(G(T(32, 158, "ForgeMCU Studio", "sans-sb", 16, "ink"), .12))
    svg, n = P(32, 184, HACKATHON["pitch"], "sans", 15, W - 64, 23, "ink2")
    body.append(G(svg, .16))
    y = 184 + (n - 1) * 23 + 50

    # pipeline: spec → 5 agents → firmware
    nodes = ["JSON spec", "architecture", "code", "test", "quality", "build", "firmware + tests"]
    widths = [width("mono", s, 12) + 28 for s in nodes]
    gap = (W - 64 - sum(widths)) / (len(nodes) - 1)
    nh, ny = 38, y + 30
    xs, cx = [], 32.0
    for wv in widths:
        xs.append(cx)
        cx += wv + gap
    gx0, gx1 = xs[1] - 12, xs[5] + widths[5] + 12
    body.append(G(R(gx0, y - 4, gx1 - gx0, nh + 52, 12, "bluesoft", "blue", 1, ' stroke-dasharray="4 4"')
                  + T(gx0 + 14, y + 15, "5 AGENTS · LANGGRAPH · EVERY I/O VALIDATED OVER MCP", "mono", 10.5,
                      "blue", ls=.5), .25, "fi"))
    for i in range(len(nodes) - 1):
        x1, x2 = xs[i] + widths[i], xs[i + 1]
        body.append(G(L(x1 + 2, ny + nh / 2, x2 - 2, ny + nh / 2, "faint", 1.4, ' class="dash"'), .4, "fi"))
    for i, (s, xv, wv) in enumerate(zip(nodes, xs, widths)):
        end = i in (0, len(nodes) - 1)
        node = R(xv, ny, wv, nh, 9, "ink" if end else "bg", None if end else "strong")
        node += T(xv + wv / 2, ny + nh / 2 + 4, s, "mono", 12, "inv" if end else "ink", "middle")
        body.append(G(node, .3 + i * .07))
    # a packet travelling down the pipeline
    path = f"M{xs[0] + widths[0]},{ny + nh / 2} H{xs[-1]}"
    body.append(f'<circle r="3.5" style="fill:var(--accent)"><animateMotion dur="3.2s" repeatCount="indefinite" '
                f'path="{path}"/></circle>')
    y = ny + nh + 48
    svg, mh = metrics(32, y, W - 64, HACKATHON["stats"], vsize=30, lsize=12.5, delay=.6)
    body.append(svg)
    y += mh + 34
    body.append(G(T(32, y, "↗  github.com/jeeva-m-21/ForgeMCU  ·  Python · FastAPI · React · TypeScript · MCP",
                    "mono", 12, "muted"), .8))
    h = y + 30
    d.add(card_shell(h), *body)
    d.write(h)


def mini_cards():
    global DOC
    cw = 430
    pad = 26
    # same height for every card so the 2×2 grid lines up
    def layout(p):
        n = len(wrap(p["summary"], "sans", 13.5, cw - 2 * pad))
        return n

    maxlines = max(layout(p) for p in PROJECTS)
    for p in PROJECTS:
        DOC = d = Doc(f"proj-{p['slug']}", f"{p['title']}: {p['kind']}", cw)
        body = [G(eyebrow(pad, 38, p["kind"]), 0), G(T(pad - 1, 82, p["title"], "serif", 34, "ink", ls=-.4), .06)]
        svg, _ = P(pad, 112, p["summary"], "sans", 13.5, cw - 2 * pad, 20.5, "muted")
        body.append(G(svg, .12))
        y = 112 + (maxlines - 1) * 20.5 + 26
        mw = (cw - 2 * pad) / 3
        for i, (v, lab) in enumerate(p["metrics"]):
            mx = pad + i * mw
            body.append(G(T(mx, y + 20, v, "sans-sb", 20, "ink", ls=-.3) + T(mx, y + 40, lab, "sans", 11.5, "muted"),
                          .2 + i * .07))
        body.insert(0, L(pad, y - 6, cw - pad, y - 6, "line"))
        y += 62
        svg, ch = chips(pad, y, cw - 2 * pad, p["stack"], delay=.35)
        body.append(svg)
        h = y + 24 + pad
        d.add(R(.5, .5, cw - 1, h - 1, 16, "bg", "line"), *body)
        d.write(h)


def diff_blocks(x, y, add, dele) -> str:
    total = add + dele
    g = round(5 * add / total) if total else 0
    g = max(1, g) if add else 0
    r = 5 - g if dele else 0
    cols = ["green"] * g + ["accent"] * r + ["strong"] * (5 - g - r)
    return "".join(R(x + i * 10, y, 8, 8, 1.5, c) for i, c in enumerate(cols))


def oss():
    global DOC
    DOC = d = Doc("oss", "Merged upstream pull requests: Apache Polaris, ClickHouse Loom, neo.mjs, git-cola, "
                         "Paca, Optiland.")
    prs = [p for r in OSS for p in r[4]]
    stars = sum(r[3] for r in OSS)
    add, dele = sum(p[2] for p in prs), sum(p[3] for p in prs)
    head = [(str(len(prs)), "merged pull requests"), (str(len(OSS)), "upstream projects"),
            (f"{stars / 1000:.1f}k", "combined stars"), (f"+{add:,}", f"lines added, −{dele} removed")]
    svg, mh = metrics(0, 0, W, head, vsize=32, lsize=13, pad=22, delay=.05)
    body = [svg]
    y = mh + 20
    list_top = y
    rows = []
    y += 10
    k = 0
    for repo, org, logo, st, items in OSS:
        d.defs.append(f'<clipPath id="lg-{logo}"><rect x="26" y="{y + 4}" width="28" height="28" rx="7"/></clipPath>')
        r = (f'<image href="{media_uri(f"oss-{logo}.png")}" x="26" y="{y + 4}" width="28" height="28" '
             f'clip-path="url(#lg-{logo})"/>')
        r += T(68, y + 23, repo, "mono-m", 13.5, "ink") + T(68 + width("mono-m", repo, 13.5) + 12, y + 23, org,
                                                           "sans", 12.5, "faint")
        r += T(W - 26, y + 23, f"★ {st:,}", "mono", 12, "muted", "end")
        rows.append(G(r, .2 + k * .06))
        k += 1
        y += 40
        for num, title, a, dl in items:
            maxw = W - 68 - 32 - 250
            t = title
            while width("sans", t, 13.5) > maxw:
                t = t[:-2].rstrip() + "…"
                t = t[:-1] if t.endswith("……") else t
            r = merge_icon(70, y + 2) + T(90, y + 14, f"#{num}", "mono", 12, "faint")
            r += T(90 + 58, y + 14, t, "sans", 13.5, "ink2")
            r += T(W - 140, y + 14, f"+{a:,}", "mono", 12, "green", "end")
            r += T(W - 88, y + 14, f"−{dl:,}", "mono", 12, "accent", "end")
            r += diff_blocks(W - 76, y + 6, a, dl)
            rows.append(G(r, .2 + k * .06))
            k += 1
            y += 28
        y += 12
    body.append(R(.5, list_top + .5, W - 1, y - list_top - 1, 16, "bg", "line"))
    body.extend(rows)
    d.add(*body)
    d.write(y + 2)


def merge_icon(x, y) -> str:
    s = "stroke:var(--purple);stroke-width:1.6;fill:none"
    return (f'<g style="{s}"><circle cx="{x + 3}" cy="{y + 2}" r="2"/><circle cx="{x + 3}" cy="{y + 12}" r="2"/>'
            f'<circle cx="{x + 11}" cy="{y + 7}" r="2"/><path d="M{x + 3} {y + 4}V{y + 10}"/>'
            f'<path d="M{x + 3} {y + 4}C{x + 3} {y + 7} {x + 6} {y + 7} {x + 9} {y + 7}"/></g>')


def experience():
    global DOC
    DOC = d = Doc("experience", "Experience: Zevaras, IISc Bangalore; education: VIT Chennai.")
    body, y = [], 16
    lx, tx, sx = 14, 48, W - 8
    first = y
    for i, e in enumerate(EXPERIENCE):
        dl = .1 + i * .15
        blk = C(lx, y + 10, 5, "accent" if i == 0 else "ink")
        blk += T(tx, y + 15, e["period"], "mono", 12, "muted")
        blk += T(tx - 1, y + 56, e["org"], "serif", 36, "ink", ls=-.4)
        blk += T(tx, y + 82, e["role"], "sans-m", 14.5, "ink2")
        blk += T(tx + width("sans-m", e["role"], 14.5) + 10, y + 82, "· " + e["where"], "sans", 14.5, "faint")
        blk += T(sx, y + 52, e["stat"][0], "sans-sb", 34, "ink", "end", -.6)
        blk += T(sx, y + 74, e["stat"][1], "sans", 12.5, "muted", "end")
        yy = y + 112
        for pt in e["points"]:
            lines = wrap(pt, "sans", 14, 640)
            blk += R(tx, yy - 8, 6, 1.5, 0, "faint")
            blk += "".join(T(tx + 16, yy + j * 21, ln, "sans", 14, "muted") for j, ln in enumerate(lines))
            yy += len(lines) * 21 + 6
        body.append(G(blk, dl))
        if e["stack"]:
            svg, ch = chips(tx, yy + 4, 640, e["stack"], delay=dl + .1)
            body.append(svg)
            yy += ch + 10
        last_dot = y + 10
        y = yy + 34
        if i < len(EXPERIENCE) - 1:
            body.append(L(tx, y - 18, W, y - 18, "line"))
    body.insert(0, L(lx, first + 10, lx, last_dot, "strong", 1.5))
    d.add(*body)
    d.write(y - 44)


def toolkit():
    global DOC
    DOC = d = Doc("toolkit", "Toolkit: " + "; ".join(f"{h}: {', '.join(i)}" for h, i in SKILLS))
    cw = W / 4
    body, h = [], 0
    for c, (head, items) in enumerate(SKILLS):
        x = c * cw
        if c:
            body.append(L(x, 0, x, 62 + 5 * 30 + 6, "line"))
        px = x + (0 if c == 0 else 24)
        body.append(G(eyebrow(px, 24, head), c * .08))
        for i, it in enumerate(items):
            iy = 62 + i * 30
            body.append(G(R(px, iy - 8, 6, 6, 1.5, "strong") + T(px + 16, iy, it, "sans", 15, "ink"),
                          .15 + c * .08 + i * .04))
            h = max(h, iy)
    d.add(*body)
    d.write(h + 16)


def contact():
    global DOC
    DOC = d = Doc("contact", "Say hello. Email is the best way to reach me: jeeva4772@gmail.com")
    h = 260
    d.defs.append('<pattern id="grid2" width="44" height="44" patternUnits="userSpaceOnUse">'
                  '<path d="M44 0H0V44" fill="none" style="stroke:var(--line)" stroke-width="1"/></pattern>'
                  '<radialGradient id="gm2" cx=".85" cy=".5" r=".55"><stop offset="0" stop-color="#fff"/>'
                  f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                  f'<mask id="mk2"><rect width="{W}" height="{h}" fill="url(#gm2)"/></mask>'
                  f'<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="16"/></clipPath>')
    body = [R(.5, .5, W - 1, h - 1, 16, "soft", "line"),
            f'<g clip-path="url(#cc)"><rect width="{W}" height="{h}" fill="url(#grid2)" mask="url(#mk2)"/></g>',
            G(eyebrow(36, 52, "Contact", "05"), 0),
            G(T(34, 128, "Say hello.", "serif", 72, "ink", ls=-1), .08)]
    svg, n = P(36, 170, "I’m always happy to talk about backend, AI infrastructure and developer tools. "
                        "Email is the best way to reach me.", "sans", 16, 470, 25, "ink2")
    body.append(G(svg, .16))
    mail = "jeeva4772@gmail.com"
    body.append(G(T(36, 170 + n * 25 + 18, mail, "mono-m", 15, "ink")
                  + L(36, 170 + n * 25 + 24, 36 + width("mono-m", mail, 15), 170 + n * 25 + 24, "ink", 1.2), .24))
    # signature mark on the right: the "J." monogram, set in the display serif
    body.append(G(T(W - 70, 200, "J", "serif-i", 190, "ink", "end", op=.9)
                  + C(W - 58, 190, 9, "accent", ' class="pulse"'), .2, "fi"))
    d.add(*body)
    d.write(h)


def button(name, label, primary=False):
    global DOC
    w = math.ceil(width("sans-m", label, 14) + 36)
    DOC = d = Doc(f"btn-{name}", label, w)
    fill, stroke, c = ("ink", None, "inv") if primary else ("bg", "strong", "ink")
    d.add(R(.5, .5, w - 1, 39, 9, fill, stroke), T(w / 2, 25, label, "sans-m", 14, c, "middle"))
    d.write(41)


def footer():
    global DOC
    DOC = d = Doc("footer", "jeeva.website")
    d.add(L(0, .5, W, .5, "line"),
          T(0, 40, "Jeeva M", "serif", 22, "ink"),
          T(W, 38, "jeeva.website  ·  Chennai, India  ·  built from the same design system as the site",
            "mono", 11.5, "faint", "end"))
    d.write(56)


def main():
    OUT.mkdir(exist_ok=True)
    for k, p in fetch_fonts().items():
        FACES[k] = Face(p)
    print("rendering →", OUT)
    hero()
    stats()
    section("01", "Selected work", "Things I’ve shipped", "Each one runs in production or on npm, with the numbers "
                                                          "that show it works.")
    lekt()
    kenwise()
    codemod()
    hackathon()
    mini_cards()
    section("02", "Open source", "Merged upstream", "Fixes and features accepted by maintainers at Apache, "
                                                    "ClickHouse and others.")
    oss()
    section("03", "Experience", "Where I’ve worked", "Internships in production RAG and edge computer vision.")
    experience()
    section("04", "Toolkit", "What I reach for", "Chosen per problem; these are the defaults.")
    toolkit()
    contact()
    button("site", "jeeva.website ↗", primary=True)
    button("resume", "Résumé ↗")
    button("linkedin", "LinkedIn ↗")
    button("email", "Email ↗")
    footer()


if __name__ == "__main__":
    main()
