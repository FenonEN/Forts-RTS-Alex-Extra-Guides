"""Build the interactive web guide and Discord PNG infographics from guides/counterplay.json."""

from __future__ import annotations

import json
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

SHEET_SPECS = [
    ("Part1_Sheet1_Beams_and_Snipers.png", "Beams & Snipers", "Beams & Snipers"),
    ("Part1_Sheet2_Kinetics_and_Rapid_Fire.png", "Kinetics & Rapid Fire", "Kinetics & Rapid Fire"),
    ("Part1_Sheet3_Artillery_and_Warheads.png", "Artillery & Warheads", "Artillery & Warheads"),
    ("Part1_Sheet4_Aircraft_and_Orbital.png", "Aircraft & Orbital", "Aircraft & Orbital"),
]

GROUP_ORDER = ("armor", "aa", "reflect", "special")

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
}

TIER_STYLES = {
    "hard": {
        "label": "HARD COUNTER",
        "fill": (19, 46, 33, 255),
        "border": (52, 211, 153, 255),
        "text": (209, 250, 229, 255),
        "dot": (52, 211, 153, 255),
    },
    "conditional": {
        "label": "CONDITIONAL / CAVEAT",
        "fill": (52, 36, 15, 255),
        "border": (251, 191, 36, 255),
        "text": (254, 243, 199, 255),
        "dot": (251, 191, 36, 255),
    },
    "utility": {
        "label": "UTILITY / DISRUPTION",
        "fill": (21, 41, 68, 255),
        "border": (96, 165, 250, 255),
        "text": (219, 234, 254, 255),
        "dot": (96, 165, 250, 255),
    },
}

