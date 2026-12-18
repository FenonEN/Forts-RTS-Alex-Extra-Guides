"""Build the 2-image boxless dense Discord flowchart PNGs and interactive web guide from guides/counterplay.json."""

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

# 2-image dense boxless flowchart pages (2560x1440)
DENSE_PAGES = [
    {
        "filename": "Part1_Page1.png",
        "label": "Part 1 — Page 1 (11 Weapons)",
        "columns": [
            ["terrabeamomutron_2000", "ultraconcentrated_laser", "hydraconcentrated_laser", "rapper"],
            ["scrapper", "cannon_mkv", "100mm_autoreloaded_cannon", "nuclear_impulsive_rocket"],
            ["sprayer", "fragminigun", "metal_mower"],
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
) -> int:
    """Draw one boxless weapon -> branching arrows -> counter sprites tree."""
    draw = ImageDraw.Draw(canvas)
    counters = wobj["counters"]
    n = len(counters)

    tree_h = max(weapon_max_h + 44, n * branch_pitch)
    center_y = y0 + tree_h // 2

    # Left: large free-floating weapon sprite + bold name directly underneath
    w_cx = x0 + weapon_max_w // 2
    hero = fit_image_contain(load_sprite(wobj["sprite"]), weapon_max_w, weapon_max_h)
    hero_y = center_y - 16 - hero.height // 2
    canvas.alpha_composite(hero, (w_cx - hero.width // 2, hero_y))

    f_wname = get_font(21, "bold")
    name_lines = wrap_text(draw, wobj["name"], f_wname, weapon_max_w + 30)[:2]
    ny = hero_y + hero.height + 8
    for ln in name_lines:
        lw = draw.textlength(ln, font=f_wname)
        draw.text((w_cx - lw / 2, ny), ln, font=f_wname, fill=WHITE)
        ny += 24

    trunk_x0 = x0 + weapon_max_w + 18
    split_x = trunk_x0 + 38
    arrow_x1 = split_x + 48
    counter_x0 = arrow_x1 + 12

    ys = [
        y0 + (tree_h - (n - 1) * branch_pitch) // 2 + i * branch_pitch
        for i in range(n)
    ]

    draw.line((trunk_x0, center_y - 12, split_x, center_y - 12), fill=LINE_NORMAL, width=4)
    if n > 1:
        draw.line((split_x, ys[0], split_x, ys[-1]), fill=LINE_NORMAL, width=4)

    f_lbl = get_font(17, "semibold")
    f_note = get_font(17, "regular")
    f_mult = get_font(17, "bold")

    for c, cy in zip(counters, ys):
        cid = c["id"]
        tier = c.get("tier", "hard")
        has_note = bool(c.get("note"))
        lcol = LINE_CAVEAT if (tier == "conditional" or has_note) else (LINE_UTILITY if tier == "utility" else LINE_NORMAL)
        draw.line((split_x, cy, arrow_x1 - 10, cy), fill=lcol, width=4)
        draw_arrow_head(draw, arrow_x1, cy, lcol)

        drawn_w = paste_counter(canvas, counters_map, cid, counter_x0, cy, counter_max_w, counter_max_h)
        draw = ImageDraw.Draw(canvas)

        tx = counter_x0 + drawn_w + 14
        max_txt_w = (x0 + col_w) - tx - 10

        lines_to_draw: list[tuple[str, ImageFont.ImageFont, tuple[int, int, int, int]]] = []
        inline_lbl = counters_map[cid].get("inlineLabel") or INLINE_LABELS.get(cid)
        if c.get("layers"):
            prefix = f"{c['layers']} "
            if inline_lbl:
                lines_to_draw.append((prefix + inline_lbl, f_mult, AMBER))
            else:
                lines_to_draw.append((f"{c['layers']} {counters_map[cid]['short']}", f_mult, AMBER))
        elif inline_lbl:
            lines_to_draw.append((inline_lbl, f_lbl, WHITE if tier == "hard" else (LINE_UTILITY if tier == "utility" else AMBER)))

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
    columns: list[list[str]] = spec["columns"]
    base_pitch: int = int(spec.get("branch_pitch", 94))
    wmax = spec.get("weapon_max", [240, 160])
    cmax = spec.get("counter_max", [106, 80])
    weapon_max: tuple[int, int] = (int(wmax[0]), int(wmax[1]))
    base_cmax: tuple[int, int] = (int(cmax[0]), int(cmax[1]))

    margin_x = 34
    col_gap = 28
    n_cols = max(1, len(columns))
    col_w = (W - margin_x * 2 - col_gap * (n_cols - 1)) // n_cols

    for ci, raw_wids in enumerate(columns):
        wids = [wid for wid in raw_wids if wid in weapons_by_id]
        for wid in raw_wids:
            if wid not in weapons_by_id and warnings is not None:
                warnings.append(f"{spec['filename']}: skipped unknown weapon '{wid}'")
        if not wids:
            continue

        cx0 = margin_x + ci * (col_w + col_gap)
        pitch = base_pitch
        cmax_col = base_cmax
        wmax_col = weapon_max

        def calc_heights(p_val: int, w_h: int) -> tuple[list[int], int, int]:
            hs = [max(w_h + 44, len(weapons_by_id[wid]["counters"]) * p_val) for wid in wids]
            avail = H - 56
            gap = max(18, (avail - sum(hs)) // max(1, len(wids)))
            tot = sum(hs) + gap * (len(wids) - 1)
            return hs, gap, tot

        heights, gap_y, total_col_h = calc_heights(pitch, wmax_col[1])
        if total_col_h > H - 24:
            # Proportionally compact pitch, counter icon height, and weapon box height so columns never crash
            min_gaps = 12 * (len(wids) - 1)
            scale = max(0.5, (H - 40 - min_gaps) / max(1, sum(heights)))
            pitch = max(48, int(base_pitch * scale))
            wmax_col = (max(140, int(weapon_max[0] * scale)), max(96, int(weapon_max[1] * scale)))
            cmax_col = (max(64, int(base_cmax[0] * scale)), max(50, int(base_cmax[1] * scale)))
            heights = [max(wmax_col[1] + 36, len(weapons_by_id[wid]["counters"]) * pitch) for wid in wids]
            gap_y = max(10, (H - 36 - sum(heights)) // max(1, len(wids) - 1)) if len(wids) > 1 else 0
            total_col_h = sum(heights) + gap_y * max(0, len(wids) - 1)
            if warnings is not None:
                warnings.append(
                    f"{spec['filename']} col {ci + 1} auto-scaled to fit {len(wids)} weapons vertically (branch_pitch {base_pitch} -> {pitch})."
                )

        cy = max(20, (H - total_col_h) // 2)
        for wid, th in zip(wids, heights):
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

    const state = { view: "cards", category: "All", counterId: "all", query: "" };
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
      for (const w of GUIDE.weapons) for (const c of w.counters) counts[c.id] = (counts[c.id] || 0) + 1;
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
        btn.addEventListener("click", () => { state.category = cat; renderPills(); render(); });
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
    return {
        "outputs": outputs,
        "warnings": warnings,
        "web": web_path.relative_to(ROOT_DIR).as_posix(),
    }


def main() -> None:
    res = build_all()
    for rel in res["outputs"]:
        p = ROOT_DIR / rel
        print(f"Rendered: {p} ({Image.open(p).size})")
    for w in res["warnings"]:
        print(f"Warning: {w}")
    print(f"Generated web guide: {ROOT_DIR / res['web']}")


if __name__ == "__main__":
    main()
