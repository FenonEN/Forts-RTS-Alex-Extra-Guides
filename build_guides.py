"""Build the interactive web guide and Discord PNG infographics from guides/counterplay.json."""

from __future__ import annotations

import argparse
import json
import math
import urllib.parse
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


ROOT_DIR = Path(__file__).resolve().parent
GUIDES_DIR = ROOT_DIR / "guides"
DATA_PATH = GUIDES_DIR / "counterplay.json"
WEB_OUT_PATH = GUIDES_DIR / "counterplay.html"
DISCORD_OUT_DIR = GUIDES_DIR / "discord"
MATERIALS_DIR = GUIDES_DIR / "assets" / "materials"

SHEET_SPECS = [
    (
        "Part1_Cards_1_Beams_and_Kinetics.png",
        "Beams, Sniper & Heavy Kinetics",
        [
            "terrabeamomutron_2000",
            "ultraconcentrated_laser",
            "hydraconcentrated_laser",
            "rapper",
            "scrapper",
            "cannon_mkv",
        ],
    ),
    (
        "Part1_Cards_2_RapidFire_and_Heavy.png",
        "Rapid Fire, Rocket & APHE Deckgun",
        [
            "100mm_autoreloaded_cannon",
            "sprayer",
            "fragminigun",
            "metal_mower",
            "nuclear_impulsive_rocket",
            "162mm_aphe_deckgun",
        ],
    ),
    (
        "Part1_Cards_3_Superweapons_and_Strikes.png",
        "Warheads, Nukes & Orbital Strikes",
        [
            "nuclear_emp_warhead",
            "nuclear_howitzer",
            "nighthawk_b61",
            "orbital_tractor",
            "orbital_bfg9000",
        ],
    ),
]

GROUP_ORDER = ("armor", "aa", "reflect", "special")
GROUP_LABELS = {
    "armor": "ARMOR / SHIELDS",
    "aa": "ANTI-AIR",
    "reflect": "ABSORB / REFLECT",
    "special": "SPECIAL",
}

TIER_STYLES = {
    "hard": {
        "label": "HARD COUNTER",
        "fill": (20, 56, 38, 255),
        "border": (52, 211, 153, 255),
        "text": (209, 250, 229, 255),
        "dot": (52, 211, 153, 255),
    },
    "conditional": {
        "label": "CONDITIONAL / CAVEAT",
        "fill": (66, 44, 16, 255),
        "border": (251, 191, 36, 255),
        "text": (254, 243, 199, 255),
        "dot": (251, 191, 36, 255),
    },
    "utility": {
        "label": "UTILITY / DISRUPTION",
        "fill": (23, 46, 77, 255),
        "border": (96, 165, 250, 255),
        "text": (219, 234, 254, 255),
        "dot": (96, 165, 250, 255),
    },
}

PALETTE = {
    "bg": (14, 17, 22, 255),
    "surface": (22, 27, 34, 255),
    "surface_alt": (28, 34, 44, 255),
    "surface_sprite": (15, 19, 25, 255),
    "border": (45, 55, 70, 255),
    "border_strong": (64, 78, 98, 255),
    "text": (232, 238, 245, 255),
    "muted": (148, 163, 184, 255),
    "accent": (240, 136, 62, 255),
    "note_bg": (34, 28, 20, 255),
    "note_border": (120, 82, 28, 255),
    "note_text": (253, 230, 168, 255),
    "hard_note_bg": (18, 36, 30, 255),
    "hard_note_border": (42, 98, 72, 255),
    "hard_note_text": (187, 247, 208, 255),
}


def encode_rel_url(rel_path: str, prefix: str = "../") -> str:
    parts = [p for p in rel_path.replace("\\", "/").split("/") if p]
    return prefix + "/".join(urllib.parse.quote(seg, safe="") for seg in parts)


def ensure_return_to_sender_icon(force: bool = False) -> Path:
    """Create a crisp 240x160 RGBA Return-to-Sender portal icon."""
    MATERIALS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = MATERIALS_DIR / "return-to-sender.png"
    if out_path.exists() and not force:
        return out_path

    # Supersample 2x for smooth anti-aliased curves
    w, h = 480, 320
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    # Dark rounded tile backdrop
    draw.rounded_rectangle((12, 12, w - 12, h - 12), radius=42, fill=(14, 22, 28, 255), outline=(44, 180, 128, 255), width=6)

    # Tilted glowing green portal oval on the right side
    portal = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(portal)
    pd.ellipse((230, 36, 400, 284), fill=(26, 175, 118, 75), outline=(52, 211, 153, 255), width=16)
    pd.ellipse((254, 62, 376, 258), fill=(110, 255, 198, 95), outline=(167, 243, 208, 255), width=6)
    portal = portal.rotate(-14, center=(315, 160), resample=Image.Resampling.BICUBIC)
    im = Image.alpha_composite(im, portal)
    draw = ImageDraw.Draw(im)

    # Incoming projectile dot entering and U-turn reflected arrow returning left
    # Outer dark outline for contrast + bright mint/white arrow body
    u_pts = [(118, 108), (275, 108), (298, 120), (310, 160), (298, 200), (275, 212), (105, 212)]
    draw.line(u_pts, fill=(10, 20, 18, 240), width=32, joint="curve")
    draw.line(u_pts, fill=(110, 255, 198, 255), width=20, joint="curve")

    # Leftward return arrowhead at bottom-left
    head = [(62, 212), (132, 164), (132, 260)]
    draw.polygon(head, fill=(110, 255, 198, 255), outline=(10, 20, 18, 240))

    # Small orange incoming shell dot on upper track
    draw.ellipse((68, 92, 100, 124), fill=(251, 146, 60, 255), outline=(255, 247, 237, 255), width=4)

    final = im.resize((240, 160), Image.Resampling.LANCZOS)
    final.save(out_path, "PNG")
    return out_path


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