PALETTE = {
    "bg": (14, 17, 22, 255),
    "surface": (22, 27, 34, 255),
    "surface_alt": (28, 34, 44, 255),
    "surface_sprite": (13, 17, 23, 255),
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


def paste_counter_visual(
    canvas: Image.Image,
    icon_im: Image.Image,
    box: tuple[int, int, int, int],
    is_hud_tile: bool,
    hud_size: tuple[int, int],
) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if is_hud_tile:
        hw, hh = hud_size
        scaled = icon_im.resize((hw, hh), Image.Resampling.LANCZOS)
        mask = Image.new("L", (hw, hh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, hw - 1, hh - 1), radius=8, fill=255)
        tile = Image.new("RGBA", (hw, hh), (0, 0, 0, 0))
        tile.paste(scaled, (0, 0), mask)
        px = x0 + (bw - hw) // 2
        py = y0 + (bh - hh) // 2
        canvas.alpha_composite(tile, (px, py))
        ImageDraw.Draw(canvas).rounded_rectangle(
            (px, py, px + hw - 1, py + hh - 1),
            radius=8,
            outline=(135, 162, 195, 220),
            width=1,
        )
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


def sort_counters_by_group(counters: list[dict[str, Any]], counters_map: dict[str, Any]) -> list[dict[str, Any]]:
    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    return sorted(counters, key=lambda c: order.get(counters_map[c["id"]]["group"], 99))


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

    draw.text((pad_x, 22), title, font=get_font(34, "bold"), fill=PALETTE["text"])
    draw.text((pad_x, 68), subtitle, font=get_font(18, "regular"), fill=PALETTE["muted"])

    f_tag = get_font(17, "semibold")
    tw = int(draw.textlength(page_tag, font=f_tag))
    pill_w = tw + 28
    px0 = width - pad_x - pill_w
    draw.rounded_rectangle((px0, 22, px0 + pill_w, 56), radius=17, fill=(44, 31, 22, 255), outline=PALETTE["accent"], width=2)
    draw.text((px0 + 14, 28), page_tag, font=f_tag, fill=PALETTE["accent"])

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
    draw.text((40, y + 14), "Alex Extra Upgrades & Super Weapons Counterplay Guide  |  github.com/FenonEN/Forts-RTS-Alex-Extra-Guides", font=f, fill=PALETTE["muted"])
    right = "Interactive guide: fenonen.github.io/Forts-RTS-Alex-Extra-Guides/guides/counterplay.html"
    rw = draw.textlength(right, font=f)
    draw.text((width - 40 - rw, y + 14), right, font=f, fill=PALETTE["accent"])


def draw_big_counter_tile(
    canvas: Image.Image,
    x0: int,
    y0: int,
    tile_w: int,
    tile_h: int,
    entry: dict[str, Any],
    cmeta: dict[str, Any],
) -> None:
    draw = ImageDraw.Draw(canvas)
    tier = entry.get("tier", "hard")
    st = TIER_STYLES[tier]

    draw.rounded_rectangle((x0, y0, x0 + tile_w, y0 + tile_h), radius=12, fill=st["fill"], outline=st["border"], width=2)
    # Crisp 4px colored status bar across the top of the tile
    draw.rounded_rectangle((x0 + 10, y0 + 5, x0 + tile_w - 10, y0 + 10), radius=3, fill=st["dot"])

    # Large centered visual stage (152x94 box; 112x90 rounded 5:4 HUD tile or 148x92 transparent sprite)
    vis_box = (x0 + 12, y0 + 15, x0 + tile_w - 12, y0 + 109)
    icon_im = load_sprite(cmeta["icon"])
    is_hud = "Materials-" in cmeta["icon"]
    paste_counter_visual(canvas, icon_im, vis_box, is_hud_tile=is_hud, hud_size=(112, 90))

    # Optional opaque orange layer badge (e.g. 2x, 4x+, 6x) at top-right
    layers = entry.get("layers")
    if layers:
        f_layer = get_font(15, "bold")
        lw = int(draw.textlength(layers, font=f_layer))
        bw = lw + 16
        bx0 = x0 + tile_w - bw - 8
        by0 = y0 + 14
        draw.rounded_rectangle((bx0, by0, bx0 + bw, by0 + 26), radius=7, fill=(112, 56, 18, 255), outline=PALETTE["accent"], width=2)
        draw.text((bx0 + 8, by0 + 3), layers, font=f_layer, fill=(255, 242, 224, 255))

    # Centered 1-2 line label
    f_lbl = get_font(15, "semibold")
    lines = wrap_text(draw, cmeta["name"], f_lbl, tile_w - 16)[:2]
    total_th = len(lines) * 19
    ty = y0 + 112 + (tile_h - 116 - total_th) // 2
    for ln in lines:
        tw = draw.textlength(ln, font=f_lbl)
        draw.text((x0 + (tile_w - tw) / 2, ty), ln, font=f_lbl, fill=st["text"])
        ty += 19


def measure_showcase_row(
    draw: ImageDraw.ImageDraw,
    weapon: dict[str, Any],
    counters_map: dict[str, Any],
    row_w: int,
) -> dict[str, Any]:
    pad = 24
    left_w = 430
    gap_mid = 36
    right_x_off = pad + left_w + gap_mid
    right_w = row_w - pad - right_x_off

    # Left stage height
    f_title = get_font(25, "bold")
    f_sub = get_font(15, "regular")
    title_lines = wrap_text(draw, weapon["name"], f_title, left_w)
    sub_lines = wrap_text(draw, f"Also called: {weapon['subtitle']}", f_sub, left_w) if weapon.get("subtitle") else []
    spr_box_h = 200
    left_h = spr_box_h + 14 + len(title_lines) * 30 + (len(sub_lines) * 20 + 4 if sub_lines else 0) + 10 + 28

    # Right stage: big counter tiles
    ordered = sort_counters_by_group(weapon["counters"], counters_map)
    tile_w, tile_h = 176, 158
    tile_gx, tile_gy = 14, 14
    per_row = max(1, (right_w + tile_gx) // (tile_w + tile_gx))
    num_rows = (len(ordered) + per_row - 1) // per_row
    tiles_h = num_rows * tile_h + max(0, num_rows - 1) * tile_gy

    # Notes box
    f_note = get_font(18, "regular")
    note_rows: list[tuple[list[str], bool]] = []
    for c in ordered:
        if c.get("note"):
            cname = counters_map[c["id"]]["name"]
            wrapped = wrap_text(draw, f"{cname}: {c['note']}", f_note, right_w - 36)
            note_rows.append((wrapped, c.get("tier") == "hard"))

    notes_h = 0
    if note_rows:
        notes_h = 14 + 26 + sum(len(lns) * 24 for lns, _ in note_rows) + max(0, len(note_rows) - 1) * 6 + 14

    right_h = tiles_h + (16 + notes_h if note_rows else 0)
    total_h = max(left_h, right_h) + pad * 2

    return {
        "height": total_h,
        "pad": pad,
        "left_w": left_w,
        "right_x_off": right_x_off,
        "right_w": right_w,
        "spr_box_h": spr_box_h,
        "title_lines": title_lines,
        "sub_lines": sub_lines,
        "ordered": ordered,
        "tile_w": tile_w,
        "tile_h": tile_h,
        "tile_gx": tile_gx,
        "tile_gy": tile_gy,
        "per_row": per_row,
        "tiles_h": tiles_h,
        "note_rows": note_rows,
        "notes_h": notes_h,
    }


def draw_showcase_row(
    canvas: Image.Image,
    x0: int,
    y0: int,
    row_w: int,
    weapon: dict[str, Any],
    counters_map: dict[str, Any],
    layout: dict[str, Any],
) -> None:
    draw = ImageDraw.Draw(canvas)
    pad = layout["pad"]
    rh = layout["height"]
    left_w = layout["left_w"]

    draw.rounded_rectangle((x0, y0, x0 + row_w, y0 + rh), radius=14, fill=PALETTE["surface"], outline=PALETTE["border_strong"], width=2)

    # Vertical divider between Threat Stage & Counters Stage
    div_x = x0 + pad + left_w + 18
    draw.line((div_x, y0 + pad, div_x, y0 + rh - pad), fill=PALETTE["border"], width=1)

    # Left: huge showcase sprite
    sx0 = x0 + pad
    sy0 = y0 + pad
    sbh = layout["spr_box_h"]
    draw.rounded_rectangle((sx0, sy0, sx0 + left_w, sy0 + sbh), radius=12, fill=PALETTE["surface_sprite"], outline=PALETTE["border"], width=1)
    spr = fit_image_contain(load_sprite(weapon["sprite"]), left_w - 28, sbh - 20)
    canvas.alpha_composite(spr, (sx0 + (left_w - spr.width) // 2, sy0 + (sbh - spr.height) // 2))

    # Threat title, subtitle, and mod badge centered nicely under pedestal
    ty = sy0 + sbh + 14
    f_title = get_font(25, "bold")
    for ln in layout["title_lines"]:
        tw = draw.textlength(ln, font=f_title)
        draw.text((sx0 + (left_w - tw) / 2, ty), ln, font=f_title, fill=PALETTE["text"])
        ty += 30

    if layout["sub_lines"]:
        f_sub = get_font(15, "regular")
        for sln in layout["sub_lines"]:
            sw_txt = draw.textlength(sln, font=f_sub)
            draw.text((sx0 + (left_w - sw_txt) / 2, ty), sln, font=f_sub, fill=PALETTE["muted"])
            ty += 20
        ty += 4

    f_pill = get_font(14, "semibold")
    mod_txt = weapon["mod"]
    pw = int(draw.textlength(mod_txt, font=f_pill)) + 24
    px = sx0 + (left_w - pw) // 2
    py = ty + 6
    draw.rounded_rectangle((px, py, px + pw, py + 26), radius=13, fill=PALETTE["surface_alt"], outline=PALETTE["border"], width=1)
    draw.text((px + 12, py + 4), mod_txt, font=f_pill, fill=PALETTE["muted"])

    # Right: BIG Counter Tiles grid
    rx0 = x0 + layout["right_x_off"]
    ry0 = y0 + pad
    tw_tile = layout["tile_w"]
    th_tile = layout["tile_h"]
    gx = layout["tile_gx"]
    gy = layout["tile_gy"]
    per_row = layout["per_row"]

    for i, entry in enumerate(layout["ordered"]):
        col_i = i % per_row
        row_i = i // per_row
        tx = rx0 + col_i * (tw_tile + gx)
        ty_tile = ry0 + row_i * (th_tile + gy)
        draw_big_counter_tile(canvas, tx, ty_tile, tw_tile, th_tile, entry, counters_map[entry["id"]])

    # Right bottom: Tactical Notes box
    if layout["note_rows"]:
        ny0 = ry0 + layout["tiles_h"] + 16
        ny1 = ny0 + layout["notes_h"]
        all_hard = all(is_hard for _, is_hard in layout["note_rows"])
        nbg = PALETTE["hard_note_bg"] if all_hard else PALETTE["note_bg"]
        nbr = PALETTE["hard_note_border"] if all_hard else PALETTE["note_border"]
        ntx = PALETTE["hard_note_text"] if all_hard else PALETTE["note_text"]

        draw.rounded_rectangle((rx0, ny0, rx0 + layout["right_w"], ny1), radius=10, fill=nbg, outline=nbr, width=1)
        draw.text((rx0 + 16, ny0 + 10), "TACTICAL NOTES", font=get_font(14, "bold"), fill=ntx)
        nty = ny0 + 36
        f_note = get_font(18, "regular")
        for lines, _ in layout["note_rows"]:
            for idx, ln in enumerate(lines):
                prefix = "• " if idx == 0 else "  "
                draw.text((rx0 + 16, nty), prefix + ln, font=f_note, fill=ntx)
                nty += 24
            nty += 6


def render_category_sheet(
    filename: str,
    sheet_title: str,
    category_name: str,
    data: dict[str, Any],
) -> Path:
    DISCORD_OUT_DIR.mkdir(parents=True, exist_ok=True)
    width = 1920
    margin_x = 40
    row_w = width - margin_x * 2
    row_gap = 22

    weapons = [w for w in data["weapons"] if w["category"] == category_name]
    counters_map = data["counters"]

    dummy = Image.new("RGBA", (width, 200))
    dd = ImageDraw.Draw(dummy)
    layouts = [measure_showcase_row(dd, w, counters_map, row_w) for w in weapons]

    header_h = 128
    footer_h = 48
    body_h = sum(lay["height"] for lay in layouts) + max(0, len(layouts) - 1) * row_gap
    total_h = header_h + 26 + body_h + 26 + footer_h

    canvas = Image.new("RGBA", (width, total_h), PALETTE["bg"])
    draw_header_bar(
        canvas,
        f"A Lesson on AEU Counterplay — {data['meta']['part']}: {sheet_title}",
        f"{len(weapons)} {category_name} threats  •  Full-resolution sprites, counters & tactical caveats",
        data["meta"]["part"].upper(),
        width,
    )

    cy = header_h + 26
    for w, lay in zip(weapons, layouts):
        draw_showcase_row(canvas, margin_x, cy, row_w, w, counters_map, lay)
        cy += lay["height"] + row_gap

    draw_footer_bar(canvas, total_h - footer_h, width)
    out_path = DISCORD_OUT_DIR / filename
    canvas.save(out_path, "PNG")
    return out_path


def measure_matrix_tiles(
    items: list[dict[str, Any]],
    col_w: int,
) -> tuple[list[tuple[int, int, dict[str, Any]]], int]:
    tile_w, tile_h = 90, 84
    gx, gy = 8, 8
    inner_w = col_w - 16
    per_row = max(1, (inner_w + gx) // (tile_w + gx))
    coords: list[tuple[int, int, dict[str, Any]]] = []
    for idx, entry in enumerate(items):
        cx = (idx % per_row) * (tile_w + gx)
        cy = (idx // per_row) * (tile_h + gy)
        coords.append((cx, cy, entry))
    num_rows = (len(items) + per_row - 1) // per_row if items else 0
    total_h = (num_rows * tile_h + max(0, num_rows - 1) * gy) if num_rows else 0
    return coords, total_h


def draw_matrix_tiles(
    canvas: Image.Image,
    ox: int,
    oy: int,
    coords: list[tuple[int, int, dict[str, Any]]],
    counters_map: dict[str, Any],
) -> None:
    tile_w, tile_h = 90, 84
    draw = ImageDraw.Draw(canvas)
    f_mini = get_font(12, "semibold")
    f_layer = get_font(12, "bold")

    for rx, ry, entry in coords:
        x0, y0 = ox + rx, oy + ry
        x1, y1 = x0 + tile_w, y0 + tile_h
        cmeta = counters_map[entry["id"]]
        st = TIER_STYLES[entry.get("tier", "hard")]

        draw.rounded_rectangle((x0, y0, x1, y1), radius=9, fill=st["fill"], outline=st["border"], width=1)
        draw.rounded_rectangle((x0 + 7, y0 + 4, x1 - 7, y0 + 7), radius=2, fill=st["dot"])

        # Big sprite area inside compact matrix tile (76x50)
        vis_box = (x0 + 7, y0 + 9, x1 - 7, y0 + 61)
        is_hud = "Materials-" in cmeta["icon"]
        paste_counter_visual(canvas, load_sprite(cmeta["icon"]), vis_box, is_hud_tile=is_hud, hud_size=(64, 50))

        layers = entry.get("layers")
        if layers:
            lw = int(draw.textlength(layers, font=f_layer))
            bw = lw + 10
            bx0 = x1 - bw - 4
            by0 = y0 + 9
            draw.rounded_rectangle((bx0, by0, bx0 + bw, by0 + 18), radius=4, fill=(112, 56, 18, 255), outline=PALETTE["accent"], width=1)
            draw.text((bx0 + 5, by0 + 1), layers, font=f_layer, fill=(255, 242, 224, 255))

        label = MATRIX_MINI_LABELS.get(entry["id"], cmeta["short"])
        tw = draw.textlength(label, font=f_mini)
        draw.text((x0 + (tile_w - tw) / 2, y0 + 64), label, font=f_mini, fill=st["text"])


def render_quick_matrix(data: dict[str, Any]) -> Path:
    """Render all 17 threats in one scannable matrix with large sprites and big visual counter tiles."""
    DISCORD_OUT_DIR.mkdir(parents=True, exist_ok=True)
    width = 1920
    margin_x = 32
    table_w = width - margin_x * 2

    # 380 + 306 + 210 + 210 + 306 + 444 = 1856
    cols = [
        ("THREAT WEAPON", 380),
        ("ARMOR / SHIELDS", 306),
        ("ANTI-AIR", 210),
        ("ABSORB / REFLECT", 210),
        ("SPECIAL", 306),
        ("KEY CAVEATS", 444),
    ]
    assert sum(w for _, w in cols) == table_w

    counters_map = data["counters"]
    weapons = data["weapons"]
    categories = data["categories"]

    dummy = Image.new("RGBA", (width, 200))
    dd = ImageDraw.Draw(dummy)

    f_wname = get_font(18, "bold")
    f_wsub = get_font(13, "regular")
    f_note = get_font(16, "regular")
    f_cat = get_font(17, "bold")
    f_th = get_font(15, "bold")

    spr_box_w, spr_box_h = 148, 96
    rendered_blocks: list[tuple[str, list[dict[str, Any]]]] = []
    for cat in categories:
        cat_weapons = [w for w in weapons if w["category"] == cat]
        if not cat_weapons:
            continue
        rows_info: list[dict[str, Any]] = []
        for w in cat_weapons:
            grp_tiles: dict[str, tuple[list[Any], int]] = {}
            max_tiles_h = 0
            for ci, grp in enumerate(GROUP_ORDER, start=1):
                items = [c for c in w["counters"] if counters_map[c["id"]]["group"] == grp]
                coords, th = measure_matrix_tiles(items, cols[ci][1])
                grp_tiles[grp] = (coords, th)
                if th > max_tiles_h:
                    max_tiles_h = th

            notes = []
            for c in w["counters"]:
                if c.get("note"):
                    notes.extend(wrap_text(dd, f"• {counters_map[c['id']]['short']}: {c['note']}", f_note, cols[5][1] - 24))
            notes_h = len(notes) * 21 + 8 if notes else 0

            title_lines = wrap_text(dd, w["name"], f_wname, cols[0][1] - spr_box_w - 30)
            sub_lines = wrap_text(dd, w["subtitle"], f_wsub, cols[0][1] - spr_box_w - 30) if w.get("subtitle") else []
            title_h = len(title_lines) * 22 + len(sub_lines) * 17 + 16

            row_h = max(spr_box_h + 18, max_tiles_h + 18, notes_h + 16, title_h)
            rows_info.append({
                "weapon": w,
                "grp_tiles": grp_tiles,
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
        "All 17 threats at a glance  •  Large sprites, counters & key caveats",
        "PART 1 MATRIX",
        width,
    )
    draw = ImageDraw.Draw(canvas)

    ty = header_h + 20
    draw.rounded_rectangle((margin_x, ty, width - margin_x, ty + th_h), radius=8, fill=(28, 35, 46, 255), outline=PALETTE["border_strong"], width=1)
    cx = margin_x
    for col_title, cw in cols:
        draw.text((cx + 12, ty + 12), col_title, font=f_th, fill=PALETTE["accent"])
        if cx > margin_x:
            draw.line((cx, ty + 6, cx, ty + th_h - 6), fill=PALETTE["border"], width=1)
        cx += cw
    ty += th_h

    for cat, rows in rendered_blocks:
        draw.rectangle((margin_x, ty, width - margin_x, ty + cat_h), fill=(25, 31, 40, 255), outline=PALETTE["border"], width=1)
        draw.rectangle((margin_x, ty, margin_x + 5, ty + cat_h), fill=PALETTE["accent"])
        draw.text((margin_x + 16, ty + 8), f"{cat.upper()} ({len(rows)})", font=f_cat, fill=PALETTE["text"])
        ty += cat_h

        for r_idx, info in enumerate(rows):
            w = info["weapon"]
            rh = info["row_h"]
            row_bg = PALETTE["surface"] if r_idx % 2 == 0 else (18, 23, 30, 255)
            draw.rectangle((margin_x, ty, width - margin_x, ty + rh), fill=row_bg, outline=PALETTE["border"], width=1)

            cx = margin_x
            for _, cw in cols[:-1]:
                cx += cw
                draw.line((cx, ty, cx, ty + rh), fill=PALETTE["border"], width=1)

            # Col 0: Large threat sprite + wrapped title
            sb_x0 = margin_x + 10
            sb_y0 = ty + (rh - spr_box_h) // 2
            draw.rounded_rectangle((sb_x0, sb_y0, sb_x0 + spr_box_w, sb_y0 + spr_box_h), radius=9, fill=PALETTE["surface_sprite"], outline=PALETTE["border"], width=1)
            spr = fit_image_contain(load_sprite(w["sprite"]), spr_box_w - 14, spr_box_h - 10)
            canvas.alpha_composite(spr, (sb_x0 + (spr_box_w - spr.width) // 2, sb_y0 + (spr_box_h - spr.height) // 2))

            wt_x = sb_x0 + spr_box_w + 12
            wt_y = ty + (rh - (len(info["title_lines"]) * 22 + len(info["sub_lines"]) * 17)) // 2
            for ln in info["title_lines"]:
                draw.text((wt_x, wt_y), ln, font=f_wname, fill=PALETTE["text"])
                wt_y += 22
            for sln in info["sub_lines"]:
                draw.text((wt_x, wt_y), sln, font=f_wsub, fill=PALETTE["muted"])
                wt_y += 17

            # Cols 1..4: Visual counter tiles
            cx = margin_x + cols[0][1]
            for ci, grp in enumerate(GROUP_ORDER, start=1):
                cw = cols[ci][1]
                coords, grp_h = info["grp_tiles"][grp]
                if coords:
                    max_rx = max(rx + 90 for rx, _, _ in coords)
                    start_x = cx + max(8, (cw - max_rx) // 2)
                    draw_matrix_tiles(canvas, start_x, ty + (rh - grp_h) // 2, coords, counters_map)
                else:
                    dash = "—"
                    dw = draw.textlength(dash, font=f_note)
                    draw.text((cx + (cw - dw) // 2, ty + (rh - 18) // 2), dash, font=f_note, fill=(75, 85, 99, 255))
                cx += cw

            # Col 5: Key caveats
            if info["notes"]:
                ny = ty + (rh - len(info["notes"]) * 21) // 2
                for nln in info["notes"]:
                    draw.text((cx + 12, ny), nln, font=f_note, fill=PALETTE["note_text"])
                    ny += 21
            else:
                draw.text((cx + 16, ty + (rh - 18) // 2), "—", font=f_note, fill=(75, 85, 99, 255))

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

    /* Showcase full-width horizontal cards */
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
    .tiles-grid {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
    }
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
    .tile-label {
      font-size: 0.84rem;
      font-weight: 600;
      line-height: 1.25;
    }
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
    .notes-title {
      font-size: 0.74rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
      opacity: 0.9;
    }
    .notes-box ul { margin: 0; padding-left: 18px; }
    .notes-box li + li { margin-top: 3px; }

    /* Matrix View with big visual tiles */
    .matrix-wrap {
      padding: 16px 24px 48px;
      overflow-x: auto;
    }
    table {
      width: 100%;
      min-width: 1150px;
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
      font-size: 0.86rem;
      color: var(--text);
      border-left: 4px solid var(--accent);
    }
    .tbl-weapon {
      display: flex;
      align-items: center;
      gap: 12px;
      min-width: 260px;
    }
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
    .counter-tile.mini {
      width: 84px;
      padding: 8px 5px 6px;
      gap: 4px;
      border-width: 1.5px;
      border-radius: 8px;
    }
    .counter-tile.mini::before { left: 6px; right: 6px; height: 3px; top: 3px; }
    .counter-tile.mini .tile-visual { width: 70px; height: 48px; margin-top: 2px; }
    .counter-tile.mini .tile-visual.hud-tile img { width: 58px; height: 46px; border-radius: 5px; }
    .counter-tile.mini .tile-label { font-size: 0.7rem; }
    .counter-tile.mini .layer-badge { top: 6px; right: 4px; padding: 1px 5px; font-size: 0.65rem; }
    .tbl-notes { margin: 0; padding-left: 16px; font-size: 0.85rem; color: #fde6a8; }
    .empty-state { padding: 48px 16px; text-align: center; color: var(--muted); }

    @media (max-width: 780px) {
      .showcase-card { flex-direction: column; }
      .threat-stage {
        width: 100%;
        padding-right: 0;
        padding-bottom: 14px;
        border-right: 0;
        border-bottom: 1px solid var(--border);
      }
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
            <button type="button" class="active-off" data-view="matrix">Matrix View</button>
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
    const GROUP_IDX = Object.fromEntries(GROUP_ORDER.map((g, i) => [g, i]));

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
        for (const c of w.counters) counts[c.id] = (counts[c.id] || 0) + 1;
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
      for (const w of GUIDE.weapons) counts[w.category] = (counts[w.category] || 0) + 1;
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
        return `${w.name} ${w.subtitle || ""} ${w.category} ${w.mod} ${counterText}`.toLowerCase().includes(q);
      });
    }

    function sortByGroup(counters) {
      return [...counters].sort((a, b) => {
        const ga = GROUP_IDX[GUIDE.counters[a.id].group] ?? 99;
        const gb = GROUP_IDX[GUIDE.counters[b.id].group] ?? 99;
        return ga - gb;
      });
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
        const card = document.createElement("article");
        card.className = "showcase-card";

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
        const tgrid = document.createElement("div");
        tgrid.className = "tiles-grid";
        for (const c of sortByGroup(w.counters)) tgrid.appendChild(makeTile(c, false));
        right.appendChild(tgrid);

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
    label_map = {
        "Part1_Quick_Matrix.png": "Quick Matrix",
        "Part1_Sheet1_Beams_and_Snipers.png": "Sheet 1: Beams & Snipers",
        "Part1_Sheet2_Kinetics_and_Rapid_Fire.png": "Sheet 2: Kinetics & Rapid Fire",
        "Part1_Sheet3_Artillery_and_Warheads.png": "Sheet 3: Artillery & Warheads",
        "Part1_Sheet4_Aircraft_and_Orbital.png": "Sheet 4: Aircraft & Orbital",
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
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    discord_paths: list[Path] = []

    matrix_path = render_quick_matrix(data)
    discord_paths.append(matrix_path)
    print(f"Rendered: {matrix_path} ({Image.open(matrix_path).size})")

    for fname, title, cat_name in SHEET_SPECS:
        p = render_category_sheet(fname, title, cat_name, data)
        discord_paths.append(p)
        print(f"Rendered: {p} ({Image.open(p).size})")

    web_path = build_web_guide(data, discord_paths)
    print(f"Generated web guide: {web_path}")


if __name__ == "__main__":
    main()
