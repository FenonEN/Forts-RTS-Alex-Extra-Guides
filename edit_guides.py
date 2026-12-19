"""Local zero-dependency visual editor for guides/counterplay.json & Discord PNG flowcharts."""

from __future__ import annotations

import argparse
import json
import mimetypes
import socket
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import build_guides


ROOT_DIR = Path(__file__).resolve().parent
DATA_PATH = ROOT_DIR / "guides" / "counterplay.json"
EXCLUDED_SPRITE_DIRS = {"Partial (Missing Encrypted DLC Base)"}
BUILD_LOCK = threading.Lock()


def scan_repo_sprites() -> list[dict[str, str]]:
    """Return all usable weapon, ammo, help-screen, and material PNGs in the repository."""
    items: list[dict[str, str]] = []
    scan_roots = [
        ROOT_DIR / "Weapon Sprites",
        ROOT_DIR / "guides" / "assets" / "materials",
    ]
    for base in scan_roots:
        if not base.exists():
            continue
        for p in sorted(base.rglob("*.png")):
            if any(part in EXCLUDED_SPRITE_DIRS for part in p.relative_to(ROOT_DIR).parts):
                continue
            rel = p.relative_to(ROOT_DIR).as_posix()
            folder = p.parent.relative_to(ROOT_DIR).as_posix()
            url = "/files/" + "/".join(urllib.parse.quote(seg, safe="") for seg in rel.split("/"))
            items.append({
                "relPath": rel,
                "name": p.stem,
                "folder": folder,
                "url": url,
            })
    return items


VALID_SCHEMES = {"normal", "splash", "splash_nuclear", "three_fires"}
ENHANCED_SCHEMES = {"splash", "splash_nuclear", "three_fires"}


def _validate_counter_entries(clist: Any, label: str, counters_map: dict[str, Any]) -> str | None:
    if not isinstance(clist, list):
        return f"{label} counters must be a list."
    for c in clist:
        if not isinstance(c, dict) or c.get("id") not in counters_map:
            return f"{label} references unknown counter '{c.get('id') if isinstance(c, dict) else c}'."
    return None


def validate_counterplay_payload(payload: Any) -> str | None:
    """Validate structure and referenced image files before writing counterplay.json."""
    if not isinstance(payload, dict):
        return "Root JSON must be an object."
    for key, typ in (("meta", dict), ("categories", list), ("counters", dict), ("weapons", list), ("pages", list)):
        if key not in payload or not isinstance(payload[key], typ):
            return f"Missing or invalid '{key}' field."

    for cid, cmeta in payload["counters"].items():
        if not isinstance(cmeta, dict) or not cmeta.get("name") or not cmeta.get("icon"):
            return f"Counter '{cid}' must have 'name' and 'icon'."
        icon_p = (ROOT_DIR / str(cmeta["icon"])).resolve()
        if not icon_p.is_relative_to(ROOT_DIR) or not icon_p.is_file():
            return f"Counter '{cid}' icon not found: {cmeta['icon']}"

    weapon_ids: set[str] = set()
    for w in payload["weapons"]:
        if not isinstance(w, dict) or not w.get("id") or not w.get("name") or not w.get("sprite"):
            return "Every weapon must have 'id', 'name', and 'sprite'."
        wid = str(w["id"])
        if wid in weapon_ids:
            return f"Duplicate weapon id: '{wid}'"
        weapon_ids.add(wid)
        spr_p = (ROOT_DIR / str(w["sprite"])).resolve()
        if not spr_p.is_relative_to(ROOT_DIR) or not spr_p.is_file():
            return f"Weapon '{wid}' sprite not found: {w['sprite']}"
        err = _validate_counter_entries(w.get("counters", []), f"Weapon '{wid}' (normal)", payload["counters"])
        if err:
            return err
        schemes_obj = w.get("schemes")
        if schemes_obj is not None:
            if not isinstance(schemes_obj, dict):
                return f"Weapon '{wid}' schemes must be an object."
            for sk, sv in schemes_obj.items():
                if sk not in ENHANCED_SCHEMES:
                    return f"Weapon '{wid}' has unknown scheme '{sk}'."
                err = _validate_counter_entries(sv, f"Weapon '{wid}' ({sk})", payload["counters"])
                if err:
                    return err

    for page in payload["pages"]:
        if not isinstance(page, dict) or not page.get("filename") or not isinstance(page.get("columns"), list):
            return "Every page must have 'filename' and 'columns'."
        fname = str(page["filename"])
        if "/" in fname or "\\" in fname or ".." in fname or not fname.lower().endswith(".png"):
            return f"Invalid page filename: '{fname}' (must be a .png filename with no slashes)."
        pscheme = page.get("scheme", "normal")
        if pscheme not in VALID_SCHEMES:
            return f"Page '{fname}' has unknown scheme '{pscheme}'."
        for col in page["columns"]:
            if not isinstance(col, list):
                return f"Page '{fname}' columns must be arrays."
            for slot in col:
                if isinstance(slot, str):
                    continue
                if isinstance(slot, dict) and slot.get("id"):
                    ss = slot.get("scheme")
                    if ss is not None and ss not in VALID_SCHEMES:
                        return f"Page '{fname}' slot '{slot.get('id')}' has unknown scheme '{ss}'."
                else:
                    return f"Page '{fname}' has invalid slot entry: {slot!r}"

    return None


