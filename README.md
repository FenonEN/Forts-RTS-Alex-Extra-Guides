# Forts — Alex Extra Upgrades Transparent Sprite Pack

Clean, full-resolution transparent PNG sprites for **Forts** mods (**Alex Extra Upgrades**, **Dev Patch 120**, **AEU: Super Weapons**, **AEU: Extra Blackfirebeam**, plus DLC-derived extractions) — constructed directly from Forts' Lua `Sprites` / `Root` scene graphs or extracted losslessly via two-background Black/White difference matting.

> **Interactive Visual Gallery (GitHub Pages):** **[Browse & Download Sprites](https://fenonen.github.io/Forts-RTS-Alex-Extra-Guides/)** • **[AEU Counterplay Guide (Part 1)](https://fenonen.github.io/Forts-RTS-Alex-Extra-Guides/guides/counterplay.html)** (or open [`index.html`](index.html) / [`guides/counterplay.html`](guides/counterplay.html) locally via a quick HTTP server) to search, preview against checkerboard/dark/light backgrounds, and download individual PNGs.

## Guides

### [A Lesson on AEU Counterplay — Part 1](https://fenonen.github.io/Forts-RTS-Alex-Extra-Guides/guides/counterplay.html)
- **Interactive Web Guide:** [`guides/counterplay.html`](guides/counterplay.html) — switch between **Card View** and **Matrix View**, toggle all **4 projectile enhancement schemes** (**Normal**, **Splash Beamed**, **Splash + Nuclear**, **Three Fires** with layered auras), search by threat/caveat, and reverse-filter by any counter (*e.g. "What does Energy Absorber stop?"*).
- **Discord Flowchart PNGs** ([`guides/discord/`](guides/discord), 10 pages, `2560x1440` boxless dense layout):
  - **Normal** (`31` weapons): [`Normal1.png`](guides/discord/Normal1.png) • [`Normal2.png`](guides/discord/Normal2.png) • [`Normal3.png`](guides/discord/Normal3.png) • [`Normal4.png`](guides/discord/Normal4.png)
  - **Splash Beamed** (white aura): [`Splash1.png`](guides/discord/Splash1.png) • [`Splash2.png`](guides/discord/Splash2.png) • [`Splash3.png`](guides/discord/Splash3.png)
  - **Splash + Nuclear** (white + nuclear green aura): [`Nuclear1.png`](guides/discord/Nuclear1.png) • [`Nuclear2.png`](guides/discord/Nuclear2.png)
  - **Three Fires** (white + nuclear green + Zoltraak aura): [`Three Fires1.png`](guides/discord/Three%20Fires1.png) *(layout template — counter branches pending)*
- **Data-Driven Authoring & Visual Editor:**
  - **Visual Editor (Recommended):** Double-click [`launch_editor.bat`](launch_editor.bat) (or run `python edit_guides.py`) to add/reorder weapons, pick sprites from the repo gallery, edit all 4 enhancement schemes per weapon, drag-and-drop or arrow-reorder flowchart pages, set per-page/per-slot scheme overrides, and rebuild PNGs + HTML + the data-check report in one click.
  - **CLI Rebuild:** Edit [`guides/counterplay.json`](guides/counterplay.json) directly and run `python build_guides.py`.
- **Dynamic Data Check:** [`guides/counterplay_data_check.md`](guides/counterplay_data_check.md) — cross-checks every testable chart entry across all active schemes against the mods' Lua stats (cached in [`guides/mod_data_snapshot.json`](guides/mod_data_snapshot.json)), preserves IAmDestructoman's sandbox test notes, includes the corrected **Three Fires** (`Blacknuclearsplash*`) and **Nuclear Howitzer** (`Blacknuclearsplashschowiz` + AA-upgrade stages) reference, and rebuilds automatically whenever `build_guides.py` (or `build_data_check.py`) runs.

## Included Sprites (**161 PNGs**)

| Folder | Contents | Count |
|---|---|---:|
| [`Weapon Sprites/Alex Extra Upgrades/`](Weapon%20Sprites/Alex%20Extra%20Upgrades) | Unencrypted AEU weapons + `Inverted/` warheads | 60 |
| [`Weapon Sprites/Alex Extra Upgrades/Ammunition/`](Weapon%20Sprites/Alex%20Extra%20Upgrades/Ammunition) | Self-contained AEU ammunition crates (`Orbital Tractor`, `Orbital Firebeam`, Harpoon toys) | 6 |
| [`Weapon Sprites/Alex Extra Upgrades/Help Screens/`](Weapon%20Sprites/Alex%20Extra%20Upgrades/Help%20Screens) | All 5 Help Screen tiers (`Help_Tech`), `Blank Screen/` variants, and all 6 `Screen Slides/` | 16 |
| [`Weapon Sprites/Alex Extra Upgrades (Dev Patch 120 - Changed & New)/`](Weapon%20Sprites/Alex%20Extra%20Upgrades%20(Dev%20Patch%20120%20-%20Changed%20%26%20New)) | Dev Patch 120 changed/new weapons (`Firework Warhead`, updated barrels, `Toothpaste Paint Board`) | 34 |
| [`Weapon Sprites/AEU Super Weapons/`](Weapon%20Sprites/AEU%20Super%20Weapons) | Unencrypted Super Weapons + `Ammunition/Orbital BFG9000 Ammunition.png` | 6 |
| [`Weapon Sprites/AEU Extra Blackfirebeam/`](Weapon%20Sprites/AEU%20Extra%20Blackfirebeam) | Standalone Extra Blackfirebeam weapons (`Black Weapon Beam`, `Energy Gathering Impact`, `Test Weapon`) | 3 |
| [`Weapon Sprites/Extracted From Ingame/`](Weapon%20Sprites/Extracted%20From%20Ingame) | DLC-derived weapons & beams extracted cleanly via Black/White studio screenshots | 17 |
| [`Weapon Sprites/Forts Base/Devices/`](Weapon%20Sprites/Forts%20Base/Devices) | Base Forts + `repair_station` + Overclocker `battery2` device sprites (`Reactor`, `Mine`, `Upgraded Mine`, `Derrick`, `Wind Turbine`, etc.) | 14 |
| [`Weapon Sprites/Forts Base/Technology/`](Weapon%20Sprites/Forts%20Base/Technology) | Base Forts + `weapon_pack` technology building sprites (`Workshop`, `Armoury`, `Upgrade Centre`, `Munitions Plant`, `Factory`) | 5 |

---

## Tools Included

### 1. Lua Sprite Constructor (`build_weapon_sprites.py`)
Parses Forts `Sprites` + `Root` scene graphs (`Pivot`, `PivotOffset`, `Scale`, `Angle`, `colour`, `ChildrenBehind`, `ChildrenInFront`), decodes `.tga`, `.png`, and `.dds` (including BC7) via Forts' 64-bit `DevIL.dll`, and composites premultiplied bicubic PNGs.

Requires Python 3.10+, [Pillow](https://pypi.org/project/pillow/), and a local Forts + Workshop install:

```powershell
# Export Alex Extra Upgrades + AEU: Super Weapons
python build_weapon_sprites.py

# Export only new or visually changed Dev Patch 120 weapons
python build_weapon_sprites.py --dev-diff "C:\Program Files (x86)\Steam\steamapps\workshop\content\410900\3740891685"

# Export an addon mod (e.g. AEU: Extra Blackfirebeam)
python build_weapon_sprites.py --extra-mod "C:\Program Files (x86)\Steam\steamapps\workshop\content\410900\3607511060"

# Export unencrypted Ammunition devices, Help Screens, and base Forts Devices/Tech
python build_weapon_sprites.py --ammo
python build_weapon_sprites.py --help-screens
python build_weapon_sprites.py --forts-devices
```

### 2. Black/White Studio Map & Difference-Matting Extractor (`Forts Sprite Studio BW/` + `extract_bw_sprites.py`)
Weapons built on Forts' encrypted DLC packs (High Seas, Moonshot, Weapon Pack extensions) cannot be constructed offline because base textures stay inside Forts' `.pack` archives.

To capture those cleanly without green-screen halos:
1. Copy `Forts Sprite Studio BW/maps/*` and `Forts Sprite Studio BW/mods/*` into your Forts `data/` directory and load **Sprite Studio BW** (or **Sprite Studio BW (Water)**) in Sandbox with the `Sprite Studio BW` mod enabled.
2. Hide UI (`Shift+Alt+H`) and toggle pure Black / pure White backdrop (`J`, which also hides strut nodes while active).
3. Save pairs as `Ingame Screenshots/<Name> Black.png` and `Ingame Screenshots/<Name> White.png`, then run:

```powershell
python extract_bw_sprites.py
```

### 3. Static Gallery Generator (`generate_gallery.py`)
Regenerates [`index.html`](index.html) directly from `Weapon Sprites/` (ignoring `Partial (Missing Encrypted DLC Base)/`):

```powershell
python generate_gallery.py
```

---

## Credits & Notes
- **Forts** by **EarthWork Games**
- **Alex Extra Upgrades** & **AEU: Super Weapons** by **Alex**
- **Help Screen** upgrades & artwork by **Plumekiki**
- **AEU: Extra Blackfirebeam** by its Workshop author
- No encrypted Forts `.pack` archives are unpacked or modified; all DLC-derived sprites were captured cleanly in-game via Black/White difference matting.
