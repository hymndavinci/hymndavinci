#!/usr/bin/env python3
"""
OLED Monochrome GitHub Profile SVG generator for @hymndavinci.

Generates adaptive Dark & Light mode SVGs served directly from the repo
(zero third-party stat servers, zero external font dependencies):
  - assets/hero-dark.svg
  - assets/hero-light.svg
  - assets/activity-dark.svg
  - assets/activity-light.svg

Env vars:
  GITHUB_LOGIN  - GitHub username (default: hymndavinci)
  GITHUB_TOKEN  - GitHub API token for GraphQL contribution telemetry
  AVATAR_PATH   - Path to avatar image (default: assets/avatar.jpg)
"""

from __future__ import annotations

import base64
import io
import os
import sys
from datetime import datetime, timezone, timedelta
from xml.sax.saxutils import escape as xml_escape

import requests
from PIL import Image

LOGIN = os.environ.get("GITHUB_LOGIN", "hymndavinci")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
AVATAR_PATH = os.environ.get("AVATAR_PATH", "assets/avatar.jpg")

WIB = timezone(timedelta(hours=7))

# Profile metadata
DISPLAY_NAME = "bintang"
HANDLE = f"@{LOGIN}"
LOCATION = "PURBALINGGA, ID (UTC+7)"
TAGLINE = "Web developer building self-hosted infrastructure, AI gateways & dark-mode tools."
SUBLINE = "Focus: Discord automation · LLM routing · Android internals · monochrome UI"
CHIPS = [
    ("TypeScript", 84),
    ("Next.js", 66),
    ("React 19", 72),
    ("Node.js", 66),
    ("PostgreSQL", 84),
    ("Linux", 54),
]

SANS_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO_FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Monaco, Consolas, monospace"

THEMES = {
    "dark": {
        "bg": "#0a0a0a",
        "surface_bar": "#050505",
        "surface_footer": "#070707",
        "border": "#222222",
        "divider": "#1c1c1c",
        "ink_primary": "#fafafa",
        "ink_secondary": "#a1a1aa",
        "ink_muted": "#71717a",
        "dot_grid": "#ffffff",
        "dot_opacity": "0.08",
        "live": "#22c55e",
        "chip_bg": "#121214",
        "chip_border": "#26262a",
        "chip_text": "#d4d4d8",
        "avatar_border": "#2e2e32",
        "heat": {
            "NONE": "#141417",
            "FIRST_QUARTILE": "#1e2e4d",
            "SECOND_QUARTILE": "#35538c",
            "THIRD_QUARTILE": "#6fa0ff",
            "FOURTH_QUARTILE": "#fafafa",
        },
        "heat_stroke": "#1d1d21",
    },
    "light": {
        "bg": "#ffffff",
        "surface_bar": "#fafafa",
        "surface_footer": "#fafafa",
        "border": "#e4e4e7",
        "divider": "#e4e4e7",
        "ink_primary": "#09090b",
        "ink_secondary": "#52525b",
        "ink_muted": "#71717a",
        "dot_grid": "#09090b",
        "dot_opacity": "0.09",
        "live": "#16a34a",
        "chip_bg": "#f4f4f5",
        "chip_border": "#e4e4e7",
        "chip_text": "#27272a",
        "avatar_border": "#d4d4d8",
        "heat": {
            "NONE": "#f1f1f4",
            "FIRST_QUARTILE": "#c8dafc",
            "SECOND_QUARTILE": "#7aa8ff",
            "THIRD_QUARTILE": "#2563eb",
            "FOURTH_QUARTILE": "#09090b",
        },
        "heat_stroke": "#e4e4e7",
    },
}

