"""Generate a static GitHub Pages gallery (`index.html`) for Weapon Sprites."""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path

from PIL import Image


ROOT_DIR = Path(__file__).resolve().parent
SPRITES_DIR = ROOT_DIR / "Weapon Sprites"
OUT_HTML = ROOT_DIR / "index.html"
EXCLUDED_DIRS = {"Partial (Missing Encrypted DLC Base)"}

CATEGORY_ORDER = [
    "Alex Extra Upgrades",
    "Dev Patch 120",
    "AEU Super Weapons",
    "AEU Extra Blackfirebeam",
    "Ammunition",
    "Help Screens",
    "Extracted From Ingame",
    "Forts Devices",
    "Forts Technology",
]


def classify_sprite(rel_parts: tuple[str, ...]) -> tuple[str, str, bool]:
    """Return (category, badge, is_variant) for a path relative to Weapon Sprites/."""
    top = rel_parts[0]
    sub = rel_parts[1:-1]

    if top == "Forts Base":
        if "Technology" in sub:
            return "Forts Technology", "", False
        return "Forts Devices", "", False
    if top == "Extracted From Ingame":
        return "Extracted From Ingame", "", False
    if top == "AEU Extra Blackfirebeam":
        return "AEU Extra Blackfirebeam", "", False
    if top == "AEU Super Weapons":
        if "Ammunition" in sub:
            return "Ammunition", "Super Weapons", False
        return "AEU Super Weapons", "", False
    if top == "Alex Extra Upgrades (Dev Patch 120 - Changed & New)":
        if "Help Screens" in sub:
            return "Help Screens", "Dev Patch 120", False
        if "Inverted" in sub:
            return "Dev Patch 120", "Inverted", True
        return "Dev Patch 120", "", False
    if top == "Alex Extra Upgrades":
        if "Ammunition" in sub:
            return "Ammunition", "Alex Extra Upgrades", False
        if "Blank Screen" in sub:
            return "Help Screens", "Blank Screen", True
        if "Screen Slides" in sub:
            return "Help Screens", "Screen Slide", True
        if "Help Screens" in sub:
            return "Help Screens", "", False
        if "Inverted" in sub:
            return "Alex Extra Upgrades", "Inverted", True
        return "Alex Extra Upgrades", "", False
    return top, "", False