def paste_rounded_icon(
    canvas: Image.Image,
    icon_im: Image.Image,
    box: tuple[int, int, int, int],
    is_hud_tile: bool,
) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if is_hud_tile:
        # HUD Material icons are opaque rectangular tiles; fit inside a rounded frame
        scaled = icon_im.resize((bw, bh), Image.Resampling.LANCZOS)
        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=6, fill=255)
        tile = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        tile.paste(scaled, (0, 0), mask)
        canvas.alpha_composite(tile, (x0, y0))
        ImageDraw.Draw(canvas).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=6, outline=(120, 145, 175, 210), width=1)
    else:
        fitted = fit_image_contain(icon_im, bw, bh)
        px = x0 + (bw - fitted.width) // 2
        py = y0 + (bh - fitted.height) // 2
        canvas.alpha_composite(fitted, (px, py))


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


def draw_header_bar(
    canvas: Image.Image,
    title: str,
    subtitle: str,
    page_tag: str,
    width: int,
) -> int:
    draw = ImageDraw.Draw(canvas)
    pad_x = 40
    header_h = 128

    draw.rectangle((0, 0, width, header_h), fill=(20, 25, 33, 255))
    draw.line((0, header_h, width, header_h), fill=PALETTE["border_strong"], width=2)
    draw.rectangle((0, 0, width, 5), fill=PALETTE["accent"])

    f_title = get_font(34, "bold")
    f_sub = get_font(18, "regular")
    f_tag = get_font(17, "semibold")

    draw.text((pad_x, 22), title, font=f_title, fill=PALETTE["text"])
    draw.text((pad_x, 68), subtitle, font=f_sub, fill=PALETTE["muted"])

    # Right-side pill tag
    tw = int(draw.textlength(page_tag, font=f_tag))
    pill_w = tw + 28
    px0 = width - pad_x - pill_w
    draw.rounded_rectangle((px0, 22, px0 + pill_w, 56), radius=17, fill=(44, 31, 22, 255), outline=PALETTE["accent"], width=2)
    draw.text((px0 + 14, 28), page_tag, font=f_tag, fill=PALETTE["accent"])

    # Legend bar inside bottom right of header
    lx = width - pad_x
    for key in ("utility", "conditional", "hard"):
        st = TIER_STYLES[key]
        lw = int(draw.textlength(st["label"], font=get_font(14, "semibold"))) + 34
        lx -= lw
        draw.rounded_rectangle((lx, 76, lx + lw, 104), radius=14, fill=st["fill"], outline=st["border"], width=1)
        draw.ellipse((lx + 11, 86, lx + 19, 94), fill=st["dot"])
        draw.text((lx + 24, 81), st["label"], font=get_font(14, "semibold"), fill=st["text"])
        lx -= 12

    return header_h


def draw_footer_bar(canvas: Image.Image, y: int, width: int) -> None:
    draw = ImageDraw.Draw(canvas)
    draw.line((0, y, width, y), fill=PALETTE["border"], width=2)
    draw.rectangle((0, y + 1, width, y + 48), fill=(18, 22, 29, 255))
    f = get_font(15, "regular")
    draw.text((40, y + 14), "Alex Extra Upgrades & Super Weapons Counterplay Guide  |  Sprites: github.com/FenonEN/Forts-RTS-Alex-Extra-Guides", font=f, fill=PALETTE["muted"])
    right = "Interactive guide: fenonen.github.io/Forts-RTS-Alex-Extra-Guides/guides/counterplay.html"
    rw = draw.textlength(right, font=f)
    draw.text((width - 40 - rw, y + 14), right, font=f, fill=PALETTE["accent"])


def measure_chip_layout(
    draw: ImageDraw.ImageDraw,
    counters_map: dict[str, Any],
    items: list[dict[str, Any]],
    max_w: int,
    compact: bool = False,
) -> tuple[list[tuple[int, int, int, int, dict[str, Any], dict[str, Any]]], int]:
    """Compute wrapped (x, y, w, h, entry, counter_meta) positions relative to (0, 0)."""
    f_name = get_font(15 if compact else 16, "semibold")
    f_layer = get_font(13 if compact else 14, "bold")
    icon_w = 30 if compact else 36
    chip_h = 40 if compact else 48
    gap_x = 8
    gap_y = 8

    placed: list[tuple[int, int, int, int, dict[str, Any], dict[str, Any]]] = []
    cx, cy = 0, 0
    for entry in items:
        cmeta = counters_map[entry["id"]]
        label = cmeta["short"] if compact else cmeta["name"]
        lw = int(draw.textlength(label, font=f_name))
        extra_layer = 0
        if entry.get("layers"):
            extra_layer = int(draw.textlength(entry["layers"], font=f_layer)) + 16
        cw = 10 + icon_w + 8 + lw + extra_layer + 12
        cw = min(cw, max_w)
        if cx > 0 and cx + cw > max_w:
            cx = 0
            cy += chip_h + gap_y
        placed.append((cx, cy, cw, chip_h, entry, cmeta))
        cx += cw + gap_x

    total_h = (cy + chip_h) if placed else 0
    return placed, total_h


