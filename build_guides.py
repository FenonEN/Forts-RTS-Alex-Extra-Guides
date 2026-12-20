"""Build the 2-image boxless dense Discord flowchart PNGs and interactive web guide from guides/counterplay.json."""

from __future__ import annotations

import json
import random
import urllib.parse
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import build_data_check


ROOT_DIR = Path(__file__).resolve().parent
GUIDES_DIR = ROOT_DIR / "guides"
DATA_PATH = GUIDES_DIR / "counterplay.json"
WEB_OUT_PATH = GUIDES_DIR / "counterplay.html"
DISCORD_OUT_DIR = GUIDES_DIR / "discord"

# 2-image dense boxless flowchart pages (2560x1440)
DENSE_PAGES = [
    {
        "filename": "Part1_Page1.png",
        "label": "Part 1 — Page 1 (11 Weapons)",
        "columns": [
            ["terrabeamomutron_2000", "ultraconcentrated_laser", "hydraconcentrated_laser", "rapper"],
            ["scrapper", "cannon_mkv", "100mm_autoreloaded_cannon", "nuclear_impulsive_rocket"],
            ["sprayer", "fragminigun", "metal_shredder"],
        ],
        "branch_pitch": 94,
        "weapon_max": (240, 160),
        "counter_max": (106, 80),
    },
    {
        "filename": "Part1_Page2.png",
        "label": "Part 1 — Page 2 (6 Weapons)",
        "columns": [
            ["nuclear_emp_warhead", "orbital_bfg9000"],
            ["nuclear_howitzer", "162mm_aphe_deckgun"],
            ["nighthawk_b61", "orbital_tractor"],
        ],
        "branch_pitch": 98,
        "weapon_max": (250, 175),
        "counter_max": (112, 84),
    },
]

W, H = 2560, 1440
BG = (20, 20, 20, 255)
WHITE = (242, 244, 248, 255)
MUTED = (185, 192, 204, 255)
AMBER = (255, 224, 150, 255)
LINE_NORMAL = (232, 236, 242, 255)
LINE_CAVEAT = (245, 200, 105, 255)
LINE_UTILITY = (145, 200, 255, 255)

# High-contrast beam aura palettes:
# - Splash Beam: pure white + soft blush outer glow (beam-5.tga)
# - Nuclear Beam: vivid nuclear green (beam-4.png)
# - Blackfirebeam (Three Fires): Frieren Zoltraak — pitch-black void, electric violet sparks, ice-blue corona
BEAM_COLORS = {
    "splash": {"core": (255, 255, 255), "glow": (255, 232, 239)},
    "nuclear": {"core": (24, 255, 52), "glow": (11, 255, 40)},
    "blackfire": {
        "void": (5, 3, 10),
        "violet": (124, 58, 237),
        "spark": (216, 200, 255),
        "corona": (165, 216, 255),
    },
}

SCHEME_ORDER = ["normal", "splash", "splash_nuclear", "three_fires"]

SCHEMES: dict[str, dict[str, Any]] = {
    "normal": {
        "id": "normal",
        "name": "Normal",
        "short": "Normal",
        "beams": [],
        "icons": [],
        "color": "#e8ecf2",
    },
    "splash": {
        "id": "splash",
        "name": "Splash Beamed",
        "short": "Splash",
        "beams": ["splash"],
        "icons": ["Weapon Sprites/Alex Extra Upgrades/Splash Beam.png"],
        "color": "#ffe8ef",
    },
    "splash_nuclear": {
        "id": "splash_nuclear",
        "name": "Splash + Nuclear",
        "short": "Splash+Nuke",
        "beams": ["splash", "nuclear"],
        "icons": [
            "Weapon Sprites/Alex Extra Upgrades/Splash Beam.png",
            "Weapon Sprites/AEU Super Weapons/Nuclear Beam.png",
        ],
        "color": "#18ff34",
    },
    "three_fires": {
        "id": "three_fires",
        "name": "Three Fires",
        "short": "Three Fires",
        "beams": ["splash", "nuclear", "blackfire"],
        "icons": [
            "Weapon Sprites/Alex Extra Upgrades/Splash Beam.png",
            "Weapon Sprites/AEU Super Weapons/Nuclear Beam.png",
            "Weapon Sprites/AEU Extra Blackfirebeam/Black Weapon Beam.png",
        ],
        "color": "#8b5cf6",
    },
}

# Layered silhouette aura recipes from outermost to innermost:
# (dilate_kernel, gaussian_blur_radius, rgb, opacity)
WEAPON_AURA_LAYERS: dict[str, list[tuple[int, float, tuple[int, int, int], float]]] = {
    "splash": [
        (11, 9.0, BEAM_COLORS["splash"]["glow"], 0.85),
        (5, 1.8, BEAM_COLORS["splash"]["core"], 1.0),
    ],
    "splash_nuclear": [
        (31, 9.0, BEAM_COLORS["nuclear"]["glow"], 0.78),
        (23, 1.6, BEAM_COLORS["nuclear"]["core"], 0.98),
        (15, 0.8, (20, 20, 20), 0.96),
        (11, 1.4, BEAM_COLORS["splash"]["core"], 1.0),
    ],
    "three_fires": [
        (61, 10.0, BEAM_COLORS["blackfire"]["corona"], 0.78),
        (51, 4.5, BEAM_COLORS["blackfire"]["violet"], 0.96),
        (43, 1.0, BEAM_COLORS["blackfire"]["void"], 1.0),
        (23, 2.8, BEAM_COLORS["nuclear"]["glow"], 0.68),
        (21, 1.6, BEAM_COLORS["nuclear"]["core"], 0.98),
        (13, 0.8, (20, 20, 20), 0.96),
        (9, 1.4, BEAM_COLORS["splash"]["core"], 1.0),
    ],
}

# Precomputed Zoltraak sparkle tile cache (deterministic anime energy crackles)
@lru_cache(maxsize=4)
def _zoltraak_tile(tile_size: int = 256, seed: int = 42) -> tuple[Image.Image, Image.Image, Image.Image]:
    """Return `(violet_alpha, spark_alpha, ice_alpha)` deterministic crackle tiles."""
    rng = random.Random(seed)
    m_violet = Image.new("L", (tile_size, tile_size), 0)
    m_spark = Image.new("L", (tile_size, tile_size), 0)
    m_ice = Image.new("L", (tile_size, tile_size), 0)
    dv = ImageDraw.Draw(m_violet)
    ds = ImageDraw.Draw(m_spark)
    di = ImageDraw.Draw(m_ice)

    # Dense fine violet energy dust
    for _ in range(1600):
        x = rng.randrange(tile_size)
        y = rng.randrange(tile_size)
        r = rng.choice((0, 0, 1))
        val = rng.randint(150, 255)
        if r == 0:
            dv.point((x, y), fill=val)
        else:
            dv.ellipse((x - 1, y - 1, x + 1, y + 1), fill=val)

    # Medium sparkling lavender-white flecks & tiny electric shards
    for _ in range(520):
        x = rng.randrange(tile_size)
        y = rng.randrange(tile_size)
        val = rng.randint(170, 255)
        if rng.random() < 0.35:
            dx = rng.randint(-3, 3)
            dy = rng.randint(-3, 3)
            ds.line((x, y, x + dx, y + dy), fill=val, width=1)
        else:
            ds.ellipse((x, y, x + 1, y + 1), fill=val)

    # Bright pale ice-blue pinpoints
    for _ in range(280):
        x = rng.randrange(tile_size)
        y = rng.randrange(tile_size)
        di.ellipse((x, y, x + 1, y + 1), fill=rng.randint(185, 255))

    m_violet = m_violet.filter(ImageFilter.GaussianBlur(0.9))
    return m_violet, m_spark, m_ice


