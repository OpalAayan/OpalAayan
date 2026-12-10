#!/usr/bin/env python3
"""Generate OpalAayan's serene dark/light GitHub profile SVGs from live API data."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "OpalAayan"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
CACHE_PATH = ROOT / "data" / "profile_cache.json"

MONO_FONT = "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
SANS_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

FEATURED_REPOS = [
    {
        "key": "snappy-switcher",
        "title": "snappy-switcher",
        "accent": "cyan",
        "lang": "C",
        "tags": ["Wayland", "Cairo/Pango", "AUR"],
        "desc1": "Context-aware Wayland Alt+Tab switcher in pure C.",
        "desc2": "15 themes, dynamic grouping, zero GTK or Electron.",
        "icon": "layers",
    },
    {
        "key": "opalterm",
        "title": "opalterm",
        "accent": "pink",
        "lang": "C",
        "tags": ["KMS/DRM", "Bare-Metal", "FreeType"],
        "desc1": "Hardware-accelerated terminal multiplexer in pure C.",
        "desc2": "Renders straight to Linux framebuffer — no display server.",
        "icon": "terminal",
    },
    {
        "key": "snappy-dock",
        "title": "snappy-dock",
        "accent": "violet",
        "lang": "Rust",
        "tags": ["wl_shm", "tiny-skia", "GTK4"],
        "desc1": "Modular Hyprland dock in Rust with 0% idle CPU.",
        "desc2": "VSync spring magnification & GPU Settings Studio.",
        "icon": "dock",
    },
    {
        "key": "hyprbakery",
        "repo_name": "HyprBakeryRs",
        "title": "HyprBakeryRs",
        "accent": "rose",
        "lang": "Rust",
        "tags": ["Vulkan", "libplacebo", "Quickshell"],
        "desc1": "Optimus-aware GPU image & video wallpaper scaler.",
        "desc2": "Custom GLSL shaders, AI upscaling & Wayland GUI.",
        "icon": "spark",
    },
]

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg_start": "#0E0C14",
        "bg_end": "#14111E",
        "surface": "#191624",
        "surface_alt": "#211D30",
        "border": "#2A253A",
        "border_soft": "#221E30",
        "text": "#F3EFFA",
        "secondary": "#A9A1BD",
        "muted": "#6E6684",
        "pink": "#F7AFFF",
        "rose": "#D16D9E",
        "violet": "#9B82F3",
        "cyan": "#7BDFF2",
        "mint": "#7EE7B8",
        "rust": "#F0A475",
        "wave1": "#171324",
        "wave2": "#1F1830",
        "wave3": "#291E3C",
        "glass_fill": "#1D192B",
        "glass_stroke": "#3B3256",
        "pill_bg": "#1F1B2D",
    },
    "light": {
        "bg_start": "#FAF9FD",
        "bg_end": "#F3F0FA",
        "surface": "#ECE7F7",
        "surface_alt": "#E3DCF2",
        "border": "#DFD8EE",
        "border_soft": "#E8E2F4",
        "text": "#1B1726",
        "secondary": "#544C69",
        "muted": "#837A99",
        "pink": "#B442C2",
        "rose": "#BE3E7B",
        "violet": "#6B4CE6",
        "cyan": "#0E86A8",
        "mint": "#158F62",
        "rust": "#C86428",
        "wave1": "#EFEAF9",
        "wave2": "#E7DEF6",
        "wave3": "#DFD2F4",
        "glass_fill": "#FFFFFF",
        "glass_stroke": "#CFC4E8",
        "pill_bg": "#EAE4F6",
    },
}

GITHUB_COLORS_URL = "https://raw.githubusercontent.com/ozh/github-colors/master/colors.json"

FALLBACK_GITHUB_COLORS: dict[str, str] = {
    "Rust": "#dea584",
    "C": "#555555",
    "Shell": "#89e051",
    "Python": "#3572A5",
    "CSS": "#663399",
    "QML": "#44a51c",
    "Lua": "#000080",
    "JavaScript": "#f1e05a",
    "PowerShell": "#012456",
    "Makefile": "#427819",
    "C++": "#f34b7d",
    "HTML": "#e34c26",
}

LANG_COLOR_KEYS: dict[str, str] = {
    "Rust": "rust",
    "C": "cyan",
    "Shell": "mint",
    "Python": "violet",
    "CSS": "pink",
    "QML": "rose",
    "Lua": "violet",
    "JavaScript": "rust",
    "PowerShell": "cyan",
}


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def api_get(url: str, token: str | None) -> Any:
    headers = {
        "User-Agent": "OpalAayan-Profile-Generator",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_repos(token: str | None) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = api_get(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&page={page}",
            token,
        )
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def load_cache() -> dict[str, Any] | None:
    if not CACHE_PATH.exists():
        return None
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def save_cache(data: dict[str, Any]) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def fetch_github_colors(cached_colors: dict[str, str] | None = None) -> dict[str, str]:
    merged = dict(FALLBACK_GITHUB_COLORS)
    if cached_colors:
        merged.update(cached_colors)
    try:
        req = urllib.request.Request(
            GITHUB_COLORS_URL,
            headers={"User-Agent": "OpalAayan-Profile-Generator"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        if isinstance(raw, dict):
            for lang, entry in raw.items():
                if isinstance(entry, dict):
                    color = entry.get("color")
                    if isinstance(color, str) and color.startswith("#"):
                        merged[lang] = color
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        print(f"[warn] ozh/github-colors fetch failed ({exc}); using fallback colors.")
    return merged


def lang_color(name: str, data: dict[str, Any], fallback: str) -> str:
    colors = data.get("lang_colors") or {}
    return str(colors.get(name) or FALLBACK_GITHUB_COLORS.get(name) or fallback)


def fetch_profile_data() -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        user = api_get(f"https://api.github.com/users/{USERNAME}", token)
        repos = fetch_all_repos(token)
        original_repos = [r for r in repos if not r.get("fork")]

        total_stars = sum(int(r.get("stargazers_count", 0)) for r in original_repos)
        repo_stars = {
            r["name"]: int(r.get("stargazers_count", 0))
            for r in original_repos
            if "name" in r
        }

        top_repo_obj = max(
            original_repos,
            key=lambda r: int(r.get("stargazers_count", 0)),
            default={"name": "snappy-switcher", "stargazers_count": 0},
        )

        lang_bytes: dict[str, int] = {}
        for repo in original_repos:
            lang_url = repo.get("languages_url")
            if not lang_url:
                continue
            langs = api_get(lang_url, token)
            if isinstance(langs, dict):
                for name, count in langs.items():
                    lang_bytes[name] = lang_bytes.get(name, 0) + int(count)

        total_bytes = sum(lang_bytes.values()) or 1
        sorted_langs = sorted(lang_bytes.items(), key=lambda kv: (-kv[1], kv[0]))
        top_langs = [
            {
                "name": name,
                "bytes": count,
                "pct": round((count / total_bytes) * 100.0, 1),
            }
            for name, count in sorted_langs[:6]
        ]
        top_bytes = sum(item["bytes"] for item in top_langs)
        other_bytes = max(0, total_bytes - top_bytes)
        other_pct = round((other_bytes / total_bytes) * 100.0, 1)

        created_raw = str(user.get("created_at", "2024-05-15T00:00:00Z"))
        since_year = created_raw[:4] if len(created_raw) >= 4 else "2024"

        all_github_colors = fetch_github_colors()
        needed_langs = {item["name"] for item in top_langs} | {
            repo["lang"] for repo in FEATURED_REPOS
        }
        resolved_colors = {
            name: all_github_colors[name]
            for name in sorted(needed_langs)
            if name in all_github_colors
        }

        data = {
            "username": USERNAME,
            "followers": int(user.get("followers", 0)),
            "public_repos": int(user.get("public_repos", len(repos))),
            "original_repos": len(original_repos),
            "total_stars": total_stars,
            "top_repo": {
                "name": str(top_repo_obj.get("name", "snappy-switcher")),
                "stars": int(top_repo_obj.get("stargazers_count", 0)),
            },
            "since_year": since_year,
            "repo_stars": repo_stars,
            "languages": top_langs,
            "other_pct": other_pct,
            "lang_colors": resolved_colors,
            "updated_date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        }
        save_cache(data)
        return data
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        cached = load_cache()
        if cached is not None:
            print(f"[warn] GitHub API fetch failed ({exc}); using cached profile data.")
            return cached
        raise RuntimeError(f"GitHub API fetch failed and no cache exists: {exc}") from exc


def render_icon(kind: str, x: int, y: int, color: str) -> str:
    if kind == "layers":
        return f"""<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">
      <polygon points="8,1.5 14.5,5 8,8.5 1.5,5" />
      <polyline points="1.5,8.5 8,12 14.5,8.5" />
      <polyline points="1.5,11.8 8,15 14.5,11.8" />
    </g>"""
    if kind == "terminal":
        return f"""<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">
      <rect x="1.5" y="2.5" width="13" height="11" rx="2.5" />
      <polyline points="4.5,6.5 7,8.5 4.5,10.5" />
      <line x1="8.5" y1="10.5" x2="11.5" y2="10.5" />
    </g>"""
    if kind == "dock":
        return f"""<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
      <rect x="1.5" y="9.5" width="13" height="4.5" rx="2" />
      <circle cx="5" cy="6" r="1.4" fill="{color}" stroke="none" />
      <circle cx="8" cy="4.8" r="1.7" fill="{color}" stroke="none" />
      <circle cx="11" cy="6" r="1.4" fill="{color}" stroke="none" />
    </g>"""
    return f"""<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
      <path d="M8 1.5 L9.7 6.3 L14.5 8 L9.7 9.7 L8 14.5 L6.3 9.7 L1.5 8 L6.3 6.3 Z" />
    </g>"""


def render_hero(theme_name: str, data: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 900, 280
    palette_swatches = [t["pink"], t["rose"], t["violet"], t["cyan"], t["mint"]]
    swatch_svg = "\n    ".join(
        f'<rect x="{126 + i * 24}" y="232" width="18" height="7" rx="3.5" fill="{c}" />'
        for i, c in enumerate(palette_swatches)
    )
    dot_opacity = "0.22" if theme_name == "dark" else "0.18"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="OpalAayan hero banner">
  <defs>
    <linearGradient id="hero-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <linearGradient id="opal-grad-{theme_name}" gradientUnits="userSpaceOnUse" x1="170" y1="96" x2="212" y2="136">
      <stop offset="0%" stop-color="{t['pink']}" />
      <stop offset="52%" stop-color="{t['violet']}" />
      <stop offset="100%" stop-color="{t['cyan']}" />
    </linearGradient>
    <linearGradient id="emblem-grad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['pink']}" />
      <stop offset="52%" stop-color="{t['violet']}" />
      <stop offset="100%" stop-color="{t['cyan']}" />
    </linearGradient>
    <linearGradient id="bar-grad-{theme_name}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['pink']}" />
      <stop offset="100%" stop-color="{t['violet']}" />
    </linearGradient>
    <radialGradient id="opal-glow-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['pink']}" stop-opacity="{dot_opacity}" />
      <stop offset="55%" stop-color="{t['violet']}" stop-opacity="0.10" />
      <stop offset="100%" stop-color="{t['violet']}" stop-opacity="0" />
    </radialGradient>
    <filter id="hero-blur-{theme_name}" filterUnits="userSpaceOnUse" x="-150" y="-150" width="1200" height="600">
      <feGaussianBlur stdDeviation="24" />
    </filter>
    <clipPath id="hero-clip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18" ry="18" />
    </clipPath>
    <style>
      .opal-float {{ animation: opalFloat 6s ease-in-out infinite; }}
      .status-pulse {{ animation: statusPulse 3.2s ease-in-out infinite; }}
      @keyframes opalFloat {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
      }}
      @keyframes statusPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.45; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .opal-float, .status-pulse {{ animation: none; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#hero-clip-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#hero-bg-{theme_name})" />

    <!-- Satin wave layers echoing snappy-dock -->
    <g filter="url(#hero-blur-{theme_name})">
      <path d="M 430 -40 C 510 55, 570 155, 520 310 L 960 310 L 960 -40 Z" fill="{t['wave1']}" opacity="0.92" />
      <path d="M 540 -40 C 615 70, 650 185, 610 310 L 960 310 L 960 -40 Z" fill="{t['wave2']}" opacity="0.88" />
      <path d="M 650 -40 C 710 85, 760 190, 725 310 L 960 310 L 960 -40 Z" fill="{t['wave3']}" opacity="0.82" />
    </g>

    <circle cx="755" cy="156" r="145" fill="url(#opal-glow-{theme_name})" />

    <!-- Top micro-Waybar -->
    <g transform="translate(28, 20)">
      <rect x="0" y="0" width="134" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['border']}" stroke-width="1" />
      <text x="15" y="16" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">1</text>
      <rect x="31" y="4" width="24" height="16" rx="8" fill="{t['pink']}" />
      <text x="43" y="15.5" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{t['bg_start']}">2</text>
      <text x="68" y="16" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">3</text>
      <text x="89" y="16" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">4</text>
      <text x="110" y="16" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">5</text>
    </g>

    <g transform="translate(652, 20)">
      <rect x="0" y="0" width="220" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['border']}" stroke-width="1" />
      <circle class="status-pulse" cx="15" cy="12" r="3.6" fill="{t['mint']}" />
      <text x="27" y="15.5" font-family="{MONO_FONT}" font-size="10.8" fill="{t['secondary']}">hyprland · arch · wayland</text>
    </g>

    <!-- Editorial identity -->
    <text x="32" y="79" font-family="{MONO_FONT}" font-size="12" letter-spacing="0.4" fill="{t['muted']}">~/OpalAayan  ·  why/why not</text>

    <text x="30" y="131" font-family="{SANS_FONT}" font-size="48" font-weight="800" letter-spacing="-1.2" fill="{t['text']}">Aayan<tspan fill="url(#opal-grad-{theme_name})">~</tspan></text>

    <text x="32" y="164" font-family="{SANS_FONT}" font-size="15" font-weight="500" fill="{t['secondary']}">
      <tspan fill="{t['text']}" font-weight="600">Meow Meow I do C :3</tspan>
      <tspan fill="{t['muted']}">  —  </tspan>
      <tspan>Wayland, bare-metal Linux &amp; pixel-obsessed UI.</tspan>
    </text>

    <!-- Vertical accent bar + quote -->
    <rect x="32" y="183" width="3" height="26" rx="1.5" fill="url(#bar-grad-{theme_name})" />
    <text x="45" y="200" font-family="{SANS_FONT}" font-size="13" font-style="italic" fill="{t['muted']}">“She said I’m just a freak... who is good with colors.”</text>

    <!-- Opal palette strip -->
    <text x="32" y="239" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">opal.palette</text>
    {swatch_svg}

    <!-- Layered Wayland panes + opal diamond emblem -->
    <g class="opal-float">
      <g transform="translate(680, 90) rotate(-6)">
        <rect x="0" y="0" width="128" height="94" rx="14" fill="{t['glass_fill']}" fill-opacity="0.72" stroke="{t['glass_stroke']}" stroke-width="1.2" />
        <line x1="14" y1="20" x2="54" y2="20" stroke="{t['violet']}" stroke-opacity="0.55" stroke-width="2.2" stroke-linecap="round" />
        <line x1="14" y1="32" x2="88" y2="32" stroke="{t['muted']}" stroke-opacity="0.35" stroke-width="1.8" stroke-linecap="round" />
      </g>
      <g transform="translate(716, 114) rotate(5)">
        <rect x="0" y="0" width="126" height="94" rx="14" fill="{t['surface']}" fill-opacity="0.88" stroke="{t['pink']}" stroke-opacity="0.45" stroke-width="1.2" />
        <circle cx="16" cy="16" r="3" fill="{t['pink']}" opacity="0.8" />
        <circle cx="26" cy="16" r="3" fill="{t['violet']}" opacity="0.8" />
        <circle cx="36" cy="16" r="3" fill="{t['cyan']}" opacity="0.8" />
      </g>
      <!-- Center opal diamond -->
      <g transform="translate(760, 158)">
        <polygon points="0,-32 26,0 0,32 -26,0" fill="url(#emblem-grad-{theme_name})" opacity="0.92" />
        <polygon points="0,-32 26,0 0,4" fill="#FFFFFF" opacity="0.24" />
        <polygon points="0,-32 -26,0 0,4" fill="#FFFFFF" opacity="0.10" />
        <polygon points="0,-16 13,0 0,16 -13,0" fill="none" stroke="{t['text']}" stroke-opacity="0.38" stroke-width="1.1" />
      </g>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18" ry="18" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_terminal(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 900, 236
    rows = [
        ("os", "Arch Linux · Hyprland (Wayland)", t["cyan"]),
        ("languages", "C · Rust · Shell · Python · QML · CSS", t["pink"]),
        ("graphics", "wlr-layer-shell · KMS/DRM · Cairo · tiny-skia · Vulkan", t["violet"]),
        ("setup", "fish · starship · kitty · neovim · quickshell", t["mint"]),
        ("vibe", "0% idle CPU · zero Electron · good with colors", t["rose"]),
    ]
    row_svg = []
    for idx, (label, val, col) in enumerate(rows):
        y = 92 + idx * 24
        row_svg.append(
            f'<text x="276" y="{y}" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{col}">{esc(label)}</text>'
            f'<text x="368" y="{y}" font-family="{MONO_FONT}" font-size="12.5" fill="{t["muted"]}">→</text>'
            f'<text x="390" y="{y}" font-family="{MONO_FONT}" font-size="12.5" fill="{t["text"]}">{esc(val)}</text>'
        )

    swatches = [
        t["surface_alt"],
        t["pink"],
        t["rose"],
        t["violet"],
        t["cyan"],
        t["mint"],
        t["rust"],
        t["text"],
    ]
    swatch_svg = "\n    ".join(
        f'<rect x="{276 + i * 26}" y="204" width="20" height="8" rx="4" fill="{c}" />'
        for i, c in enumerate(swatches)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Hyprland kitty fastfetch terminal card">
  <defs>
    <linearGradient id="term-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <linearGradient id="term-top-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['pink']}" stop-opacity="0.7" />
      <stop offset="50%" stop-color="{t['violet']}" stop-opacity="0.7" />
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0.7" />
    </linearGradient>
    <clipPath id="term-clip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" ry="16" />
    </clipPath>
  </defs>

  <g clip-path="url(#term-clip-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#term-bg-{theme_name})" />
    <rect x="0" y="0" width="{w}" height="34" fill="{t['surface']}" />
    <rect x="0" y="0" width="{w}" height="2" fill="url(#term-top-{theme_name})" />
    <line x1="0" y1="34" x2="{w}" y2="34" stroke="{t['border']}" stroke-width="1" />

    <!-- Window title bar -->
    <g transform="translate(18, 9)" fill="none" stroke="{t['pink']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
      <polyline points="2,4 6,8 2,12" />
      <line x1="8" y1="12" x2="13" y2="12" />
    </g>
    <text x="40" y="21" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{t['text']}">kitty — opal@arch:~</text>
    <text x="880" y="21" text-anchor="end" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">[ tiled · fish · fastfetch ]</text>

    <!-- Left pane: minimalist geometric cat/opal emblem -->
    <g transform="translate(132, 114)">
      <circle cx="0" cy="0" r="48" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.2" />
      <!-- Cat ears + silhouette -->
      <path d="M -26 -4 L -24 -32 L -8 -16 Q 0 -19 8 -16 L 24 -32 L 26 -4 Q 28 24 0 26 Q -28 24 -26 -4 Z"
            fill="{t['surface_alt']}" stroke="{t['pink']}" stroke-width="1.7" stroke-linejoin="round" />
      <!-- Inner ears -->
      <polygon points="-20,-12 -20,-24 -12,-16" fill="{t['rose']}" opacity="0.7" />
      <polygon points="20,-12 20,-24 12,-16" fill="{t['rose']}" opacity="0.7" />
      <!-- Eyes + nose -->
      <circle cx="-10" cy="1" r="2.6" fill="{t['cyan']}" />
      <circle cx="10" cy="1" r="2.6" fill="{t['cyan']}" />
      <polygon points="0,7 -3,3.5 3,3.5" fill="{t['pink']}" />
      <!-- Opal diamond forehead accent -->
      <polygon points="0,-12 4.5,-6 0,0 -4.5,-6" fill="{t['violet']}" opacity="0.9" />
    </g>
    <text x="132" y="186" text-anchor="middle" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{t['pink']}">(^w^)</text>
    <text x="132" y="205" text-anchor="middle" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">hyprland, btw</text>

    <!-- Pane divider -->
    <line x1="248" y1="50" x2="248" y2="218" stroke="{t['border']}" stroke-width="1" />

    <!-- Right pane: fastfetch output -->
    <text x="276" y="64" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{t['violet']}">&gt; fastfetch --preset opal</text>
    <line x1="276" y1="73" x2="500" y2="73" stroke="{t['border']}" stroke-width="1" />

    {''.join(row_svg)}
    {swatch_svg}
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" ry="16" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_repo_card(
    theme_name: str, repo: dict[str, Any], stars: int, data: dict[str, Any]
) -> str:
    t = THEMES[theme_name]
    w, h = 440, 158
    accent = t[repo["accent"]]
    lang = repo["lang"]
    dot_color = lang_color(lang, data, t[LANG_COLOR_KEYS.get(lang, "cyan")])

    # Compute pill positions cleanly without overlap
    tag_pills = []
    cur_x = 114
    for tag in repo["tags"]:
        pill_w = max(48, len(tag) * 7 + 16)
        tag_pills.append(
            f'<rect x="{cur_x}" y="119" width="{pill_w}" height="20" rx="10" fill="{t["pill_bg"]}" stroke="{t["border"]}" stroke-width="1" />'
            f'<text x="{cur_x + pill_w / 2:.1f}" y="132.5" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.2" fill="{t["secondary"]}">{esc(tag)}</text>'
        )
        cur_x += pill_w + 7

    star_str = f"{stars:,}"
    star_pill_w = max(54, len(star_str) * 7 + 34)
    star_pill_x = w - 18 - star_pill_w

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(repo['title'])} repository card">
  <defs>
    <linearGradient id="card-bg-{repo['key']}-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <radialGradient id="card-glow-{repo['key']}-{theme_name}" cx="92%" cy="10%" r="55%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.16" />
      <stop offset="100%" stop-color="{accent}" stop-opacity="0" />
    </radialGradient>
    <clipPath id="card-clip-{repo['key']}-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="15" ry="15" />
    </clipPath>
  </defs>

  <g clip-path="url(#card-clip-{repo['key']}-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#card-bg-{repo['key']}-{theme_name})" />
    <rect width="{w}" height="{h}" fill="url(#card-glow-{repo['key']}-{theme_name})" />
    <rect x="0" y="0" width="{w}" height="2.5" fill="{accent}" opacity="0.75" />

    <!-- Header icon + repo name -->
    {render_icon(repo['icon'], 20, 21, accent)}
    <text x="44" y="34" font-family="{SANS_FONT}" font-size="16" font-weight="700" fill="{t['text']}">{esc(repo['title'])}</text>

    <!-- Live star pill -->
    <rect x="{star_pill_x}" y="18" width="{star_pill_w}" height="23" rx="11.5" fill="{t['pill_bg']}" stroke="{t['border']}" stroke-width="1" />
    <path d="M {star_pill_x + 14} 24.5 L {star_pill_x + 15.6} 27.9 L {star_pill_x + 19.3} 28.4 L {star_pill_x + 16.6} 30.9 L {star_pill_x + 17.3} 34.5 L {star_pill_x + 14} 32.7 L {star_pill_x + 10.7} 34.5 L {star_pill_x + 11.4} 30.9 L {star_pill_x + 8.7} 28.4 L {star_pill_x + 12.4} 27.9 Z" fill="{accent}" />
    <text x="{star_pill_x + 24}" y="33.5" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{t['text']}">{esc(star_str)}</text>

    <!-- Description -->
    <text x="20" y="68" font-family="{SANS_FONT}" font-size="13" fill="{t['secondary']}">{esc(repo['desc1'])}</text>
    <text x="20" y="88" font-family="{SANS_FONT}" font-size="13" fill="{t['secondary']}">{esc(repo['desc2'])}</text>

    <!-- Footer: language dot + tags -->
    <circle cx="25" cy="129" r="4.5" fill="{dot_color}" stroke="{t['text']}" stroke-opacity="0.18" stroke-width="0.7" />
    <text x="36" y="133" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{t['text']}">{esc(lang)}</text>
    {''.join(tag_pills)}
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="15" ry="15" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_stats(theme_name: str, data: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 900, 204

    top_repo_name = data["top_repo"]["name"]
    top_repo_stars = data["top_repo"]["stars"]

    stat_cells = [
        ("TOTAL STARS", str(data["total_stars"]), "across original repos", t["pink"], 32, 48),
        ("ORIGINAL REPOS", str(data["original_repos"]), f"{data['public_repos']} total public", t["cyan"], 224, 48),
        ("TOP PROJECT", top_repo_name, f"{top_repo_stars}★ on GitHub", t["violet"], 32, 120),
        ("FOLLOWERS", str(data["followers"]), f"active since {data['since_year']}", t["mint"], 224, 120),
    ]
    cells_svg = []
    for label, big_val, sub, col, x, y in stat_cells:
        val_size = "20" if len(big_val) <= 10 else "14.5"
        val_y = y + 38 if len(big_val) <= 10 else y + 36
        cells_svg.append(
            f'<rect x="{x}" y="{y}" width="176" height="64" rx="10" fill="{t["surface"]}" stroke="{t["border_soft"]}" stroke-width="1" />'
            f'<text x="{x + 12}" y="{y + 15}" font-family="{MONO_FONT}" font-size="9" font-weight="700" letter-spacing="0.6" fill="{t["muted"]}">{esc(label)}</text>'
            f'<text x="{x + 12}" y="{val_y}" font-family="{SANS_FONT}" font-size="{val_size}" font-weight="700" fill="{col}">{esc(big_val)}</text>'
            f'<text x="{x + 12}" y="{y + 55}" font-family="{MONO_FONT}" font-size="9.8" fill="{t["secondary"]}">{esc(sub)}</text>'
        )

    # Language bar (422px wide, 2px gaps between segments)
    langs = data.get("languages", [])[:6]
    other_pct = float(data.get("other_pct", 0.0))
    segments = [
        (
            item["name"],
            float(item["pct"]),
            lang_color(item["name"], data, t[LANG_COLOR_KEYS.get(item["name"], "violet")]),
        )
        for item in langs
    ]
    if other_pct > 0.2:
        segments.append(("Other", other_pct, t["muted"]))

    bar_x = 446
    bar_y = 60
    bar_w = 422
    gap = 2.0
    total_gap = gap * max(0, len(segments) - 1)
    avail_w = bar_w - total_gap
    total_pct = sum(p for _, p, _ in segments) or 100.0

    bar_rects = []
    cur_x = float(bar_x)
    for idx, (_, pct, col) in enumerate(segments):
        if idx == len(segments) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        else:
            seg_w = max(4.0, avail_w * (pct / total_pct))
        bar_rects.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="10" fill="{col}" />'
        )
        cur_x += seg_w + gap

    # 2x3 language legend
    legend_svg = []
    for idx, item in enumerate(langs):
        col_idx = idx % 2
        row_idx = idx // 2
        lx = 446 + col_idx * 214
        ly = 98 + row_idx * 27
        color = lang_color(item["name"], data, t[LANG_COLOR_KEYS.get(item["name"], "violet")])
        legend_svg.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}" stroke="{t["text"]}" stroke-opacity="0.18" stroke-width="0.7" />'
            f'<text x="{lx + 17}" y="{ly}" font-family="{SANS_FONT}" font-size="12.5" font-weight="600" fill="{t["text"]}">{esc(item["name"])}</text>'
            f'<text x="{lx + 196}" y="{ly}" text-anchor="end" font-family="{MONO_FONT}" font-size="11.5" fill="{t["secondary"]}">{item["pct"]:.1f}%</text>'
        )

    other_footer = ""
    if other_pct > 0.2:
        other_footer = (
            f'<circle cx="450" cy="178.5" r="3.5" fill="{t["muted"]}" />'
            f'<text x="459" y="182" font-family="{MONO_FONT}" font-size="10" fill="{t["muted"]}">Other · {other_pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="OpalAayan live GitHub telemetry and language spectrum">
  <defs>
    <linearGradient id="stats-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <clipPath id="stats-clip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" ry="16" />
    </clipPath>
    <clipPath id="bar-clip-{theme_name}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5" ry="5" />
    </clipPath>
  </defs>

  <g clip-path="url(#stats-clip-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#stats-bg-{theme_name})" />

    <!-- Left panel -->
    <text x="32" y="34" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.1" fill="{t['muted']}">LIVE TELEMETRY</text>
    {''.join(cells_svg)}

    <!-- Center divider -->
    <line x1="422" y1="24" x2="422" y2="180" stroke="{t['border']}" stroke-width="1" />

    <!-- Right panel -->
    <text x="446" y="34" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.1" fill="{t['muted']}">LANGUAGE SPECTRUM</text>
    <text x="868" y="34" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{t['muted']}">non-fork repos</text>

    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5" fill="{t['surface']}" />
    <g clip-path="url(#bar-clip-{theme_name})">
      {''.join(bar_rects)}
    </g>

    {''.join(legend_svg)}

    {other_footer}
    <text x="868" y="182" text-anchor="end" font-family="{MONO_FONT}" font-size="10" fill="{t['muted']}">synced automatically · {esc(data['updated_date'])}</text>
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" ry="16" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_footer(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 900, 64
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="OpalAayan serene footer">
  <defs>
    <linearGradient id="foot-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="50%" stop-color="{t['bg_end']}" />
      <stop offset="100%" stop-color="{t['bg_start']}" />
    </linearGradient>
    <linearGradient id="foot-wave-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['pink']}" stop-opacity="0" />
      <stop offset="25%" stop-color="{t['pink']}" stop-opacity="0.42" />
      <stop offset="50%" stop-color="{t['violet']}" stop-opacity="0.45" />
      <stop offset="75%" stop-color="{t['cyan']}" stop-opacity="0.42" />
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0" />
    </linearGradient>
    <clipPath id="foot-clip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" ry="14" />
    </clipPath>
  </defs>

  <g clip-path="url(#foot-clip-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#foot-bg-{theme_name})" />
    <path d="M 0 18 Q 150 6, 300 18 T 600 18 T 900 18" fill="none" stroke="url(#foot-wave-{theme_name})" stroke-width="1.3" />
    <text x="450" y="42" text-anchor="middle" font-family="{MONO_FONT}" font-size="11.5" fill="{t['secondary']}">crafted in C, Rust &amp; questionable sleep schedules  ·  <tspan fill="{t['pink']}">(^w^)</tspan></text>
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" ry="14" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_profile_data()
    repo_stars = data.get("repo_stars", {})

    for theme_name in ("dark", "light"):
        (ASSETS_DIR / f"hero-{theme_name}.svg").write_text(
            render_hero(theme_name, data), encoding="utf-8"
        )
        (ASSETS_DIR / f"terminal-{theme_name}.svg").write_text(
            render_terminal(theme_name), encoding="utf-8"
        )
        for repo in FEATURED_REPOS:
            lookup_name = repo.get("repo_name", repo["key"])
            stars = int(repo_stars.get(lookup_name, 0))
            (ASSETS_DIR / f"card-{repo['key']}-{theme_name}.svg").write_text(
                render_repo_card(theme_name, repo, stars, data), encoding="utf-8"
            )
        (ASSETS_DIR / f"stats-{theme_name}.svg").write_text(
            render_stats(theme_name, data), encoding="utf-8"
        )
        (ASSETS_DIR / f"footer-{theme_name}.svg").write_text(
            render_footer(theme_name), encoding="utf-8"
        )

    print(
        f"Generated 16 SVGs in {ASSETS_DIR} "
        f"(total_stars={data['total_stars']}, original_repos={data['original_repos']}, "
        f"followers={data['followers']})"
    )


if __name__ == "__main__":
    main()