EDITOR_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AEU Counterplay Strategy Editor</title>
  <style>
    :root {
      --bg: #0e1116;
      --surface: #161b22;
      --surface-2: #1d2430;
      --surface-3: #10141b;
      --border: #2c3646;
      --text: #e6edf3;
      --muted: #94a3b8;
      --accent: #f0883e;
      --accent-soft: rgba(240, 136, 62, 0.16);
      --green: #34d399;
      --green-bg: rgba(19, 46, 33, 0.9);
      --amber: #fbbf24;
      --amber-bg: rgba(56, 38, 14, 0.9);
      --blue: #60a5fa;
      --blue-bg: rgba(20, 40, 68, 0.9);
      --red: #f87171;
      --red-bg: rgba(68, 22, 24, 0.85);
      --radius: 10px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      height: 100vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    button, input, select, textarea { font: inherit; color: inherit; }
    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 18px;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      flex: 0 0 auto;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand h1 { margin: 0; font-size: 1.08rem; }
    .status-pill {
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 600;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
    }
    .status-pill.dirty { background: var(--amber-bg); border-color: var(--amber); color: var(--amber); }
    .status-pill.saved { background: var(--green-bg); border-color: var(--green); color: var(--green); }
    .tabs { display: flex; gap: 6px; }
    .tab-btn {
      padding: 7px 13px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
      cursor: pointer;
      font-size: 0.86rem;
      font-weight: 600;
    }
    .tab-btn.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
    .actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .btn {
      padding: 7px 13px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      cursor: pointer;
      font-size: 0.85rem;
      font-weight: 600;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .btn:hover { border-color: var(--accent); }
    .btn:disabled { opacity: 0.5; cursor: wait; }
    .btn-primary { background: var(--accent); border-color: var(--accent); color: #0e1116; }
    .btn-sm { padding: 4px 8px; font-size: 0.78rem; border-radius: 6px; }
    .btn-danger { border-color: #7f1d1d; color: #fca5a5; background: rgba(69, 10, 10, 0.55); }
    .btn-danger:hover { border-color: var(--red); }

    .banner {
      padding: 8px 18px;
      font-size: 0.84rem;
      border-bottom: 1px solid var(--border);
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex: 0 0 auto;
    }
    .banner.show { display: flex; }
    .banner.ok { background: var(--green-bg); color: #d1fae5; }
    .banner.warn { background: var(--amber-bg); color: #fef3c7; }
    .banner.err { background: var(--red-bg); color: #fee2e2; }

    .workspace { flex: 1; min-height: 0; display: flex; overflow: hidden; }
    .tab-pane { display: none; width: 100%; height: 100%; overflow: hidden; }
    .tab-pane.active { display: flex; }

    /* Sidebar + Main Editor split */
    .sidebar {
      width: 320px;
      flex: 0 0 auto;
      background: var(--surface);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      min-height: 0;
    }
    .sidebar-head {
      padding: 12px;
      border-bottom: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .sidebar-list { flex: 1; overflow-y: auto; padding: 8px; display: flex; flex-direction: column; gap: 6px; }
    .list-item {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid transparent;
      background: var(--surface-3);
      cursor: pointer;
      text-align: left;
    }
    .list-item:hover { border-color: #415066; }
    .list-item.active { border-color: var(--accent); background: var(--accent-soft); }
    .list-thumb {
      width: 52px;
      height: 36px;
      flex: 0 0 auto;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #0a0d12;
      border-radius: 6px;
      border: 1px solid var(--border);
      padding: 2px;
    }
    .list-thumb img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .list-meta { min-width: 0; flex: 1; }
    .list-title { font-size: 0.87rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .list-sub { font-size: 0.75rem; color: var(--muted); }

    .main-scroll { flex: 1; overflow-y: auto; padding: 20px 24px 40px; min-width: 0; }
    .panel {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      margin-bottom: 18px;
    }
    .panel-title {
      margin: 0 0 12px;
      font-size: 0.92rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--accent);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    input[type="text"], input[type="search"], input[type="number"], select, textarea {
      background: var(--surface-3);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 7px 10px;
      font-size: 0.88rem;
      outline: none;
      width: 100%;
    }
    input:focus, select:focus, textarea:focus { border-color: var(--accent); }
    textarea { resize: vertical; min-height: 54px; }
    .field-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }
    .field label { display: block; font-size: 0.76rem; color: var(--muted); margin-bottom: 4px; font-weight: 600; }

    .weapon-hero-row { display: flex; flex-wrap: wrap; gap: 18px; align-items: flex-start; }
    .hero-preview-box {
      width: 210px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      align-items: center;
    }
    .hero-img-wrap {
      width: 210px;
      height: 132px;
      background: #0a0d12;
      border: 1px solid var(--border);
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 8px;
      transition: box-shadow 0.15s, border-color 0.15s;
    }
    .hero-img-wrap img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .hero-img-wrap.aura-splash {
      border-color: #ffffff;
      box-shadow: 0 0 12px rgba(255, 225, 235, 0.55);
    }
    .hero-img-wrap.aura-splash img {
      filter: drop-shadow(0 0 4px #ffffff) drop-shadow(0 0 9px rgba(255, 225, 235, 0.85));
    }
    .hero-img-wrap.aura-splash_nuclear {
      border-color: #18ff34;
      box-shadow: inset 0 0 0 2.5px #141414, inset 0 0 0 4.5px #ffffff, 0 0 14px rgba(24, 255, 52, 0.6);
    }
    .hero-img-wrap.aura-splash_nuclear img {
      filter: drop-shadow(0 0 2px #ffffff) drop-shadow(0 0 3.5px #141414) drop-shadow(0 0 6.5px #18ff34) drop-shadow(0 0 12px rgba(11, 255, 40, 0.8));
    }
    .hero-img-wrap.aura-three_fires {
      border-color: #a5d8ff;
      box-shadow: inset 0 0 0 3px #05030a, inset 0 0 0 4.5px #7c3aed, inset 0 0 0 6.5px #18ff34, inset 0 0 0 8.5px #141414, inset 0 0 0 10px #ffffff, 0 0 18px rgba(124, 58, 237, 0.8);
    }
    .hero-img-wrap.aura-three_fires img {
      filter: drop-shadow(0 0 2px #ffffff) drop-shadow(0 0 3px #141414) drop-shadow(0 0 5.5px #18ff34) drop-shadow(0 0 8px #05030a) drop-shadow(0 0 11px #7c3aed) drop-shadow(0 0 16px rgba(165, 216, 255, 0.78));
    }

    /* Scheme tabs & actions */
    .scheme-tabs {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
    }
    .scheme-tab {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface-3);
      color: var(--muted);
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
    }
    .scheme-tab .beam-stack { display: inline-flex; align-items: center; gap: 2px; }
    .scheme-tab img { width: 18px; height: 14px; object-fit: contain; }
    .scheme-tab:hover { border-color: #4b576b; color: var(--text); }
    .scheme-tab.active[data-scheme="normal"] { border-color: #e8ecf2; color: #fff; background: rgba(232, 236, 242, 0.14); }
    .scheme-tab.active[data-scheme="splash"] { border-color: #ffffff; color: #fff; background: rgba(255, 225, 235, 0.16); box-shadow: 0 0 10px rgba(255, 225, 235, 0.5); }
    .scheme-tab.active[data-scheme="splash_nuclear"] { border-color: #18ff34; color: #d7ffe0; background: rgba(11, 255, 40, 0.14); box-shadow: inset 0 0 0 1px #141414, inset 0 0 0 2.5px #ffffff, 0 0 10px rgba(24, 255, 52, 0.6); }
    .scheme-tab.active[data-scheme="three_fires"] { border-color: #a5d8ff; color: #eef2ff; background: linear-gradient(135deg, rgba(5, 3, 10, 0.92), rgba(76, 29, 149, 0.45)); box-shadow: inset 0 0 0 1.5px #18ff34, inset 0 0 0 3px #141414, inset 0 0 0 4.5px #ffffff, 0 0 12px rgba(124, 58, 237, 0.8); }
    .scheme-actions-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      margin-bottom: 12px;
      font-size: 0.78rem;
      color: var(--muted);
    }
    .scheme-dots { display: inline-flex; gap: 3px; margin-left: 5px; vertical-align: middle; }
    .scheme-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
    .slot-scheme-sel {
      width: auto !important;
      max-width: 112px;
      padding: 3px 6px !important;
      font-size: 0.74rem !important;
    }
    .lane-card.slot-splash { border-left: 3px solid #ffffff; }
    .lane-card.slot-splash_nuclear { border-left: 3px solid #18ff34; }
    .lane-card.slot-three_fires { border-left: 3px solid #8b5cf6; }

    /* Quick counter icon palette */
    .quick-palette {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin-bottom: 14px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--border);
    }
    .quick-chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 9px 4px 5px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      cursor: pointer;
      font-size: 0.79rem;
    }
    .quick-chip:hover { border-color: var(--accent); background: var(--accent-soft); }
    .quick-chip img { width: 24px; height: 20px; object-fit: contain; }

    .strategy-list { display: flex; flex-direction: column; gap: 10px; }
    .strategy-row {
      display: grid;
      grid-template-columns: 64px 200px 140px 95px 1fr auto;
      gap: 10px;
      align-items: center;
      padding: 10px 12px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface-3);
    }
    .strategy-row.tier-hard { border-left: 4px solid var(--green); }
    .strategy-row.tier-conditional { border-left: 4px solid var(--amber); }
    .strategy-row.tier-utility { border-left: 4px solid var(--blue); }
    .strat-icon {
      width: 60px;
      height: 46px;
      background: #0a0d12;
      border-radius: 7px;
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 3px;
    }
    .strat-icon img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .row-actions { display: flex; gap: 4px; }

    /* Pages & Columns tab */
    .columns-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
    .col-lane {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      min-height: 280px;
    }
    .col-head { display: flex; justify-content: space-between; align-items: center; font-size: 0.86rem; font-weight: 700; }
    .meter { height: 6px; border-radius: 4px; background: var(--surface-3); overflow: hidden; margin-bottom: 4px; }
    .meter-fill { height: 100%; background: var(--green); transition: width 0.15s; }
    .meter-fill.warn { background: var(--amber); }
    .lane-card {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 7px 9px;
      border-radius: 8px;
      background: var(--surface-3);
      border: 1px solid var(--border);
    }
    .lane-card img { width: 42px; height: 30px; object-fit: contain; flex: 0 0 auto; }
    .lane-name { font-size: 0.83rem; font-weight: 600; flex: 1; min-width: 0; }
    .unassigned-wrap { display: flex; flex-wrap: wrap; gap: 8px; }
    .unassigned-chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 10px;
      border-radius: 8px;
      background: var(--surface-3);
      border: 1px solid var(--border);
      font-size: 0.82rem;
    }
    .unassigned-chip img { width: 34px; height: 24px; object-fit: contain; }
    .page-tab-btn { cursor: grab; }
    .page-tab-btn:active { cursor: grabbing; }
    .page-tab-btn.drag-over { outline: 2px solid var(--accent); outline-offset: 1px; }

    /* Live Preview tab */
    .preview-toolbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 14px;
    }
    .preview-stage {
      background: #0a0c10;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      overflow: auto;
      text-align: center;
    }
    .preview-stage img.fit { max-width: 100%; height: auto; }
    .preview-stage img.full { width: 2560px; max-width: none; height: auto; }

    /* Sprite Picker modal */
    dialog {
      max-width: min(1050px, 94vw);
      width: 100%;
      max-height: 88vh;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface);
      color: var(--text);
      padding: 0;
    }
    dialog::backdrop { background: rgba(0, 0, 0, 0.78); }
    .modal-head {
      padding: 12px 16px;
      border-bottom: 1px solid var(--border);
      display: flex;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    .modal-filters { padding: 10px 16px; border-bottom: 1px solid var(--border); display: flex; gap: 10px; }
    .sprite-picker-grid {
      padding: 14px 16px;
      overflow-y: auto;
      max-height: 64vh;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(138px, 1fr));
      gap: 10px;
    }
    .sp-card {
      padding: 8px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-3);
      cursor: pointer;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
      text-align: center;
    }
    .sp-card:hover { border-color: var(--accent); background: var(--accent-soft); }
    .sp-card img { width: 100%; height: 76px; object-fit: contain; }
    .sp-card span { font-size: 0.75rem; word-break: break-word; }

    @media (max-width: 1020px) {
      .strategy-row { grid-template-columns: 52px 1fr 1fr; }
      .columns-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <h1>AEU Counterplay Strategy Editor</h1>
      <span id="dirtyPill" class="status-pill saved">Saved</span>
    </div>
    <nav class="tabs">
      <button type="button" class="tab-btn active" data-tab="weapons">Weapons &amp; Strategies</button>
      <button type="button" class="tab-btn" data-tab="pages">Pages &amp; Columns</button>
      <button type="button" class="tab-btn" data-tab="counters">Counters Catalog</button>
      <button type="button" class="tab-btn" data-tab="preview">Live PNG Preview</button>
    </nav>
    <div class="actions">
      <a class="btn" href="/files/guides/counterplay.html" target="_blank" rel="noopener">Open Web Guide</a>
      <button id="btnSaveOnly" type="button" class="btn">Save JSON</button>
      <button id="btnSaveRebuild" type="button" class="btn btn-primary">Save &amp; Rebuild PNGs</button>
    </div>
  </header>

  <div id="banner" class="banner">
    <span id="bannerText"></span>
    <button type="button" class="btn btn-sm" onclick="document.getElementById('banner').classList.remove('show')">Dismiss</button>
  </div>

  <div class="workspace">
    <!-- TAB 1: WEAPONS & STRATEGIES -->
    <section id="tab-weapons" class="tab-pane active">
      <aside class="sidebar">
        <div class="sidebar-head">
          <input id="weaponSearch" type="search" placeholder="Filter weapons...">
          <div style="display:flex;gap:6px;">
            <button id="btnAddWeapon" type="button" class="btn btn-sm btn-primary" style="flex:1;">+ New Weapon</button>
            <button id="btnDupWeapon" type="button" class="btn btn-sm">Duplicate</button>
          </div>
        </div>
        <div id="weaponList" class="sidebar-list"></div>
      </aside>
      <main id="weaponEditor" class="main-scroll"></main>
    </section>

    <!-- TAB 2: PAGES & COLUMNS -->
    <section id="tab-pages" class="tab-pane">
      <main id="pagesEditor" class="main-scroll"></main>
    </section>

    <!-- TAB 3: COUNTERS CATALOG -->
    <section id="tab-counters" class="tab-pane">
      <aside class="sidebar">
        <div class="sidebar-head">
          <button id="btnAddCounter" type="button" class="btn btn-sm btn-primary">+ New Counter</button>
        </div>
        <div id="counterList" class="sidebar-list"></div>
      </aside>
      <main id="counterEditor" class="main-scroll"></main>
    </section>

    <!-- TAB 4: LIVE PNG PREVIEW -->
    <section id="tab-preview" class="tab-pane">
      <main id="previewPane" class="main-scroll"></main>
    </section>
  </div>

  <dialog id="spriteModal">
    <div class="modal-head">
      <strong>Pick Sprite or Material Icon</strong>
      <button type="button" class="btn btn-sm" onclick="document.getElementById('spriteModal').close()">Close</button>
    </div>
    <div class="modal-filters">
      <input id="spriteSearch" type="search" placeholder="Search sprite filename...">
      <select id="spriteFolder" style="max-width:340px;"></select>
    </div>
    <div id="spriteGrid" class="sprite-picker-grid"></div>
  </dialog>

  <script>
    let DATA = null;
    let SPRITES = [];
    let SPRITE_URL_MAP = {};
    let activeTab = "weapons";
    let selectedWeaponId = null;
    let selectedScheme = "normal";
    let selectedCounterId = null;
    let selectedPageIdx = 0;
    let previewPageIdx = 0;
    let previewZoom = "fit";
    let cacheBust = Date.now();
    let isDirty = false;
    let spriteCallback = null;

    const SCHEME_ORDER = ["normal", "splash", "splash_nuclear", "three_fires"];
    const SCHEMES = {
      normal: { id: "normal", name: "Normal", short: "Normal", color: "#e8ecf2", icons: [] },
      splash: {
        id: "splash",
        name: "Splash Beamed",
        short: "Splash",
        color: "#ffe1eb",
        icons: ["Weapon Sprites/Alex Extra Upgrades/Splash Beam.png"],
      },
      splash_nuclear: {
        id: "splash_nuclear",
        name: "Splash + Nuclear",
        short: "Splash+Nuke",
        color: "#21ff3b",
        icons: [
          "Weapon Sprites/Alex Extra Upgrades/Splash Beam.png",
          "Weapon Sprites/AEU Super Weapons/Nuclear Beam.png",
        ],
      },
      three_fires: {
        id: "three_fires",
        name: "Three Fires",
        short: "Three Fires",
        color: "#8b5cf6",
        icons: [
          "Weapon Sprites/Alex Extra Upgrades/Splash Beam.png",
          "Weapon Sprites/AEU Super Weapons/Nuclear Beam.png",
          "Weapon Sprites/AEU Extra Blackfirebeam/Black Weapon Beam.png",
        ],
      },
    };

    function getWeaponCounters(w, scheme = "normal") {
      if (!w) return [];
      if (!scheme || scheme === "normal") return w.counters || (w.counters = []);
      return (w.schemes && Array.isArray(w.schemes[scheme])) ? w.schemes[scheme] : [];
    }

    function ensureWeaponSchemeList(w, scheme) {
      if (!scheme || scheme === "normal") return (w.counters = w.counters || []);
      w.schemes = w.schemes || {};
      if (!Array.isArray(w.schemes[scheme])) w.schemes[scheme] = [];
      return w.schemes[scheme];
    }

    function slotId(slot) {
      return typeof slot === "string" ? slot : String(slot?.id || "");
    }

    function slotScheme(slot, page) {
      if (typeof slot === "object" && slot !== null && slot.scheme) return slot.scheme;
      return page?.scheme || "normal";
    }

    function makeSlot(wid, scheme, page) {
      const def = page?.scheme || "normal";
      if (!scheme || scheme === def) return wid;
      return { id: wid, scheme };
    }

    const els = {
      dirtyPill: document.getElementById("dirtyPill"),
      banner: document.getElementById("banner"),
      bannerText: document.getElementById("bannerText"),
      btnSaveOnly: document.getElementById("btnSaveOnly"),
      btnSaveRebuild: document.getElementById("btnSaveRebuild"),
      weaponSearch: document.getElementById("weaponSearch"),
      weaponList: document.getElementById("weaponList"),
      weaponEditor: document.getElementById("weaponEditor"),
      pagesEditor: document.getElementById("pagesEditor"),
      counterList: document.getElementById("counterList"),
      counterEditor: document.getElementById("counterEditor"),
      previewPane: document.getElementById("previewPane"),
      spriteModal: document.getElementById("spriteModal"),
      spriteSearch: document.getElementById("spriteSearch"),
      spriteFolder: document.getElementById("spriteFolder"),
      spriteGrid: document.getElementById("spriteGrid"),
    };

    function fileUrl(relPath) {
      if (SPRITE_URL_MAP[relPath]) return SPRITE_URL_MAP[relPath];
      return "/files/" + relPath.split("/").map(encodeURIComponent).join("/");
    }

    function markDirty(val = true) {
      isDirty = val;
      els.dirtyPill.textContent = val ? "Unsaved changes" : "Saved";
      els.dirtyPill.className = "status-pill " + (val ? "dirty" : "saved");
    }

    function showBanner(kind, msg) {
      els.banner.className = `banner show ${kind}`;
      els.bannerText.textContent = msg;
    }

    function slugify(str) {
      return str.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "item";
    }

    function uniqueId(base, existingSet) {
      let id = slugify(base);
      let n = 2;
      while (existingSet.has(id)) {
        id = `${slugify(base)}_${n++}`;
      }
      return id;
    }

    async function init() {
      const [dataRes, sprRes] = await Promise.all([
        fetch("/api/data"),
        fetch("/api/sprites"),
      ]);
      DATA = await dataRes.json();
      SPRITES = await sprRes.json();
      SPRITE_URL_MAP = Object.fromEntries(SPRITES.map((s) => [s.relPath, s.url]));

      if (DATA.weapons.length) selectedWeaponId = DATA.weapons[0].id;
      const cKeys = Object.keys(DATA.counters);
      if (cKeys.length) selectedCounterId = cKeys[0];

      populateSpriteFolders();
      renderAll();
    }

    function renderAll() {
      renderWeaponList();
      renderWeaponEditor();
      renderPagesEditor();
      renderCounterList();
      renderCounterEditor();
      renderPreviewPane();
    }

    /* ---------- TAB SWITCHING ---------- */
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
        document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `tab-${activeTab}`));
        renderAll();
      });
    });

    /* ---------- WEAPONS & STRATEGIES ---------- */
    function renderWeaponList() {
      const q = els.weaponSearch.value.trim().toLowerCase();
      els.weaponList.innerHTML = "";
      DATA.weapons.forEach((w, idx) => {
        if (q && !`${w.name} ${w.category} ${w.mod} ${w.id}`.toLowerCase().includes(q)) return;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "list-item" + (w.id === selectedWeaponId ? " active" : "");
        btn.addEventListener("click", () => {
          selectedWeaponId = w.id;
          renderWeaponList();
          renderWeaponEditor();
        });

        const thumb = document.createElement("div");
        thumb.className = "list-thumb";
        const img = document.createElement("img");
        img.src = fileUrl(w.sprite);
        thumb.appendChild(img);

        const meta = document.createElement("div");
        meta.className = "list-meta";
        const t = document.createElement("div");
        t.className = "list-title";
        t.textContent = w.name;
        const dots = SCHEME_ORDER.slice(1).filter((sid) => getWeaponCounters(w, sid).length > 0);
        if (dots.length) {
          const dspan = document.createElement("span");
          dspan.className = "scheme-dots";
          for (const sid of dots) {
            const dot = document.createElement("span");
            dot.className = "scheme-dot";
            dot.style.background = SCHEMES[sid].color;
            dot.title = `${SCHEMES[sid].name}: ${getWeaponCounters(w, sid).length} counters`;
            dspan.appendChild(dot);
          }
          t.appendChild(dspan);
        }
        const s = document.createElement("div");
        s.className = "list-sub";
        const activeCount = getWeaponCounters(w, selectedScheme).length;
        s.textContent = `${activeCount} (${SCHEMES[selectedScheme].short}) • ${w.category}`;
        meta.append(t, s);
        btn.append(thumb, meta);
        els.weaponList.appendChild(btn);
      });
    }

    function renderWeaponEditor() {
      const wIdx = DATA.weapons.findIndex((x) => x.id === selectedWeaponId);
      if (wIdx < 0) {
        els.weaponEditor.innerHTML = `<div class="panel">Select a weapon or click <strong>+ New Weapon</strong>.</div>`;
        return;
      }
      const w = DATA.weapons[wIdx];
      els.weaponEditor.innerHTML = "";

      // Info panel
      const pInfo = document.createElement("div");
      pInfo.className = "panel";
      pInfo.innerHTML = `
        <div class="panel-title">
          <span>Weapon Details (${w.id})</span>
          <div style="display:flex;gap:6px;">
            <button id="wMoveUp" class="btn btn-sm" type="button" ${wIdx === 0 ? "disabled" : ""}>Move Up</button>
            <button id="wMoveDn" class="btn btn-sm" type="button" ${wIdx === DATA.weapons.length - 1 ? "disabled" : ""}>Move Down</button>
            <button id="wDelete" class="btn btn-sm btn-danger" type="button">Delete Weapon</button>
          </div>
        </div>
        <div class="weapon-hero-row">
          <div class="hero-preview-box">
            <div class="hero-img-wrap${selectedScheme !== "normal" ? " aura-" + selectedScheme : ""}"><img id="wHeroImg" src="${fileUrl(w.sprite)}"></div>
            <button id="wPickSpr" class="btn btn-sm" type="button" style="width:100%;justify-content:center;">Change Sprite</button>
          </div>
          <div style="flex:1;min-width:260px;">
            <div class="field-grid">
              <div class="field"><label>Weapon Name</label><input id="wName" type="text"></div>
              <div class="field"><label>Subtitle / Alias (optional)</label><input id="wSub" type="text" placeholder="e.g. Metal Shredder"></div>
              <div class="field"><label>Category</label><select id="wCat"></select></div>
              <div class="field"><label>Mod Source</label><input id="wMod" type="text"></div>
            </div>
            <div class="field" style="margin-top:10px;">
              <label>Sprite Path</label>
              <input id="wSprPath" type="text" readonly style="opacity:0.75;">
            </div>
          </div>
        </div>
      `;
      els.weaponEditor.appendChild(pInfo);

      const wName = pInfo.querySelector("#wName");
      const wSub = pInfo.querySelector("#wSub");
      const wCat = pInfo.querySelector("#wCat");
      const wMod = pInfo.querySelector("#wMod");
      const wSprPath = pInfo.querySelector("#wSprPath");

      wName.value = w.name;
      wSub.value = w.subtitle || "";
      wMod.value = w.mod || "";
      wSprPath.value = w.sprite;

      for (const cat of DATA.categories) {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        if (cat === w.category) opt.selected = true;
        wCat.appendChild(opt);
      }

      wName.addEventListener("input", () => { w.name = wName.value; markDirty(); renderWeaponList(); });
      wSub.addEventListener("input", () => {
        if (wSub.value.trim()) w.subtitle = wSub.value;
        else delete w.subtitle;
        markDirty();
      });
      wCat.addEventListener("change", () => { w.category = wCat.value; markDirty(); renderWeaponList(); });
      wMod.addEventListener("input", () => { w.mod = wMod.value; markDirty(); });

      pInfo.querySelector("#wPickSpr").addEventListener("click", () => {
        openSpritePicker((rel) => {
          w.sprite = rel;
          markDirty();
          renderWeaponList();
          renderWeaponEditor();
        });
      });
      pInfo.querySelector("#wMoveUp").addEventListener("click", () => {
        if (wIdx <= 0) return;
        [DATA.weapons[wIdx - 1], DATA.weapons[wIdx]] = [DATA.weapons[wIdx], DATA.weapons[wIdx - 1]];
        markDirty();
        renderWeaponList();
        renderWeaponEditor();
      });
      pInfo.querySelector("#wMoveDn").addEventListener("click", () => {
        if (wIdx >= DATA.weapons.length - 1) return;
        [DATA.weapons[wIdx], DATA.weapons[wIdx + 1]] = [DATA.weapons[wIdx + 1], DATA.weapons[wIdx]];
        markDirty();
        renderWeaponList();
        renderWeaponEditor();
      });
      pInfo.querySelector("#wDelete").addEventListener("click", () => {
        if (!confirm(`Delete "${w.name}" and remove it from all pages?`)) return;
        DATA.weapons.splice(wIdx, 1);
        for (const p of DATA.pages) {
          p.columns = p.columns.map((col) => col.filter((slot) => slotId(slot) !== w.id));
        }
        selectedWeaponId = DATA.weapons[Math.min(wIdx, DATA.weapons.length - 1)]?.id || null;
        markDirty();
        renderAll();
      });

      // Counters & Strategies panel (with 4 projectile enhancement scheme tabs)
      const activeList = ensureWeaponSchemeList(w, selectedScheme);
      const pStrat = document.createElement("div");
      pStrat.className = "panel";
      const hStrat = document.createElement("div");
      hStrat.className = "panel-title";
      hStrat.innerHTML = `<span>Counterplay Branches — ${SCHEMES[selectedScheme].name} (${activeList.length})</span><span style="font-size:0.76rem;color:var(--muted);text-transform:none;">Click an icon below to add a branch</span>`;
      pStrat.appendChild(hStrat);

      const schemeTabs = document.createElement("div");
      schemeTabs.className = "scheme-tabs";
      for (const sid of SCHEME_ORDER) {
        const sm = SCHEMES[sid];
        const sb = document.createElement("button");
        sb.type = "button";
        sb.dataset.scheme = sid;
        sb.className = "scheme-tab" + (selectedScheme === sid ? " active" : "");
        if (sm.icons.length) {
          const stack = document.createElement("span");
          stack.className = "beam-stack";
          for (const ic of sm.icons) {
            const img = document.createElement("img");
            img.src = fileUrl(ic);
            img.alt = "";
            stack.appendChild(img);
          }
          sb.appendChild(stack);
        }
        const lbl = document.createElement("span");
        lbl.textContent = `${sm.name} (${getWeaponCounters(w, sid).length})`;
        sb.appendChild(lbl);
        sb.addEventListener("click", () => {
          selectedScheme = sid;
          renderWeaponList();
          renderWeaponEditor();
        });
        schemeTabs.appendChild(sb);
      }
      pStrat.appendChild(schemeTabs);

      const copyCandidates = SCHEME_ORDER.filter((sid) => sid !== selectedScheme && getWeaponCounters(w, sid).length > 0);
      if (copyCandidates.length || (selectedScheme !== "normal" && activeList.length > 0)) {
        const sActions = document.createElement("div");
        sActions.className = "scheme-actions-bar";
        if (copyCandidates.length) {
          const lbl = document.createElement("span");
          lbl.textContent = "Copy branches from:";
          sActions.appendChild(lbl);
          for (const srcId of copyCandidates) {
            const cb = document.createElement("button");
            cb.type = "button";
            cb.className = "btn btn-sm";
            cb.textContent = SCHEMES[srcId].short;
            cb.addEventListener("click", () => {
              const srcCopy = JSON.parse(JSON.stringify(getWeaponCounters(w, srcId)));
              if (selectedScheme === "normal") w.counters = srcCopy;
              else {
                w.schemes = w.schemes || {};
                w.schemes[selectedScheme] = srcCopy;
              }
              markDirty();
              renderWeaponList();
              renderWeaponEditor();
            });
            sActions.appendChild(cb);
          }
        }
        if (selectedScheme !== "normal" && activeList.length > 0) {
          const bClr = document.createElement("button");
          bClr.type = "button";
          bClr.className = "btn btn-sm btn-danger";
          bClr.textContent = "Clear Scheme";
          bClr.addEventListener("click", () => {
            if (w.schemes) delete w.schemes[selectedScheme];
            markDirty();
            renderWeaponList();
            renderWeaponEditor();
          });
          sActions.appendChild(bClr);
        }
        pStrat.appendChild(sActions);
      }

      const palette = document.createElement("div");
      palette.className = "quick-palette";
      for (const [cid, cmeta] of Object.entries(DATA.counters)) {
        const qc = document.createElement("button");
        qc.type = "button";
        qc.className = "quick-chip";
        qc.innerHTML = `<img src="${fileUrl(cmeta.icon)}"><span>+ ${cmeta.short}</span>`;
        qc.addEventListener("click", () => {
          ensureWeaponSchemeList(w, selectedScheme).push({ id: cid, tier: cmeta.group === "special" ? "utility" : "hard" });
          markDirty();
          renderWeaponList();
          renderWeaponEditor();
        });
        palette.appendChild(qc);
      }
      pStrat.appendChild(palette);

      const slist = document.createElement("div");
      slist.className = "strategy-list";

      activeList.forEach((c, ci) => {
        const cmeta = DATA.counters[c.id];
        const row = document.createElement("div");
        row.className = `strategy-row tier-${c.tier || "hard"}`;

        const iconDiv = document.createElement("div");
        iconDiv.className = "strat-icon";
        iconDiv.innerHTML = `<img src="${fileUrl(cmeta.icon)}">`;

        const cSelect = document.createElement("select");
        for (const [cid, meta] of Object.entries(DATA.counters)) {
          const opt = document.createElement("option");
          opt.value = cid;
          opt.textContent = meta.name;
          if (cid === c.id) opt.selected = true;
          cSelect.appendChild(opt);
        }
        cSelect.addEventListener("change", () => {
          c.id = cSelect.value;
          markDirty();
          renderWeaponEditor();
        });

        const tSelect = document.createElement("select");
        for (const [tv, tl] of [["hard", "Hard (White/Green)"], ["conditional", "Conditional (Amber)"], ["utility", "Utility (Blue)"]]) {
          const opt = document.createElement("option");
          opt.value = tv;
          opt.textContent = tl;
          if (tv === (c.tier || "hard")) opt.selected = true;
          tSelect.appendChild(opt);
        }
        tSelect.addEventListener("change", () => {
          c.tier = tSelect.value;
          markDirty();
          renderWeaponEditor();
        });

        const layersIn = document.createElement("input");
        layersIn.type = "text";
        layersIn.placeholder = "2x / 4x+";
        layersIn.value = c.layers || "";
        layersIn.title = "Optional layer multiplier (e.g. 2x, 4x+, 6x)";
        layersIn.addEventListener("input", () => {
          if (layersIn.value.trim()) c.layers = layersIn.value.trim();
          else delete c.layers;
          markDirty();
        });

        const noteIn = document.createElement("input");
        noteIn.type = "text";
        noteIn.placeholder = "*Optional caveat or tactic note...";
        noteIn.value = c.note || "";
        noteIn.addEventListener("input", () => {
          if (noteIn.value.trim()) c.note = noteIn.value;
          else delete c.note;
          markDirty();
        });

        const act = document.createElement("div");
        act.className = "row-actions";
        const bUp = document.createElement("button");
        bUp.type = "button";
        bUp.className = "btn btn-sm";
        bUp.textContent = "↑";
        bUp.disabled = ci === 0;
        bUp.addEventListener("click", () => {
          [activeList[ci - 1], activeList[ci]] = [activeList[ci], activeList[ci - 1]];
          markDirty();
          renderWeaponEditor();
        });
        const bDn = document.createElement("button");
        bDn.type = "button";
        bDn.className = "btn btn-sm";
        bDn.textContent = "↓";
        bDn.disabled = ci === activeList.length - 1;
        bDn.addEventListener("click", () => {
          [activeList[ci], activeList[ci + 1]] = [activeList[ci + 1], activeList[ci]];
          markDirty();
          renderWeaponEditor();
        });
        const bDel = document.createElement("button");
        bDel.type = "button";
        bDel.className = "btn btn-sm btn-danger";
        bDel.textContent = "×";
        bDel.addEventListener("click", () => {
          activeList.splice(ci, 1);
          markDirty();
          renderWeaponList();
          renderWeaponEditor();
        });
        act.append(bUp, bDn, bDel);

        row.append(iconDiv, cSelect, tSelect, layersIn, noteIn, act);
        slist.appendChild(row);
      });

      pStrat.appendChild(slist);
      els.weaponEditor.appendChild(pStrat);
    }

    document.getElementById("btnAddWeapon").addEventListener("click", () => {
      openSpritePicker((rel, sObj) => {
        const existing = new Set(DATA.weapons.map((w) => w.id));
        const id = uniqueId(sObj.name, existing);
        DATA.weapons.push({
          id,
          name: sObj.name,
          category: DATA.categories[0] || "Beams & Snipers",
          mod: "Alex Extra Upgrades",
          sprite: rel,
          counters: [{ id: "return_to_sender", tier: "hard" }, { id: "energy_absorber", tier: "hard" }],
        });
        selectedWeaponId = id;
        markDirty();
        renderAll();
      });
    });

    document.getElementById("btnDupWeapon").addEventListener("click", () => {
      const src = DATA.weapons.find((w) => w.id === selectedWeaponId);
      if (!src) return;
      const existing = new Set(DATA.weapons.map((w) => w.id));
      const copy = JSON.parse(JSON.stringify(src));
      copy.id = uniqueId(src.id + "_copy", existing);
      copy.name = src.name + " (Copy)";
      DATA.weapons.push(copy);
      selectedWeaponId = copy.id;
      markDirty();
      renderAll();
    });

    els.weaponSearch.addEventListener("input", renderWeaponList);

    /* ---------- PAGES & COLUMNS ---------- */
    let draggedPageIdx = null;

    function movePage(fromIdx, toIdx) {
      if (fromIdx === toIdx || fromIdx < 0 || toIdx < 0 || fromIdx >= DATA.pages.length || toIdx >= DATA.pages.length) return;
      const curSelected = DATA.pages[selectedPageIdx];
      const curPreview = DATA.pages[previewPageIdx];
      const [moved] = DATA.pages.splice(fromIdx, 1);
      DATA.pages.splice(toIdx, 0, moved);
      selectedPageIdx = Math.max(0, DATA.pages.indexOf(curSelected));
      previewPageIdx = Math.max(0, DATA.pages.indexOf(curPreview));
      markDirty();
      renderPagesEditor();
      renderPreviewPane();
    }

    function renderPagesEditor() {
      const wMap = Object.fromEntries(DATA.weapons.map((w) => [w.id, w]));
      els.pagesEditor.innerHTML = "";
      if (!DATA.pages.length) {
        els.pagesEditor.innerHTML = `<div class="panel">No pages defined.</div>`;
        return;
      }
      if (selectedPageIdx >= DATA.pages.length) selectedPageIdx = DATA.pages.length - 1;
      const page = DATA.pages[selectedPageIdx];

      const bar = document.createElement("div");
      bar.className = "panel";
      bar.innerHTML = `
        <div class="panel-title">
          <span>Flowchart Pages (${DATA.pages.length})</span>
          <div style="display:flex;gap:8px;flex-wrap:wrap;" id="pageTabRow"></div>
        </div>
        <div class="field-grid">
          <div class="field"><label>Output PNG Filename</label><input id="pgFile" type="text"></div>
          <div class="field"><label>Display Label</label><input id="pgLabel" type="text"></div>
          <div class="field"><label>Page Scheme (Aura)</label><select id="pgScheme"></select></div>
          <div class="field"><label>Branch Pitch (px)</label><input id="pgPitch" type="number" min="50" max="150"></div>
          <div class="field"><label>Weapon Max W / H</label><div style="display:flex;gap:6px;"><input id="pgWW" type="number"><input id="pgWH" type="number"></div></div>
          <div class="field"><label>Counter Max W / H</label><div style="display:flex;gap:6px;"><input id="pgCW" type="number"><input id="pgCH" type="number"></div></div>
        </div>
      `;
      els.pagesEditor.appendChild(bar);

      const ptRow = bar.querySelector("#pageTabRow");
      DATA.pages.forEach((p, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn btn-sm page-tab-btn" + (i === selectedPageIdx ? " btn-primary" : "");
        b.textContent = p.filename;
        b.draggable = DATA.pages.length > 1;
        b.title = DATA.pages.length > 1 ? "Click to select or drag to reorder" : p.filename;
        b.addEventListener("click", () => { selectedPageIdx = i; renderPagesEditor(); });
        b.addEventListener("dragstart", (e) => {
          draggedPageIdx = i;
          e.dataTransfer.effectAllowed = "move";
          e.dataTransfer.setData("text/plain", String(i));
        });
        b.addEventListener("dragover", (e) => {
          if (draggedPageIdx === null || draggedPageIdx === i) return;
          e.preventDefault();
          e.dataTransfer.dropEffect = "move";
          b.classList.add("drag-over");
        });
        b.addEventListener("dragleave", () => { b.classList.remove("drag-over"); });
        b.addEventListener("drop", (e) => {
          e.preventDefault();
          b.classList.remove("drag-over");
          if (draggedPageIdx !== null && draggedPageIdx !== i) {
            const from = draggedPageIdx;
            draggedPageIdx = null;
            movePage(from, i);
          }
        });
        b.addEventListener("dragend", () => {
          draggedPageIdx = null;
          ptRow.querySelectorAll(".drag-over").forEach((el) => el.classList.remove("drag-over"));
        });
        ptRow.appendChild(b);
      });

      if (DATA.pages.length > 1) {
        const bMoveL = document.createElement("button");
        bMoveL.type = "button";
        bMoveL.className = "btn btn-sm";
        bMoveL.textContent = "←";
        bMoveL.title = "Move Page Left";
        bMoveL.setAttribute("aria-label", "Move Page Left");
        bMoveL.disabled = selectedPageIdx === 0;
        bMoveL.addEventListener("click", () => movePage(selectedPageIdx, selectedPageIdx - 1));
        ptRow.appendChild(bMoveL);

        const bMoveR = document.createElement("button");
        bMoveR.type = "button";
        bMoveR.className = "btn btn-sm";
        bMoveR.textContent = "→";
        bMoveR.title = "Move Page Right";
        bMoveR.setAttribute("aria-label", "Move Page Right");
        bMoveR.disabled = selectedPageIdx === DATA.pages.length - 1;
        bMoveR.addEventListener("click", () => movePage(selectedPageIdx, selectedPageIdx + 1));
        ptRow.appendChild(bMoveR);
      }

      const bAddPg = document.createElement("button");
      bAddPg.type = "button";
      bAddPg.className = "btn btn-sm";
      bAddPg.textContent = "+ Add Page";
      bAddPg.addEventListener("click", () => {
        const n = DATA.pages.length + 1;
        DATA.pages.push({
          filename: `Part1_Page${n}.png`,
          label: `Part 1 — Page ${n}`,
          columns: [[], [], []],
          branch_pitch: 94,
          weapon_max: [240, 160],
          counter_max: [106, 80],
        });
        selectedPageIdx = DATA.pages.length - 1;
        markDirty();
        renderPagesEditor();
      });
      ptRow.appendChild(bAddPg);

      if (DATA.pages.length > 1) {
        const bDelPg = document.createElement("button");
        bDelPg.type = "button";
        bDelPg.className = "btn btn-sm btn-danger";
        bDelPg.textContent = "Delete Page";
        bDelPg.addEventListener("click", () => {
          if (!confirm(`Delete page "${page.filename}"?`)) return;
          DATA.pages.splice(selectedPageIdx, 1);
          selectedPageIdx = Math.max(0, selectedPageIdx - 1);
          markDirty();
          renderPagesEditor();
        });
        ptRow.appendChild(bDelPg);
      }

      const pgFile = bar.querySelector("#pgFile");
      const pgLabel = bar.querySelector("#pgLabel");
      const pgScheme = bar.querySelector("#pgScheme");
      const pgPitch = bar.querySelector("#pgPitch");
      const pgWW = bar.querySelector("#pgWW");
      const pgWH = bar.querySelector("#pgWH");
      const pgCW = bar.querySelector("#pgCW");
      const pgCH = bar.querySelector("#pgCH");

      const pageScheme = page.scheme || "normal";
      for (const sid of SCHEME_ORDER) {
        const opt = document.createElement("option");
        opt.value = sid;
        opt.textContent = SCHEMES[sid].name;
        if (sid === pageScheme) opt.selected = true;
        pgScheme.appendChild(opt);
      }

      pgFile.value = page.filename;
      pgLabel.value = page.label || "";
      pgPitch.value = page.branch_pitch || 94;
      pgWW.value = page.weapon_max?.[0] || 240;
      pgWH.value = page.weapon_max?.[1] || 160;
      pgCW.value = page.counter_max?.[0] || 106;
      pgCH.value = page.counter_max?.[1] || 80;

      pgFile.addEventListener("input", () => { page.filename = pgFile.value.trim(); markDirty(); });
      pgLabel.addEventListener("input", () => { page.label = pgLabel.value; markDirty(); });
      pgScheme.addEventListener("change", () => {
        if (pgScheme.value === "normal") delete page.scheme;
        else page.scheme = pgScheme.value;
        markDirty();
        renderPagesEditor();
      });
      pgPitch.addEventListener("input", () => { page.branch_pitch = Number(pgPitch.value) || 94; markDirty(); renderPagesEditor(); });
      [pgWW, pgWH].forEach((inp) => inp.addEventListener("input", () => {
        page.weapon_max = [Number(pgWW.value) || 240, Number(pgWH.value) || 160];
        markDirty();
      }));
      [pgCW, pgCH].forEach((inp) => inp.addEventListener("input", () => {
        page.counter_max = [Number(pgCW.value) || 106, Number(pgCH.value) || 80];
        markDirty();
      }));

      // 3 Columns Grid
      while (page.columns.length < 3) page.columns.push([]);
      const cgrid = document.createElement("div");
      cgrid.className = "columns-grid";

      const pitch = Number(page.branch_pitch) || 94;
      const wh = Number(page.weapon_max?.[1]) || 160;
      const maxHBudget = pageScheme !== "normal" ? 1368 : 1416;

      page.columns.forEach((col, ci) => {
        const lane = document.createElement("div");
        lane.className = "col-lane";
        const entries = col
          .map((slot, rawIdx) => ({
            slot,
            rawIdx,
            wid: slotId(slot),
            w: wMap[slotId(slot)],
            effScheme: slotScheme(slot, page),
          }))
          .filter((e) => Boolean(e.w));
        const heights = entries.map((e) => Math.max(wh + 44, getWeaponCounters(e.w, e.effScheme).length * pitch));
        const estH = heights.reduce((a, b) => a + b, 0) + Math.max(0, heights.length - 1) * 18;
        const pct = Math.min(100, Math.round((estH / maxHBudget) * 100));
        const warn = estH > maxHBudget;

        lane.innerHTML = `
          <div class="col-head">
            <span>Column ${ci + 1} (${entries.length})</span>
            <span style="font-size:0.77rem;color:${warn ? "var(--amber)" : "var(--muted)"};">${estH} / ${maxHBudget} px${warn ? " (auto-scales)" : ""}</span>
          </div>
          <div class="meter"><div class="meter-fill ${warn ? "warn" : ""}" style="width:${pct}%"></div></div>
        `;

        entries.forEach((ent, pos) => {
          const { slot, rawIdx, wid, w, effScheme } = ent;
          const card = document.createElement("div");
          card.className = "lane-card" + (effScheme !== "normal" ? ` slot-${effScheme}` : "");
          const branchCount = getWeaponCounters(w, effScheme).length;
          card.innerHTML = `<img src="${fileUrl(w.sprite)}"><div class="lane-name">${w.name} <span style="color:${branchCount ? "var(--muted)" : "var(--amber)"};font-weight:400;">(${branchCount})</span></div>`;

          const sSel = document.createElement("select");
          sSel.className = "slot-scheme-sel";
          sSel.title = "Scheme for this weapon slot on this page";
          const curOverride = (typeof slot === "object" && slot !== null && slot.scheme) ? slot.scheme : "__default__";
          const defOpt = document.createElement("option");
          defOpt.value = "__default__";
          defOpt.textContent = `Page (${SCHEMES[pageScheme].short})`;
          if (curOverride === "__default__") defOpt.selected = true;
          sSel.appendChild(defOpt);
          for (const sid of SCHEME_ORDER) {
            const opt = document.createElement("option");
            opt.value = sid;
            opt.textContent = SCHEMES[sid].short;
            if (curOverride === sid) opt.selected = true;
            sSel.appendChild(opt);
          }
          sSel.addEventListener("change", () => {
            col[rawIdx] = sSel.value === "__default__" ? wid : makeSlot(wid, sSel.value, page);
            markDirty();
            renderPagesEditor();
          });

          const act = document.createElement("div");
          act.className = "row-actions";

          const bL = document.createElement("button");
          bL.type = "button"; bL.className = "btn btn-sm"; bL.textContent = "←"; bL.disabled = ci === 0;
          bL.addEventListener("click", () => {
            const moved = col.splice(rawIdx, 1)[0];
            page.columns[ci - 1].push(moved);
            markDirty();
            renderPagesEditor();
          });

          const bR = document.createElement("button");
          bR.type = "button"; bR.className = "btn btn-sm"; bR.textContent = "→"; bR.disabled = ci === page.columns.length - 1;
          bR.addEventListener("click", () => {
            const moved = col.splice(rawIdx, 1)[0];
            page.columns[ci + 1].push(moved);
            markDirty();
            renderPagesEditor();
          });

          const bU = document.createElement("button");
          bU.type = "button"; bU.className = "btn btn-sm"; bU.textContent = "↑"; bU.disabled = pos === 0;
          bU.addEventListener("click", () => {
            const prevRaw = entries[pos - 1].rawIdx;
            [col[prevRaw], col[rawIdx]] = [col[rawIdx], col[prevRaw]];
            markDirty();
            renderPagesEditor();
          });

          const bD = document.createElement("button");
          bD.type = "button"; bD.className = "btn btn-sm"; bD.textContent = "↓"; bD.disabled = pos === entries.length - 1;
          bD.addEventListener("click", () => {
            const nextRaw = entries[pos + 1].rawIdx;
            [col[rawIdx], col[nextRaw]] = [col[nextRaw], col[rawIdx]];
            markDirty();
            renderPagesEditor();
          });

          const bX = document.createElement("button");
          bX.type = "button"; bX.className = "btn btn-sm btn-danger"; bX.textContent = "×";
          bX.addEventListener("click", () => {
            col.splice(rawIdx, 1); markDirty(); renderPagesEditor();
          });

          act.append(bL, bU, bD, bR, bX);
          card.append(sSel, act);
          lane.appendChild(card);
        });
        cgrid.appendChild(lane);
      });
      els.pagesEditor.appendChild(cgrid);

      // Weapons not yet placed on this page with the current page scheme
      const onThisPageWithScheme = new Set(
        page.columns.flat().filter((s) => slotScheme(s, page) === pageScheme).map(slotId)
      );
      const onAnyPage = new Set(DATA.pages.flatMap((p) => p.columns.flat()).map(slotId));
      const available = DATA.weapons.filter((w) => !onThisPageWithScheme.has(w.id));

      const pAvail = document.createElement("div");
      pAvail.className = "panel";
      pAvail.style.marginTop = "18px";
      pAvail.innerHTML = `<div class="panel-title"><span>Add Weapons for ${SCHEMES[pageScheme].name} (${available.length})</span></div>`;
      const uwrap = document.createElement("div");
      uwrap.className = "unassigned-wrap";
      if (!available.length) {
        uwrap.innerHTML = `<span style="color:var(--muted);font-size:0.85rem;">All weapons are placed on this page for ${SCHEMES[pageScheme].name}.</span>`;
      } else {
        for (const w of available) {
          const isElsewhere = onAnyPage.has(w.id);
          const scCount = getWeaponCounters(w, pageScheme).length;
          const chip = document.createElement("div");
          chip.className = "unassigned-chip";
          const emptyWarn = scCount === 0 ? ` <em style="color:var(--amber);">(0 ${SCHEMES[pageScheme].short})</em>` : ` <em style="color:var(--muted);">(${scCount})</em>`;
          chip.innerHTML = `<img src="${fileUrl(w.sprite)}"><span>${w.name}${emptyWarn}${isElsewhere ? "" : ' <em style="color:var(--amber);">(unassigned)</em>'}</span>`;
          for (let ci = 0; ci < 3; ci++) {
            const b = document.createElement("button");
            b.type = "button";
            b.className = "btn btn-sm";
            b.textContent = `+C${ci + 1}`;
            b.addEventListener("click", () => {
              page.columns[ci].push(w.id);
              markDirty();
              renderPagesEditor();
            });
            chip.appendChild(b);
          }
          uwrap.appendChild(chip);
        }
      }
      pAvail.appendChild(uwrap);
      els.pagesEditor.appendChild(pAvail);
    }

    /* ---------- COUNTERS CATALOG ---------- */
    function renderCounterList() {
      els.counterList.innerHTML = "";
      for (const [cid, cmeta] of Object.entries(DATA.counters)) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "list-item" + (cid === selectedCounterId ? " active" : "");
        btn.addEventListener("click", () => { selectedCounterId = cid; renderCounterList(); renderCounterEditor(); });
        btn.innerHTML = `
          <div class="list-thumb"><img src="${fileUrl(cmeta.icon)}"></div>
          <div class="list-meta">
            <div class="list-title">${cmeta.name}</div>
            <div class="list-sub">${cid} • ${cmeta.group}</div>
          </div>
        `;
        els.counterList.appendChild(btn);
      }
    }

    function renderCounterEditor() {
      const cmeta = selectedCounterId ? DATA.counters[selectedCounterId] : null;
      if (!cmeta) {
        els.counterEditor.innerHTML = `<div class="panel">Select a counter or click <strong>+ New Counter</strong>.</div>`;
        return;
      }
      const cid = selectedCounterId;
      const usedCount = DATA.weapons.reduce((acc, w) => {
        let n = 0;
        for (const sid of SCHEME_ORDER) n += getWeaponCounters(w, sid).filter((c) => c.id === cid).length;
        return acc + n;
      }, 0);

      els.counterEditor.innerHTML = `
        <div class="panel">
          <div class="panel-title">
            <span>Counter: ${cid} (used ${usedCount}x)</span>
            <button id="cDelete" type="button" class="btn btn-sm btn-danger" ${usedCount > 0 ? "disabled title='Remove from weapons first'" : ""}>Delete Counter</button>
          </div>
          <div class="weapon-hero-row">
            <div class="hero-preview-box">
              <div class="hero-img-wrap"><img src="${fileUrl(cmeta.icon)}"></div>
              <button id="cPickIcon" class="btn btn-sm" type="button" style="width:100%;justify-content:center;">Change Icon / Sprite</button>
            </div>
            <div style="flex:1;min-width:260px;">
              <div class="field-grid">
                <div class="field"><label>Full Name</label><input id="cName" type="text"></div>
                <div class="field"><label>Short Name</label><input id="cShort" type="text"></div>
                <div class="field"><label>Group</label><select id="cGroup">
                  <option value="armor">armor</option>
                  <option value="aa">aa</option>
                  <option value="reflect">reflect</option>
                  <option value="special">special</option>
                </select></div>
                <div class="field"><label>Inline Flowchart Label (optional)</label><input id="cInline" type="text" placeholder="Shown beside icon on PNG"></div>
              </div>
              <div class="field" style="margin-top:10px;"><label>Icon Path</label><input type="text" readonly value="${cmeta.icon}" style="opacity:0.75;"></div>
            </div>
          </div>
        </div>
      `;

      const cName = els.counterEditor.querySelector("#cName");
      const cShort = els.counterEditor.querySelector("#cShort");
      const cGroup = els.counterEditor.querySelector("#cGroup");
      const cInline = els.counterEditor.querySelector("#cInline");

      cName.value = cmeta.name;
      cShort.value = cmeta.short || "";
      cGroup.value = cmeta.group || "special";
      cInline.value = cmeta.inlineLabel || "";

      cName.addEventListener("input", () => { cmeta.name = cName.value; markDirty(); renderCounterList(); });
      cShort.addEventListener("input", () => { cmeta.short = cShort.value; markDirty(); });
      cGroup.addEventListener("change", () => { cmeta.group = cGroup.value; markDirty(); renderCounterList(); });
      cInline.addEventListener("input", () => {
        if (cInline.value.trim()) cmeta.inlineLabel = cInline.value;
        else delete cmeta.inlineLabel;
        markDirty();
      });

      els.counterEditor.querySelector("#cPickIcon").addEventListener("click", () => {
        openSpritePicker((rel) => {
          cmeta.icon = rel;
          markDirty();
          renderCounterList();
          renderCounterEditor();
        });
      });

      els.counterEditor.querySelector("#cDelete").addEventListener("click", () => {
        if (usedCount > 0) return;
        delete DATA.counters[cid];
        selectedCounterId = Object.keys(DATA.counters)[0] || null;
        markDirty();
        renderAll();
      });
    }

    document.getElementById("btnAddCounter").addEventListener("click", () => {
      openSpritePicker((rel, sObj) => {
        const existing = new Set(Object.keys(DATA.counters));
        const id = uniqueId(sObj.name, existing);
        DATA.counters[id] = {
          name: sObj.name,
          short: sObj.name,
          group: rel.includes("Materials-") ? "armor" : "special",
          icon: rel,
        };
        selectedCounterId = id;
        markDirty();
        renderAll();
      });
    });

    /* ---------- LIVE PNG PREVIEW ---------- */
    function renderPreviewPane() {
      els.previewPane.innerHTML = "";
      if (!DATA.pages.length) return;
      if (previewPageIdx >= DATA.pages.length) previewPageIdx = DATA.pages.length - 1;
      const pg = DATA.pages[previewPageIdx];
      const imgUrl = `/files/guides/discord/${encodeURIComponent(pg.filename)}?t=${cacheBust}`;

      const bar = document.createElement("div");
      bar.className = "preview-toolbar";
      const left = document.createElement("div");
      left.style.display = "flex";
      left.style.gap = "8px";
      left.style.flexWrap = "wrap";
      DATA.pages.forEach((p, idx) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn btn-sm" + (idx === previewPageIdx ? " btn-primary" : "");
        b.textContent = p.filename;
        b.addEventListener("click", () => { previewPageIdx = idx; renderPreviewPane(); });
        left.appendChild(b);
      });

      const right = document.createElement("div");
      right.style.display = "flex";
      right.style.gap = "8px";
      const bZoom = document.createElement("button");
      bZoom.type = "button";
      bZoom.className = "btn btn-sm";
      bZoom.textContent = previewZoom === "fit" ? "Zoom: 100% Full-Res" : "Zoom: Fit Width";
      bZoom.addEventListener("click", () => { previewZoom = previewZoom === "fit" ? "full" : "fit"; renderPreviewPane(); });

      const aDl = document.createElement("a");
      aDl.className = "btn btn-sm";
      aDl.href = imgUrl;
      aDl.download = pg.filename;
      aDl.textContent = `Download ${pg.filename}`;

      right.append(bZoom, aDl);
      bar.append(left, right);
      els.previewPane.appendChild(bar);

      const stage = document.createElement("div");
      stage.className = "preview-stage";
      const img = document.createElement("img");
      img.className = previewZoom;
      img.src = imgUrl;
      img.alt = pg.filename;
      stage.appendChild(img);
      els.previewPane.appendChild(stage);
    }

    /* ---------- SPRITE PICKER ---------- */
    function populateSpriteFolders() {
      const folders = Array.from(new Set(SPRITES.map((s) => s.folder))).sort();
      els.spriteFolder.innerHTML = `<option value="all">All Folders (${SPRITES.length})</option>`;
      for (const f of folders) {
        const opt = document.createElement("option");
        opt.value = f;
        opt.textContent = f;
        els.spriteFolder.appendChild(opt);
      }
    }

    function renderSpritePicker() {
      const q = els.spriteSearch.value.trim().toLowerCase();
      const fld = els.spriteFolder.value;
      els.spriteGrid.innerHTML = "";
      const list = SPRITES.filter((s) => (fld === "all" || s.folder === fld) && (!q || s.name.toLowerCase().includes(q) || s.folder.toLowerCase().includes(q)));
      for (const s of list) {
        const card = document.createElement("button");
        card.type = "button";
        card.className = "sp-card";
        card.innerHTML = `<img loading="lazy" src="${s.url}"><span>${s.name}</span>`;
        card.addEventListener("click", () => {
          els.spriteModal.close();
          if (spriteCallback) spriteCallback(s.relPath, s);
        });
        els.spriteGrid.appendChild(card);
      }
    }

    function openSpritePicker(cb) {
      spriteCallback = cb;
      renderSpritePicker();
      els.spriteModal.showModal();
      els.spriteSearch.focus();
    }

    els.spriteSearch.addEventListener("input", renderSpritePicker);
    els.spriteFolder.addEventListener("change", renderSpritePicker);

    /* ---------- SAVE & REBUILD ---------- */
    function buildCleanPayload() {
      const clean = JSON.parse(JSON.stringify(DATA));
      for (const w of clean.weapons) {
        if (w.schemes && typeof w.schemes === "object") {
          for (const k of Object.keys(w.schemes)) {
            if (!Array.isArray(w.schemes[k]) || w.schemes[k].length === 0) delete w.schemes[k];
          }
          if (Object.keys(w.schemes).length === 0) delete w.schemes;
        }
      }
      return clean;
    }

    async function saveData(rebuild) {
      els.btnSaveOnly.disabled = true;
      els.btnSaveRebuild.disabled = true;
      try {
        const res = await fetch(`/api/save?rebuild=${rebuild ? 1 : 0}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(buildCleanPayload()),
        });
        const body = await res.json();
        if (!res.ok || !body.ok) {
          showBanner("err", body.error || "Save failed.");
          return;
        }
        markDirty(false);
        cacheBust = Date.now();
        if (rebuild) {
          const warnTxt = body.warnings && body.warnings.length ? ` | Warnings: ${body.warnings.join(" ; ")}` : "";
          showBanner(body.warnings?.length ? "warn" : "ok", `Saved counterplay.json & rebuilt ${body.outputs.length} PNGs + web guide${warnTxt}`);
          if (activeTab === "preview") renderPreviewPane();
        } else {
          showBanner("ok", "Saved guides/counterplay.json (PNGs not rebuilt yet).");
        }
      } catch (err) {
        showBanner("err", `Request failed: ${err}`);
      } finally {
        els.btnSaveOnly.disabled = false;
        els.btnSaveRebuild.disabled = false;
      }
    }

    els.btnSaveOnly.addEventListener("click", () => saveData(false));
    els.btnSaveRebuild.addEventListener("click", () => saveData(true));
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        saveData(true);
      }
    });
    window.addEventListener("beforeunload", (e) => {
      if (isDirty) { e.preventDefault(); e.returnValue = ""; }
    });

    init();
  </script>
</body>
</html>
"""


class EditorHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_bytes(self, status: int, content_type: str, data: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, payload: Any) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", EDITOR_HTML.encode("utf-8"))
            return
        if path == "/api/data":
            self._send_bytes(HTTPStatus.OK, "application/json; charset=utf-8", DATA_PATH.read_bytes())
            return
        if path == "/api/sprites":
            self._send_json(HTTPStatus.OK, scan_repo_sprites())
            return
        if path.startswith("/files/"):
            rel_raw = urllib.parse.unquote(path[len("/files/"):])
            if not rel_raw or "\x00" in rel_raw:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return
            target = (ROOT_DIR / rel_raw).resolve()
            if not target.is_relative_to(ROOT_DIR) or not target.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "File not found"})
                return
            ctype, _ = mimetypes.guess_type(str(target))
            self._send_bytes(HTTPStatus.OK, ctype or "application/octet-stream", target.read_bytes())
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown route"})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/save":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                payload = json.loads(raw.decode("utf-8"))
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"Invalid JSON: {exc}"})
                return

            err = validate_counterplay_payload(payload)
            if err:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": err})
                return

            with BUILD_LOCK:
                DATA_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                if qs.get("rebuild", ["0"])[0] == "1":
                    res = build_guides.build_all(DATA_PATH)
                    self._send_json(HTTPStatus.OK, {"ok": True, **res})
                else:
                    self._send_json(HTTPStatus.OK, {"ok": True, "outputs": [], "warnings": []})
            return

        if path == "/api/rebuild":
            with BUILD_LOCK:
                res = build_guides.build_all(DATA_PATH)
                self._send_json(HTTPStatus.OK, {"ok": True, **res})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown route"})


def pick_free_port(start_port: int) -> int:
    for port in range(start_port, start_port + 25):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start_port


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch the local visual AEU Counterplay Strategy Editor.")
    parser.add_argument("--port", type=int, default=8765, help="Starting localhost port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the web browser automatically")
    args = parser.parse_args()

    port = pick_free_port(args.port)
    server = ThreadingHTTPServer(("127.0.0.1", port), EditorHandler)
    url = f"http://127.0.0.1:{port}/"
    print(f"AEU Counterplay Editor running at {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down editor.")
        server.server_close()


if __name__ == "__main__":
    main()
