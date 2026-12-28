#!/usr/bin/env python3
"""Generate crisp 2x Retina M3E project card PNGs with real icons fetched from each repo.

Uses GitHub Trees API (with GITHUB_TOKEN) to locate the repo's real icon/logo:
- prefers app icons (ic_launcher-playstore.png, ic_launcher.png, logo.png, icon.png, app_icon.png)
- falls back to a clean M3E letter squircle if no icon image is found in the repo.
Saves assets/project-{idx}-{lang}-{theme}.png (so icons always render on GitHub without camo stripping).
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import pathlib
import urllib.error
import urllib.request
from PIL import Image, ImageDraw, ImageFont

USERNAME = os.environ.get("GITHUB_USERNAME", "Vaniahorosh").strip() or "Vaniahorosh"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

W, H = 432, 96
SCALE = 2

THEMES = {
    "dark": {
        "surface": (19, 17, 24, 255),
        "outline": (50, 44, 66, 255),
        "primary": (203, 181, 255, 255),
        "primary_container": (67, 49, 107, 255),
        "secondary": (201, 190, 216, 255),
        "text": (239, 234, 247, 255),
        "muted": (157, 146, 176, 255),
        "deco_a": (83, 62, 135, 195),
        "drift": (239, 234, 247, 195),
        "page_bg": (13, 17, 23),
    },
    "light": {
        "surface": (255, 255, 255, 255),
        "outline": (211, 200, 232, 255),
        "primary": (103, 78, 167, 255),
        "primary_container": (232, 221, 254, 255),
        "secondary": (93, 83, 112, 255),
        "text": (27, 22, 38, 255),
        "muted": (99, 88, 119, 255),
        "deco_a": (214, 198, 250, 215),
        "drift": (244, 240, 252, 235),
        "page_bg": (255, 255, 255),
    },
}

LANG_COLORS = {
    "Java": (240, 158, 84, 255),
    "Kotlin": (178, 140, 255, 255),
    "CSS": (86, 182, 232, 255),
    "HTML": (240, 122, 96, 255),
    "JavaScript": (232, 211, 102, 255),
    "TypeScript": (88, 166, 240, 255),
    "Python": (103, 185, 138, 255),
    "C++": (227, 138, 181, 255),
    "C#": (137, 201, 126, 255),
    "Shell": (120, 194, 164, 255),
}

ICON_KEYWORDS = [
    ("ic_launcher-playstore.png", 100),
    ("app_icon.png", 96),
    ("logo.png", 92),
    ("icon.png", 90),
    ("mipmap-xxxhdpi/ic_launcher.png", 88),
    ("mipmap-xxxhdpi/ic_launcher_round.png", 86),
    ("mipmap-xxhdpi/ic_launcher.png", 84),
    ("ic_launcher.png", 80),
    ("logo.jpg", 70),
    ("icon.jpg", 68),
    ("appicon.png", 66),
    ("favicon.png", 62),
    ("icon.ico", 58),
    ("app.ico", 56),
]


def _request_json(url: str) -> dict | list:
    headers = {
        "User-Agent": f"{USERNAME}-profile-updater",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_bytes(url: str) -> bytes:
    headers = {"User-Agent": f"{USERNAME}-profile-updater"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _truncate(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def fetch_projects() -> list[dict]:
    repos = _request_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    if not isinstance(repos, list):
        return []
    out = []
    for r in repos:
        if r.get("fork") or (r.get("name") or "").lower() == USERNAME.lower():
            continue
        out.append({
            "name": r.get("name") or "",
            "description": (r.get("description") or "").strip(),
            "stars": int(r.get("stargazers_count") or 0),
            "language": r.get("language") or "Repo",
            "default_branch": r.get("default_branch") or "main",
            "updated_at": r.get("pushed_at") or r.get("updated_at") or "",
        })
    out.sort(key=lambda x: (x["stars"], x["updated_at"]), reverse=True)
    return out[:4]


def fetch_repo_icon(repo_name: str, branch: str) -> Image.Image | None:
    """Search repo file tree for the best icon/logo image."""
    try:
        tree_data = _request_json(f"https://api.github.com/repos/{USERNAME}/{repo_name}/git/trees/{branch}?recursive=1")
    except (urllib.error.URLError, ValueError, TimeoutError):
        return None
    tree = tree_data.get("tree") if isinstance(tree_data, dict) else []
    if not isinstance(tree, list):
        return None

    best_score = -1
    best_path = ""
    for node in tree:
        if node.get("type") != "blob":
            continue
        path = node.get("path") or ""
        low = path.lower()
        if not low.endswith((".png", ".jpg", ".jpeg", ".ico", ".webp")):
            continue
        # Skip test/screenshot folders
        if any(skip in low for skip in ("screenshot", "banner", "preview", "mock", "node_modules", "/test/")):
            continue
        score = -1
        for kw, pts in ICON_KEYWORDS:
            if low.endswith(kw):
                score = max(score, pts)
            elif kw.split(".")[0] in pathlib.Path(low).name:
                score = max(score, pts - 25)
        if score > best_score:
            best_score = score
            best_path = path

    if not best_path or best_score < 35:
        return None

    raw_url = f"https://raw.githubusercontent.com/{USERNAME}/{repo_name}/{branch}/{best_path}"
    try:
        data = _download_bytes(raw_url)
        img = Image.open(io.BytesIO(data)).convert("RGBA")
        print(f"Found icon for {repo_name}: {best_path} ({img.size[0]}x{img.size[1]})")
        return img
    except Exception as exc:
        print(f"[warn] Could not load icon {best_path} for {repo_name}: {exc}")
        return None


def smooth_cookie_pts(cx: float, cy: float, ro: float, ri: float, lobes: int) -> list[tuple[float, float]]:
    pts = []
    total = lobes * 12
    for i in range(total):
        th = (i / total) * 2 * math.pi
        wave = 0.5 * (1.0 + math.cos(lobes * th))
        r = ri + (ro - ri) * (wave ** 0.72)
        ang = th - math.pi / 2
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    return pts


def render_card(proj: dict, icon: Image.Image | None, lang: str, theme_name: str, idx: int) -> None:
    t = THEMES[theme_name]
    canvas = Image.new("RGBA", (W * SCALE, H * SCALE), t["surface"])
    draw = ImageDraw.Draw(canvas)

    # Subtle snowdrift caps on top border
    for x0, x1, amp in [(28, 138, 6.5), (274, 396, 7.0)]:
        pts = [(x0 * SCALE, 0)]
        for s in range(17):
            frac = s / 16
            px = (x0 + (x1 - x0) * frac) * SCALE
            py = (amp * math.sin(frac * math.pi) * (0.75 + 0.25 * math.sin(frac * 3 * math.pi))) * SCALE
            pts.append((px, py))
        pts.append((x1 * SCALE, 0))
        draw.polygon(pts, fill=t["drift"])

    # Official M3E decorative shape (Cookie6Sided / SoftBurst)
    lobes = 6 if idx % 2 == 0 else 10
    draw.polygon(smooth_cookie_pts(392 * SCALE, 34 * SCALE, 12 * SCALE, 8.4 * SCALE, lobes), fill=t["deco_a"])

    # Icon squircle (real repo icon if found, else M3E initial badge)
    ix, iy, isize = 20 * SCALE, 20 * SCALE, 42 * SCALE
    mask = Image.new("L", (isize, isize), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, isize - 1, isize - 1], radius=13 * SCALE, fill=255)
    if icon is not None:
        bg_badge = Image.new("RGBA", (isize, isize), t["primary_container"])
        resized = icon.resize((isize, isize), Image.LANCZOS)
        bg_badge.alpha_composite(resized)
        canvas.paste(bg_badge, (ix, iy), mask)
    else:
        badge = Image.new("RGBA", (isize, isize), t["primary_container"])
        bd = ImageDraw.Draw(badge)
        ifont = load_font(18 * SCALE, bold=True)
        initial = (proj["name"] or "P")[:1].upper()
        bd.text((isize / 2, isize / 2), initial, font=ifont, fill=t["primary"], anchor="mm")
        canvas.paste(badge, (ix, iy), mask)

    # Text
    title_f = load_font(15.5 * SCALE, bold=True)
    desc_f = load_font(12 * SCALE, bold=False)
    meta_f = load_font(11.5 * SCALE, bold=True)
    arrow_f = load_font(14 * SCALE, bold=True)

    name = _truncate(proj["name"], 26)
    fallback_desc = "Открыть репозиторий" if lang == "ru" else "Open repository"
    desc = _truncate(proj["description"] or fallback_desc, 42)
    draw.text((74 * SCALE, 22 * SCALE), name, font=title_f, fill=t["text"])
    draw.text((74 * SCALE, 44 * SCALE), desc, font=desc_f, fill=t["muted"])

    # Bottom meta row
    prog = proj["language"] or "Repo"
    lc = LANG_COLORS.get(prog, t["primary"])
    dr = 4 * SCALE
    draw.ellipse([78 * SCALE - dr, 76 * SCALE - dr, 78 * SCALE + dr, 76 * SCALE + dr], fill=lc)
    draw.text((88 * SCALE, 69 * SCALE), _truncate(prog, 10), font=meta_f, fill=t["secondary"])
    draw.text((160 * SCALE, 69 * SCALE), f"★ {proj['stars']}", font=meta_f, fill=t["muted"])
    draw.text((408 * SCALE, 76 * SCALE), "↗", font=arrow_f, fill=t["primary"], anchor="rm")

    # Round outer card & smooth onto GitHub page bg
    card_mask = Image.new("L", (W * SCALE, H * SCALE), 0)
    ImageDraw.Draw(card_mask).rounded_rectangle([0, 0, W * SCALE - 1, H * SCALE - 1], radius=22 * SCALE, fill=255)
    out = Image.new("RGBA", (W * SCALE, H * SCALE), t["page_bg"] + (255,))
    out.paste(canvas, (0, 0), card_mask)
    ImageDraw.Draw(out).rounded_rectangle([0, 0, W * SCALE - 1, H * SCALE - 1], radius=22 * SCALE, outline=t["outline"], width=SCALE)

    out_path = ASSETS / f"project-{idx}-{lang}-{theme_name}.png"
    out.convert("RGB").save(out_path, format="PNG", optimize=True)
    print(f"Wrote {out_path.relative_to(ROOT)}")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for old in ASSETS.glob("project-*-*-*.png"):
        old.unlink()
    projects = fetch_projects()
    for idx, proj in enumerate(projects):
        skip_icons = {"prime_messenger"}
        icon = None if proj["name"].lower() in skip_icons else fetch_repo_icon(proj["name"], proj["default_branch"])
        for lang in ("ru", "en"):
            for theme in ("dark", "light"):
                render_card(proj, icon, lang, theme, idx)


if __name__ == "__main__":
    main()