def _tile_mask(tile: Image.Image, size: tuple[int, int]) -> Image.Image:
    w, h = size
    tw, th = tile.size
    out = Image.new("L", (w, h), 0)
    for ty in range(0, h, th):
        for tx in range(0, w, tw):
            out.paste(tile, (tx, ty))
    return out


def _make_zoltraak_crackles(ring_mask: Image.Image, seed: int = 42) -> Image.Image:
    """Apply deterministic Zoltraak violet/lavender-white/ice-blue crackles strictly inside `ring_mask`."""
    tv, ts, ti = _zoltraak_tile(256, seed)
    w, h = ring_mask.size

    av = ImageChops.multiply(_tile_mask(tv, (w, h)), ring_mask)
    as_ = ImageChops.multiply(_tile_mask(ts, (w, h)), ring_mask)
    ai = ImageChops.multiply(_tile_mask(ti, (w, h)), ring_mask)

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for alpha, rgb in (
        (av, BEAM_COLORS["blackfire"]["violet"]),
        (as_, BEAM_COLORS["blackfire"]["spark"]),
        (ai, BEAM_COLORS["blackfire"]["corona"]),
    ):
        layer = Image.new("RGBA", (w, h), (*rgb, 255))
        layer.putalpha(alpha)
        out = Image.alpha_composite(out, layer)
    return out


def get_weapon_counters(wobj: dict[str, Any], scheme: str) -> list[dict[str, Any]]:
    """Return counter list for the requested projectile enhancement scheme."""
    if not scheme or scheme == "normal":
        return list(wobj.get("counters", []))
    return list(wobj.get("schemes", {}).get(scheme, []))


def parse_slot(slot: Any, page_scheme: str) -> tuple[str, str]:
    """Normalize a page column entry (`id` or `{id, scheme}`) into `(weapon_id, scheme)`."""
    if isinstance(slot, dict):
        wid = str(slot.get("id", ""))
        sc = str(slot.get("scheme") or page_scheme or "normal")
        return wid, sc
    return str(slot), (page_scheme or "normal")


def composite_clamped(canvas: Image.Image, overlay: Image.Image, x: int, y: int) -> None:
    """Alpha-composite overlay onto canvas at (x, y), safely clipping out-of-bounds edges."""
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(canvas.width, x + overlay.width)
    y1 = min(canvas.height, y + overlay.height)
    if x1 <= x0 or y1 <= y0:
        return
    sx0 = x0 - x
    sy0 = y0 - y
    crop = overlay.crop((sx0, sy0, sx0 + (x1 - x0), sy0 + (y1 - y0)))
    canvas.alpha_composite(crop, (x0, y0))


