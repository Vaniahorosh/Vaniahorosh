#!/usr/bin/env python3
"""Generate animated M3E Hero GIF cards with strictly official M3E shapes.

Runs in GitHub Actions (uses Pillow + DejaVu/Liberation sans fonts).
Renders a seamless 24-frame loop where:
- The Cookie9Sided halo frame behind the photo smoothly rotates
- All official small M3E background shapes gently rotate & float
- The photo inside Cookie9Sided stays crisp and upright
"""

from __future__ import annotations

import math
import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
AVATAR_PATH = ASSETS / "avatar.jpg"

W, H = 880, 248
SCALE = 2
FRAMES = 48
FRAME_MS = 120  # calm ~5.76s seamless loop (slow, cozy drift)

THEMES = {
    "dark": {
        "surface": (19, 17, 24, 255),
        "surface_high": (28, 25, 36, 255),
        "outline": (50, 44, 66, 255),
        "primary": (203, 181, 255, 255),
        "primary_container": (67, 49, 107, 195),
        "secondary": (201, 190, 216, 255),
        "text": (239, 234, 247, 255),
        "deco_a": (83, 62, 135, 210),
        "deco_b": (61, 46, 102, 220),
        "deco_c": (99, 69, 132, 210),
        "java": (240, 158, 84, 255),
        "kotlin": (185, 147, 255, 255),
        "css": (109, 192, 240, 255),
    },
    "light": {
        "surface": (255, 255, 255, 255),
        "surface_high": (243, 239, 250, 255),
        "outline": (211, 200, 232, 255),
        "primary": (103, 78, 167, 255),
        "primary_container": (232, 221, 254, 220),
        "secondary": (93, 83, 112, 255),
        "text": (27, 22, 38, 255),
        "deco_a": (214, 198, 250, 225),
        "deco_b": (228, 217, 252, 235),
        "deco_c": (242, 213, 234, 225),
        "java": (201, 109, 28, 255),
        "kotlin": (116, 68, 217, 255),
        "css": (27, 122, 181, 255),
    },
}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    ]
    for path in candidates:
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def smooth_closed_polygon(cx: float, cy: float, r_outer: float, r_inner: float, lobes: int, rot_deg: float = 0.0, samples_per_lobe: int = 16) -> list[tuple[float, float]]:
    """Generate smooth official M3E scalloped polygon (Cookie / SoftBurst / Sunny / Clover)."""
    pts: list[tuple[float, float]] = []
    total = lobes * samples_per_lobe
    rot = math.radians(rot_deg)
    for i in range(total):
        theta = (i / total) * (2.0 * math.pi)
        # Cosine wave smoothly interpolates between outer and inner radius
        wave = 0.5 * (1.0 + math.cos(lobes * theta))
        # Slight power curve gives softer, rounder M3E cookie lobes
        r = r_inner + (r_outer - r_inner) * (wave ** 0.72)
        ang = theta - math.pi / 2.0 + rot
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    return pts


def rotated_round_rect(draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, radius: float, angle_deg: float, fill: tuple) -> None:
    pad = 8
    tmp_size = int(max(w, h) * 1.6) + pad * 2
    tmp = Image.new("RGBA", (tmp_size, tmp_size), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    x0 = (tmp_size - w) / 2
    y0 = (tmp_size - h) / 2
    td.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=radius, fill=fill)
    rot = tmp.rotate(-angle_deg, resample=Image.BICUBIC)
    draw._image.alpha_composite(rot, (int(cx - tmp_size / 2), int(cy - tmp_size / 2)))