def collect_sprites() -> list[dict[str, object]]:
    """Scan Weapon Sprites/ (excluding partial DLC renders) and collect metadata."""
    items: list[dict[str, object]] = []
    for p in sorted(SPRITES_DIR.rglob("*.png")):
        rel_ws = p.relative_to(SPRITES_DIR)
        if any(part in EXCLUDED_DIRS for part in rel_ws.parts):
            continue
        rel_repo = p.relative_to(ROOT_DIR)
        url = "/".join(urllib.parse.quote(seg, safe="") for seg in rel_repo.parts)
        with Image.open(p) as im:
            w, h = im.size
        size_kb = round(p.stat().st_size / 1024.0, 1)
        cat, badge, is_variant = classify_sprite(rel_ws.parts)
        items.append({
            "name": p.stem,
            "filename": p.name,
            "category": cat,
            "badge": badge,
            "variant": is_variant,
            "url": url,
            "relPath": rel_repo.as_posix(),
            "width": w,
            "height": h,
            "sizeKb": size_kb,
        })

    order_map = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    items.sort(key=lambda x: (order_map.get(str(x["category"]), 999), str(x["badge"]), str(x["name"]).lower()))
    return items


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Forts — Alex Extra Upgrades Transparent Sprite Gallery</title>
  <style>
    :root {
      --bg: #0e1116;
      --surface: #161b22;
      --surface-2: #1f2630;
      --border: #2b3442;
      --text: #e6edf3;
      --muted: #8b949e;
      --accent: #f0883e;
      --accent-soft: rgba(240, 136, 62, 0.16);
      --radius: 10px;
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
    header {
      border-bottom: 1px solid var(--border);
      background: linear-gradient(180deg, #171d26 0%, #0e1116 100%);
      padding: 20px 24px 16px;
    }
    .container { max-width: 1400px; margin: 0 auto; }
    .header-top {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    h1 {
      margin: 0;
      font-size: 1.45rem;
      letter-spacing: -0.01em;
    }
    .subtitle {
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 0.92rem;
    }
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
    .search-wrap {
      flex: 1 1 260px;
      max-width: 420px;
      position: relative;
    }
    .search-wrap input {
      width: 100%;
      padding: 9px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.95rem;
      outline: none;
    }
    .search-wrap input:focus { border-color: var(--accent); }
    .right-tools {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .toggle-btn-group {
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      background: var(--surface);
    }
    .toggle-btn-group button {
      border: 0;
      background: transparent;
      color: var(--muted);
      padding: 7px 11px;
      font-size: 0.84rem;
      cursor: pointer;
    }
    .toggle-btn-group button.active {
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }
    .checkbox-label {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 0.86rem;
      color: var(--muted);
      cursor: pointer;
      user-select: none;
      padding: 6px 10px;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--surface);
    }
    .pills {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
    }
    .pill {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 0.84rem;
      cursor: pointer;
      transition: border-color 0.15s, color 0.15s, background 0.15s;
    }
    .pill:hover { border-color: #4b576b; color: var(--text); }
    .pill.active {
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }
    .status-bar {
      padding: 12px 24px 0;
      color: var(--muted);
      font-size: 0.88rem;
    }
    .grid {
      padding: 16px 24px 48px;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
      gap: 14px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      transition: transform 0.14s ease, border-color 0.14s ease;
    }
    .card:hover {
      transform: translateY(-2px);
      border-color: var(--accent);
    }
    .thumb-box {
      height: 165px;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 12px;
      border-bottom: 1px solid var(--border);
    }
    .bg-checker {
      background-color: #1c2128;
      background-image:
        linear-gradient(45deg, #252b34 25%, transparent 25%),
        linear-gradient(-45deg, #252b34 25%, transparent 25%),
        linear-gradient(45deg, transparent 75%, #252b34 75%),
        linear-gradient(-45deg, transparent 75%, #252b34 75%);
      background-size: 16px 16px;
      background-position: 0 0, 0 8px, 8px -8px, -8px 0;
    }
    .bg-dark { background: #090b0e; }
    .bg-light { background: #f2f4f7; }
    .thumb-box img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      display: block;
    }
    .card-body {
      padding: 10px 12px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      flex: 1;
      justify-content: space-between;
    }
    .card-title {
      font-size: 0.9rem;
      font-weight: 600;
      word-break: break-word;
    }
    .card-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      font-size: 0.77rem;
      color: var(--muted);
    }
    .badge {
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: #c9d1d9;
      padding: 1px 6px;
      border-radius: 5px;
      font-size: 0.72rem;
      white-space: nowrap;
    }
    .empty-state {
      grid-column: 1 / -1;
      text-align: center;
      padding: 48px 16px;
      color: var(--muted);
    }
    dialog {
      max-width: min(960px, 94vw);
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface);
      color: var(--text);
      padding: 0;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.7);
    }
    dialog::backdrop { background: rgba(0, 0, 0, 0.75); }
    .modal-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
    }
    .modal-title { font-size: 1.05rem; font-weight: 600; margin: 0; }
    .modal-close {
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 7px;
      padding: 5px 10px;
      cursor: pointer;
    }
    .modal-preview {
      min-height: 280px;
      max-height: 62vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
      overflow: auto;
    }
    .modal-preview img {
      max-width: 100%;
      max-height: 56vh;
      object-fit: contain;
    }
    .modal-foot {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 14px 18px;
      border-top: 1px solid var(--border);
      font-size: 0.86rem;
      color: var(--muted);
    }
    .modal-actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .btn {
      display: inline-block;
      padding: 7px 12px;
      border-radius: 7px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 0.86rem;
      cursor: pointer;
      text-decoration: none;
    }
    .btn:hover { border-color: var(--accent); text-decoration: none; }
    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #0e1116;
      font-weight: 600;
    }
  </style>
</head>
<body>
  <header>
    <div class="container header-top">
      <div>
        <h1>Forts — Alex Extra Upgrades Sprite Gallery</h1>
        <p class="subtitle">
          Transparent PNG sprites from <strong>Alex Extra Upgrades</strong>, <strong>Dev Patch 120</strong>,
          <strong>AEU: Super Weapons</strong>, <strong>AEU: Extra Blackfirebeam</strong>, and DLC in-game extractions.
        </p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="btn btn-primary" href="guides/counterplay.html">Counterplay Guide</a>
        <a class="btn" href="https://github.com/FenonEN/Forts-RTS-Alex-Extra-Guides" target="_blank" rel="noopener">GitHub Repo</a>
      </div>
    </div>
  </header>

  <section class="controls">
    <div class="container">
      <div class="controls-row">
        <div class="search-wrap">
          <input id="search" type="search" placeholder="Search sprite, category, or mod (press / to focus)..." autocomplete="off">
        </div>
        <div class="right-tools">
          <label class="checkbox-label">
            <input id="showVariants" type="checkbox" checked>
            Show Inverted / Blank / Slides
          </label>
          <div class="toggle-btn-group" aria-label="Background preview">
            <button type="button" class="active" data-bg="bg-checker">Checker</button>
            <button type="button" data-bg="bg-dark">Dark</button>
            <button type="button" data-bg="bg-light">Light</button>
          </div>
        </div>
      </div>
      <div id="pills" class="pills"></div>
    </div>
  </section>

  <div class="container">
    <div id="status" class="status-bar"></div>
    <main id="grid" class="grid"></main>
  </div>

  <dialog id="modal">
    <div class="modal-head">
      <h2 id="modalTitle" class="modal-title"></h2>
      <button id="modalClose" class="modal-close" type="button">Esc</button>
    </div>
    <div id="modalPreview" class="modal-preview bg-checker">
      <img id="modalImg" alt="">
    </div>
    <div class="modal-foot">
      <div id="modalMeta"></div>
      <div class="modal-actions">
        <button id="modalPrev" class="btn" type="button">&larr; Prev</button>
        <button id="modalNext" class="btn" type="button">Next &rarr;</button>
        <a id="modalRaw" class="btn" target="_blank" rel="noopener">Open Raw</a>
        <a id="modalDownload" class="btn btn-primary" download>Download PNG</a>
      </div>
    </div>
  </dialog>

  <script>
    const SPRITES = __SPRITES_JSON__;
    const CATEGORIES = __CATEGORIES_JSON__;

    const state = {
      category: "All",
      query: "",
      bg: "bg-checker",
      showVariants: true,
      filtered: [],
      activeIndex: -1,
    };

    const els = {
      search: document.getElementById("search"),
      pills: document.getElementById("pills"),
      status: document.getElementById("status"),
      grid: document.getElementById("grid"),
      showVariants: document.getElementById("showVariants"),
      bgButtons: Array.from(document.querySelectorAll("[data-bg]")),
      modal: document.getElementById("modal"),
      modalTitle: document.getElementById("modalTitle"),
      modalPreview: document.getElementById("modalPreview"),
      modalImg: document.getElementById("modalImg"),
      modalMeta: document.getElementById("modalMeta"),
      modalRaw: document.getElementById("modalRaw"),
      modalDownload: document.getElementById("modalDownload"),
      modalClose: document.getElementById("modalClose"),
      modalPrev: document.getElementById("modalPrev"),
      modalNext: document.getElementById("modalNext"),
    };

    function renderPills() {
      const counts = { All: SPRITES.length };
      for (const s of SPRITES) {
        counts[s.category] = (counts[s.category] || 0) + 1;
      }
      const list = ["All", ...CATEGORIES.filter((c) => counts[c])];
      els.pills.innerHTML = "";
      for (const cat of list) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pill" + (state.category === cat ? " active" : "");
        btn.textContent = `${cat} (${counts[cat] || 0})`;
        btn.addEventListener("click", () => {
          state.category = cat;
          renderPills();
          renderGrid();
        });
        els.pills.appendChild(btn);
      }
    }

    function applyFilters() {
      const q = state.query.trim().toLowerCase();
      state.filtered = SPRITES.filter((s) => {
        if (!state.showVariants && s.variant) return false;
        if (state.category !== "All" && s.category !== state.category) return false;
        if (!q) return true;
        return (
          s.name.toLowerCase().includes(q) ||
          s.category.toLowerCase().includes(q) ||
          (s.badge && s.badge.toLowerCase().includes(q)) ||
          s.relPath.toLowerCase().includes(q)
        );
      });
    }

    function renderGrid() {
      applyFilters();
      els.status.textContent = `Showing ${state.filtered.length} of ${SPRITES.length} transparent PNG sprites`;
      els.grid.innerHTML = "";
      if (!state.filtered.length) {
        const empty = document.createElement("div");
        empty.className = "empty-state";
        empty.textContent = "No matching sprites found.";
        els.grid.appendChild(empty);
        return;
      }
      const frag = document.createDocumentFragment();
      state.filtered.forEach((s, idx) => {
        const card = document.createElement("article");
        card.className = "card";
        card.tabIndex = 0;

        const thumb = document.createElement("div");
        thumb.className = `thumb-box ${state.bg}`;
        const img = document.createElement("img");
        img.src = s.url;
        img.alt = s.name;
        img.loading = "lazy";
        thumb.appendChild(img);

        const body = document.createElement("div");
        body.className = "card-body";
        const title = document.createElement("div");
        title.className = "card-title";
        title.textContent = s.name;

        const meta = document.createElement("div");
        meta.className = "card-meta";
        const dims = document.createElement("span");
        dims.textContent = `${s.width}x${s.height} \u2022 ${s.sizeKb} KB`;
        meta.appendChild(dims);

        const tagText = s.badge || s.category;
        const badge = document.createElement("span");
        badge.className = "badge";
        badge.textContent = tagText;
        meta.appendChild(badge);

        body.appendChild(title);
        body.appendChild(meta);
        card.appendChild(thumb);
        card.appendChild(body);

        const open = () => openModal(idx);
        card.addEventListener("click", open);
        card.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            open();
          }
        });
        frag.appendChild(card);
      });
      els.grid.appendChild(frag);
    }

    function openModal(idx) {
      if (idx < 0 || idx >= state.filtered.length) return;
      state.activeIndex = idx;
      const s = state.filtered[idx];
      els.modalTitle.textContent = s.name + (s.badge ? ` (${s.badge})` : "");
      els.modalPreview.className = `modal-preview ${state.bg}`;
      els.modalImg.src = s.url;
      els.modalImg.alt = s.name;
      els.modalMeta.textContent = `${s.category} \u2022 ${s.width}x${s.height} px \u2022 ${s.sizeKb} KB \u2022 ${s.relPath}`;
      els.modalRaw.href = s.url;
      els.modalDownload.href = s.url;
      els.modalDownload.download = s.filename;
      if (!els.modal.open) els.modal.showModal();
    }

    function stepModal(delta) {
      if (!els.modal.open || !state.filtered.length) return;
      const next = (state.activeIndex + delta + state.filtered.length) % state.filtered.length;
      openModal(next);
    }

    els.search.addEventListener("input", (e) => {
      state.query = e.target.value;
      renderGrid();
    });

    els.showVariants.addEventListener("change", (e) => {
      state.showVariants = e.target.checked;
      renderGrid();
    });

    els.bgButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.bg = btn.dataset.bg;
        els.bgButtons.forEach((b) => b.classList.toggle("active", b === btn));
        document.querySelectorAll(".thumb-box").forEach((el) => {
          el.className = `thumb-box ${state.bg}`;
        });
        if (els.modal.open) {
          els.modalPreview.className = `modal-preview ${state.bg}`;
        }
      });
    });

    els.modalClose.addEventListener("click", () => els.modal.close());
    els.modalPrev.addEventListener("click", () => stepModal(-1));
    els.modalNext.addEventListener("click", () => stepModal(1));
    els.modal.addEventListener("click", (e) => {
      if (e.target === els.modal) els.modal.close();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== els.search && !els.modal.open) {
        e.preventDefault();
        els.search.focus();
      } else if (els.modal.open) {
        if (e.key === "ArrowLeft") stepModal(-1);
        else if (e.key === "ArrowRight") stepModal(1);
      }
    });

    renderPills();
    renderGrid();
  </script>
</body>
</html>
"""


def main() -> None:
    items = collect_sprites()
    sprites_json = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    categories_json = json.dumps(CATEGORY_ORDER, ensure_ascii=False)
    html = (
        HTML_TEMPLATE
        .replace("__SPRITES_JSON__", sprites_json)
        .replace("__CATEGORIES_JSON__", categories_json)
    )
    OUT_HTML.write_text(html, encoding="utf-8")

    by_cat: dict[str, int] = {}
    for item in items:
        cat = str(item["category"])
        by_cat[cat] = by_cat.get(cat, 0) + 1
    print(f"Generated {OUT_HTML} with {len(items)} sprites:")
    for cat in CATEGORY_ORDER:
        if cat in by_cat:
            print(f"  {cat}: {by_cat[cat]}")


if __name__ == "__main__":
    main()