def _dilate_alpha(mask: Image.Image, kernel_size: int) -> Image.Image:
    """Fast exact square dilation by chaining MaxFilter passes (radius <= 7 per pass)."""
    remaining_r = max(0, (kernel_size - 1) // 2)
    out = mask
    while remaining_r > 0:
        step_r = min(7, remaining_r)
        out = out.filter(ImageFilter.MaxFilter(step_r * 2 + 1))
        remaining_r -= step_r
    return out


def _make_silhouette_glow(
    alpha_mask: Image.Image,
    dilate_k: int,
    blur_r: float,
    rgb: tuple[int, int, int],
    opacity: float,
) -> Image.Image:
    expanded = _dilate_alpha(alpha_mask, dilate_k)
    blurred = expanded.filter(ImageFilter.GaussianBlur(blur_r)) if blur_r > 0 else expanded
    if opacity < 1.0:
        blurred = blurred.point(lambda v: int(v * opacity))
    layer = Image.new("RGBA", alpha_mask.size, (*rgb, 255))
    layer.putalpha(blurred)
    return layer


def apply_weapon_aura(im: Image.Image, scheme: str) -> tuple[Image.Image, int]:
    """Return `(composited_image_with_aura, pad_px)` for enhanced schemes."""
    layers = WEAPON_AURA_LAYERS.get(scheme)
    if not layers:
        return im, 0

    pad = max(30, max(dk // 2 + int(br * 2.5) + 6 for dk, br, _, _ in layers))
    padded = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    padded.paste(im, (pad, pad))
    alpha_mask = padded.getchannel("A")

    out = Image.new("RGBA", padded.size, (0, 0, 0, 0))
    if scheme == "three_fires":
        # Outermost Zoltraak corona, violet glow, thick pitch-black void band
        for dilate_k, blur_r, rgb, opacity in layers[:3]:
            out = Image.alpha_composite(out, _make_silhouette_glow(alpha_mask, dilate_k, blur_r, rgb, opacity))
        # Crackling violet/lavender-white/ice-blue sparks riding BOTH edges of the black void band
        outer_ring = ImageChops.subtract(_dilate_alpha(alpha_mask, 51), _dilate_alpha(alpha_mask, 39))
        inner_ring = ImageChops.subtract(_dilate_alpha(alpha_mask, 29), _dilate_alpha(alpha_mask, 21))
        ring_mask = ImageChops.lighter(outer_ring, inner_ring).filter(ImageFilter.GaussianBlur(0.8))
        out = Image.alpha_composite(out, _make_zoltraak_crackles(ring_mask, seed=42))
        # Inner Nuclear Green -> dark separator -> pure Splash White
        for dilate_k, blur_r, rgb, opacity in layers[3:]:
            out = Image.alpha_composite(out, _make_silhouette_glow(alpha_mask, dilate_k, blur_r, rgb, opacity))
    else:
        for dilate_k, blur_r, rgb, opacity in layers:
            out = Image.alpha_composite(out, _make_silhouette_glow(alpha_mask, dilate_k, blur_r, rgb, opacity))

    out = Image.alpha_composite(out, padded)
    return out, pad


def _draw_glow_rect(
    canvas: Image.Image,
    inset: int,
    width: int,
    rgb: tuple[int, int, int],
    opacity: float,
    blur_r: float = 0.0,
) -> None:
    w, h = canvas.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rectangle(
        (inset, inset, w - 1 - inset, h - 1 - inset),
        outline=(*rgb, int(255 * opacity)),
        width=width,
    )
    if blur_r > 0:
        layer = layer.filter(ImageFilter.GaussianBlur(blur_r))
    canvas.alpha_composite(layer)


def draw_page_border_aura(canvas: Image.Image, scheme: str) -> None:
    """Draw high-contrast concentric beam border bands around the full canvas."""
    if scheme == "normal" or scheme not in WEAPON_AURA_LAYERS:
        return

    w, h = canvas.size
    if scheme == "splash":
        _draw_glow_rect(canvas, 4, 16, BEAM_COLORS["splash"]["glow"], 0.78, blur_r=14.0)
        _draw_glow_rect(canvas, 0, 4, BEAM_COLORS["splash"]["core"], 0.98)
        return

    if scheme == "splash_nuclear":
        # Distinct outer Nuclear Green -> dark #141414 gap -> inner pure Splash White
        _draw_glow_rect(canvas, 4, 18, BEAM_COLORS["nuclear"]["glow"], 0.72, blur_r=14.0)
        _draw_glow_rect(canvas, 0, 7, BEAM_COLORS["nuclear"]["core"], 0.98)
        _draw_glow_rect(canvas, 9, 7, (20, 20, 20), 0.98)
        _draw_glow_rect(canvas, 17, 4, BEAM_COLORS["splash"]["core"], 1.0)
        _draw_glow_rect(canvas, 19, 6, BEAM_COLORS["splash"]["glow"], 0.62, blur_r=7.0)
        return

    if scheme == "three_fires":
        # Outermost Frieren Zoltraak (ice-blue corona + violet glow + pitch-black void + crackles)
        _draw_glow_rect(canvas, 2, 24, BEAM_COLORS["blackfire"]["corona"], 0.76, blur_r=16.0)
        _draw_glow_rect(canvas, 4, 16, BEAM_COLORS["blackfire"]["violet"], 0.92, blur_r=7.0)
        _draw_glow_rect(canvas, 0, 3, BEAM_COLORS["blackfire"]["corona"], 0.96)
        _draw_glow_rect(canvas, 3, 3, BEAM_COLORS["blackfire"]["violet"], 0.96)
        _draw_glow_rect(canvas, 6, 10, BEAM_COLORS["blackfire"]["void"], 1.0)

        # Crisp Zoltraak sparkle mask riding both edges of the black void band
        ring = Image.new("L", (w, h), 0)
        rd = ImageDraw.Draw(ring)
        rd.rectangle((2, 2, w - 3, h - 3), outline=255, width=6)
        rd.rectangle((14, 14, w - 15, h - 15), outline=255, width=6)
        ring = ring.filter(ImageFilter.GaussianBlur(0.8))
        canvas.alpha_composite(_make_zoltraak_crackles(ring, seed=77))

        # Middle Nuclear Green -> dark #141414 gap -> innermost pure Splash White
        _draw_glow_rect(canvas, 20, 8, BEAM_COLORS["nuclear"]["glow"], 0.72, blur_r=6.0)
        _draw_glow_rect(canvas, 22, 4, BEAM_COLORS["nuclear"]["core"], 0.98)
        _draw_glow_rect(canvas, 27, 5, (20, 20, 20), 0.98)
        _draw_glow_rect(canvas, 32, 3, BEAM_COLORS["splash"]["core"], 1.0)
        _draw_glow_rect(canvas, 34, 5, BEAM_COLORS["splash"]["glow"], 0.55, blur_r=5.0)

INLINE_LABELS = {
    "manual_aa": "Manual Anti Air",
    "auto_aa": "Automatic Anti Air",
    "return_to_sender": "Return to senders",
    "decoy_ammo": "Decoy Ammunition",
    "smoke_return": "Missile Returning Smoke Bombs",
    "magna_drop": "Magna drop",
}

MATRIX_MINI_LABELS = {
    "composite_armor": "Composite",
    "heavy_armor": "Heavy Armor",
    "heavy_shield": "Heavy Shield",
    "instant_shield": "Inst. Shield",
    "instant_bracing": "Inst. Bracing",
    "pillar": "Pillar",
    "manual_aa": "Manual AA",
    "auto_aa": "Auto AA",
    "energy_absorber": "Absorber",
    "return_to_sender": "Portal / RTS",
    "decoy_ammo": "Decoy Ammo",
    "smoke_return": "Smoke Return",
    "magna_drop": "Magna Drop",
    "magnet_launcher": "Magnet L.",
}


def encode_rel_url(rel_path: str, prefix: str = "../") -> str:
    parts = [p for p in rel_path.replace("\\", "/").split("/") if p]
    return prefix + "/".join(urllib.parse.quote(seg, safe="") for seg in parts)


@lru_cache(maxsize=64)
def get_font(size: int, weight: str = "regular") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    win_fonts = Path(r"C:\Windows\Fonts")
    candidates = {
        "bold": ["segoeuib.ttf", "arialbd.ttf"],
        "semibold": ["seguisb.ttf", "segoeuib.ttf", "arialbd.ttf"],
        "regular": ["segoeui.ttf", "arial.ttf"],
    }.get(weight, ["segoeui.ttf"])
    for name in candidates:
        fp = win_fonts / name
        if fp.exists():
            return ImageFont.truetype(str(fp), size=size)
    return ImageFont.load_default()


@lru_cache(maxsize=128)
def load_sprite(rel_path: str) -> Image.Image:
    p = ROOT_DIR / rel_path
    if not p.exists():
        raise FileNotFoundError(f"Sprite not found: {p}")
    with Image.open(p) as im:
        return im.convert("RGBA")


def fit_image_contain(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    w, h = im.size
    if w <= 0 or h <= 0:
        return im
    scale = min(max_w / w, max_h / h)
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for word in words[1:]:
        cand = f"{cur} {word}"
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def paste_counter(
    canvas: Image.Image,
    counters_map: dict[str, Any],
    cid: str,
    x0: int,
    cy: int,
    max_w: int,
    max_h: int,
) -> int:
    """Paste counter sprite left-aligned at x0, vertically centered at cy; return drawn width."""
    meta = counters_map[cid]
    im = load_sprite(meta["icon"])
    if "Materials-" in meta["icon"]:
        hh = max_h
        hw = min(max_w, int(round(hh * 1.24)))
        hh = int(round(hw / 1.24))
        scaled = im.resize((hw, hh), Image.Resampling.LANCZOS)
        y0 = cy - hh // 2
        canvas.alpha_composite(scaled, (x0, y0))
        ImageDraw.Draw(canvas).rectangle((x0, y0, x0 + hw - 1, y0 + hh - 1), outline=(140, 165, 200, 190), width=2)
        return hw
    fitted = fit_image_contain(im, max_w, max_h)
    y0 = cy - fitted.height // 2
    canvas.alpha_composite(fitted, (x0, y0))
    return fitted.width


def draw_arrow_head(draw: ImageDraw.ImageDraw, x: int, y: int, col: tuple[int, int, int, int]) -> None:
    pts = [(x, y), (x - 13, y - 7), (x - 13, y + 7)]
    draw.polygon(pts, fill=col)


def draw_weapon_tree(
    canvas: Image.Image,
    wobj: dict[str, Any],
    counters_map: dict[str, Any],
    x0: int,
    y0: int,
    col_w: int,
    branch_pitch: int,
    weapon_max_w: int,
    weapon_max_h: int,
    counter_max_w: int,
    counter_max_h: int,
    scheme: str = "normal",
) -> int:
    """Draw one boxless weapon -> branching arrows -> counter sprites tree."""
    draw = ImageDraw.Draw(canvas)
    counters = get_weapon_counters(wobj, scheme)
    n = len(counters)

    label_gap = 28 if scheme == "three_fires" else (14 if scheme == "splash_nuclear" else 8)
    trunk_gap = 30 if scheme == "three_fires" else (22 if scheme == "splash_nuclear" else 18)
    stub_len = 32 if scheme == "three_fires" else 38
    extra_h = 84 if scheme == "three_fires" else (56 if scheme == "splash_nuclear" else 44)

    tree_h = max(weapon_max_h + extra_h, n * branch_pitch)
    center_y = y0 + tree_h // 2

    # Left: large free-floating weapon sprite (with layered beam aura if enhanced) + bold name underneath
    w_cx = x0 + weapon_max_w // 2
    hero = fit_image_contain(load_sprite(wobj["sprite"]), weapon_max_w, weapon_max_h)
    hero_y = center_y - 16 - (label_gap - 8) // 2 - hero.height // 2
    hero_aura, aura_pad = apply_weapon_aura(hero, scheme)
    composite_clamped(canvas, hero_aura, w_cx - hero.width // 2 - aura_pad, hero_y - aura_pad)
    draw = ImageDraw.Draw(canvas)

    f_wname = get_font(21, "bold")
    name_lines = wrap_text(draw, wobj["name"], f_wname, weapon_max_w + 30)[:2]
    ny = hero_y + hero.height + label_gap
    for ln in name_lines:
        lw = draw.textlength(ln, font=f_wname)
        draw.text((w_cx - lw / 2, ny), ln, font=f_wname, fill=WHITE)
        ny += 24

    if n == 0:
        return tree_h

    trunk_x0 = x0 + weapon_max_w + trunk_gap
    split_x = trunk_x0 + stub_len
    arrow_x1 = split_x + 48
    counter_x0 = arrow_x1 + 12
    trunk_y = center_y - 12

    if n == 1:
        ys = [trunk_y]
    else:
        ys = [
            y0 + (tree_h - (n - 1) * branch_pitch) // 2 + i * branch_pitch
            for i in range(n)
        ]
        draw.line((trunk_x0, trunk_y, split_x, trunk_y), fill=LINE_NORMAL, width=4)
        draw.line((split_x, min(ys[0], trunk_y), split_x, max(ys[-1], trunk_y)), fill=LINE_NORMAL, width=4)

    f_lbl = get_font(17, "semibold")
    f_note = get_font(17, "regular")
    f_mult = get_font(17, "bold")

    for c, cy in zip(counters, ys):
        cid = c["id"]
        tier = c.get("tier", "hard")
        lcol = LINE_CAVEAT if tier == "conditional" else (LINE_UTILITY if tier == "utility" else LINE_NORMAL)
        line_start_x = trunk_x0 if n == 1 else split_x
        draw.line((line_start_x, cy, arrow_x1 - 10, cy), fill=lcol, width=4)
        draw_arrow_head(draw, arrow_x1, cy, lcol)

        drawn_w = paste_counter(canvas, counters_map, cid, counter_x0, cy, counter_max_w, counter_max_h)
        draw = ImageDraw.Draw(canvas)

        tx = counter_x0 + drawn_w + 14
        max_txt_w = (x0 + col_w) - tx - 10

        lines_to_draw: list[tuple[str, ImageFont.ImageFont, tuple[int, int, int, int]]] = []
        inline_lbl = counters_map[cid].get("inlineLabel") or INLINE_LABELS.get(cid)
        lbl_col = WHITE if tier == "hard" else (LINE_UTILITY if tier == "utility" else AMBER)
        if c.get("layers"):
            prefix = f"{c['layers']} "
            if inline_lbl:
                lines_to_draw.append((prefix + inline_lbl, f_mult, lbl_col))
            else:
                lines_to_draw.append((f"{c['layers']} {counters_map[cid]['short']}", f_mult, lbl_col))
        elif inline_lbl:
            lines_to_draw.append((inline_lbl, f_lbl, lbl_col))

        if c.get("note"):
            note_col = AMBER if tier == "conditional" else (LINE_UTILITY if tier == "utility" else MUTED)
            for nln in wrap_text(draw, f"*{c['note']}", f_note, max_txt_w)[:4]:
                lines_to_draw.append((nln, f_note, note_col))

        if lines_to_draw:
            line_h = 21
            total_th = len(lines_to_draw) * line_h
            ty = cy - total_th // 2
            for text_s, fnt, col in lines_to_draw:
                draw.text((tx, ty), text_s, font=fnt, fill=col)
                ty += line_h

    return tree_h


def render_dense_page(
    spec: dict[str, Any],
    weapons_by_id: dict[str, dict[str, Any]],
    counters_map: dict[str, Any],
    warnings: list[str] | None = None,
) -> Path:
    DISCORD_OUT_DIR.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", (W, H), BG)
    page_scheme = str(spec.get("scheme") or "normal")
    draw_page_border_aura(im, page_scheme)

    columns: list[list[Any]] = spec["columns"]
    base_pitch: int = int(spec.get("branch_pitch", 94))
    wmax = spec.get("weapon_max", [240, 160])
    cmax = spec.get("counter_max", [106, 80])
    weapon_max: tuple[int, int] = (int(wmax[0]), int(wmax[1]))
    base_cmax: tuple[int, int] = (int(cmax[0]), int(cmax[1]))

    border_pad = 48 if page_scheme == "three_fires" else (38 if page_scheme != "normal" else 20)
    margin_x = 54 if page_scheme == "three_fires" else (44 if page_scheme != "normal" else 34)
    col_gap = 28
    n_cols = max(1, len(columns))
    col_w = (W - margin_x * 2 - col_gap * (n_cols - 1)) // n_cols

    for ci, raw_slots in enumerate(columns):
        slots: list[tuple[str, str]] = []
        for raw_slot in raw_slots:
            wid, slot_scheme = parse_slot(raw_slot, page_scheme)
            if wid in weapons_by_id:
                slots.append((wid, slot_scheme))
            elif warnings is not None:
                warnings.append(f"{spec['filename']}: skipped unknown weapon '{wid}'")
        if not slots:
            continue

        cx0 = margin_x + ci * (col_w + col_gap)
        pitch = base_pitch
        cmax_col = base_cmax
        wmax_col = weapon_max

        def _slot_extra_h(sc: str) -> int:
            return 84 if sc == "three_fires" else (56 if sc == "splash_nuclear" else 44)

        def calc_heights(p_val: int, w_h: int) -> tuple[list[int], int, int]:
            hs = [max(w_h + _slot_extra_h(sc), len(get_weapon_counters(weapons_by_id[wid], sc)) * p_val) for wid, sc in slots]
            avail = H - (border_pad * 2 + 16)
            gap = max(18, (avail - sum(hs)) // max(1, len(slots)))
            tot = sum(hs) + gap * (len(slots) - 1)
            return hs, gap, tot

        heights, gap_y, total_col_h = calc_heights(pitch, wmax_col[1])
        max_col_h = H - border_pad * 2
        if total_col_h > max_col_h:
            # Proportionally compact pitch, counter icon height, and weapon box height so columns never crash
            min_gaps = 12 * (len(slots) - 1)
            scale = max(0.5, (max_col_h - min_gaps) / max(1, sum(heights)))
            pitch = max(48, int(base_pitch * scale))
            wmax_col = (max(140, int(weapon_max[0] * scale)), max(96, int(weapon_max[1] * scale)))
            cmax_col = (max(64, int(base_cmax[0] * scale)), max(50, int(base_cmax[1] * scale)))
            heights = [max(wmax_col[1] + max(36, _slot_extra_h(sc) - 8), len(get_weapon_counters(weapons_by_id[wid], sc)) * pitch) for wid, sc in slots]
            gap_y = max(10, (max_col_h - sum(heights)) // max(1, len(slots) - 1)) if len(slots) > 1 else 0
            total_col_h = sum(heights) + gap_y * max(0, len(slots) - 1)
            if warnings is not None:
                warnings.append(
                    f"{spec['filename']} col {ci + 1} auto-scaled to fit {len(slots)} weapons vertically (branch_pitch {base_pitch} -> {pitch})."
                )

        cy = max(border_pad, (H - total_col_h) // 2)
        for (wid, slot_scheme), th in zip(slots, heights):
            draw_weapon_tree(
                im,
                weapons_by_id[wid],
                counters_map,
                cx0,
                cy,
                col_w,
                pitch,
                wmax_col[0],
                wmax_col[1],
                cmax_col[0],
                cmax_col[1],
                scheme=slot_scheme,
            )
            cy += th + gap_y

    out_path = DISCORD_OUT_DIR / spec["filename"]
    im.save(out_path, "PNG")
    return out_path


WEB_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>__TITLE__ — __PART__ | Forts AEU Counterplay Guide</title>
  <style>
    :root {
      --bg: #0e1116;
      --surface: #161b22;
      --surface-2: #1d2430;
      --surface-spr: #0c1016;
      --border: #2b3544;
      --text: #e6edf3;
      --muted: #94a3b8;
      --accent: #f0883e;
      --accent-soft: rgba(240, 136, 62, 0.16);
      --hard-bg: rgba(19, 46, 33, 0.92);
      --hard-bd: #34d399;
      --hard-tx: #d1fae5;
      --cond-bg: rgba(52, 36, 15, 0.92);
      --cond-bd: #fbbf24;
      --cond-tx: #fef3c7;
      --util-bg: rgba(21, 41, 68, 0.92);
      --util-bd: #60a5fa;
      --util-tx: #dbeafe;
      --radius: 12px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .container { max-width: 1420px; margin: 0 auto; }
    header {
      border-bottom: 1px solid var(--border);
      background: linear-gradient(180deg, #171e28 0%, #0e1116 100%);
      padding: 20px 24px 16px;
    }
    .header-top {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
    }
    h1 { margin: 0; font-size: 1.5rem; letter-spacing: -0.01em; }
    .subtitle { margin: 4px 0 0; color: var(--muted); font-size: 0.93rem; }
    .nav-actions { display: flex; flex-wrap: wrap; gap: 8px; }
    .btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 0.86rem;
      font-weight: 500;
      cursor: pointer;
    }
    .btn:hover { border-color: var(--accent); text-decoration: none; }
    .btn-accent {
      background: var(--accent);
      border-color: var(--accent);
      color: #0e1116;
      font-weight: 600;
    }
    .discord-strip {
      margin-top: 14px;
      padding: 10px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: rgba(22, 27, 34, 0.78);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px 10px;
      font-size: 0.84rem;
    }
    .discord-strip strong { color: var(--text); margin-right: 4px; }
    .dl-pill {
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 0.81rem;
    }
    .dl-pill:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
    .controls {
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(14, 17, 22, 0.94);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
      padding: 12px 24px;
    }
    .controls-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    .search-wrap { flex: 1 1 260px; max-width: 390px; }
    .search-wrap input, .counter-select {
      width: 100%;
      padding: 8px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.92rem;
      outline: none;
    }
    .search-wrap input:focus, .counter-select:focus { border-color: var(--accent); }
    .right-tools {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .counter-filter-wrap {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 0.84rem;
      color: var(--muted);
    }
    .counter-select { width: auto; min-width: 220px; cursor: pointer; }
    .toggle-group {
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      background: var(--surface);
    }
    .toggle-group button {
      border: 0;
      background: transparent;
      color: var(--muted);
      padding: 7px 12px;
      font-size: 0.85rem;
      cursor: pointer;
    }
    .toggle-group button.active {
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }
    .pills {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
      align-items: center;
    }
    .scheme-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
      align-items: center;
    }
    .scheme-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 0.83rem;
      font-weight: 600;
      cursor: pointer;
    }
    .scheme-pill img { width: 18px; height: 14px; object-fit: contain; }
    .scheme-pill .beam-stack { display: inline-flex; align-items: center; gap: 2px; }
    .scheme-pill:hover { border-color: #4b576b; color: var(--text); }
    .scheme-pill.active[data-scheme="normal"] {
      border-color: #e8ecf2;
      background: rgba(232, 236, 242, 0.14);
      color: #ffffff;
    }
    .scheme-pill.active[data-scheme="splash"] {
      border-color: #ffffff;
      background: rgba(255, 225, 235, 0.16);
      color: #ffffff;
      box-shadow: 0 0 10px rgba(255, 225, 235, 0.55);
    }
    .scheme-pill.active[data-scheme="splash_nuclear"] {
      border-color: #18ff34;
      background: rgba(11, 255, 40, 0.14);
      color: #d7ffe0;
      box-shadow: inset 0 0 0 1px #141414, inset 0 0 0 2.5px #ffffff, 0 0 12px rgba(24, 255, 52, 0.72);
    }
    .scheme-pill.active[data-scheme="three_fires"] {
      border-color: #a5d8ff;
      background: linear-gradient(135deg, rgba(5, 3, 10, 0.92), rgba(76, 29, 149, 0.45));
      color: #eef2ff;
      box-shadow: inset 0 0 0 1.5px #18ff34, inset 0 0 0 3px #141414, inset 0 0 0 4.5px #ffffff, 0 0 14px rgba(124, 58, 237, 0.85);
    }
    .card-scheme-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 2px;
    }
    .card-scheme-btn {
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 600;
      cursor: pointer;
    }
    .card-scheme-btn.active { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
    .showcase-card.aura-splash {
      border-color: rgba(255, 255, 255, 0.85);
      box-shadow: 0 0 18px rgba(255, 225, 235, 0.28);
    }
    .showcase-card.aura-splash .sprite-pedestal img {
      filter: drop-shadow(0 0 5px #ffffff) drop-shadow(0 0 10px rgba(255, 225, 235, 0.85));
    }
    .showcase-card.aura-splash_nuclear {
      border-color: #18ff34;
      box-shadow: inset 0 0 0 3px #141414, inset 0 0 0 5px #ffffff, 0 0 20px rgba(11, 255, 40, 0.38);
    }
    .showcase-card.aura-splash_nuclear .sprite-pedestal img {
      filter: drop-shadow(0 0 2px #ffffff) drop-shadow(0 0 4px #141414) drop-shadow(0 0 7px #18ff34) drop-shadow(0 0 14px rgba(11, 255, 40, 0.78));
    }
    .showcase-card.aura-three_fires {
      border-color: #a5d8ff;
      box-shadow: inset 0 0 0 3px #05030a, inset 0 0 0 5px #7c3aed, inset 0 0 0 7px #18ff34, inset 0 0 0 10px #141414, inset 0 0 0 12px #ffffff, 0 0 26px rgba(124, 58, 237, 0.55);
    }
    .showcase-card.aura-three_fires .sprite-pedestal img {
      filter: drop-shadow(0 0 2px #ffffff) drop-shadow(0 0 3px #141414) drop-shadow(0 0 6px #18ff34) drop-shadow(0 0 9px #05030a) drop-shadow(0 0 13px #7c3aed) drop-shadow(0 0 20px rgba(165, 216, 255, 0.75));
    }
    .pill {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 0.83rem;
      cursor: pointer;
    }
    .pill:hover { border-color: #4b576b; color: var(--text); }
    .pill.active {
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }
    .subbar {
      padding: 12px 24px 0;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font-size: 0.85rem;
      color: var(--muted);
    }
    .legend { display: flex; flex-wrap: wrap; gap: 8px; }
    .legend-item {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      border: 1px solid;
    }
    .lg-hard { background: var(--hard-bg); border-color: var(--hard-bd); color: var(--hard-tx); }
    .lg-cond { background: var(--cond-bg); border-color: var(--cond-bd); color: var(--cond-tx); }
    .lg-util { background: var(--util-bg); border-color: var(--util-bd); color: var(--util-tx); }

    .cards-stack {
      padding: 16px 24px 48px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }
    .showcase-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px;
      display: flex;
      gap: 24px;
      align-items: stretch;
    }
    .threat-stage {
      width: 280px;
      flex: 0 0 auto;
      padding-right: 22px;
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      justify-content: center;
    }
    .sprite-pedestal {
      width: 100%;
      height: 154px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-spr);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 10px;
      margin-bottom: 12px;
    }
    .sprite-pedestal img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .card-title { margin: 0; font-size: 1.2rem; }
    .card-sub { margin: 3px 0 8px; font-size: 0.83rem; color: var(--muted); }
    .tag-row { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-top: 6px; }
    .tag {
      font-size: 0.74rem;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
    }
    .tag-accent {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }
    .counters-stage {
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 14px;
      min-width: 0;
    }
    .tiles-grid { display: flex; flex-wrap: wrap; gap: 12px; }
    .counter-tile {
      position: relative;
      width: 150px;
      padding: 12px 10px 10px;
      border-radius: 10px;
      border: 2px solid;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      cursor: pointer;
      color: inherit;
      text-align: center;
      transition: transform 0.12s ease;
    }
    .counter-tile::before {
      content: "";
      position: absolute;
      top: 4px;
      left: 10px;
      right: 10px;
      height: 4px;
      border-radius: 4px;
    }
    .counter-tile:hover { transform: translateY(-2px); }
    .counter-tile.tier-hard { background: var(--hard-bg); border-color: var(--hard-bd); color: var(--hard-tx); }
    .counter-tile.tier-hard::before { background: var(--hard-bd); }
    .counter-tile.tier-conditional { background: var(--cond-bg); border-color: var(--cond-bd); color: var(--cond-tx); }
    .counter-tile.tier-conditional::before { background: var(--cond-bd); }
    .counter-tile.tier-utility { background: var(--util-bg); border-color: var(--util-bd); color: var(--util-tx); }
    .counter-tile.tier-utility::before { background: var(--util-bd); }
    .tile-visual {
      width: 124px;
      height: 82px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: 2px;
    }
    .tile-visual img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .tile-visual.hud-tile img {
      width: 98px;
      height: 78px;
      object-fit: cover;
      border-radius: 7px;
      border: 1px solid rgba(160, 185, 215, 0.65);
    }
    .tile-label { font-size: 0.84rem; font-weight: 600; line-height: 1.25; }
    .layer-badge {
      position: absolute;
      top: 10px;
      right: 8px;
      padding: 2px 7px;
      border-radius: 6px;
      background: #703812;
      border: 1.5px solid var(--accent);
      color: #fff2e0;
      font-size: 0.74rem;
      font-weight: 700;
    }
    .notes-box {
      padding: 11px 14px;
      border-radius: 9px;
      background: rgba(54, 38, 16, 0.75);
      border: 1px solid #78521c;
      color: #fde6a8;
      font-size: 0.9rem;
    }
    .notes-box.all-hard {
      background: rgba(18, 38, 30, 0.75);
      border-color: #2a6248;
      color: #bbf7d0;
    }
    .notes-title { font-size: 0.74rem; font-weight: 700; letter-spacing: 0.05em; margin-bottom: 4px; opacity: 0.9; }
    .notes-box ul { margin: 0; padding-left: 18px; }
    .notes-box li + li { margin-top: 3px; }
    .matrix-wrap { padding: 16px 24px 48px; overflow-x: auto; }
    table {
      width: 100%;
      min-width: 1150px;
      border-collapse: collapse;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
    }
    th, td { padding: 10px 12px; border: 1px solid var(--border); vertical-align: middle; text-align: left; }
    th { background: var(--surface-2); color: var(--accent); font-size: 0.78rem; letter-spacing: 0.04em; }
    tr.cat-row td { background: #1a212b; font-weight: 700; font-size: 0.86rem; color: var(--text); border-left: 4px solid var(--accent); }
    .tbl-weapon { display: flex; align-items: center; gap: 12px; min-width: 260px; }
    .tbl-spr {
      width: 108px;
      height: 68px;
      flex: 0 0 auto;
      border-radius: 8px;
      background: var(--surface-spr);
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 5px;
    }
    .tbl-spr img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .mini-tiles { display: flex; flex-wrap: wrap; gap: 7px; }
    .counter-tile.mini { width: 84px; padding: 8px 5px 6px; gap: 4px; border-width: 1.5px; border-radius: 8px; }
    .counter-tile.mini::before { left: 6px; right: 6px; height: 3px; top: 3px; }
    .counter-tile.mini .tile-visual { width: 70px; height: 48px; margin-top: 2px; }
    .counter-tile.mini .tile-visual.hud-tile img { width: 58px; height: 46px; border-radius: 5px; }
    .counter-tile.mini .tile-label { font-size: 0.7rem; }
    .counter-tile.mini .layer-badge { top: 6px; right: 4px; padding: 1px 5px; font-size: 0.65rem; }
    .tbl-notes { margin: 0; padding-left: 16px; font-size: 0.85rem; color: #fde6a8; }
    .empty-state { padding: 48px 16px; text-align: center; color: var(--muted); }
    @media (max-width: 780px) {
      .showcase-card { flex-direction: column; }
      .threat-stage { width: 100%; padding-right: 0; padding-bottom: 14px; border-right: 0; border-bottom: 1px solid var(--border); }
      .counter-tile { width: calc(50% - 6px); }
    }
  </style>
</head>
<body>
  <header>
    <div class="container">
      <div class="header-top">
        <div>
          <h1>__TITLE__ — __PART__</h1>
          <p class="subtitle">__SUBTITLE__</p>
        </div>
        <nav class="nav-actions">
          <a class="btn btn-accent" href="../index.html">Sprite Gallery</a>
          <a class="btn" href="__REPO_URL__/blob/main/guides/counterplay_data_check.md" target="_blank" rel="noopener">Data Check</a>
          <a class="btn" href="__REPO_URL__" target="_blank" rel="noopener">GitHub Repo</a>
        </nav>
      </div>
      <div class="discord-strip">
        <strong>Discord Flowchart PNGs (2560&times;1440):</strong>
        __DISCORD_LINKS__
      </div>
    </div>
  </header>

  <section class="controls">
    <div class="container">
      <div class="controls-row">
        <div class="search-wrap">
          <input id="search" type="search" placeholder="Search threat, counter, or note (/ to focus)..." autocomplete="off">
        </div>
        <div class="right-tools">
          <label class="counter-filter-wrap">
            Countered by:
            <select id="counterSelect" class="counter-select"></select>
          </label>
          <div class="toggle-group" aria-label="View mode">
            <button type="button" class="active" data-view="cards">Card View</button>
            <button type="button" data-view="matrix">Matrix View</button>
          </div>
        </div>
      </div>
      <div id="schemeBar" class="scheme-bar"></div>
      <div id="pills" class="pills"></div>
    </div>
  </section>

  <div class="container">
    <div class="subbar">
      <div id="status"></div>
      <div class="legend">
        <span class="legend-item lg-hard">Hard Counter</span>
        <span class="legend-item lg-cond">Conditional / Caveat</span>
        <span class="legend-item lg-util">Utility / Disruption</span>
      </div>
    </div>
    <main id="content"></main>
  </div>

  <script>
    const GUIDE = __GUIDE_JSON__;
    const GROUP_ORDER = ["armor", "aa", "reflect", "special"];
    const GROUP_IDX = Object.fromEntries(GROUP_ORDER.map((g, i) => [g, i]));

    const state = { view: "cards", scheme: "normal", category: "All", counterId: "all", query: "" };
    const cardSchemeOverrides = {};
    const els = {
      search: document.getElementById("search"),
      counterSelect: document.getElementById("counterSelect"),
      schemeBar: document.getElementById("schemeBar"),
      pills: document.getElementById("pills"),
      status: document.getElementById("status"),
      content: document.getElementById("content"),
      viewButtons: Array.from(document.querySelectorAll("[data-view]")),
    };

    function getCounters(w, scheme) {
      if (!scheme || scheme === "normal") return w.counters || [];
      return (w.schemes && w.schemes[scheme]) ? w.schemes[scheme] : [];
    }

    function effectiveCardScheme(w) {
      return cardSchemeOverrides[w.id] || state.scheme;
    }

    function renderSchemeBar() {
      const order = GUIDE.schemeOrder || ["normal"];
      els.schemeBar.innerHTML = "";
      for (const sid of order) {
        const sm = GUIDE.schemes[sid];
        const count = GUIDE.weapons.filter((w) => getCounters(w, sid).length > 0).length;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.dataset.scheme = sid;
        btn.className = "scheme-pill" + (state.scheme === sid ? " active" : "");
        if (sm.iconUrls && sm.iconUrls.length) {
          const stack = document.createElement("span");
          stack.className = "beam-stack";
          for (const u of sm.iconUrls) {
            const img = document.createElement("img");
            img.src = u;
            img.alt = "";
            stack.appendChild(img);
          }
          btn.appendChild(stack);
        }
        const txt = document.createElement("span");
        txt.textContent = `${sm.name} (${count})`;
        btn.appendChild(txt);
        btn.addEventListener("click", () => {
          state.scheme = sid;
          for (const k of Object.keys(cardSchemeOverrides)) delete cardSchemeOverrides[k];
          renderSchemeBar();
          populateCounterSelect();
          renderPills();
          render();
        });
        els.schemeBar.appendChild(btn);
      }
    }

    function populateCounterSelect() {
      const counts = {};
      for (const w of GUIDE.weapons) for (const c of getCounters(w, state.scheme)) counts[c.id] = (counts[c.id] || 0) + 1;
      const prev = state.counterId;
      els.counterSelect.innerHTML = "";
      const allOpt = document.createElement("option");
      allOpt.value = "all";
      allOpt.textContent = "All counters";
      els.counterSelect.appendChild(allOpt);
      for (const [cid, cmeta] of Object.entries(GUIDE.counters)) {
        if (!counts[cid]) continue;
        const opt = document.createElement("option");
        opt.value = cid;
        opt.textContent = `${cmeta.name} (${counts[cid]})`;
        els.counterSelect.appendChild(opt);
      }
      if (prev !== "all" && !counts[prev]) state.counterId = "all";
      els.counterSelect.value = state.counterId;
    }

    function renderPills() {
      const counts = { All: 0 };
      for (const w of GUIDE.weapons) {
        if (state.scheme !== "normal" && getCounters(w, state.scheme).length === 0) continue;
        counts.All++;
        counts[w.category] = (counts[w.category] || 0) + 1;
      }
      const list = ["All", ...GUIDE.categories.filter((c) => counts[c])];
      if (state.category !== "All" && !counts[state.category]) state.category = "All";
      els.pills.innerHTML = "";
      for (const cat of list) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pill" + (state.category === cat ? " active" : "");
        btn.textContent = `${cat} (${counts[cat] || 0})`;
        btn.addEventListener("click", () => { state.category = cat; renderPills(); render(); });
        els.pills.appendChild(btn);
      }
    }

    function getFiltered() {
      const q = state.query.trim().toLowerCase();
      return GUIDE.weapons.filter((w) => {
        const cList = getCounters(w, state.scheme);
        if (state.scheme !== "normal" && cList.length === 0) return false;
        if (state.category !== "All" && w.category !== state.category) return false;
        if (state.counterId !== "all" && !cList.some((c) => c.id === state.counterId)) return false;
        if (!q) return true;
        const counterText = cList.map((c) => {
          const cm = GUIDE.counters[c.id];
          return `${cm.name} ${cm.short} ${c.note || ""}`;
        }).join(" ");
        return `${w.name} ${w.subtitle || ""} ${w.category} ${w.mod} ${counterText}`.toLowerCase().includes(q);
      });
    }

    function sortByGroup(counters) {
      return [...counters].sort((a, b) => (GROUP_IDX[GUIDE.counters[a.id].group] ?? 99) - (GROUP_IDX[GUIDE.counters[b.id].group] ?? 99));
    }

    function makeTile(c, mini) {
      const cm = GUIDE.counters[c.id];
      const tile = document.createElement("button");
      tile.type = "button";
      tile.className = `counter-tile tier-${c.tier || "hard"}${mini ? " mini" : ""}`;
      tile.title = `Filter by ${cm.name}`;
      tile.addEventListener("click", () => {
        state.counterId = (state.counterId === c.id) ? "all" : c.id;
        els.counterSelect.value = state.counterId;
        render();
      });
      const vis = document.createElement("div");
      vis.className = "tile-visual" + (cm.isHudTile ? " hud-tile" : "");
      const img = document.createElement("img");
      img.src = cm.url;
      img.alt = cm.name;
      vis.appendChild(img);
      tile.appendChild(vis);
      if (c.layers) {
        const lb = document.createElement("span");
        lb.className = "layer-badge";
        lb.textContent = c.layers;
        tile.appendChild(lb);
      }
      const lbl = document.createElement("span");
      lbl.className = "tile-label";
      lbl.textContent = mini ? (cm.miniLabel || cm.short) : cm.name;
      tile.appendChild(lbl);
      return tile;
    }

    function renderCards(list) {
      const stack = document.createElement("div");
      stack.className = "cards-stack";
      for (const w of list) {
        const wScheme = effectiveCardScheme(w);
        const activeCounters = getCounters(w, wScheme);
        const card = document.createElement("article");
        card.className = "showcase-card" + (wScheme !== "normal" ? ` aura-${wScheme}` : "");
        const left = document.createElement("div");
        left.className = "threat-stage";
        const ped = document.createElement("div");
        ped.className = "sprite-pedestal";
        const simg = document.createElement("img");
        simg.src = w.url;
        simg.alt = w.name;
        ped.appendChild(simg);
        left.appendChild(ped);
        const h2 = document.createElement("h2");
        h2.className = "card-title";
        h2.textContent = w.name;
        left.appendChild(h2);
        if (w.subtitle) {
          const p = document.createElement("p");
          p.className = "card-sub";
          p.textContent = `Also called: ${w.subtitle}`;
          left.appendChild(p);
        }
        const trow = document.createElement("div");
        trow.className = "tag-row";
        const t1 = document.createElement("span");
        t1.className = "tag tag-accent";
        t1.textContent = w.category;
        const t2 = document.createElement("span");
        t2.className = "tag";
        t2.textContent = w.mod;
        trow.append(t1, t2);
        left.appendChild(trow);
        card.appendChild(left);

        const right = document.createElement("div");
        right.className = "counters-stage";
        const availSchemes = (GUIDE.schemeOrder || ["normal"]).filter((sid) => sid === "normal" || getCounters(w, sid).length > 0);
        if (availSchemes.length > 1) {
          const srow = document.createElement("div");
          srow.className = "card-scheme-row";
          for (const sid of availSchemes) {
            const sb = document.createElement("button");
            sb.type = "button";
            sb.className = "card-scheme-btn" + (wScheme === sid ? " active" : "");
            sb.textContent = `${GUIDE.schemes[sid].name} (${getCounters(w, sid).length})`;
            sb.addEventListener("click", () => {
              cardSchemeOverrides[w.id] = sid;
              render();
            });
            srow.appendChild(sb);
          }
          right.appendChild(srow);
        }
        const tgrid = document.createElement("div");
        tgrid.className = "tiles-grid";
        for (const c of sortByGroup(activeCounters)) tgrid.appendChild(makeTile(c, false));
        right.appendChild(tgrid);
        const noted = activeCounters.filter((c) => c.note);
        if (noted.length) {
          const allHard = noted.every((c) => c.tier === "hard");
          const nb = document.createElement("div");
          nb.className = "notes-box" + (allHard ? " all-hard" : "");
          const nt = document.createElement("div");
          nt.className = "notes-title";
          nt.textContent = "TACTICAL NOTES";
          const ul = document.createElement("ul");
          for (const c of noted) {
            const li = document.createElement("li");
            li.textContent = `${GUIDE.counters[c.id].name}: ${c.note}`;
            ul.appendChild(li);
          }
          nb.append(nt, ul);
          right.appendChild(nb);
        }
        card.appendChild(right);
        stack.appendChild(card);
      }
      els.content.appendChild(stack);
    }

    function renderMatrix(list) {
      const wrap = document.createElement("div");
      wrap.className = "matrix-wrap";
      const table = document.createElement("table");
      table.innerHTML = `<thead><tr><th>THREAT WEAPON</th><th>ARMOR / SHIELDS</th><th>ANTI-AIR</th><th>ABSORB / REFLECT</th><th>SPECIAL</th><th>KEY CAVEATS</th></tr></thead>`;
      const tbody = document.createElement("tbody");
      for (const cat of GUIDE.categories) {
        const catItems = list.filter((w) => w.category === cat);
        if (!catItems.length) continue;
        const catRow = document.createElement("tr");
        catRow.className = "cat-row";
        const ctd = document.createElement("td");
        ctd.colSpan = 6;
        ctd.textContent = `${cat.toUpperCase()} (${catItems.length})`;
        catRow.appendChild(ctd);
        tbody.appendChild(catRow);
        for (const w of catItems) {
          const activeCounters = getCounters(w, state.scheme);
          const tr = document.createElement("tr");
          const td0 = document.createElement("td");
          const tw = document.createElement("div");
          tw.className = "tbl-weapon";
          const sbox = document.createElement("div");
          sbox.className = "tbl-spr";
          const img = document.createElement("img");
          img.src = w.url;
          img.alt = w.name;
          sbox.appendChild(img);
          const nm = document.createElement("div");
          const b = document.createElement("strong");
          b.textContent = w.name;
          nm.appendChild(b);
          if (w.subtitle) {
            const sub = document.createElement("div");
            sub.style.fontSize = "0.77rem";
            sub.style.color = "var(--muted)";
            sub.textContent = w.subtitle;
            nm.appendChild(sub);
          }
          tw.append(sbox, nm);
          td0.appendChild(tw);
          tr.appendChild(td0);
          for (const grp of GROUP_ORDER) {
            const td = document.createElement("td");
            const items = activeCounters.filter((c) => GUIDE.counters[c.id].group === grp);
            if (items.length) {
              const cw = document.createElement("div");
              cw.className = "mini-tiles";
              for (const c of items) cw.appendChild(makeTile(c, true));
              td.appendChild(cw);
            } else {
              td.textContent = "—";
              td.style.color = "#4b5563";
            }
            tr.appendChild(td);
          }
          const tdNotes = document.createElement("td");
          const noted = activeCounters.filter((c) => c.note);
          if (noted.length) {
            const ul = document.createElement("ul");
            ul.className = "tbl-notes";
            for (const c of noted) {
              const li = document.createElement("li");
              li.textContent = `${GUIDE.counters[c.id].short}: ${c.note}`;
              ul.appendChild(li);
            }
            tdNotes.appendChild(ul);
          } else {
            tdNotes.textContent = "—";
            tdNotes.style.color = "#4b5563";
          }
          tr.appendChild(tdNotes);
          tbody.appendChild(tr);
        }
      }
      table.appendChild(tbody);
      wrap.appendChild(table);
      els.content.appendChild(wrap);
    }

    function render() {
      const list = getFiltered();
      const totalForScheme = GUIDE.weapons.filter((w) => state.scheme === "normal" || getCounters(w, state.scheme).length > 0).length;
      const schemeTag = state.scheme !== "normal" ? ` • ${GUIDE.schemes[state.scheme].name}` : "";
      const filterSuffix = state.counterId !== "all" ? ` • Countered by ${GUIDE.counters[state.counterId].name}` : "";
      els.status.textContent = `Showing ${list.length} of ${totalForScheme} weapons${schemeTag}${filterSuffix}`;
      els.content.innerHTML = "";
      if (!list.length) {
        const empty = document.createElement("div");
        empty.className = "empty-state";
        empty.textContent = "No matching weapons or counters found.";
        els.content.appendChild(empty);
        return;
      }
      if (state.view === "cards") renderCards(list);
      else renderMatrix(list);
    }

    els.search.addEventListener("input", (e) => { state.query = e.target.value; render(); });
    els.counterSelect.addEventListener("change", (e) => { state.counterId = e.target.value; render(); });
    els.viewButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.view = btn.dataset.view;
        els.viewButtons.forEach((b) => b.classList.toggle("active", b === btn));
        render();
      });
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== els.search) { e.preventDefault(); els.search.focus(); }
    });

    renderSchemeBar();
    populateCounterSelect();
    renderPills();
    render();
  </script>
</body>
</html>
"""


def build_web_guide(data: dict[str, Any], discord_entries: list[tuple[str, Path]]) -> Path:
    web_data = {
        "meta": data["meta"],
        "categories": data["categories"],
        "schemeOrder": SCHEME_ORDER,
        "schemes": {
            sid: {
                **smeta,
                "iconUrls": [encode_rel_url(p, prefix="../") for p in smeta["icons"]],
            }
            for sid, smeta in SCHEMES.items()
        },
        "counters": {},
        "weapons": [],
    }
    for cid, cmeta in data["counters"].items():
        web_data["counters"][cid] = {
            **cmeta,
            "miniLabel": MATRIX_MINI_LABELS.get(cid, cmeta["short"]),
            "url": encode_rel_url(cmeta["icon"], prefix="../"),
            "isHudTile": "Materials-" in cmeta["icon"],
        }
    for w in data["weapons"]:
        web_data["weapons"].append({
            **w,
            "url": encode_rel_url(w["sprite"], prefix="../"),
        })

    dl_links = []
    for lbl, dp in discord_entries:
        rel = dp.relative_to(ROOT_DIR).as_posix()
        href = encode_rel_url(rel, prefix="../")
        dl_links.append(f'<a class="dl-pill" href="{href}" download="{dp.name}">{lbl}</a>')

    guide_json = json.dumps(web_data, ensure_ascii=False).replace("</", "<\\/")
    html = (
        WEB_HTML_TEMPLATE
        .replace("__TITLE__", data["meta"]["title"])
        .replace("__PART__", data["meta"]["part"])
        .replace("__SUBTITLE__", data["meta"]["subtitle"])
        .replace("__REPO_URL__", data["meta"]["repoUrl"])
        .replace("__DISCORD_LINKS__", "\n        ".join(dl_links))
        .replace("__GUIDE_JSON__", guide_json)
    )
    WEB_OUT_PATH.write_text(html, encoding="utf-8")
    return WEB_OUT_PATH


def build_all(data_path: Path = DATA_PATH) -> dict[str, Any]:
    """Rebuild all dense Discord PNG pages and counterplay.html from JSON."""
    load_sprite.cache_clear()
    data = json.loads(data_path.read_text(encoding="utf-8"))
    weapons_by_id = {w["id"]: w for w in data["weapons"]}
    counters_map = data["counters"]
    pages = data.get("pages", DENSE_PAGES)

    warnings: list[str] = []
    discord_entries: list[tuple[str, Path]] = []
    outputs: list[str] = []
    for spec in pages:
        p = render_dense_page(spec, weapons_by_id, counters_map, warnings=warnings)
        discord_entries.append((spec.get("label", p.stem), p))
        outputs.append(p.relative_to(ROOT_DIR).as_posix())

    web_path = build_web_guide(data, discord_entries)
    data_check_path = build_data_check.generate_data_check(data_path)
    return {
        "outputs": outputs,
        "warnings": warnings,
        "web": web_path.relative_to(ROOT_DIR).as_posix(),
        "data_check": data_check_path.relative_to(ROOT_DIR).as_posix(),
    }


def main() -> None:
    res = build_all()
    for rel in res["outputs"]:
        p = ROOT_DIR / rel
        print(f"Rendered: {p} ({Image.open(p).size})")
    for w in res["warnings"]:
        print(f"Warning: {w}")
    print(f"Generated web guide: {ROOT_DIR / res['web']}")
    print(f"Generated data check: {ROOT_DIR / res['data_check']}")


if __name__ == "__main__":
    main()