def draw_chip_list(
    canvas: Image.Image,
    ox: int,
    oy: int,
    placed: list[tuple[int, int, int, int, dict[str, Any], dict[str, Any]]],
    compact: bool = False,
) -> None:
    draw = ImageDraw.Draw(canvas)
    f_name = get_font(15 if compact else 16, "semibold")
    f_layer = get_font(13 if compact else 14, "bold")
    icon_w = 30 if compact else 36
    icon_h = 28 if compact else 34

    for rx, ry, cw, ch, entry, cmeta in placed:
        x0, y0 = ox + rx, oy + ry
        x1, y1 = x0 + cw, y0 + ch
        tier = entry.get("tier", "hard")
        st = TIER_STYLES[tier]
        draw.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=st["fill"], outline=st["border"], width=1)

        # Icon box
        ix0 = x0 + 8
        iy0 = y0 + (ch - icon_h) // 2
        icon_im = load_sprite(cmeta["icon"])
        is_hud = "Materials-" in cmeta["icon"]
        paste_rounded_icon(canvas, icon_im, (ix0, iy0, ix0 + icon_w, iy0 + icon_h), is_hud_tile=is_hud)

        label = cmeta["short"] if compact else cmeta["name"]
        tx = ix0 + icon_w + 8
        ty = y0 + (ch - (18 if compact else 20)) // 2 - 1
        draw.text((tx, ty), label, font=f_name, fill=st["text"])

        layers = entry.get("layers")
        if layers:
            lw_txt = int(draw.textlength(layers, font=f_layer))
            bx0 = x1 - lw_txt - 18
            by0 = y0 + 8
            by1 = y1 - 8
            draw.rounded_rectangle((bx0, by0, x1 - 7, by1), radius=5, fill=(108, 56, 20, 255), outline=PALETTE["accent"], width=1)
            draw.text((bx0 + 6, by0 + (by1 - by0 - 16) // 2 - 1), layers, font=f_layer, fill=(255, 240, 220, 255))


def measure_weapon_card(
    draw: ImageDraw.ImageDraw,
    weapon: dict[str, Any],
    counters_map: dict[str, Any],
    card_w: int,
) -> dict[str, Any]:
    pad = 22
    inner_w = card_w - pad * 2
    head_h = 104

    # Group counters in logical order
    grouped: list[tuple[str, list[tuple[int, int, int, int, dict[str, Any], dict[str, Any]]], int]] = []
    label_col_w = 172
    chips_max_w = inner_w - label_col_w
    for grp in GROUP_ORDER:
        grp_items = [c for c in weapon["counters"] if counters_map[c["id"]]["group"] == grp]
        if not grp_items:
            continue
        placed, gh = measure_chip_layout(draw, counters_map, grp_items, chips_max_w, compact=False)
        grouped.append((grp, placed, max(48, gh)))

    groups_h = sum(gh for _, _, gh in grouped) + max(0, len(grouped) - 1) * 10

    # Tactical notes
    f_note = get_font(17, "regular")
    note_rows: list[tuple[str, list[str], bool]] = []
    for c in weapon["counters"]:
        if c.get("note"):
            cname = counters_map[c["id"]]["name"]
            full_txt = f"{cname}: {c['note']}"
            wrapped = wrap_text(draw, full_txt, f_note, inner_w - 36)
            is_hard = c.get("tier") == "hard"
            note_rows.append((cname, wrapped, is_hard))

    notes_h = 0
    if note_rows:
        notes_h = 14 + 26 + sum(len(lines) * 23 for _, lines, _ in note_rows) + max(0, len(note_rows) - 1) * 6 + 14

    total_h = pad + head_h + 16 + groups_h + (16 + notes_h if note_rows else 0) + pad
    return {
        "height": total_h,
        "grouped": grouped,
        "note_rows": note_rows,
        "notes_h": notes_h,
        "label_col_w": label_col_w,
        "head_h": head_h,
        "pad": pad,
    }


def draw_weapon_card(
    canvas: Image.Image,
    x0: int,
    y0: int,
    card_w: int,
    card_h: int,
    weapon: dict[str, Any],
    layout: dict[str, Any],
) -> None:
    draw = ImageDraw.Draw(canvas)
    pad = layout["pad"]
    inner_w = card_w - pad * 2

    draw.rounded_rectangle((x0, y0, x0 + card_w, y0 + card_h), radius=14, fill=PALETTE["surface"], outline=PALETTE["border_strong"], width=2)

    # Top sprite box + header
    sx0, sy0 = x0 + pad, y0 + pad
    sw, sh = 176, layout["head_h"]
    draw.rounded_rectangle((sx0, sy0, sx0 + sw, sy0 + sh), radius=10, fill=PALETTE["surface_sprite"], outline=PALETTE["border"], width=1)
    spr = fit_image_contain(load_sprite(weapon["sprite"]), sw - 16, sh - 14)
    canvas.alpha_composite(spr, (sx0 + (sw - spr.width) // 2, sy0 + (sh - spr.height) // 2))

    # Title, subtitle, and badges
    tx = sx0 + sw + 18
    ty = sy0 + 6
    f_title = get_font(26, "bold")
    title_max_w = x0 + card_w - pad - tx
    title_lines = wrap_text(draw, weapon["name"], f_title, title_max_w)
    for line in title_lines[:2]:
        draw.text((tx, ty), line, font=f_title, fill=PALETTE["text"])
        ty += 31

    if weapon.get("subtitle"):
        f_sub = get_font(16, "regular")
        sub_lines = wrap_text(draw, f"Also called: {weapon['subtitle']}", f_sub, title_max_w)
        draw.text((tx, ty + 1), sub_lines[0], font=f_sub, fill=PALETTE["muted"])
        ty += 23

    # Mod + category pills
    bx = tx
    by = max(ty + 6, sy0 + sh - 30)
    f_pill = get_font(14, "semibold")
    for text, is_accent in ((weapon["category"], True), (weapon["mod"], False)):
        pw = int(draw.textlength(text, font=f_pill)) + 20
        fill = (44, 31, 22, 255) if is_accent else PALETTE["surface_alt"]
        outline = PALETTE["accent"] if is_accent else PALETTE["border"]
        tcol = PALETTE["accent"] if is_accent else PALETTE["muted"]
        draw.rounded_rectangle((bx, by, bx + pw, by + 26), radius=13, fill=fill, outline=outline, width=1)
        draw.text((bx + 10, by + 4), text, font=f_pill, fill=tcol)
        bx += pw + 8

    # Divider
    cy = sy0 + sh + 12
    draw.line((x0 + pad, cy, x0 + card_w - pad, cy), fill=PALETTE["border"], width=1)
    cy += 12

    # Grouped counters
    f_grp = get_font(14, "bold")
    for grp, placed, gh in layout["grouped"]:
        draw.text((x0 + pad, cy + 14), GROUP_LABELS[grp], font=f_grp, fill=PALETTE["muted"])
        draw_chip_list(canvas, x0 + pad + layout["label_col_w"], cy, placed, compact=False)
        cy += gh + 10

    # Tactical notes box
    if layout["note_rows"]:
        ny0 = cy + 6
        ny1 = y0 + card_h - pad
        all_hard = all(is_hard for _, _, is_hard in layout["note_rows"])
        nbg = PALETTE["hard_note_bg"] if all_hard else PALETTE["note_bg"]
        nbr = PALETTE["hard_note_border"] if all_hard else PALETTE["note_border"]
        ntx = PALETTE["hard_note_text"] if all_hard else PALETTE["note_text"]

        draw.rounded_rectangle((x0 + pad, ny0, x0 + card_w - pad, ny1), radius=10, fill=nbg, outline=nbr, width=1)
        draw.text((x0 + pad + 14, ny0 + 10), "TACTICAL NOTES", font=get_font(14, "bold"), fill=ntx)
        ty = ny0 + 34
        f_note = get_font(17, "regular")
        for _, lines, _ in layout["note_rows"]:
            for idx, ln in enumerate(lines):
                prefix = "• " if idx == 0 else "  "
                draw.text((x0 + pad + 14, ty), prefix + ln, font=f_note, fill=ntx)
                ty += 23
            ty += 6


def render_card_sheet(
    filename: str,
    sheet_title: str,
    weapon_ids: list[str],
    weapons_by_id: dict[str, dict[str, Any]],
    counters_map: dict[str, Any],
    part_label: str,
) -> Path:
    DISCORD_OUT_DIR.mkdir(parents=True, exist_ok=True)
    width = 1920
    margin_x = 40
    col_gap = 24
    row_gap = 22
    col_w = (width - margin_x * 2 - col_gap) // 2

    dummy = Image.new("RGBA", (width, 200))
    dummy_draw = ImageDraw.Draw(dummy)

    items = [weapons_by_id[wid] for wid in weapon_ids]
    rows: list[tuple[bool, list[tuple[dict[str, Any], dict[str, Any], int]], int]] = []

    idx = 0
    # If odd number of cards (Sheet 3 has 5), render the first (Nuclear EMP Warhead with 8 counters) full-width cleanly
    if len(items) % 2 == 1:
        w0 = items[0]
        full_w = width - margin_x * 2
        lay0 = measure_weapon_card(dummy_draw, w0, counters_map, full_w)
        rows.append((True, [(w0, lay0, full_w)], lay0["height"]))
        idx = 1

    while idx < len(items):
        left = items[idx]
        right = items[idx + 1]
        ll = measure_weapon_card(dummy_draw, left, counters_map, col_w)
        rl = measure_weapon_card(dummy_draw, right, counters_map, col_w)
        rh = max(ll["height"], rl["height"])
        rows.append((False, [(left, ll, col_w), (right, rl, col_w)], rh))
        idx += 2

    header_h = 128
    footer_h = 48
    body_h = sum(rh for _, _, rh in rows) + max(0, len(rows) - 1) * row_gap
    total_h = header_h + 28 + body_h + 28 + footer_h

    canvas = Image.new("RGBA", (width, total_h), PALETTE["bg"])
    draw_header_bar(
        canvas,
        f"A Lesson on AEU Counterplay — {part_label}: {sheet_title}",
        "Color-coded counters & practical caveats rebuilt with full-res sprites",
        part_label,
        width,
    )

    cy = header_h + 28
    for is_full, pair, rh in rows:
        if is_full:
            w_obj, lay, cw = pair[0]
            draw_weapon_card(canvas, margin_x, cy, cw, rh, w_obj, lay)
        else:
            (w_l, l_l, cw_l), (w_r, l_r, cw_r) = pair
            draw_weapon_card(canvas, margin_x, cy, cw_l, rh, w_l, l_l)
            draw_weapon_card(canvas, margin_x + cw_l + col_gap, cy, cw_r, rh, w_r, l_r)
        cy += rh + row_gap

    draw_footer_bar(canvas, total_h - footer_h, width)
    out_path = DISCORD_OUT_DIR / filename
    canvas.save(out_path, "PNG")
    return out_path


def render_quick_matrix(data: dict[str, Any]) -> Path:
    """Render all 17 weapons as a single crisp Discord cheat-sheet matrix."""
    DISCORD_OUT_DIR.mkdir(parents=True, exist_ok=True)
    width = 1920
    margin_x = 32
    table_w = width - margin_x * 2

    # Column widths summing to 1856
    cols = [
        ("THREAT WEAPON", 360),
        ("ARMOR / SHIELDS", 350),
        ("ANTI-AIR", 270),
        ("ABSORB / REFLECT", 320),
        ("SPECIAL", 220),
        ("KEY CAVEATS", 336),
    ]
    assert sum(w for _, w in cols) == table_w

    counters_map = data["counters"]
    weapons = data["weapons"]
    categories = data["categories"]

    dummy = Image.new("RGBA", (width, 200))
    dd = ImageDraw.Draw(dummy)

    f_wname = get_font(18, "bold")
    f_wsub = get_font(13, "regular")
    f_note = get_font(15, "regular")
    f_cat = get_font(17, "bold")
    f_th = get_font(15, "bold")

    # Pre-measure every category block & weapon row
    rendered_blocks: list[tuple[str, list[dict[str, Any]]]] = []
    for cat in categories:
        cat_weapons = [w for w in weapons if w["category"] == cat]
        if not cat_weapons:
            continue
        rows_info: list[dict[str, Any]] = []
        for w in cat_weapons:
            grp_chips: dict[str, list[Any]] = {}
            max_chips_h = 0
            for ci, grp in enumerate(GROUP_ORDER, start=1):
                cw = cols[ci][1] - 18
                items = [c for c in w["counters"] if counters_map[c["id"]]["group"] == grp]
                placed, ch = measure_chip_layout(dd, counters_map, items, cw, compact=True)
                grp_chips[grp] = placed
                if ch > max_chips_h:
                    max_chips_h = ch

            notes = []
            for c in w["counters"]:
                if c.get("note"):
                    notes.extend(wrap_text(dd, f"• {counters_map[c['id']]['short']}: {c['note']}", f_note, cols[5][1] - 20))
            notes_h = len(notes) * 20 + 6 if notes else 0

            title_lines = wrap_text(dd, w["name"], f_wname, cols[0][1] - 114)
            sub_lines = wrap_text(dd, w["subtitle"], f_wsub, cols[0][1] - 114) if w.get("subtitle") else []
            title_h = len(title_lines) * 22 + len(sub_lines) * 17 + 12

            row_h = max(72, max_chips_h + 18, notes_h + 16, title_h)
            rows_info.append({
                "weapon": w,
                "grp_chips": grp_chips,
                "notes": notes,
                "title_lines": title_lines,
                "sub_lines": sub_lines,
                "row_h": row_h,
            })
        rendered_blocks.append((cat, rows_info))

    header_h = 128
    th_h = 44
    cat_h = 38
    footer_h = 48
    body_h = th_h + sum(cat_h + sum(r["row_h"] for r in rows) for _, rows in rendered_blocks)
    total_h = header_h + 20 + body_h + 24 + footer_h

    canvas = Image.new("RGBA", (width, total_h), PALETTE["bg"])
    draw_header_bar(
        canvas,
        "A Lesson on AEU Counterplay — Part 1 Quick Reference Matrix",
        "All 17 threats at a glance: armor/shields, anti-air, reflectors, special disruption & key caveats",
        "PART 1 MATRIX",
        width,
    )
    draw = ImageDraw.Draw(canvas)

    ty = header_h + 20
    # Table header row
    draw.rounded_rectangle((margin_x, ty, width - margin_x, ty + th_h), radius=8, fill=(28, 35, 46, 255), outline=PALETTE["border_strong"], width=1)
    cx = margin_x
    for col_title, cw in cols:
        draw.text((cx + 12, ty + 12), col_title, font=f_th, fill=PALETTE["accent"])
        if cx > margin_x:
            draw.line((cx, ty + 6, cx, ty + th_h - 6), fill=PALETTE["border"], width=1)
        cx += cw
    ty += th_h

    for cat, rows in rendered_blocks:
        # Category band
        draw.rectangle((margin_x, ty, width - margin_x, ty + cat_h), fill=(25, 31, 40, 255), outline=PALETTE["border"], width=1)
        draw.rectangle((margin_x, ty, margin_x + 5, ty + cat_h), fill=PALETTE["accent"])
        draw.text((margin_x + 16, ty + 8), f"{cat.upper()} ({len(rows)})", font=f_cat, fill=PALETTE["text"])
        ty += cat_h

        for r_idx, info in enumerate(rows):
            w = info["weapon"]
            rh = info["row_h"]
            row_bg = PALETTE["surface"] if r_idx % 2 == 0 else (18, 23, 30, 255)
            draw.rectangle((margin_x, ty, width - margin_x, ty + rh), fill=row_bg, outline=PALETTE["border"], width=1)

            # Vertical column dividers
            cx = margin_x
            for _, cw in cols[:-1]:
                cx += cw
                draw.line((cx, ty, cx, ty + rh), fill=PALETTE["border"], width=1)

            # Col 0: Weapon sprite + title
            spr_box = (margin_x + 10, ty + (rh - 54) // 2, margin_x + 96, ty + (rh - 54) // 2 + 54)
            draw.rounded_rectangle(spr_box, radius=7, fill=PALETTE["surface_sprite"], outline=PALETTE["border"], width=1)
            spr = fit_image_contain(load_sprite(w["sprite"]), 78, 46)
            canvas.alpha_composite(spr, (spr_box[0] + (86 - spr.width) // 2, spr_box[1] + (54 - spr.height) // 2))

            wt_y = ty + (rh - (len(info["title_lines"]) * 22 + len(info["sub_lines"]) * 17)) // 2
            for ln in info["title_lines"]:
                draw.text((margin_x + 106, wt_y), ln, font=f_wname, fill=PALETTE["text"])
                wt_y += 22
            for sln in info["sub_lines"]:
                draw.text((margin_x + 106, wt_y), sln, font=f_wsub, fill=PALETTE["muted"])
                wt_y += 17

            # Cols 1..4: Compact counter chips
            cx = margin_x + cols[0][1]
            for ci, grp in enumerate(GROUP_ORDER, start=1):
                cw = cols[ci][1]
                placed = info["grp_chips"][grp]
                if placed:
                    grp_h = max(py + ch for _, py, _, ch, _, _ in placed)
                    draw_chip_list(canvas, cx + 9, ty + (rh - grp_h) // 2, placed, compact=True)
                else:
                    dash = "—"
                    dw = draw.textlength(dash, font=f_note)
                    draw.text((cx + (cw - dw) // 2, ty + (rh - 18) // 2), dash, font=f_note, fill=(75, 85, 99, 255))
                cx += cw

            # Col 5: Key caveats
            if info["notes"]:
                ny = ty + (rh - len(info["notes"]) * 20) // 2
                for nln in info["notes"]:
                    draw.text((cx + 10, ny), nln, font=f_note, fill=PALETTE["note_text"])
                    ny += 20
            else:
                draw.text((cx + 14, ty + (rh - 18) // 2), "—", font=f_note, fill=(75, 85, 99, 255))

            ty += rh

    draw_footer_bar(canvas, total_h - footer_h, width)
    out_path = DISCORD_OUT_DIR / "Part1_Quick_Matrix.png"
    canvas.save(out_path, "PNG")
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
      --hard-bg: rgba(20, 56, 38, 0.85);
      --hard-bd: #34d399;
      --hard-tx: #d1fae5;
      --cond-bg: rgba(66, 44, 16, 0.88);
      --cond-bd: #fbbf24;
      --cond-tx: #fef3c7;
      --util-bg: rgba(23, 46, 77, 0.88);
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

    .cards-grid {
      padding: 16px 24px 48px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(540px, 100%), 1fr));
      gap: 16px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .card-head {
      display: flex;
      gap: 14px;
      align-items: center;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }
    .sprite-box {
      width: 128px;
      height: 82px;
      flex: 0 0 auto;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface-spr);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 6px;
    }
    .sprite-box img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .card-title { margin: 0; font-size: 1.15rem; }
    .card-sub { margin: 2px 0 6px; font-size: 0.84rem; color: var(--muted); }
    .tag-row { display: flex; flex-wrap: wrap; gap: 6px; }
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
    .group-row {
      display: grid;
      grid-template-columns: 124px 1fr;
      gap: 8px 12px;
      align-items: start;
    }
    .group-label {
      font-size: 0.74rem;
      font-weight: 700;
      color: var(--muted);
      letter-spacing: 0.04em;
      padding-top: 8px;
    }
    .chips-wrap { display: flex; flex-wrap: wrap; gap: 8px; }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 5px 10px 5px 7px;
      border-radius: 8px;
      border: 1px solid;
      font-size: 0.84rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.1s ease;
    }
    .chip:hover { transform: translateY(-1px); }
    .chip.tier-hard { background: var(--hard-bg); border-color: var(--hard-bd); color: var(--hard-tx); }
    .chip.tier-conditional { background: var(--cond-bg); border-color: var(--cond-bd); color: var(--cond-tx); }
    .chip.tier-utility { background: var(--util-bg); border-color: var(--util-bd); color: var(--util-tx); }
    .chip-icon {
      width: 28px;
      height: 26px;
      flex: 0 0 auto;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .chip-icon img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .chip-icon.hud-tile img {
      width: 28px;
      height: 24px;
      object-fit: cover;
      border-radius: 4px;
      border: 1px solid rgba(160, 185, 215, 0.55);
    }
    .layer-pill {
      padding: 1px 6px;
      border-radius: 5px;
      background: rgba(240, 136, 62, 0.22);
      border: 1px solid var(--accent);
      color: #ffe0c2;
      font-size: 0.74rem;
      font-weight: 700;
    }
    .notes-box {
      padding: 10px 13px;
      border-radius: 9px;
      background: rgba(54, 38, 16, 0.75);
      border: 1px solid #78521c;
      color: #fde6a8;
      font-size: 0.87rem;
    }
    .notes-box.all-hard {
      background: rgba(18, 38, 30, 0.75);
      border-color: #2a6248;
      color: #bbf7d0;
    }
    .notes-title {
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
      opacity: 0.9;
    }
    .notes-box ul { margin: 0; padding-left: 18px; }
    .notes-box li + li { margin-top: 3px; }

    .matrix-wrap {
      padding: 16px 24px 48px;
      overflow-x: auto;
    }
    table {
      width: 100%;
      min-width: 1050px;
      border-collapse: collapse;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
    }
    th, td {
      padding: 10px 12px;
      border: 1px solid var(--border);
      vertical-align: middle;
      text-align: left;
    }
    th {
      background: var(--surface-2);
      color: var(--accent);
      font-size: 0.78rem;
      letter-spacing: 0.04em;
    }
    tr.cat-row td {
      background: #1a212b;
      font-weight: 700;
      font-size: 0.85rem;
      color: var(--text);
      border-left: 4px solid var(--accent);
    }
    .tbl-weapon {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 240px;
    }
    .tbl-spr {
      width: 68px;
      height: 44px;
      flex: 0 0 auto;
      border-radius: 6px;
      background: var(--surface-spr);
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 4px;
    }
    .tbl-spr img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .tbl-notes { margin: 0; padding-left: 16px; font-size: 0.83rem; color: #fde6a8; }
    .empty-state {
      padding: 48px 16px;
      text-align: center;
      color: var(--muted);
    }
    @media (max-width: 640px) {
      .group-row { grid-template-columns: 1fr; }
      .group-label { padding-top: 0; }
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
          <a class="btn" href="__REPO_URL__" target="_blank" rel="noopener">GitHub Repo</a>
        </nav>
      </div>
      <div class="discord-strip">
        <strong>Discord Cheat-Sheet PNGs:</strong>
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
    const GROUP_LABELS = {
      armor: "ARMOR / SHIELDS",
      aa: "ANTI-AIR",
      reflect: "ABSORB / REFLECT",
      special: "SPECIAL",
    };

    const state = {
      view: "cards",
      category: "All",
      counterId: "all",
      query: "",
    };

    const els = {
      search: document.getElementById("search"),
      counterSelect: document.getElementById("counterSelect"),
      pills: document.getElementById("pills"),
      status: document.getElementById("status"),
      content: document.getElementById("content"),
      viewButtons: Array.from(document.querySelectorAll("[data-view]")),
    };

    function populateCounterSelect() {
      const counts = {};
      for (const w of GUIDE.weapons) {
        for (const c of w.counters) {
          counts[c.id] = (counts[c.id] || 0) + 1;
        }
      }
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
    }

    function renderPills() {
      const counts = { All: GUIDE.weapons.length };
      for (const w of GUIDE.weapons) {
        counts[w.category] = (counts[w.category] || 0) + 1;
      }
      const list = ["All", ...GUIDE.categories.filter((c) => counts[c])];
      els.pills.innerHTML = "";
      for (const cat of list) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pill" + (state.category === cat ? " active" : "");
        btn.textContent = `${cat} (${counts[cat] || 0})`;
        btn.addEventListener("click", () => {
          state.category = cat;
          renderPills();
          render();
        });
        els.pills.appendChild(btn);
      }
    }

    function getFiltered() {
      const q = state.query.trim().toLowerCase();
      return GUIDE.weapons.filter((w) => {
        if (state.category !== "All" && w.category !== state.category) return false;
        if (state.counterId !== "all" && !w.counters.some((c) => c.id === state.counterId)) return false;
        if (!q) return true;
        const counterText = w.counters.map((c) => {
          const cm = GUIDE.counters[c.id];
          return `${cm.name} ${cm.short} ${c.note || ""}`;
        }).join(" ");
        const hay = `${w.name} ${w.subtitle || ""} ${w.category} ${w.mod} ${counterText}`.toLowerCase();
        return hay.includes(q);
      });
    }

    function makeChip(c, compact) {
      const cm = GUIDE.counters[c.id];
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = `chip tier-${c.tier || "hard"}`;
      chip.title = `Filter by ${cm.name}`;
      chip.addEventListener("click", () => {
        state.counterId = (state.counterId === c.id) ? "all" : c.id;
        els.counterSelect.value = state.counterId;
        render();
      });

      const iconWrap = document.createElement("span");
      iconWrap.className = "chip-icon" + (cm.isHudTile ? " hud-tile" : "");
      const img = document.createElement("img");
      img.src = cm.url;
      img.alt = cm.name;
      iconWrap.appendChild(img);
      chip.appendChild(iconWrap);

      const label = document.createElement("span");
      label.textContent = compact ? cm.short : cm.name;
      chip.appendChild(label);

      if (c.layers) {
        const lp = document.createElement("span");
        lp.className = "layer-pill";
        lp.textContent = c.layers;
        chip.appendChild(lp);
      }
      return chip;
    }

    function renderCards(list) {
      const grid = document.createElement("div");
      grid.className = "cards-grid";
      for (const w of list) {
        const card = document.createElement("article");
        card.className = "card";

        const head = document.createElement("div");
        head.className = "card-head";
        const sbox = document.createElement("div");
        sbox.className = "sprite-box";
        const simg = document.createElement("img");
        simg.src = w.url;
        simg.alt = w.name;
        sbox.appendChild(simg);
        head.appendChild(sbox);

        const hmeta = document.createElement("div");
        const h2 = document.createElement("h2");
        h2.className = "card-title";
        h2.textContent = w.name;
        hmeta.appendChild(h2);
        if (w.subtitle) {
          const p = document.createElement("p");
          p.className = "card-sub";
          p.textContent = `Also called: ${w.subtitle}`;
          hmeta.appendChild(p);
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
        hmeta.appendChild(trow);
        head.appendChild(hmeta);
        card.appendChild(head);

        for (const grp of GROUP_ORDER) {
          const items = w.counters.filter((c) => GUIDE.counters[c.id].group === grp);
          if (!items.length) continue;
          const row = document.createElement("div");
          row.className = "group-row";
          const lbl = document.createElement("div");
          lbl.className = "group-label";
          lbl.textContent = GROUP_LABELS[grp];
          const cw = document.createElement("div");
          cw.className = "chips-wrap";
          for (const c of items) cw.appendChild(makeChip(c, false));
          row.append(lbl, cw);
          card.appendChild(row);
        }

        const noted = w.counters.filter((c) => c.note);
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
          card.appendChild(nb);
        }
        grid.appendChild(card);
      }
      els.content.appendChild(grid);
    }

    function renderMatrix(list) {
      const wrap = document.createElement("div");
      wrap.className = "matrix-wrap";
      const table = document.createElement("table");
      table.innerHTML = `
        <thead>
          <tr>
            <th>THREAT WEAPON</th>
            <th>ARMOR / SHIELDS</th>
            <th>ANTI-AIR</th>
            <th>ABSORB / REFLECT</th>
            <th>SPECIAL</th>
            <th>KEY CAVEATS</th>
          </tr>
        </thead>
      `;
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
            const items = w.counters.filter((c) => GUIDE.counters[c.id].group === grp);
            if (items.length) {
              const cw = document.createElement("div");
              cw.className = "chips-wrap";
              for (const c of items) cw.appendChild(makeChip(c, true));
              td.appendChild(cw);
            } else {
              td.textContent = "—";
              td.style.color = "#4b5563";
            }
            tr.appendChild(td);
          }

          const tdNotes = document.createElement("td");
          const noted = w.counters.filter((c) => c.note);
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
      const filterSuffix = state.counterId !== "all" ? ` • Countered by ${GUIDE.counters[state.counterId].name}` : "";
      els.status.textContent = `Showing ${list.length} of ${GUIDE.weapons.length} weapons${filterSuffix}`;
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

    els.search.addEventListener("input", (e) => {
      state.query = e.target.value;
      render();
    });

    els.counterSelect.addEventListener("change", (e) => {
      state.counterId = e.target.value;
      render();
    });

    els.viewButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.view = btn.dataset.view;
        els.viewButtons.forEach((b) => b.classList.toggle("active", b === btn));
        render();
      });
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== els.search) {
        e.preventDefault();
        els.search.focus();
      }
    });

    populateCounterSelect();
    renderPills();
    render();
  </script>
</body>
</html>
"""


def build_web_guide(data: dict[str, Any], discord_paths: list[Path]) -> Path:
    web_data = {
        "meta": data["meta"],
        "categories": data["categories"],
        "counters": {},
        "weapons": [],
    }
    for cid, cmeta in data["counters"].items():
        web_data["counters"][cid] = {
            **cmeta,
            "url": encode_rel_url(cmeta["icon"], prefix="../"),
            "isHudTile": "Materials-" in cmeta["icon"],
        }
    for w in data["weapons"]:
        web_data["weapons"].append({
            **w,
            "url": encode_rel_url(w["sprite"], prefix="../"),
        })

    dl_links = []
    label_map = {
        "Part1_Quick_Matrix.png": "Quick Matrix",
        "Part1_Cards_1_Beams_and_Kinetics.png": "Cards 1: Beams & Kinetics",
        "Part1_Cards_2_RapidFire_and_Heavy.png": "Cards 2: Rapid Fire & Heavy",
        "Part1_Cards_3_Superweapons_and_Strikes.png": "Cards 3: Strikes & Nukes",
    }
    for dp in discord_paths:
        rel = dp.relative_to(ROOT_DIR).as_posix()
        href = encode_rel_url(rel, prefix="../")
        lbl = label_map.get(dp.name, dp.stem)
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Build interactive guide & Discord PNG sheets from guides/counterplay.json.")
    parser.add_argument("--refresh-assets", action="store_true", help="Regenerate return-to-sender.png icon")
    args = parser.parse_args()

    rts_path = ensure_return_to_sender_icon(force=args.refresh_assets)
    print(f"Icon ready: {rts_path}")

    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    weapons_by_id = {w["id"]: w for w in data["weapons"]}
    counters_map = data["counters"]

    discord_paths: list[Path] = []
    matrix_path = render_quick_matrix(data)
    discord_paths.append(matrix_path)
    print(f"Rendered: {matrix_path} ({Image.open(matrix_path).size})")

    for fname, title, wids in SHEET_SPECS:
        p = render_card_sheet(fname, title, wids, weapons_by_id, counters_map, data["meta"]["part"])
        discord_paths.append(p)
        print(f"Rendered: {p} ({Image.open(p).size})")

    web_path = build_web_guide(data, discord_paths)
    print(f"Generated web guide: {web_path}")


if __name__ == "__main__":
    main()
