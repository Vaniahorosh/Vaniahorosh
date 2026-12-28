#!/usr/bin/env python3
"""Generate M3E-styled auto-updating GitHub stats and Tetris activity SVGs.

Uses only the Python standard library so GitHub Actions needs zero pip installs.
Environment variables:
  GITHUB_USERNAME  Target GitHub login (default: Vaniahorosh)
  GITHUB_TOKEN     Optional GitHub token (recommended for GraphQL contributions)
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import pathlib
import random
import urllib.error
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "Vaniahorosh").strip() or "Vaniahorosh"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

THEMES = {
    "dark": {
        "surface": "#131118",
        "surface_high": "#1C1924",
        "surface_highest": "#262231",
        "outline": "#322C42",
        "primary": "#CBB5FF",
        "primary_container": "#43316B",
        "on_primary_container": "#EAE0FF",
        "secondary": "#C9BED8",
        "tertiary": "#E7B6DC",
        "text": "#EFEAF7",
        "muted": "#9D92B0",
        "grid_levels": ["#1C1924", "#3B2B63", "#5F45A3", "#8E6BE0", "#CBB5FF"],
        "tetromino": ["#CBB5FF", "#E7B6DC", "#9A7AE6", "#EAE0FF", "#B495F8"],
        "badge_bg": "#241E30",
        "dot_track": "#262231",
        "deco_a": "#533E87",
        "deco_b": "#3D2E66",
    },
    "light": {
        "surface": "#FFFFFF",
        "surface_high": "#F3EFFA",
        "surface_highest": "#E8E1F5",
        "outline": "#D3C8E8",
        "primary": "#674EA7",
        "primary_container": "#E8DDFE",
        "on_primary_container": "#210E4B",
        "secondary": "#5D5370",
        "tertiary": "#8E4F7D",
        "text": "#1B1626",
        "muted": "#635877",
        "grid_levels": ["#ECE7F5", "#D2C2F7", "#A382EA", "#7450C7", "#4A2B94"],
        "tetromino": ["#674EA7", "#8E4F7D", "#7450C7", "#A382EA", "#593D9E"],
        "badge_bg": "#EBE4F7",
        "dot_track": "#E4DBF3",
        "deco_a": "#D6C6FA",
        "deco_b": "#E4D9FC",
    },
}

LANG_COLORS = {
    "Java": "#F09E54",
    "Kotlin": "#B28CFF",
    "CSS": "#56B6E8",
    "HTML": "#F07A60",
    "JavaScript": "#E8D366",
    "TypeScript": "#58A6F0",
    "Python": "#67B98A",
    "C++": "#E38AB5",
    "C#": "#89C97E",
    "Shell": "#78C2A4",
}

FONT_SANS = "'Google Sans', 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Cascadia Code', ui-monospace, SFMono-Regular, monospace"


def _scallop_path(outer: float, inner: float, lobes: int) -> str:
    """Build smooth official M3E scalloped polygon (Cookie / SoftBurst / Sunny)."""
    steps = lobes * 2
    pts = []
    for i in range(steps):
        ang = (i * math.pi * 2) / steps - math.pi / 2
        r = outer if i % 2 == 0 else inner
        pts.append((round(math.cos(ang) * r, 2), round(math.sin(ang) * r, 2)))
    mx = round((pts[-1][0] + pts[0][0]) / 2, 2)
    my = round((pts[-1][1] + pts[0][1]) / 2, 2)
    segs = [f"M {mx} {my}"]
    for i in range(steps):
        px, py = pts[i]
        nx, ny = pts[(i + 1) % steps]
        segs.append(f"Q {px} {py} {round((px + nx) / 2, 2)} {round((py + ny) / 2, 2)}")
    segs.append("Z")
    return " ".join(segs)


def _m3e_bg_shapes_stats(t: dict) -> str:
    """Strictly official Material 3 Expressive animated background shapes (visible, nested <g>)."""
    cookie4 = _scallop_path(13, 8.2, 4)
    cookie6 = _scallop_path(14, 10.2, 6)
    softburst = _scallop_path(13, 8.8, 10)
    sunny = _scallop_path(11.5, 8.2, 8)
    return f"""  <!-- Official M3E animated background shapes -->
  <g opacity="0.82">
    <g transform="translate(492, 42)"><g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="9s" repeatCount="indefinite"/>
      <path d="{cookie6}" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(566, 42)"><g>
      <animateTransform attributeName="transform" type="translate" values="0,0;0,-8;0,0" dur="3.0s" repeatCount="indefinite"/>
      <path d="{cookie4}" fill="{t['deco_b']}"/>
    </g></g>
    <g transform="translate(646, 40)"><g>
      <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="8s" repeatCount="indefinite"/>
      <path d="{softburst}" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(476, 196)"><g>
      <animateTransform attributeName="transform" type="translate" values="0,0;7,-6;0,0" dur="3.4s" repeatCount="indefinite"/>
      <rect x="-14" y="-6.5" width="28" height="13" rx="6.5" transform="rotate(-14)" fill="{t['deco_b']}"/>
    </g></g>
    <g transform="translate(566, 198)"><g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="10s" repeatCount="indefinite"/>
      <path d="{sunny}" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(816, 196)"><g>
      <animateTransform attributeName="transform" type="translate" values="0,0;-6,6;0,0" dur="3.2s" repeatCount="indefinite"/>
      <rect x="-9.5" y="-9.5" width="19" height="19" rx="5" transform="rotate(45)" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(766, 266)"><g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="11s" repeatCount="indefinite"/>
      <path d="{cookie4}" fill="{t['deco_b']}"/>
    </g></g>
    <g transform="translate(620, 268)"><g>
      <animateTransform attributeName="transform" type="translate" values="0,0;0,-6;0,0" dur="2.9s" repeatCount="indefinite"/>
      <path d="M-10 8 V-2 A10 10 0 0 1 10 -2 V8 Z" fill="{t['deco_a']}"/>
    </g></g>
  </g>"""


def _m3e_bg_shapes_tetris(t: dict) -> str:
    """Strictly official Material 3 Expressive animated background shapes (visible, nested <g>)."""
    cookie6 = _scallop_path(12.5, 9, 6)
    cookie4 = _scallop_path(11.5, 7.2, 4)
    softburst = _scallop_path(11.5, 7.8, 10)
    sunny = _scallop_path(10.5, 7.5, 8)
    return f"""  <!-- Official M3E animated background shapes -->
  <g opacity="0.82">
    <g transform="translate(418, 38)"><g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="9s" repeatCount="indefinite"/>
      <path d="{cookie6}" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(476, 36)"><g>
      <animateTransform attributeName="transform" type="translate" values="0,0;0,7;0,0" dur="3.0s" repeatCount="indefinite"/>
      <path d="{cookie4}" fill="{t['deco_b']}"/>
    </g></g>
    <g transform="translate(534, 40)"><g>
      <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="8s" repeatCount="indefinite"/>
      <path d="{softburst}" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(592, 34)"><g>
      <animateTransform attributeName="transform" type="translate" values="0,0;6,-5;0,0" dur="3.3s" repeatCount="indefinite"/>
      <rect x="-13" y="-5.5" width="26" height="11" rx="5.5" transform="rotate(-12)" fill="{t['deco_a']}"/>
    </g></g>
    <g transform="translate(646, 40)"><g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="10s" repeatCount="indefinite"/>
      <path d="{sunny}" fill="{t['deco_b']}"/>
    </g></g>
  </g>"""


def _snow_layer_svg(w: int, h: int, theme_name: str, count: int = 12, drift_h: int = 10, seed: int = 1) -> str:
    """Lightweight slow falling snow + subtle snowdrifts along the top edge of a card."""
    is_dark = theme_name == "dark"
    drift_fill = "#F5F2FC" if is_dark else "#F4F0FC"
    drift_op = "0.92" if is_dark else "0.98"
    flake_fill = "#FFFFFF" if is_dark else "#B59BF2"

    # Soft wavy snowdrift cap tucked along the top rounded border
    cap_paths = [
        f"M 46 1 C 72 {drift_h + 4}, 118 {drift_h + 2}, 152 {drift_h - 3} C 186 {drift_h + 5}, 228 {drift_h + 2}, 256 1 Z",
        f"M {w - 260} 1 C {w - 224} {drift_h + 3}, {w - 180} {drift_h + 6}, {w - 140} {drift_h - 2} C {w - 102} {drift_h + 5}, {w - 66} {drift_h + 2}, {w - 42} 1 Z",
    ]
    if w >= 600:
        mid = w // 2
        cap_paths.append(
            f"M {mid - 88} 1 C {mid - 50} {drift_h + 2}, {mid - 16} {drift_h + 5}, {mid + 20} {drift_h - 2} C {mid + 52} {drift_h + 4}, {mid + 76} {drift_h + 1}, {mid + 98} 1 Z"
        )

    rng = random.Random(seed)
    flakes = []
    for _ in range(count):
        fx = round(rng.uniform(22, w - 22), 1)
        r = round(rng.uniform(1.8, 3.3), 1)
        dur = round(rng.uniform(8.5, 14.5), 1)
        begin = round(-rng.uniform(0.0, dur), 1)
        dx = round(rng.uniform(-18, 18), 1)
        op = round(rng.uniform(0.58, 0.92), 2)
        flakes.append(
            f'    <circle cx="{fx}" cy="-6" r="{r}" fill="{flake_fill}" opacity="{op}">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="0,0;{dx},{h + 16}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    drifts = "\n".join(f'    <path d="{d}" fill="{drift_fill}" opacity="{drift_op}"/>' for d in cap_paths)
    clip_id = f"snow-clip-{w}-{h}-{seed}"
    return (
        f'  <defs><clipPath id="{clip_id}"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="27"/></clipPath></defs>\n'
        f'  <g clip-path="url(#{clip_id})" pointer-events="none">\n'
        f'{drifts}\n'
        + "\n".join(flakes)
        + "\n  </g>"
    )


def _request_json(url: str, method: str = "GET", payload: dict | None = None) -> dict | list:
    headers = {
        "User-Agent": f"{USERNAME}-profile-updater",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data() -> dict:
    """Fetch profile stats, language breakdown, and contribution calendar."""
    fallback_calendar = build_fallback_calendar()
    stats = {
        "public_repos": 0,
        "stars": 0,
        "followers": 0,
        "commits_year": 0,
        "current_streak": 0,
        "languages": [
            {"name": "Java", "pct": 58},
            {"name": "Kotlin", "pct": 24},
            {"name": "CSS", "pct": 18},
        ],
        "calendar": fallback_calendar,
        "projects": [],
        "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).strftime("%d.%m.%Y · %H:%M"),
        "live": False,
    }

    # 1. Try GraphQL (works best in GitHub Actions with GITHUB_TOKEN)
    if TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            followers { totalCount }
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
              totalCount
              nodes {
                name
                description
                url
                homepageUrl
                updatedAt
                stargazerCount
                primaryLanguage { name }
                latestRelease {
                  tagName
                  url
                  releaseAssets(first: 5) {
                    nodes {
                      name
                      downloadUrl
                    }
                  }
                }
                languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
                  edges {
                    size
                    node { name }
                  }
                }
              }
            }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                    contributionLevel
                  }
                }
              }
            }
          }
        }
        """
        try:
            res = _request_json(
                "https://api.github.com/graphql",
                method="POST",
                payload={"query": query, "variables": {"login": USERNAME}},
            )
            user = (res.get("data") or {}).get("user")
            if user:
                stats["followers"] = user["followers"]["totalCount"]
                repos = user["repositories"]
                stats["public_repos"] = repos["totalCount"]
                stars = 0
                lang_bytes: dict[str, int] = {}
                project_nodes: list[dict] = []
                for node in repos.get("nodes") or []:
                    stars += int(node.get("stargazerCount") or 0)
                    for edge in (node.get("languages") or {}).get("edges") or []:
                        name = edge["node"]["name"]
                        lang_bytes[name] = lang_bytes.get(name, 0) + int(edge["size"] or 0)
                    if node.get("name", "").lower() != USERNAME.lower():
                        rel = node.get("latestRelease") or {}
                        assets = (rel.get("releaseAssets") or {}).get("nodes") or []
                        dl_url = rel.get("url") or ""
                        if assets:
                            preferred = next(
                                (a["downloadUrl"] for a in assets if a.get("name", "").lower().endswith((".apk", ".exe", ".msi", ".dmg", ".appimage", ".zip"))),
                                assets[0].get("downloadUrl") or dl_url,
                            )
                            dl_url = preferred
                        homepage = (node.get("homepageUrl") or "").strip()
                        project_nodes.append({
                            "name": node.get("name") or "",
                            "description": (node.get("description") or "").strip(),
                            "url": node.get("url") or f"https://github.com/{USERNAME}/{node.get('name', '')}",
                            "homepage": homepage,
                            "release_tag": (rel.get("tagName") or "").strip(),
                            "release_dl": dl_url.strip(),
                            "stars": int(node.get("stargazerCount") or 0),
                            "language": (node.get("primaryLanguage") or {}).get("name") or "",
                            "updated_at": node.get("updatedAt") or "",
                        })
                # Sort projects: prefer most stars, then most recently updated
                project_nodes.sort(key=lambda r: (r["stars"], r["updated_at"]), reverse=True)
                stats["projects"] = project_nodes[:4]
                stats["stars"] = stars
                if lang_bytes:
                    stats["languages"] = normalize_languages(lang_bytes)

                cc = user["contributionsCollection"]
                cal = cc["contributionCalendar"]
                stats["commits_year"] = int(cal.get("totalContributions") or 0)
                weeks = cal.get("weeks") or []
                if weeks:
                    stats["calendar"] = parse_graphql_calendar(weeks)
                    stats["current_streak"] = compute_streak(weeks)
                stats["live"] = True
                return stats
        except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as exc:
            print(f"[warn] GraphQL fetch failed: {exc}")

    # 2. Fallback to public REST API (no token needed)
    try:
        user = _request_json(f"https://api.github.com/users/{USERNAME}")
        stats["public_repos"] = int(user.get("public_repos") or 0)
        stats["followers"] = int(user.get("followers") or 0)
        repos = _request_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
        if isinstance(repos, list):
            stats["stars"] = sum(int(r.get("stargazers_count") or 0) for r in repos if not r.get("fork"))
            lang_counts: dict[str, int] = {}
            project_nodes: list[dict] = []
            for r in repos:
                if r.get("fork"):
                    continue
                if r.get("language"):
                    lang = r["language"]
                    lang_counts[lang] = lang_counts.get(lang, 0) + 1
                if (r.get("name") or "").lower() != USERNAME.lower():
                    project_nodes.append({
                        "name": r.get("name") or "",
                        "description": (r.get("description") or "").strip(),
                        "url": r.get("html_url") or "",
                        "stars": int(r.get("stargazers_count") or 0),
                        "language": r.get("language") or "",
                        "updated_at": r.get("pushed_at") or r.get("updated_at") or "",
                    })
            project_nodes.sort(key=lambda r: (r["stars"], r["updated_at"]), reverse=True)
            stats["projects"] = project_nodes[:4]
            if lang_counts:
                stats["languages"] = normalize_languages(lang_counts)
        stats["live"] = True
    except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as exc:
        print(f"[warn] REST fetch failed: {exc}")

    return stats