def prepare_avatar_cookie(size: int) -> tuple[Image.Image, Image.Image]:
    """Crop avatar cleanly and mask inside official Cookie9Sided."""
    src = Image.open(AVATAR_PATH).convert("RGBA")
    sw, sh = src.size
    crop = int(min(sw, sh) * 0.72)
    x0 = (sw - crop) // 2
    y0 = max(0, int((sh - crop) * 0.42))
    if y0 + crop > sh:
        y0 = sh - crop
    cropped = src.crop((x0, y0, x0 + crop, y0 + crop)).resize((size, size), Image.LANCZOS)

    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    pts = smooth_closed_polygon(size / 2, size / 2, size * 0.488, size * 0.410, 9, rot_deg=0.0)
    md.polygon(pts, fill=255)

    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(cropped, (0, 0), mask)
    return out, mask


def build_base_mask() -> Image.Image:
    m = Image.new("L", (W * SCALE, H * SCALE), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, W * SCALE - 1, H * SCALE - 1], radius=30 * SCALE, fill=255)
    return m


def render_hero_gif(lang: str, theme_name: str, avatar_img: Image.Image, card_mask: Image.Image) -> None:
    t = THEMES[theme_name]
    greeting = "Привет, я Иван" if lang == "ru" else "Hi, I'm Ivan"
    subtitle = "@Vaniahorosh · разработчик" if lang == "ru" else "@Vaniahorosh · developer"
    chip_k = "Kotlin · база" if lang == "ru" else "Kotlin · basics"

    title_font = load_font(34 * SCALE, bold=True)
    sub_font = load_font(17 * SCALE, bold=False)
    pill_font = load_font(12.5 * SCALE, bold=True)

    # Pre-render static foreground text + pills layer once for speed and razor sharpness
    fg = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    fd.text((38 * SCALE, 56 * SCALE), greeting, font=title_font, fill=t["text"])
    fd.text((40 * SCALE, 114 * SCALE), subtitle, font=sub_font, fill=t["secondary"])

    pills = [
        (40, 84, t["java"], "Java"),
        (134, 124, t["kotlin"], chip_k),
        (268, 78, t["css"], "CSS"),
        (356, 92, t["primary"], "UI / UX"),
    ]
    py = 166 * SCALE
    ph = 32 * SCALE
    for px, pw, dot_c, label in pills:
        x0, x1 = px * SCALE, (px + pw) * SCALE
        fd.rounded_rectangle([x0, py, x1, py + ph], radius=ph // 2, fill=t["surface_high"], outline=t["outline"], width=SCALE)
        dr = 4 * SCALE
        dcx = (px + 17) * SCALE
        dcy = py + ph // 2
        fd.ellipse([dcx - dr, dcy - dr, dcx + dr, dcy + dr], fill=dot_c)
        fd.text(((px + 29) * SCALE, py + 8 * SCALE), label, font=pill_font, fill=t["text"])

    # Pre-render Cookie9Sided border ring once
    ring = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    cookie_cx, cookie_cy = 724 * SCALE, 124 * SCALE
    av_size = avatar_img.size[0]
    ring_pts = smooth_closed_polygon(cookie_cx, cookie_cy, 88 * SCALE, 74 * SCALE, 9, rot_deg=0.0)
    rd.polygon(ring_pts, outline=t["primary"], width=int(2.8 * SCALE))

    # Build card background with soft radial purple glow
    bg_base = Image.new("RGBA", (W * SCALE, H * SCALE), t["surface"])
    glow = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(240, 20, -18):
        alpha = int(14 * (1 - r / 240))
        c = (*t["primary"][:3], alpha)
        gd.ellipse(
            [cookie_cx - r * SCALE * 1.1, cookie_cy - r * SCALE, cookie_cx + r * SCALE * 1.1, cookie_cy + r * SCALE],
            fill=c,
        )
    bg_base.alpha_composite(glow)

    # Pre-render subtle winter snowdrift caps along top edge of Hero card
    snow_layer = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
    sd = ImageDraw.Draw(snow_layer)
    drift_col = (239, 234, 247, 205) if theme_name == "dark" else (244, 240, 252, 240)
    for x0, x1, amp in [(44, 260, 11), (340, 540, 9), (600, 836, 12)]:
        pts = [(x0 * SCALE, 0)]
        steps = 20
        for s in range(steps + 1):
            frac = s / steps
            px = (x0 + (x1 - x0) * frac) * SCALE
            # Smooth soft double-mound snowdrift
            py = (amp * math.sin(frac * math.pi) * (0.75 + 0.25 * math.sin(frac * 3 * math.pi))) * SCALE
            pts.append((px, py))
        pts.append((x1 * SCALE, 0))
        sd.polygon(pts, fill=drift_col)

    # Fixed lightweight snowflake tracks (14 flakes, seamless vertical loop)
    flake_col = (255, 255, 255, 165) if theme_name == "dark" else (180, 155, 235, 170)
    flakes = [
        (64, 18, 2.2, 10), (142, 72, 1.8, -8), (228, 34, 2.6, 12), (312, 116, 1.9, -10),
        (388, 52, 2.3, 8), (464, 144, 1.7, -6), (542, 26, 2.5, 10), (618, 96, 2.0, -12),
        (694, 42, 1.8, 6), (768, 124, 2.4, -8), (826, 66, 2.1, 10), (108, 198, 2.0, -10),
        (348, 212, 1.8, 8), (586, 206, 2.2, -6),
    ]

    frames: list[Image.Image] = []
    for f in range(FRAMES):
        phase = f / FRAMES  # 0..1 seamless loop
        angle = phase * 360.0
        bob = math.sin(phase * 2.0 * math.pi)
        bob_cos = math.cos(phase * 2.0 * math.pi)

        canvas = bg_base.copy()
        draw = ImageDraw.Draw(canvas)

        # Strictly official M3E animated background shapes
        # 1. Cookie6Sided (rotates one full 6-fold step = 60 deg per loop for seamless speed!)
        draw.polygon(smooth_closed_polygon(398 * SCALE, (44 + bob * 3) * SCALE, 15 * SCALE, 11 * SCALE, 6, 12 + phase * 60), fill=t["deco_a"])
        # 2. Cookie4Sided (rotates 90 deg per loop = seamless)
        draw.polygon(smooth_closed_polygon(526 * SCALE, (196 - bob * 5) * SCALE, 14 * SCALE, 8.8 * SCALE, 4, 15 - phase * 90), fill=t["deco_b"])
        # 3. Sunny (8 lobes, 45 deg = seamless)
        draw.polygon(smooth_closed_polygon(818 * SCALE, (164 + bob_cos * 4) * SCALE, 11 * SCALE, 7.8 * SCALE, 8, phase * 45), fill=t["deco_a"])
        # 4. SoftBurst (10 lobes, 36 deg = seamless)
        draw.polygon(smooth_closed_polygon(578 * SCALE, (108 + bob * 5) * SCALE, 13.5 * SCALE, 9.2 * SCALE, 10, phase * 36), fill=t["deco_c"])
        # 5. Clover4Leaf (90 deg = seamless)
        draw.polygon(smooth_closed_polygon(442 * SCALE, (98 - bob_cos * 4) * SCALE, 11.5 * SCALE, 6.8 * SCALE, 4, 45 + phase * 90), fill=t["deco_a"])
        # 6. SoftBurst small top-right
        draw.polygon(smooth_closed_polygon(832 * SCALE, (82 + bob * 4) * SCALE, 10 * SCALE, 6.8 * SCALE, 10, -phase * 36), fill=t["deco_c"])

        # 7. Slanted / rounded Square
        rotated_round_rect(draw, 492 * SCALE, (68 - bob * 5) * SCALE, 22 * SCALE, 22 * SCALE, 6 * SCALE, 18 + bob_cos * 8, t["deco_b"])
        # 8. Pills
        rotated_round_rect(draw, 566 * SCALE, (36 + bob_cos * 4) * SCALE, 34 * SCALE, 14 * SCALE, 7 * SCALE, -18 + bob * 5, t["deco_a"])
        rotated_round_rect(draw, 262 * SCALE, (34 + bob * 4) * SCALE, 24 * SCALE, 10 * SCALE, 5 * SCALE, 14 - bob_cos * 5, t["deco_a"])
        rotated_round_rect(draw, 478 * SCALE, (214 - bob_cos * 4) * SCALE, 28 * SCALE, 11 * SCALE, 5.5 * SCALE, -12 + bob * 5, t["deco_a"])
        # 9. Diamond
        rotated_round_rect(draw, 830 * SCALE, (206 + bob * 5) * SCALE, 18 * SCALE, 18 * SCALE, 5 * SCALE, 45 + bob_cos * 10, t["deco_b"])

        # 10. Arch
        ax, ay = 508 * SCALE, (138 + bob * 4) * SCALE
        ar = 10 * SCALE
        draw.pieslice([ax - ar, ay - ar, ax + ar, ay + ar], 180, 360, fill=t["deco_a"])
        draw.rectangle([ax - ar, ay, ax + ar, ay + ar], fill=t["deco_a"])

        # 11. Circles
        for cx, cy, rr, clr, dy in [
            (449, 141, 5, t["deco_a"], bob * 3),
            (322, 38, 6.5, t["deco_b"], -bob_cos * 3),
            (842, 44, 6.5, t["deco_a"], bob * 4),
            (621, 219, 5.5, t["deco_c"], -bob * 4),
            (36, 156, 4.5, t["deco_b"], bob_cos * 3),
        ]:
            draw.ellipse(
                [(cx - rr) * SCALE, (cy - rr + dy) * SCALE, (cx + rr) * SCALE, (cy + rr + dy) * SCALE],
                fill=clr,
            )

        # Upright photo inside Cookie9Sided + purple outline (no halo shape behind it)
        canvas.alpha_composite(avatar_img, (int(cookie_cx - av_size / 2), int(cookie_cy - av_size / 2)))
        canvas.alpha_composite(ring)

        # Foreground text & pills
        canvas.alpha_composite(fg)

        # Gentle winter snowfall + subtle top snowdrifts
        for fx0, fy0, fr, fdx in flakes:
            fy = (fy0 + phase * H) % H
            fx = fx0 + math.sin(phase * 2.0 * math.pi) * fdx
            draw.ellipse(
                [(fx - fr) * SCALE, (fy - fr) * SCALE, (fx + fr) * SCALE, (fy + fr) * SCALE],
                fill=flake_col,
            )
        canvas.alpha_composite(snow_layer)

        # Outer card rounded mask + border
        out = Image.new("RGBA", (W * SCALE, H * SCALE), t["surface"][:3] + (0,))
        out.paste(canvas, (0, 0), card_mask)
        od = ImageDraw.Draw(out)
        od.rounded_rectangle([0, 0, W * SCALE - 1, H * SCALE - 1], radius=30 * SCALE, outline=t["outline"], width=SCALE)

        # Downsample sharply to 1x and quantize to adaptive 256-color GIF frame
        small = out.resize((W, H), Image.LANCZOS)
        # Composite onto GitHub page bg so rounded corners stay silky smooth (no 1-bit GIF jagged edges)
        page_bg = (13, 17, 23) if theme_name == "dark" else (255, 255, 255)
        flat = Image.new("RGB", (W, H), page_bg)
        flat.paste(small, (0, 0), small.split()[3])
        frames.append(flat.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG))

    out_path = ASSETS / f"hero-{lang}-{theme_name}.gif"
    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Wrote {out_path.relative_to(ROOT)} ({out_path.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    if not AVATAR_PATH.exists():
        raise FileNotFoundError(f"Missing avatar photo: {AVATAR_PATH}")
    avatar_img, _ = prepare_avatar_cookie(180 * SCALE)
    card_mask = build_base_mask()
    for lang in ("ru", "en"):
        for theme in ("dark", "light"):
            render_hero_gif(lang, theme, avatar_img, card_mask)


if __name__ == "__main__":
    main()