MONTH_ABBR = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
              "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def encode_avatar(path: str, size: int = 240) -> str | None:
    if not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side))
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=86, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def fetch_contributions(login: str, token: str) -> dict:
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required to fetch GraphQL contribution telemetry.")

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                contributionLevel
                date
              }
            }
          }
        }
      }
    }
    """
    resp = requests.post(
        "https://api.github.com/graphql",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        json={"query": query, "variables": {"login": login}},
        timeout=20,
    )
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("errors"):
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")

    user = (payload.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"User {login!r} not found")

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    all_days = [d for w in weeks for d in w["contributionDays"]]

    active_days = sum(1 for d in all_days if d["contributionCount"] > 0)
    peak_day = max((d["contributionCount"] for d in all_days), default=0)

    longest_streak = 0
    cur = 0
    for d in all_days:
        if d["contributionCount"] > 0:
            cur += 1
            if cur > longest_streak:
                longest_streak = cur
        else:
            cur = 0

    return {
        "total": int(cal["totalContributions"]),
        "weeks": weeks,
        "active_days": active_days,
        "longest_streak": longest_streak,
        "peak_day": peak_day,
    }


def build_hero_svg(theme_name: str, stats: dict, avatar_uri: str | None, synced_str: str) -> str:
    t = THEMES[theme_name]
    W, H = 900, 268
    TOP_H = 38
    FOOTER_Y = 200

    # Chips layout
    chip_parts = []
    cx = 172
    cy = 160
    for label, cw in CHIPS:
        chip_parts.append(
            f'<rect x="{cx}" y="{cy}" width="{cw}" height="22" rx="4" '
            f'fill="{t["chip_bg"]}" stroke="{t["chip_border"]}" stroke-width="1" />'
            f'<text x="{cx + cw / 2:.1f}" y="{cy + 14.5:.1f}" text-anchor="middle" '
            f'class="chip">{xml_escape(label)}</text>'
        )
        cx += cw + 8
    chips_svg = "\n    ".join(chip_parts)

    # Avatar block
    if avatar_uri:
        avatar_svg = f"""
    <g clip-path="url(#avatarClip)">
      <image href="{avatar_uri}" x="24" y="58" width="122" height="122" preserveAspectRatio="xMidYMid slice" />
    </g>
    <rect x="24" y="58" width="122" height="122" rx="8" fill="none" stroke="{t['avatar_border']}" stroke-width="1" />"""
    else:
        avatar_svg = f"""
    <rect x="24" y="58" width="122" height="122" rx="8" fill="{t['chip_bg']}" stroke="{t['avatar_border']}" stroke-width="1" />
    <text x="85" y="128" text-anchor="middle" class="name">{xml_escape(DISPLAY_NAME[0].upper())}</text>"""

    # Bottom 4-column ledger
    ledger_items = [
        ("ACTIVE BUILD", "bunny · Discord Infra", True),
        ("CONTRIBUTIONS (52W)", f"{stats['total']:,}", False),
        ("BEST STREAK", f"{stats['longest_streak']} days ({stats['active_days']}d active)", False),
        ("PORTFOLIO", "hymndavinci.my.id", False),
    ]
    cell_w = W / 4
    ledger_parts = []
    for i, (k, v, has_dot) in enumerate(ledger_items):
        lx = i * cell_w
        if i > 0:
            ledger_parts.append(
                f'<line x1="{lx:.1f}" y1="{FOOTER_Y}" x2="{lx:.1f}" y2="{H}" stroke="{t["divider"]}" stroke-width="1" />'
            )
        pad_x = lx + 24
        ledger_parts.append(
            f'<text x="{pad_x:.1f}" y="{FOOTER_Y + 24}" class="k">{xml_escape(k)}</text>'
        )
        if has_dot:
            ledger_parts.append(
                f'<circle cx="{pad_x + 4:.1f}" cy="{FOOTER_Y + 42.5}" r="3.5" fill="{t["live"]}" />'
                f'<text x="{pad_x + 14:.1f}" y="{FOOTER_Y + 47}" class="v">{xml_escape(v)}</text>'
            )
        else:
            ledger_parts.append(
                f'<text x="{pad_x:.1f}" y="{FOOTER_Y + 47}" class="v">{xml_escape(v)}</text>'
            )
    ledger_svg = "\n    ".join(ledger_parts)

    return f"""<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="shellClip">
      <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" />
    </clipPath>
    <clipPath id="avatarClip">
      <rect x="24" y="58" width="122" height="122" rx="8" />
    </clipPath>
    <pattern id="dotGrid" x="0" y="0" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['dot_grid']}" fill-opacity="{t['dot_opacity']}" />
    </pattern>
    <linearGradient id="gridFade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="white" stop-opacity="0" />
      <stop offset="55%" stop-color="white" stop-opacity="0.55" />
      <stop offset="100%" stop-color="white" stop-opacity="1" />
    </linearGradient>
    <mask id="gridMask">
      <rect x="520" y="{TOP_H}" width="380" height="{FOOTER_Y - TOP_H}" fill="url(#gridFade)" />
    </mask>
    <style>
      .bar {{ font-family: {MONO_FONT}; font-size: 10.5px; font-weight: 500; letter-spacing: 0.08em; fill: {t['ink_secondary']}; }}
      .bar-muted {{ font-family: {MONO_FONT}; font-size: 10.5px; font-weight: 500; letter-spacing: 0.06em; fill: {t['ink_muted']}; }}
      .name {{ font-family: {SANS_FONT}; font-size: 31px; font-weight: 700; letter-spacing: -0.03em; fill: {t['ink_primary']}; }}
      .handle {{ font-family: {MONO_FONT}; font-size: 14.5px; font-weight: 400; letter-spacing: 0; fill: {t['ink_muted']}; }}
      .tagline {{ font-family: {SANS_FONT}; font-size: 14.5px; font-weight: 400; fill: {t['ink_secondary']}; }}
      .subline {{ font-family: {MONO_FONT}; font-size: 11.5px; font-weight: 400; fill: {t['ink_muted']}; }}
      .chip {{ font-family: {MONO_FONT}; font-size: 11px; font-weight: 500; fill: {t['chip_text']}; }}
      .k {{ font-family: {MONO_FONT}; font-size: 9.5px; font-weight: 600; letter-spacing: 0.09em; fill: {t['ink_muted']}; }}
      .v {{ font-family: {SANS_FONT}; font-size: 14px; font-weight: 600; letter-spacing: -0.01em; fill: {t['ink_primary']}; }}
      .pulse {{ animation: livePulse 2.4s ease-out infinite; transform-origin: 29px 19px; }}
      @keyframes livePulse {{
        0% {{ opacity: 0.55; r: 3.5px; }}
        70% {{ opacity: 0; r: 8.5px; }}
        100% {{ opacity: 0; r: 8.5px; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse {{ animation: none; opacity: 0; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#shellClip)">
    <!-- Base canvas -->
    <rect x="0" y="0" width="{W}" height="{H}" fill="{t['bg']}" />
    <!-- Top telemetry strip -->
    <rect x="0" y="0" width="{W}" height="{TOP_H}" fill="{t['surface_bar']}" />
    <line x1="0" y1="{TOP_H}" x2="{W}" y2="{TOP_H}" stroke="{t['divider']}" stroke-width="1" />
    <!-- Right architectural micro-grid -->
    <rect x="520" y="{TOP_H}" width="380" height="{FOOTER_Y - TOP_H}" fill="url(#dotGrid)" mask="url(#gridMask)" />
    <!-- Bottom ledger strip -->
    <rect x="0" y="{FOOTER_Y}" width="{W}" height="{H - FOOTER_Y}" fill="{t['surface_footer']}" />
    <line x1="0" y1="{FOOTER_Y}" x2="{W}" y2="{FOOTER_Y}" stroke="{t['divider']}" stroke-width="1" />

    <!-- Top bar content -->
    <circle cx="29" cy="19.5" r="3.5" fill="{t['live']}" class="pulse" />
    <circle cx="29" cy="19.5" r="3.5" fill="{t['live']}" />
    <text x="43" y="23" class="bar">ONLINE <tspan fill="{t['ink_muted']}">·</tspan> {xml_escape(LOCATION)}</text>
    <text x="{W - 24}" y="23" text-anchor="end" class="bar-muted">HYMNDAVINCI // SYNCED {xml_escape(synced_str)}</text>

    <!-- Portrait -->
    {avatar_svg}

    <!-- Identity copy -->
    <text x="172" y="90" class="name">{xml_escape(DISPLAY_NAME)}<tspan dx="11" class="handle">{xml_escape(HANDLE)}</tspan></text>
    <text x="172" y="120" class="tagline">{xml_escape(TAGLINE)}</text>
    <text x="172" y="143" class="subline">{xml_escape(SUBLINE)}</text>

    <!-- Stack chips -->
    {chips_svg}

    <!-- Bottom 4-column telemetry ledger -->
    {ledger_svg}
  </g>

  <!-- Crisp outer hairline border -->
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def build_activity_svg(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    W, H = 900, 224
    HDR_H = 58
    weeks = stats["weeks"][-53:]
    n_weeks = len(weeks)

    # Heatmap geometry (53 cols flush from x=58 to x=876)
    grid_x = 58.0
    grid_y = 88.0
    cell_w = 12.0
    cell_h = 11.0
    pitch_x = (876.0 - grid_x - cell_w) / max(1, n_weeks - 1)
    pitch_y = 14.2

    # Percentile-calibrated intensity thresholds so single-day outliers don't flatten the matrix
    nonzero = sorted(
        d["contributionCount"]
        for w in weeks
        for d in w["contributionDays"]
        if d["contributionCount"] > 0
    )
    if nonzero:
        t1 = max(2, nonzero[int(len(nonzero) * 0.40)])
        t2 = max(t1 + 1, nonzero[int(len(nonzero) * 0.72)])
        t3 = max(t2 + 1, nonzero[int(len(nonzero) * 0.90)])
    else:
        t1, t2, t3 = 2, 4, 8

    def level_for(count: int) -> str:
        if count <= 0:
            return "NONE"
        if count <= t1:
            return "FIRST_QUARTILE"
        if count <= t2:
            return "SECOND_QUARTILE"
        if count <= t3:
            return "THIRD_QUARTILE"
        return "FOURTH_QUARTILE"

    # Month labels along top of heatmap
    month_parts = []
    last_month = None
    last_label_x = -999.0
    for wi, week in enumerate(weeks):
        days = week["contributionDays"]
        if not days:
            continue
        first_date = days[0]["date"]
        m_idx = int(first_date[5:7]) - 1
        if m_idx != last_month:
            x = grid_x + wi * pitch_x
            if x - last_label_x >= 38:
                month_parts.append(
                    f'<text x="{x:.1f}" y="78" class="axis">{MONTH_ABBR[m_idx]}</text>'
                )
                last_label_x = x
            last_month = m_idx
    months_svg = "\n    ".join(month_parts)

    # Day axis labels (Mon, Wed, Fri -> weekday indices 1, 3, 5 in Sunday-start GitHub calendar)
    day_labels = [(1, "MON"), (3, "WED"), (5, "FRI")]
    day_axis_svg = "\n    ".join(
        f'<text x="24" y="{grid_y + idx * pitch_y + 9:.1f}" class="axis">{lbl}</text>'
        for idx, lbl in day_labels
    )

    # Cells
    cells = []
    for wi, week in enumerate(weeks):
        x = grid_x + wi * pitch_x
        for di, day in enumerate(week["contributionDays"]):
            y = grid_y + di * pitch_y
            lvl = level_for(day.get("contributionCount", 0))
            fill = t["heat"][lvl]
            stroke_attr = f' stroke="{t["heat_stroke"]}" stroke-width="0.75"' if lvl == "NONE" else ""
            cells.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_w}" height="{cell_h}" rx="2.2" '
                f'fill="{fill}"{stroke_attr} />'
            )
    cells_svg = "\n    ".join(cells)

    # Header KPI blocks (right-aligned zone x=508..876)
    kpis = [
        ("TOTAL", f"{stats['total']:,}"),
        ("ACTIVE DAYS", f"{stats['active_days']}d"),
        ("BEST STREAK", f"{stats['longest_streak']}d"),
        ("PEAK DAY", f"{stats['peak_day']}"),
    ]
    kpi_x_start = 508
    kpi_step = 94
    kpi_parts = []
    for i, (lbl, val) in enumerate(kpis):
        kx = kpi_x_start + i * kpi_step
        kpi_parts.append(
            f'<line x1="{kx - 14}" y1="14" x2="{kx - 14}" y2="{HDR_H - 14}" stroke="{t["divider"]}" stroke-width="1" />'
            f'<text x="{kx}" y="24" class="k">{xml_escape(lbl)}</text>'
            f'<text x="{kx}" y="44" class="kpi">{xml_escape(val)}</text>'
        )
    kpis_svg = "\n    ".join(kpi_parts)

    # Legend (bottom right, flush to x=876)
    levels_order = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    leg_y = 197
    more_x = 876
    leg_x_start = more_x - 36 - len(levels_order) * 15
    legend_parts = [
        f'<text x="{leg_x_start - 10}" y="{leg_y + 9}" text-anchor="end" class="foot">LESS</text>'
    ]
    for i, lvl in enumerate(levels_order):
        lx = leg_x_start + i * 15
        stroke_attr = f' stroke="{t["heat_stroke"]}" stroke-width="0.75"' if lvl == "NONE" else ""
        legend_parts.append(
            f'<rect x="{lx}" y="{leg_y}" width="10.5" height="10.5" rx="2" fill="{t["heat"][lvl]}"{stroke_attr} />'
        )
    legend_parts.append(
        f'<text x="{more_x}" y="{leg_y + 9}" text-anchor="end" class="foot">MORE</text>'
    )
    legend_svg = "\n    ".join(legend_parts)

    return f"""<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="actClip">
      <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" />
    </clipPath>
    <style>
      .title {{ font-family: {MONO_FONT}; font-size: 11px; font-weight: 700; letter-spacing: 0.09em; fill: {t['ink_primary']}; }}
      .sub {{ font-family: {SANS_FONT}; font-size: 11.5px; font-weight: 400; fill: {t['ink_muted']}; }}
      .k {{ font-family: {MONO_FONT}; font-size: 9px; font-weight: 600; letter-spacing: 0.09em; fill: {t['ink_muted']}; }}
      .kpi {{ font-family: {MONO_FONT}; font-size: 15.5px; font-weight: 700; fill: {t['ink_primary']}; }}
      .axis {{ font-family: {MONO_FONT}; font-size: 9px; font-weight: 500; letter-spacing: 0.05em; fill: {t['ink_muted']}; }}
      .foot {{ font-family: {MONO_FONT}; font-size: 9px; font-weight: 500; letter-spacing: 0.07em; fill: {t['ink_muted']}; }}
    </style>
  </defs>

  <g clip-path="url(#actClip)">
    <rect x="0" y="0" width="{W}" height="{H}" fill="{t['bg']}" />
    <rect x="0" y="0" width="{W}" height="{HDR_H}" fill="{t['surface_bar']}" />
    <line x1="0" y1="{HDR_H}" x2="{W}" y2="{HDR_H}" stroke="{t['divider']}" stroke-width="1" />

    <!-- Header title -->
    <text x="24" y="25" class="title">ACTIVITY TELEMETRY</text>
    <text x="24" y="43" class="sub">Rolling 52-week GitHub contribution matrix · refreshed daily</text>

    <!-- Header KPI strip -->
    {kpis_svg}

    <!-- Heatmap -->
    {months_svg}
    {day_axis_svg}
    {cells_svg}

    <!-- Footer metadata + legend -->
    <text x="24" y="206" class="foot">PUBLIC + PRIVATE CONTRIBUTIONS · GITHUB GRAPHQL ({n_weeks} WEEKS)</text>
    {legend_svg}
  </g>

  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def generate_hero(out_path: str = "assets/profile.svg", theme: str = "dark") -> dict:
    stats = fetch_contributions(LOGIN, TOKEN)
    avatar_uri = encode_avatar(AVATAR_PATH)
    now_wib = datetime.now(WIB)
    synced_str = now_wib.strftime("%b %d, %Y").upper()

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(build_hero_svg(theme, stats, avatar_uri, synced_str))
    print(
        f"wrote {out_path} ({theme}) | "
        f"total={stats['total']} active={stats['active_days']}d "
        f"streak={stats['longest_streak']}d peak={stats['peak_day']}"
    )
    return stats


def generate_activities(
    dark_path: str = "assets/radar-langs.svg",
    light_path: str = "assets/radar-focus.svg",
) -> dict:
    stats = fetch_contributions(LOGIN, TOKEN)
    for path, theme in ((dark_path, "dark"), (light_path, "light")):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(build_activity_svg(theme, stats))
    print(
        f"wrote {dark_path} (dark), {light_path} (light) | "
        f"total={stats['total']} active={stats['active_days']}d "
        f"streak={stats['longest_streak']}d peak={stats['peak_day']}"
    )
    return stats


def main() -> None:
    out_path = os.environ.get("OUT_PATH", "assets/profile.svg")
    generate_hero(out_path, theme="dark")
    generate_activities("assets/radar-langs.svg", "assets/radar-focus.svg")


if __name__ == "__main__":
    main()