def normalize_languages(raw: dict[str, int], top_n: int = 4) -> list[dict]:
    items = sorted(raw.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    total = sum(v for _, v in items) or 1
    out = []
    running = 0
    for idx, (name, value) in enumerate(items):
        if idx == len(items) - 1:
            pct = max(0, 100 - running)
        else:
            pct = round(value * 100 / total)
            running += pct
        out.append({"name": name, "pct": pct})
    return out


def parse_graphql_calendar(weeks: list[dict]) -> list[list[int]]:
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    grid: list[list[int]] = []
    for week in weeks[-52:]:
        col = [level_map.get(day.get("contributionLevel", "NONE"), 0) for day in week.get("contributionDays") or []]
        while len(col) < 7:
            col.append(0)
        grid.append(col[:7])
    return grid


def compute_streak(weeks: list[dict]) -> int:
    days = [d for w in weeks for d in (w.get("contributionDays") or [])]
    if not days:
        return 0
    streak = 0
    idx = len(days) - 1
    if days[idx].get("contributionCount", 0) == 0 and idx > 0:
        idx -= 1
    while idx >= 0 and days[idx].get("contributionCount", 0) > 0:
        streak += 1
        idx -= 1
    return streak


def build_fallback_calendar() -> list[list[int]]:
    """Deterministic pattern used only when offline / before first Action run."""
    grid: list[list[int]] = []
    for w in range(52):
        col = []
        for d in range(7):
            seed = (w * 13 + d * 7 + (w // 4) * 3) % 19
            if seed in (0, 2, 5, 8, 11, 14):
                col.append(0)
            elif seed in (1, 3, 7):
                col.append(1)
            elif seed in (4, 9, 13):
                col.append(2)
            elif seed in (6, 12, 16):
                col.append(3)
            else:
                col.append(4)
        grid.append(col)
    return grid


def render_stats_svg(stats: dict, lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    is_ru = lang == "ru"

    title = "Статистика" if is_ru else "Statistics"
    lbl_repos = "Репозитории" if is_ru else "Repositories"
    lbl_commits = "Контрибуции / год" if is_ru else "Contributions / yr"
    lbl_stars = "Звёзды" if is_ru else "Stars"
    lbl_followers = "Подписчики" if is_ru else "Followers"
    lbl_langs = "Распределение языков" if is_ru else "Top languages"
    lbl_updated = f"Обновлено · {stats['updated_at']} МСК" if is_ru else f"Updated · {stats['updated_at']} MSK"

    # Metric tiles
    metrics = [
        (lbl_repos, str(stats["public_repos"])),
        (lbl_commits, str(stats["commits_year"])),
        (lbl_stars, str(stats["stars"])),
        (lbl_followers, str(stats["followers"])),
    ]
    tiles_svg = []
    for i, (label, val) in enumerate(metrics):
        x = 32 + i * 206
        tiles_svg.append(
            f"""
  <rect x="{x}" y="86" width="194" height="84" rx="22" fill="{t['surface_high']}"/>
  <text x="{x + 20}" y="128" fill="{t['text']}" font-family="{FONT_MONO}" font-size="28" font-weight="700">{html.escape(val)}</text>
  <text x="{x + 20}" y="152" fill="{t['muted']}" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">{html.escape(label)}</text>"""
        )

    # Stacked tonal language bar (M3E pill bar)
    bar_x, bar_y, bar_w, bar_h = 32, 224, 816, 16
    bar_segments = []
    legend_items = []
    cursor = bar_x
    langs = stats["languages"]
    gap = 4
    usable_w = bar_w - gap * max(0, len(langs) - 1)

    for idx, item in enumerate(langs):
        name = item["name"]
        pct = max(0, int(item["pct"]))
        color = LANG_COLORS.get(name, t["primary"])
        seg_w = max(14, round(usable_w * pct / 100)) if pct > 0 else 0
        if idx == len(langs) - 1:
            seg_w = max(0, bar_x + bar_w - cursor)
        if seg_w > 0:
            bar_segments.append(
                f'  <rect x="{cursor}" y="{bar_y}" width="{seg_w}" height="{bar_h}" rx="8" fill="{color}"/>'
            )
            cursor += seg_w + gap
        lx = 32 + idx * 170
        legend_items.append(
            f"""
  <circle cx="{lx + 6}" cy="264" r="5.5" fill="{color}"/>
  <text x="{lx + 19}" y="268" fill="{t['text']}" font-family="{FONT_SANS}" font-size="13" font-weight="600">{html.escape(name)}</text>
  <text x="{lx + 19 + len(name) * 7.6 + 10}" y="268" fill="{t['muted']}" font-family="{FONT_MONO}" font-size="12">{pct}%</text>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="304" viewBox="0 0 880 304" fill="none">
  <title>{html.escape(title)} — {html.escape(USERNAME)}</title>
  <rect x="0.5" y="0.5" width="879" height="303" rx="28" fill="{t['surface']}" stroke="{t['outline']}" stroke-width="1"/>
{_m3e_bg_shapes_stats(t)}

  <!-- Header -->
  <circle cx="44" cy="44" r="14" fill="{t['primary_container']}"/>
  <circle cx="44" cy="44" r="5" fill="{t['primary']}">
    <animate attributeName="r" values="4.5;6.2;4.5" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="1;0.65;1" dur="2.6s" repeatCount="indefinite"/>
  </circle>
  <text x="69" y="50.5" fill="{t['text']}" font-family="{FONT_SANS}" font-size="19" font-weight="700" letter-spacing="-0.02em">{html.escape(title)}</text>

  <!-- Metric bento tiles -->{"".join(tiles_svg)}

  <!-- Languages -->
  <text x="32" y="210" fill="{t['text']}" font-family="{FONT_SANS}" font-size="14" font-weight="600">{html.escape(lbl_langs)}</text>
  <text x="848" y="210" text-anchor="end" fill="{t['muted']}" font-family="{FONT_MONO}" font-size="11.5">{html.escape(lbl_updated)}</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8" fill="{t['dot_track']}"/>
{chr(10).join(bar_segments)}
{"".join(legend_items)}
{_snow_layer_svg(880, 304, theme_name, count=18, drift_h=12, seed=11)}
</svg>
"""


def render_tetris_svg(stats: dict, lang: str, theme_name: str) -> str:
    """Render an M3E-styled animated Tetris contribution graph SVG."""
    t = THEMES[theme_name]
    title = "Активность" if lang == "ru" else "Activity"
    lbl_less = "Меньше" if lang == "ru" else "Less"
    lbl_more = "Больше" if lang == "ru" else "More"
    grid = stats["calendar"]
    cols = len(grid)
    rows = 7
    cell = 11.5
    gap = 3.5
    pitch = cell + gap  # 15px
    grid_w = cols * pitch - gap
    origin_x = round((880 - grid_w) / 2, 1)
    origin_y = 78

    # Base contribution cells
    cells = []
    for w in range(cols):
        for d in range(rows):
            lvl = grid[w][d]
            x = round(origin_x + w * pitch, 1)
            y = round(origin_y + d * pitch, 1)
            fill = t["grid_levels"][max(0, min(4, lvl))]
            cells.append(f'  <rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{fill}"/>')

    # Randomized falling M3E tetromino pieces (shuffled on every workflow run)
    shapes = [
        [(0, 0), (1, 0), (2, 0), (1, 1)],  # T
        [(0, 0), (0, 1), (0, 2), (1, 2)],  # L
        [(1, 0), (1, 1), (1, 2), (0, 2)],  # J
        [(0, 0), (1, 0), (2, 0), (3, 0)],  # I
        [(0, 0), (0, 1), (0, 2), (0, 3)],  # I vertical
        [(0, 0), (1, 0), (1, 1), (2, 1)],  # Z
        [(1, 0), (2, 0), (0, 1), (1, 1)],  # S
        [(0, 0), (1, 0), (0, 1), (1, 1)],  # O
    ]
    rng = random.SystemRandom()
    candidate_cols = list(range(1, max(2, cols - 4), 6))
    rng.shuffle(candidate_cols)
    chosen_cols = sorted(candidate_cols[: rng.randint(6, min(8, len(candidate_cols)))])

    falling_svg = []
    for col in chosen_cols:
        blocks = rng.choice(shapes)
        color = rng.choice(t["tetromino"])
        dur_val = round(rng.uniform(3.8, 7.2), 1)
        begin_val = round(-rng.uniform(0.0, dur_val), 1)
        start_y = round(origin_y - rng.randint(28, 44), 1)
        mid1_y = round(origin_y + rng.randint(10, 28), 1)
        mid2_y = round(origin_y + rng.randint(40, 60), 1)
        end_y = round(origin_y + rng.randint(72, 92), 1)
        px = round(origin_x + col * pitch, 1)
        rects = "".join(
            f'<rect x="{bx * pitch}" y="{by * pitch}" width="{cell}" height="{cell}" rx="3.5" fill="{color}"/>'
            for bx, by in blocks
        )
        falling_svg.append(
            f"""  <g opacity="0.92">
    <animateTransform attributeName="transform" type="translate"
      values="{px},{start_y};{px},{mid1_y};{px},{mid2_y};{px},{end_y}"
      keyTimes="0;0.34;0.7;1" dur="{dur_val}s" begin="{begin_val}s" repeatCount="indefinite"/>
    <animate attributeName="opacity"
      values="0;0.96;0.96;0.2;0"
      keyTimes="0;0.1;0.78;0.92;1" dur="{dur_val}s" begin="{begin_val}s" repeatCount="indefinite"/>
    {rects}
  </g>"""
        )

    # Bottom subtle Tetris row-clear pulse line
    legend_cells = []
    for i, fill in enumerate(t["grid_levels"]):
        lx = 718 + i * 16
        legend_cells.append(f'  <rect x="{lx}" y="35" width="11" height="11" rx="3" fill="{fill}"/>')

    # Decorative M3E mini-piece icon on the left
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="206" viewBox="0 0 880 206" fill="none">
  <title>{html.escape(title)}</title>
  <rect x="0.5" y="0.5" width="879" height="205" rx="28" fill="{t['surface']}" stroke="{t['outline']}" stroke-width="1"/>
{_m3e_bg_shapes_tetris(t)}

  <!-- Header -->
  <g transform="translate(32, 27)">
    <rect x="0" y="10" width="10" height="10" rx="3" fill="{t['primary']}"/>
    <rect x="12" y="10" width="10" height="10" rx="3" fill="{t['tertiary']}"/>
    <rect x="24" y="10" width="10" height="10" rx="3" fill="{t['primary']}"/>
    <rect x="12" y="-2" width="10" height="10" rx="3" fill="{t['primary_container']}" stroke="{t['primary']}" stroke-width="1.2"/>
  </g>
  <text x="80" y="45" fill="{t['text']}" font-family="{FONT_SANS}" font-size="19" font-weight="700" letter-spacing="-0.02em">{html.escape(title)}</text>

  <!-- Legend -->
  <text x="708" y="44.5" text-anchor="end" fill="{t['muted']}" font-family="{FONT_SANS}" font-size="11.5">{html.escape(lbl_less)}</text>
{chr(10).join(legend_cells)}
  <text x="808" y="44.5" fill="{t['muted']}" font-family="{FONT_SANS}" font-size="11.5">{html.escape(lbl_more)}</text>

  <!-- Playfield container -->
  <rect x="28" y="66" width="824" height="122" rx="18" fill="{t['surface_high']}" opacity="0.55"/>
  <clipPath id="tetris-clip">
    <rect x="30" y="68" width="820" height="118" rx="16"/>
  </clipPath>

  <g clip-path="url(#tetris-clip)">
{chr(10).join(cells)}
{chr(10).join(falling_svg)}
    <!-- Subtle clearing row highlight -->
    <rect x="30" y="{origin_y + 6 * pitch}" width="820" height="{cell}" rx="4" fill="{t['primary']}" opacity="0">
      <animate attributeName="opacity" values="0;0;0.38;0;0" keyTimes="0;0.68;0.76;0.86;1" dur="5.8s" repeatCount="indefinite"/>
    </rect>
  </g>
{_snow_layer_svg(880, 206, theme_name, count=16, drift_h=11, seed=23)}
</svg>
"""


def _truncate(text: str, limit: int = 48) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def render_project_card_svg(project: dict, lang: str, theme_name: str, idx: int) -> str:
    """Render compact clickable M3E repository card SVG (432x96) paired with flush buttons below."""
    t = THEMES[theme_name]
    name = _truncate(project.get("name") or "Project", 28)
    default_desc = "Открыть репозиторий на GitHub" if lang == "ru" else "Open repository on GitHub"
    desc = _truncate(project.get("description") or default_desc, 44)
    prog_lang = project.get("language") or "Repo"
    lang_color = LANG_COLORS.get(prog_lang, t["primary"])
    stars = int(project.get("stars") or 0)
    cookie_small = _scallop_path(12, 8.4, 6)
    softburst = _scallop_path(10.5, 7.2, 10)
    initial = (project.get("name") or "P")[:1].upper()
    dur_rot = 9 + (idx % 3)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="432" height="96" viewBox="0 0 432 96" fill="none">
  <title>{html.escape(name)}</title>
  <rect x="0.5" y="0.5" width="431" height="95" rx="22" fill="{t['surface']}" stroke="{t['outline']}" stroke-width="1"/>
{_snow_layer_svg(432, 96, theme_name, count=6, drift_h=6, seed=31 + idx)}
  <g opacity="0.72">
    <g transform="translate(392, 32)"><g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{dur_rot}s" repeatCount="indefinite"/>
      <path d="{cookie_small if idx % 2 == 0 else softburst}" fill="{t['deco_a']}"/>
    </g></g>
  </g>

  <!-- Repo badge icon -->
  <rect x="20" y="20" width="38" height="38" rx="13" fill="{t['primary_container']}"/>
  <text x="39" y="45" text-anchor="middle" fill="{t['primary']}" font-family="{FONT_SANS}" font-size="16" font-weight="800">{html.escape(initial)}</text>

  <!-- Repo title & description -->
  <text x="72" y="36" fill="{t['text']}" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" letter-spacing="-0.01em">{html.escape(name)}</text>
  <text x="72" y="55" fill="{t['muted']}" font-family="{FONT_SANS}" font-size="12">{html.escape(desc)}</text>

  <!-- Compact bottom meta -->
  <circle cx="78" cy="76" r="4" fill="{lang_color}"/>
  <text x="88" y="80" fill="{t['secondary']}" font-family="{FONT_SANS}" font-size="11.5" font-weight="600">{html.escape(_truncate(prog_lang, 10))}</text>
  <text x="158" y="80" fill="{t['muted']}" font-family="{FONT_MONO}" font-size="11.5" font-weight="600">★ {stars}</text>
  <text x="408" y="80" text-anchor="end" fill="{t['primary']}" font-family="{FONT_SANS}" font-size="13" font-weight="700">↗</text>
</svg>
"""


def render_pill_button_svg(label: str, theme_name: str, accent: bool = False) -> str:
    """Render a minimal M3E pill button SVG (height 26) for Website / Release version."""
    t = THEMES[theme_name]
    w = max(72, int(len(label) * 7.6 + 28))
    fill = t["primary_container"] if accent else t["surface_high"]
    stroke = t["primary"] if accent else t["outline"]
    text_c = t["on_primary_container"] if accent else t["text"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="26" viewBox="0 0 {w} 26" fill="none">
  <title>{html.escape(label)}</title>
  <rect x="0.5" y="0.5" width="{w - 1}" height="25" rx="12.5" fill="{fill}" stroke="{stroke}" stroke-width="1"/>
  <text x="{w / 2:.1f}" y="17" text-anchor="middle" fill="{text_c}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700">{html.escape(label)}</text>
</svg>
"""


def update_readme_projects(projects: list[dict]) -> None:
    """Update inline RU and EN clickable project card blocks inside README.md (and README.en.md)."""
    if not projects:
        return

    def _build_cards_html(lang: str) -> str:
        # Pair cards side-by-side; Website pill on the LEFT, version pill on the RIGHT right under each card
        rows = []
        for i in range(0, len(projects), 2):
            chunk = projects[i : i + 2]
            cells = []
            for offset, proj in enumerate(chunk):
                idx = i + offset
                url = html.escape(proj["url"], quote=True)
                alt = html.escape(proj["name"], quote=True)
                dark_src = f"./assets/project-{idx}-{lang}-dark.png"
                light_src = f"./assets/project-{idx}-{lang}-light.png"
                card = (
                    f'<a href="{url}"><picture>'
                    f'<source media="(prefers-color-scheme: dark)" srcset="{dark_src}">'
                    f'<source media="(prefers-color-scheme: light)" srcset="{light_src}">'
                    f'<img alt="{alt}" src="{dark_src}" width="100%">'
                    f'</picture></a>'
                )
                left_btn = ""
                right_btn = ""
                if proj.get("homepage"):
                    hp = html.escape(proj["homepage"], quote=True)
                    site_dark = f"./assets/project-{idx}-site-{lang}-dark.svg"
                    site_light = f"./assets/project-{idx}-site-{lang}-light.svg"
                    site_alt = "Сайт" if lang == "ru" else "Website"
                    left_btn = (
                        f'<a href="{hp}"><picture>'
                        f'<source media="(prefers-color-scheme: dark)" srcset="{site_dark}">'
                        f'<source media="(prefers-color-scheme: light)" srcset="{site_light}">'
                        f'<img alt="{site_alt}" src="{site_dark}" height="26">'
                        f'</picture></a>'
                    )
                if proj.get("release_tag") and proj.get("release_dl"):
                    dl = html.escape(proj["release_dl"], quote=True)
                    tag = html.escape(proj["release_tag"], quote=True)
                    dl_dark = f"./assets/project-{idx}-dl-{lang}-dark.svg"
                    dl_light = f"./assets/project-{idx}-dl-{lang}-light.svg"
                    right_btn = (
                        f'<a href="{dl}"><picture>'
                        f'<source media="(prefers-color-scheme: dark)" srcset="{dl_dark}">'
                        f'<source media="(prefers-color-scheme: light)" srcset="{dl_light}">'
                        f'<img alt="{tag}" src="{dl_dark}" height="26">'
                        f'</picture></a>'
                    )
                inner = card
                if left_btn or right_btn:
                    spacer = "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;" if (left_btn and right_btn) else ""
                    inner += f'<br>{left_btn}{spacer}{right_btn}'
                cells.append(f'<td align="center" width="50%" valign="top">{inner}</td>')
            rows.append("<tr>" + "".join(cells) + "</tr>")
        return '<table width="100%">' + "".join(rows) + "</table>"

    def _replace_marker(content: str, start_tag: str, end_tag: str, inner: str) -> str:
        if start_tag not in content or end_tag not in content:
            return content
        before = content.split(start_tag, 1)[0]
        after = content.split(end_tag, 1)[1]
        return before + start_tag + "\n" + inner + "\n" + end_tag + after

    readme_path = ROOT / "README.md"
    if readme_path.exists():
        content = readme_path.read_text(encoding="utf-8")
        content = _replace_marker(content, "<!-- PROJECTS_RU:START -->", "<!-- PROJECTS_RU:END -->", _build_cards_html("ru"))
        content = _replace_marker(content, "<!-- PROJECTS_EN:START -->", "<!-- PROJECTS_EN:END -->", _build_cards_html("en"))
        readme_path.write_text(content, encoding="utf-8")
        print("Updated inline RU & EN projects blocks in README.md")

    en_path = ROOT / "README.en.md"
    if en_path.exists():
        content = en_path.read_text(encoding="utf-8")
        content = _replace_marker(content, "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->", _build_cards_html("en"))
        en_path.write_text(content, encoding="utf-8")
        print("Updated projects block in README.en.md")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_github_data()
    print(f"Fetched data for {USERNAME} (live={stats['live']}, repos={stats['public_repos']}, projects={len(stats['projects'])}, commits={stats['commits_year']})")

    for lang in ("ru", "en"):
        for theme in ("dark", "light"):
            path = ASSETS_DIR / f"stats-{lang}-{theme}.svg"
            path.write_text(render_stats_svg(stats, lang, theme), encoding="utf-8")
            print(f"Wrote {path.relative_to(ROOT)}")

    for lang in ("ru", "en"):
        for theme in ("dark", "light"):
            path = ASSETS_DIR / f"tetris-{lang}-{theme}.svg"
            path.write_text(render_tetris_svg(stats, lang, theme), encoding="utf-8")
            print(f"Wrote {path.relative_to(ROOT)}")

    # Auto-generate clickable project cards
    for old in ASSETS_DIR.glob("project-*.svg"):
        old.unlink()
    for idx, proj in enumerate(stats["projects"]):
        for lang in ("ru", "en"):
            for theme in ("dark", "light"):
                path = ASSETS_DIR / f"project-{idx}-{lang}-{theme}.svg"
                path.write_text(render_project_card_svg(proj, lang, theme, idx), encoding="utf-8")
                print(f"Wrote {path.relative_to(ROOT)}")
                if proj.get("homepage"):
                    site_label = "Сайт ↗" if lang == "ru" else "Site ↗"
                    sp = ASSETS_DIR / f"project-{idx}-site-{lang}-{theme}.svg"
                    sp.write_text(render_pill_button_svg(site_label, theme, accent=False), encoding="utf-8")
                    print(f"Wrote {sp.relative_to(ROOT)}")
                if proj.get("release_tag") and proj.get("release_dl"):
                    # Only the version tag on the download button, nothing extra
                    dp = ASSETS_DIR / f"project-{idx}-dl-{lang}-{theme}.svg"
                    dp.write_text(render_pill_button_svg(proj["release_tag"], theme, accent=True), encoding="utf-8")
                    print(f"Wrote {dp.relative_to(ROOT)}")
    update_readme_projects(stats["projects"])


if __name__ == "__main__":
    main()
