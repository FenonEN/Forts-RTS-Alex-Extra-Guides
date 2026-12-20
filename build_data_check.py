"""Dynamically generate guides/counterplay_data_check.md from guides/counterplay.json and guides/mod_data_snapshot.json."""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent
GUIDES_DIR = ROOT_DIR / "guides"
DATA_PATH = GUIDES_DIR / "counterplay.json"
SNAPSHOT_PATH = GUIDES_DIR / "mod_data_snapshot.json"
OUT_PATH = GUIDES_DIR / "counterplay_data_check.md"

SCHEME_ORDER = ["normal", "splash", "splash_nuclear", "three_fires"]
SCHEME_LABELS = {
    "normal": "Normal",
    "splash": "Splash Beamed",
    "splash_nuclear": "Splash + Nuclear",
    "three_fires": "Three Fires",
}

MATERIAL_IDS = [
    "heavy_armor",
    "composite_armor",
    "instant_shield",
    "heavy_shield",
    "instant_bracing",
    "materials_instant_armour",
    "pillar",
]
PLAY_ONLY_IDS = {
    "energy_absorber",
    "decoy_ammo",
    "smoke_return",
    "magna_drop",
    "magnet_launcher",
}
VERDICT_ORDER = [
    ("Agrees", "Agrees"),
    ("Agrees, inside bounds", "Agrees, inside the bounds the data allows"),
    ("Consistent", "Consistent (the data gives no number to compare)"),
    ("Differs", "Differs (a limit of this check, see below)"),
    ("Not comparable", "Not comparable (depends on the whole fort, on rounds fired, or on play)"),
]


def fmt_num(val: float | int | None) -> str:
    if val is None:
        return "None"
    if isinstance(val, int):
        return str(val)
    if abs(val) >= 1_000_000:
        return f"{val:.1e}".replace(".0e", "e")
    if float(val).is_integer():
        return str(int(val))
    s = f"{val:.5f}".rstrip("0").rstrip(".")
    return s


def fmt_bool(val: bool | None) -> str:
    if val is True:
        return "true"
    if val is False:
        return "false"
    return "not set"


def clean_md(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def effective_note(entry: dict[str, Any]) -> str:
    note = (entry.get("note") or "").strip()
    layers = (entry.get("layers") or "").strip()
    if note:
        if layers and layers.lower() not in note.lower():
            return f"{layers} — {note}"
        return note
    if entry.get("tier") == "hard":
        return "Hard counter"
    if layers:
        return layers
    return entry.get("tier", "—").capitalize()


def is_play_only(counter_id: str, note: str) -> bool:
    if counter_id in PLAY_ONLY_IDS:
        return True
    if counter_id == "return_to_sender" and "portal" not in note.lower():
        return True
    return False


def get_mult(mults: dict[str, Any], mat_id: str, field: str) -> float:
    return float(mults.get(mat_id, {}).get(field, 1.0))


def evaluate_row(
    weapon: dict[str, Any],
    w_snap: dict[str, Any] | None,
    counter_id: str,
    counter_meta: dict[str, Any],
    entry: dict[str, Any],
    scheme: str,
    materials: dict[str, Any],
    meta_snap: dict[str, Any],
    *,
    use_p119: bool = False,
) -> tuple[str, str]:
    """Return (data_summary, verdict) for a single checkable row."""
    note = effective_note(entry)
    note_l = note.lower()
    tier = entry.get("tier", "hard")

    if w_snap is None:
        return (
            "no mod data mapping in `mod_data_snapshot.json` yet (newly added weapon or custom entry)",
            "Not comparable",
        )

    if use_p119 and not w_snap.get("p119_comparable", True):
        return ("Patch 119 names this item differently or does not have it", "Not comparable")

    variant = w_snap.get("variants", {}).get(scheme)
    if not variant or not variant.get("available", False):
        missing_name = variant.get("projectile", f"{scheme}_{w_snap['save_name']}") if variant else f"{scheme}_{w_snap['save_name']}"
        return (f"the data has no projectile for this scheme (no projectile {missing_name})", "Not comparable")

    proj_name = variant["projectile"]
    mults = w_snap["p119_multipliers"] if (use_p119 and w_snap.get("p119_multipliers") is not None) else variant.get("multipliers", {})
    direct_base = float(variant.get("direct", 0))
    pen_base = float(variant.get("penetration", 0))
    splash_base = float(variant.get("splash", 0))
    struct_splash_base = float(variant.get("structure_splash", 0))
    radius = float(variant.get("radius", 0))
    force = float(variant.get("force", 0))
    impact = float(variant.get("impact", 0))
    destroy_shields = bool(variant.get("destroy_shields", False))
    deflected_by_shields = bool(variant.get("deflected_by_shields", False))
    is_beam = bool(variant.get("is_beam", False))
    burst = int(variant.get("rounds_per_burst", 1))
    reload_bank = int(variant.get("reload_bank", 1))
    wdb = variant.get("weapon_damage_bonus")

    # 1. Anti-air rows
    if counter_id in ("manual_aa", "auto_aa"):
        aa_hp = variant.get("aa_hp")
        can_sd = variant.get("can_be_shot_down")
        aa_marker = variant.get("aa_marker")
        aa_note = variant.get("aa_proj_note")
        if variant.get("aa_upgrade_stages"):
            return (
                f"`{proj_name}` has `AntiAirHitpoints` {fmt_num(aa_hp)}, but shooting it with AA **upgrades** it "
                f"through 3 `superhowiz` stages (up to 5760 AA HP, bullet-immune at stage 2) instead of destroying it; "
                f"whether AA is viable is play, not data",
                "Not comparable",
            )
        target_name = aa_marker if aa_marker else proj_name
        extra = f"; {aa_note}" if aa_note else ""
        return (
            f"{target_name} `AntiAirHitpoints` {fmt_num(aa_hp)}, `CanBeShotDown` {fmt_bool(can_sd)}{extra} "
            "(the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data)",
            "Not comparable",
        )

    # 2. Return to Sender (active portals)
    if counter_id == "return_to_sender":
        portal_hp = float(meta_snap.get("portal_hp", 60))
        if direct_base >= portal_hp:
            return (f"`ProjectileDamage` {fmt_num(direct_base)} against the portal's `HitPoints` {fmt_num(portal_hp)}", "Agrees")
        return (f"`ProjectileDamage` {fmt_num(direct_base)} against the portal's `HitPoints` {fmt_num(portal_hp)}: predicts survives", "Differs")

    # 3. Wind Turbine
    if counter_id == "wind_turbine":
        wt_hps = meta_snap.get("wind_turbine_hps", [125, 150, 200])
        lo_hp, hi_hp = min(wt_hps), max(wt_hps)
        hp_list = ", ".join(str(x) for x in wt_hps)
        wdb_str = fmt_num(wdb) if wdb is not None else "None"
        base_info = (
            f"`ProjectileSplashDamage` {fmt_num(splash_base)} (radius {fmt_num(radius)}), "
            f"`ProjectileDamage` {fmt_num(direct_base)}, `WeaponDamageBonus` {wdb_str}; "
            f"the mods' own wind turbines have `HitPoints` {hp_list}"
        )
        if "little damage" in note_l:
            if splash_base < lo_hp:
                return (base_info, "Consistent")
            return (
                base_info + " (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used)",
                "Not comparable",
            )
        if "destroys" in note_l:
            if splash_base >= hi_hp:
                return (base_info, "Consistent")
            return (
                base_info + " (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used)",
                "Not comparable",
            )
        return (base_info, "Consistent")

    # 4. Material rows
    mat = materials.get(counter_id)
    if not mat:
        return (f"counter `{counter_id}` has no material mapping in `mod_data_snapshot.json`", "Not comparable")

    hp = float(mat["hp_p119"] if use_p119 else mat["hp_dev120"])
    reflects_beams = mat.get("reflects_beams")
    per_mat_dmg = variant.get("per_material_damage", {})
    eff_direct = float(per_mat_dmg.get(counter_id, direct_base)) * get_mult(mults, counter_id, "direct")
    eff_splash = splash_base * get_mult(mults, counter_id, "splash")
    eff_struct_splash = struct_splash_base * get_mult(mults, counter_id, "splash")
    is_shield = counter_id in ("instant_shield", "heavy_shield")

    # Beams
    if is_beam:
        if tier == "hard" and is_shield and reflects_beams:
            return ("the projectile is a beam and the material has `ReflectsBeams` true", "Consistent")
        if counter_id == "pillar" and "tanked" in note_l:
            return (
                f"`ProjectileDamage` {fmt_num(eff_direct)} against {fmt_num(hp)} `HitPoints`, "
                f"`ProjectileSplashMaxForce` {fmt_num(force)}, `Impact` {fmt_num(impact)} "
                "(outcome depends on the whole fort's structure, not on one piece's HP)",
                "Not comparable",
            )
        return (
            f"`ProjectileDamage` {fmt_num(eff_direct)} per tick (a beam damages a piece over the time it stays on it, which is not in the data)",
            "Not comparable",
        )

    # Hard counter on shields
    if tier == "hard" and is_shield and not destroy_shields and deflected_by_shields:
        return (
            f"`DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` {fmt_num(eff_direct)} against {fmt_num(hp)} `HitPoints`",
            "Consistent",
        )

    # Angle-dependent / structural-rigidity notes
    if "angled" in note_l:
        return ("the angle of the piece is a matter of building, not a field of the data", "Not comparable")
    if "tanked" in note_l:
        return (
            f"`ProjectileDamage` {fmt_num(eff_direct)} against {fmt_num(hp)} `HitPoints`, "
            f"`ProjectileSplashMaxForce` {fmt_num(force)}, `Impact` {fmt_num(impact)} "
            "(outcome depends on the whole fort's structure, not on one piece's HP)",
            "Not comparable",
        )

    # Burst weapons (non-hard-counter rows)
    if burst > 1:
        return (
            f"{burst} rounds per burst; per round `ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)} "
            f"against {fmt_num(hp)} `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data)",
            "Not comparable",
        )

    # Check layer-count claims (e.g. "Destroys 2 layers (3 built)", "Penetrates 1 layer (2 built)", "Destroys/damages 1 layer")
    m_layer = re.search(r"\b(destroys/damages|destroys|penetrates|damages)\s+(\d+(?:\.\d+)?)\s+layers?\b", note_l)
    if m_layer:
        verb = m_layer.group(1)
        claimed = float(m_layer.group(2))
        rounds = reload_bank if ("full reload" in note_l and reload_bank > 1) else 1
        lo_total = rounds * eff_direct
        hi_total = rounds * (eff_direct + pen_base + eff_splash + eff_struct_splash)
        lo_ratio = lo_total / hp
        hi_ratio = hi_total / hp
        prefix = f"{rounds} x " if rounds > 1 else ""
        if verb == "damages":
            if lo_ratio < claimed and hi_ratio < claimed:
                return (f"{fmt_num(lo_ratio)} to {fmt_num(hi_ratio)} of one layer's {fmt_num(hp)} `HitPoints` per round", "Agrees")
            if lo_ratio >= claimed:
                return (f"{fmt_num(lo_ratio)} to {fmt_num(hi_ratio)} of one layer's {fmt_num(hp)} `HitPoints` per round: predicts destroyed", "Differs")
            return (f"{fmt_num(lo_ratio)} to {fmt_num(hi_ratio)} of one layer's {fmt_num(hp)} `HitPoints` per round", "Agrees, inside bounds")
        if verb == "destroys/damages":
            lo_layers = math.ceil(lo_ratio - 1e-9)
            hi_layers = math.ceil(hi_ratio - 1e-9)
            rng = f"{lo_layers}" if lo_layers == hi_layers else f"{lo_layers} to {hi_layers}"
            detail = (
                f"{rng} layers: {prefix}({fmt_num(eff_direct)} direct, +{fmt_num(pen_base)} penetration, "
                f"+{fmt_num(eff_splash)} splash) against {fmt_num(hp)} `HitPoints` = "
                f"{fmt_num(lo_ratio)} to {fmt_num(hi_ratio)}, rounded up"
            )
            target = math.ceil(claimed - 1e-9)
            if lo_layers == hi_layers == target:
                return (detail, "Agrees")
            if lo_layers <= target <= hi_layers:
                return (detail, "Agrees, inside bounds")
            if target > hi_layers:
                return (detail + " (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide)", "Not comparable")
            return (detail, "Differs")
        # destroys / penetrates -> floor
        lo_layers = math.floor(lo_ratio + 1e-9)
        hi_layers = math.floor(hi_ratio + 1e-9)
        rng = f"{lo_layers}" if lo_layers == hi_layers else f"{lo_layers} to {hi_layers}"
        detail = (
            f"{rng} layers: {prefix}({fmt_num(eff_direct)} direct, +{fmt_num(pen_base)} penetration, "
            f"+{fmt_num(eff_splash)} splash) against {fmt_num(hp)} `HitPoints` = "
            f"{fmt_num(lo_ratio)} to {fmt_num(hi_ratio)}, rounded down"
        )
        if claimed != math.floor(claimed):
            if lo_ratio <= claimed <= hi_ratio:
                return (detail, "Agrees, inside bounds")
            return (detail, "Differs")
        target = int(claimed)
        if lo_layers == hi_layers == target:
            return (detail, "Agrees")
        if lo_layers <= target <= hi_layers:
            return (detail, "Agrees, inside bounds")
        if target > hi_layers:
            return (detail + " (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide)", "Not comparable")
        return (detail, "Differs")

    # Non-layer splash/structure/shield notes
    splash_total = eff_splash + eff_struct_splash
    hit_total = eff_direct + eff_splash + eff_struct_splash
    is_splash_only_note = (
        ("splash" in note_l or "explosion" in note_l or "within its explosion radius" in note_l)
        and "hit piece" not in note_l
        and "bounces" not in note_l
    )

    if "bounces" in note_l and is_shield:
        pred_dest = destroy_shields or hit_total >= hp
        pred_word = "destroyed" if pred_dest else "survives"
        return (
            f"`ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)}, "
            f"`StructureSplashDamage` {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`"
            f"{', `DestroyShields` is set' if destroy_shields else ''}: predicts {pred_word}; "
            "whether it reflects depends on impact speed, which is not in the data",
            "Differs",
        )

    if is_splash_only_note:
        pred_dest = (is_shield and destroy_shields) or splash_total >= hp
        if "little damage" in note_l:
            if not pred_dest:
                return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`: predicts survives", "Consistent")
            return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`: predicts destroyed", "Differs")
        if "decent damage" in note_l:
            return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`", "Consistent")
        if "destroys" in note_l:
            sh_part = ", `DestroyShields` is set" if (is_shield and destroy_shields) else ""
            centre_note = " (centre value, no falloff)"
            if pred_dest:
                return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)}{centre_note} against {fmt_num(hp)} `HitPoints`{sh_part}: predicts destroyed", "Agrees")
            return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)}{centre_note} against {fmt_num(hp)} `HitPoints`{sh_part}: predicts survives", "Differs")

    if "little damage" in note_l:
        pred_dest = splash_total >= hp
        if not pred_dest:
            return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`: predicts survives", "Consistent")
        return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`: predicts destroyed", "Differs")

    if "decent damage" in note_l:
        return (f"splash {fmt_num(eff_splash)}, structure splash {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`", "Consistent")

    if "damages" in note_l and "destroys" not in note_l:
        pred_dest = (is_shield and destroy_shields) or hit_total >= hp
        sh_part = ", `DestroyShields` is set" if (is_shield and destroy_shields) else ""
        if not pred_dest:
            return (f"`ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)}, `StructureSplashDamage` {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`{sh_part}: predicts survives", "Agrees")
        return (f"`ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)}, `StructureSplashDamage` {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`{sh_part}: predicts destroyed", "Differs")

    if "destroys" in note_l:
        pred_dest = (is_shield and destroy_shields) or hit_total >= hp
        sh_part = ", `DestroyShields` is set" if (is_shield and destroy_shields) else ""
        if pred_dest:
            return (f"`ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)}, `StructureSplashDamage` {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`{sh_part}: predicts destroyed", "Agrees")
        return (f"`ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)}, `StructureSplashDamage` {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`{sh_part}: predicts survives", "Differs")

    return (
        f"`ProjectileDamage` {fmt_num(eff_direct)}, splash {fmt_num(eff_splash)}, `StructureSplashDamage` {fmt_num(eff_struct_splash)} against {fmt_num(hp)} `HitPoints`",
        "Consistent",
    )


def format_mult_summary(mults: dict[str, Any], materials: dict[str, Any]) -> str:
    parts = []
    for mid, mvals in mults.items():
        if not mvals:
            continue
        label = materials[mid]["label"] if mid in materials else f"`{mid}`"
        bits = []
        if "direct" in mvals:
            bits.append(f"Direct x{fmt_num(mvals['direct'])}")
        if "splash" in mvals:
            bits.append(f"Splash x{fmt_num(mvals['splash'])}")
        if bits:
            parts.append(f"{label} " + ", ".join(bits))
    return "; ".join(parts) if parts else "none"


def generate_data_check(
    data_path: Path = DATA_PATH,
    snapshot_path: Path = SNAPSHOT_PATH,
    out_path: Path = OUT_PATH,
) -> Path:
    cp = json.loads(data_path.read_text(encoding="utf-8"))
    snap = json.loads(snapshot_path.read_text(encoding="utf-8"))

    materials = snap["materials"]
    snap_weapons = snap["weapons"]
    meta_snap = snap["meta"]
    counters_meta = cp["counters"]
    weapons = cp["weapons"]

    # Collect evaluated rows & play-only entries dynamically across all 4 schemes
    rows_by_scheme: dict[str, list[dict[str, Any]]] = {s: [] for s in SCHEME_ORDER}
    play_only_counts: Counter[str] = Counter()
    play_only_charts: dict[str, set[str]] = defaultdict(set)

    for w in weapons:
        wid = w["id"]
        wname = w["name"]
        ws = snap_weapons.get(wid)
        for sch in SCHEME_ORDER:
            entries = w.get("counters", []) if sch == "normal" else w.get("schemes", {}).get(sch, [])
            for entry in entries:
                cid = entry["id"]
                cmeta = counters_meta.get(cid, {"name": cid})
                cname = cmeta["name"]
                note = effective_note(entry)
                if is_play_only(cid, note):
                    play_only_counts[cid] += 1
                    play_only_charts[cid].add(wname)
                    continue
                data_desc, verdict = evaluate_row(
                    w, ws, cid, cmeta, entry, sch, materials, meta_snap, use_p119=False
                )
                p119_desc, p119_verdict = evaluate_row(
                    w, ws, cid, cmeta, entry, sch, materials, meta_snap, use_p119=True
                )
                rows_by_scheme[sch].append({
                    "weapon_id": wid,
                    "weapon_name": wname,
                    "counter_id": cid,
                    "counter_name": cname,
                    "scheme": sch,
                    "scheme_label": SCHEME_LABELS[sch],
                    "note": note,
                    "data_desc": data_desc,
                    "verdict": verdict,
                    "p119_desc": p119_desc,
                    "p119_verdict": p119_verdict,
                    "p119_comparable": bool(ws.get("p119_comparable", True)) if ws else False,
                })

    active_schemes = [s for s in SCHEME_ORDER if rows_by_scheme[s]]
    if "three_fires" in active_schemes:
        has_tf_rows = True
    else:
        has_tf_rows = False
    all_rows = [r for s in active_schemes for r in rows_by_scheme[s]]
    total_rows = len(all_rows)
    total_play_only = sum(play_only_counts.values())
    diff_rows = [r for r in all_rows if r["verdict"] == "Differs"]

    active_names = ", ".join(SCHEME_LABELS[s] for s in active_schemes[:-1]) + (" and " + SCHEME_LABELS[active_schemes[-1]] if len(active_schemes) > 1 else SCHEME_LABELS[active_schemes[0]])

    lines: list[str] = []
    lines.append("# A Lesson on AEU Counterplay - Data Check")
    lines.append("")
    lines.append(
        f"A cross-check of {total_rows} entries of the tested results in [`counterplay.json`](counterplay.json) against the "
        f"weapon and material values in the mods' own data files (stored offline in [`mod_data_snapshot.json`](mod_data_snapshot.json) "
        f"and regenerated automatically by [`build_data_check.py`](../build_data_check.py) on every rebuild), covering all "
        f"{len(weapons)} weapon charts and the {active_names} schemes. Your tested results are the reference: this page does not "
        "change any of them, and where the data and a test differ, the test is the one to trust (see Limits)."
    )
    lines.append("")

    # Scope
    lines.append("## Scope")
    lines.append("")
    lines.append(
        "- Checked: every entry of every chart that is about a material (Heavy Armor, Composite Armor, Instant "
        "and Heavy Energy Shield, Instant Bracing, Instant Armour, Pillar), the Wind Turbine entries, the "
        "Return to Sender entry about active portals, and, for the anti-air entries, whether the data lets the "
        "projectile be shot down. A row is one entry of a chart against one weapon item."
    )
    lines.append(
        f"- Game and mods: {meta_snap['game']} with **Alex Extra Upgrades [Dev Patch 120]** (Workshop 3740891685), "
        "**AEU: Super Weapons** (Workshop 2447980297), and **AEU: Extra Blackfirebeam** (Workshop 3607511060) loaded over the base game. "
        "Every row is also cross-checked against **Alex Extra Upgrades** Patch 119 (Workshop 2189600200); the rows that change are listed "
        'under "Patch 119 and Dev Patch 120".'
    )
    lines.append(
        f"- Not checked: {total_play_only} entries about play, not data (Energy Absorber, Return to Sender, Decoy "
        "Ammunition, Missile Returning Smoke Bombs, Magna Dropping, Magnet Launcher). They are listed under "
        '"Entries the data cannot speak to".'
    )
    if has_tf_rows:
        lines.append(
            f"- Three Fires: `counterplay.json` currently has {len(rows_by_scheme['three_fires'])} checkable Three Fires rows; "
            'they are evaluated against the true `Blacknuclearsplash*` projectiles (and `Blacknuclearbfgproj` for the Orbital BFG9000).'
        )
    else:
        lines.append(
            "- Three Fires: `counterplay.json` has no counter entries for it yet (its page is a layout template), so there "
            'are no tested results and no verdicts yet. Its true `Blacknuclearsplash*` projectile values — including Nuclear Howitzer\'s '
            '`Blacknuclearsplashschowiz` and 3 escalating AA-upgrade stages — are listed under "Three Fires: values for when its counters are written". '
            "Once you add Three Fires counters in `edit_guides.py` and rebuild, this file will automatically add a `The rows: Three Fires` section and summary column."
        )
    lines.append(
        "- Metal Shredder fix: the chart `metal_shredder` (previously misnamed `metal_mower`) maps solely to `kaotikbuzzsaw` "
        '("Metal Shredder", projectile `explosivebuzzsaw`). The separate Dev Patch 120 weapon `buzzsawmetal` ("Metal Mower") is no longer duplicated into these rows.'
    )
    lines.append("")

    # Result summary table
    lines.append("## Result")
    lines.append("")
    cols = [SCHEME_LABELS[s] for s in active_schemes]
    lines.append("| Verdict | " + " | ".join(cols) + " | All |")
    lines.append("|---|" + "---:|" * (len(active_schemes) + 1))
    for v_key, v_label in VERDICT_ORDER:
        counts = [sum(1 for r in rows_by_scheme[s] if r["verdict"] == v_key) for s in active_schemes]
        lines.append(f"| {v_label} | " + " | ".join(str(c) for c in counts) + f" | {sum(counts)} |")
    totals = [len(rows_by_scheme[s]) for s in active_schemes]
    lines.append("| Rows checked | " + " | ".join(str(t) for t in totals) + f" | {total_rows} |")
    lines.append("")

    # How the values were read
    lines.append("## How the values were read")
    lines.append("")
    lines.append(
        "Every number below is a field in the mods' Lua, cached in [`mod_data_snapshot.json`](mod_data_snapshot.json) "
        "so this check stays fast and reproducible offline without requiring Steam Workshop folders."
    )
    lines.append("")
    lines.append(
        "- The weapon's projectile gives `ProjectileDamage` (direct), `PenetrationDamage`, `ProjectileSplashDamage`, "
        "`StructureSplashDamage`, `DestroyShields`, `DeflectedByShields` and `ProjectileType`. The projectile's "
        "`DamageMultiplier` entry for the material (`Direct` or `Splash`) is applied when it has one."
    )
    lines.append(
        "- Splash Beamed uses `splash<name>`, Splash + Nuclear uses `nuclearsplash<name>` (or `splashnuclearhowiz` for Nuclear Howitzer), "
        "and **Three Fires** uses `Blacknuclearsplash<name>` (NOT `Black<name>`, which is Blackfirebeam-only — see the Three Fires section). "
        "The Orbital BFG9000 has no `splashbfgproj`, so its Splash Beamed and Splash + Nuclear variants are missing while Three Fires uses `Blacknuclearbfgproj`."
    )
    lines.append("- The material gives `HitPoints` and `ReflectsBeams`:")
    lines.append("")
    lines.append("| Material | `HitPoints` Dev Patch 120 | `HitPoints` Patch 119 | `ReflectsBeams` (Dev Patch 120) |")
    lines.append("|---|---:|---:|---|")
    for mid in MATERIAL_IDS:
        m = materials[mid]
        rb = "not set" if m["reflects_beams"] is None else ("true" if m["reflects_beams"] else "false")
        lines.append(f"| {m['label']} (`{m['save_name']}`) | {m['hp_dev120']} | {m['hp_p119']} | {rb} |")
    lines.append("")
    lines.append(
        "- Layers = rounds x damage / `HitPoints`. Rounds is 1, except the 100mm Autoreloaded Cannon at full reload (`ReloadBank` `Max` = 6). "
        "Low end counts `ProjectileDamage` only; high end adds `PenetrationDamage`, `ProjectileSplashDamage`, and `StructureSplashDamage`."
    )
    lines.append("- Burst weapons and beams are not compared on layer counts. Shields reflect when `DeflectedByShields` is true and `DestroyShields` is false (or beam + `ReflectsBeams`).")
    lines.append("- Wind Turbine: the mods' own turbine levels have `HitPoints` 125, 150, 200; the base game's own turbine is not in the data tables.")
    lines.append("- Anti-air rows report `AntiAirHitpoints` and `CanBeShotDown` (and, for Three Fires Nuclear Howitzer, its AA-triggered upgrade chain).")
    lines.append("")

    # Per-scheme row tables
    for s in active_schemes:
        s_rows = rows_by_scheme[s]
        lines.append(f"## The rows: {SCHEME_LABELS[s]} ({len(s_rows)})")
        lines.append("")
        lines.append("| Weapon | Counter | Your tested result | What the data gives | Verdict |")
        lines.append("|---|---|---|---|---|")
        for r in s_rows:
            lines.append(
                f"| {clean_md(r['weapon_name'])} | {clean_md(r['counter_name'])} | {clean_md(r['note'])} | {clean_md(r['data_desc'])} | {r['verdict']} |"
            )
        lines.append("")

    # Differing rows
    lines.append(f"## The {len(diff_rows)} rows that differ")
    lines.append("")
    lines.append(
        "These are limits of how simply the data was read here, not errors in the tested results. The reading above "
        "treats a blast as one number on one piece, with no fall-off over distance, no blast radius, no structural "
        "force or link strain, and no reflection. The game applies more than that, and your results from play are the judge."
    )
    lines.append("")
    if diff_rows:
        for r in diff_rows:
            lines.append(f"- {r['weapon_name']} against {r['counter_name']} ({r['scheme_label']}): {r['data_desc']}.")
    else:
        lines.append("- None.")
    lines.append("")

    # Tested in the game (preserved from PR #1, dynamically matched to current counterplay.json)
    row_lookup = {(r["weapon_id"], r["counter_id"], r["scheme"]): r for r in all_rows}
    sandbox_tests = snap.get("sandbox_tests", [])
    lines.append("## Tested in the game")
    lines.append("")
    lines.append(
        "The differing rows originally found by IAmDestructoman (PR #1) were tried in a Forts sandbox with the mods loaded. "
        "Each row below is matched dynamically against the current `counterplay.json` — if a note is later edited, the original tested note is flagged. "
        "*(Note: the 4 `Metal Mower` / `buzzsawmetal` test drops from PR #1 are omitted here now that the chart is corrected to `Metal Shredder` / `kaotikbuzzsaw`.)*"
    )
    lines.append("")
    lines.append("| Weapon | Counter | Scheme | Your tested result | What the data gives | In the game | Reading |")
    lines.append("|---|---|---|---|---|---|---|")
    for t in sandbox_tests:
        key = (t["weapon_id"], t["counter_id"], t["scheme"])
        cur = row_lookup.get(key)
        if cur:
            wname = cur["weapon_name"]
            cname = cur["counter_name"]
            note_display = cur["note"]
            if cur["note"].strip() != t["tested_note"].strip():
                note_display += f" *(originally tested: \"{t['tested_note']}\")*"
            data_desc = cur["data_desc"]
        else:
            wname = t["weapon_id"]
            cname = t["counter_id"]
            note_display = f"*(removed from current chart; originally: \"{t['tested_note']}\")*"
            data_desc = "—"
        lines.append(
            f"| {clean_md(wname)} | {clean_md(cname)} | {SCHEME_LABELS[t['scheme']]} | "
            f"{clean_md(note_display)} | {clean_md(data_desc)} | {clean_md(t['in_game'])} | {clean_md(t['reading'])} |"
        )
    lines.append("")
    lines.append(
        "**Which mods define the Deckgun and the B61.** With **Alex Extra Upgrades [Dev Patch 120]** and **AEU: Super Weapons** loaded, "
        "the game lists the 162mm Deckgun (`turret250mm`), the Nuclear Howitzer, the Nuclear Beam, and the B61 ammunition (`ammo_nighthawkSW`) "
        "among the device types, although its log shows the line 369 error of Super Weapons' `weapons/weapon_list.lua` (`howitzerflak` not found). "
        "Four of the B61 cases were run on both Patch 119 and Dev Patch 120 stacks and gave the same numbers."
    )
    lines.append("")

    # Patch 119 and Dev Patch 120
    same_cnt = 0
    diff_num_cnt = 0
    not_comp_cnt = 0
    verdict_changes = []
    for r in all_rows:
        if not r["p119_comparable"]:
            not_comp_cnt += 1
            continue
        if r["verdict"] != r["p119_verdict"]:
            diff_num_cnt += 1
            verdict_changes.append(r)
        elif r["data_desc"] != r["p119_desc"]:
            diff_num_cnt += 1
        else:
            same_cnt += 1

    lines.append("## Patch 119 and Dev Patch 120")
    lines.append("")
    lines.append(
        f"Of the {total_rows} rows, {same_cnt} give the same numbers and verdict with Patch 119, {diff_num_cnt} differ in a number "
        f"({len(verdict_changes)} of them in the verdict), and {not_comp_cnt} are for items that Patch 119 names differently or does not have, "
        "so they are not compared. Dev Patch 120 changes damage values and `DamageMultiplier` lists (for example the Nuclear Howitzer inherits "
        "`Splash` x7.5 against Instant Armour, Heavy Armor and Pillar via `CopyDamageMultipliers`)."
    )
    lines.append("")
    if verdict_changes:
        lines.append("| Weapon | Counter | Scheme | Your tested result | Dev Patch 120 | Patch 119 |")
        lines.append("|---|---|---|---|---|---|")
        for r in verdict_changes:
            lines.append(
                f"| {clean_md(r['weapon_name'])} | {clean_md(r['counter_name'])} | {r['scheme_label']} | "
                f"{clean_md(r['note'])} | {r['verdict']} | {r['p119_verdict']} |"
            )
        lines.append("")

    # Play-only entries
    lines.append("## Entries the data cannot speak to")
    lines.append("")
    lines.append("These are about play (reflection, absorption, decoys, smoke, magnets), not a field of the data. They are listed, not guessed:")
    lines.append("")
    lines.append("| Counter | Entries | Charts |")
    lines.append("|---|---:|---|")
    ordered_play = ["energy_absorber", "return_to_sender", "decoy_ammo", "smoke_return", "magna_drop", "magnet_launcher"]
    for cid in ordered_play:
        cnt = play_only_counts.get(cid, 0)
        if not cnt:
            continue
        cname = counters_meta.get(cid, {"name": cid})["name"]
        charts = sorted(play_only_charts[cid])
        chart_str = f"{len(charts)} charts" if len(charts) > 3 else ", ".join(charts)
        lines.append(f"| {cname} | {cnt} | {chart_str} |")
    lines.append("")

    # Three Fires reference section
    tf_heading = (
        "## Three Fires: projectile reference (corrected `Blacknuclearsplash*` math)"
        if has_tf_rows
        else "## Three Fires: values for when its counters are written"
    )
    lines.append(tf_heading)
    lines.append("")
    if not has_tf_rows:
        lines.append(
            "`counterplay.json` has no counter entries for Three Fires yet, so there are no tested results to compare yet. "
            "Below are the **true Three Fires** (`Blacknuclearsplash*`) projectile values read from **AEU: Extra Blackfirebeam** "
            "(Workshop 3607511060, ItemVersion 173) — ready for when you fill out Three Fires counters in `edit_guides.py`."
        )
    else:
        lines.append(
            "Reference table of the **true Three Fires** (`Blacknuclearsplash*`) projectile values in **AEU: Extra Blackfirebeam** "
            "(Workshop 3607511060, ItemVersion 173), used for the Three Fires verdict table above."
        )
    lines.append("")
    lines.append("> **Correction from PR #1:** `Black<saveName>` is the **Blackfirebeam-only** conversion (it copies `nuclearsplash` with Splash x1.1 and Radius x1.2). "
                 "The actual **Three Fires** (Splash + Nuclear + Blackfirebeam) projectile generated in `scripts/ProjectilesVersionFonctions.lua` (lines 391-481) is **`Blacknuclearsplash<saveName>`**, "
                 "which stacks on top of `Black*` for **Splash = `nuclearsplash` x 1.452** (`1.1 * 1.1 * 1.2`), **Radius = `nuclearsplash` x 1.728** (`1.2^3`), and **Force = `nuclearsplash` x 1.2** (plus per-weapon overrides below).")
    lines.append("")
    lines.append("| Weapon | True Three Fires Projectile | `Black*` Only (for comparison) | Direct | Pen | Three Fires Splash (radius) | Force | `DestroyShields` |")
    lines.append("|---|---|---|---:|---:|---|---:|---|")
    excluded_beams = []
    mult_rows = []
    override_notes = []
    for w in weapons:
        ws = snap_weapons.get(w["id"])
        if not ws:
            continue
        tf = ws["variants"].get("three_fires", {})
        if not tf.get("available", False):
            excluded_beams.append(w["name"])
            continue
        bo = f"`{tf['black_only_projectile']}` ({fmt_num(tf['black_only_splash'])} / {fmt_num(tf['black_only_radius'])})" if tf.get("black_only_projectile") else "—"
        lines.append(
            f"| {w['name']} | `{tf['projectile']}` | {bo} | {fmt_num(tf.get('direct', 0))} | "
            f"{fmt_num(tf.get('penetration', 0))} | {fmt_num(tf.get('splash', 0))} ({fmt_num(tf.get('radius', 0))}) | "
            f"{fmt_num(tf.get('force', 0))} | {fmt_bool(tf.get('destroy_shields', False))} |"
        )
        mstr = format_mult_summary(tf.get("multipliers", {}), materials)
        mult_rows.append((w["name"], mstr))
        if tf.get("note"):
            override_notes.append((w["name"], tf["note"]))
    lines.append("")

    # Nuclear Howitzer AA-upgrade stages sub-table
    nh_tf = snap_weapons.get("nuclear_howitzer", {}).get("variants", {}).get("three_fires", {})
    if nh_tf.get("aa_upgrade_stages"):
        lines.append("### Nuclear Howitzer Three Fires (`Blacknuclearsplashschowiz`) — AA Upgrade Stages")
        lines.append("")
        lines.append(
            "Contrary to PR #1 (which checked only the main `MakeBlackVersion` loop), **Nuclear Howitzer DOES have a Three Fires projectile!** "
            "In `3607511060/weapons/projectile_list.lua` (lines 307-331, 389-397, 526, and 534-620), `nuclearhowiz.Effects.Age.t10` converts the shell in flight into `schowiz` "
            "(which does not contain the word `nuclear`), so `MakeSplashVersion`, `MakeNuclearVersion`, and `MakeBlackVersion` all run on it — creating `Blacknuclearsplashschowiz`. "
            "Even worse for defenders: **shooting it with Anti-Air upgrades it through 3 escalating `superhowiz` stages instead of killing it:**"
        )
        lines.append("")
        lines.append("| Stage | Projectile | Direct | Splash | Radius | Force | AA HP | Notes |")
        lines.append("|---|---|---:|---:|---:|---:|---:|---|")
        for st in nh_tf["aa_upgrade_stages"]:
            lines.append(
                f"| {st['stage']} | `{st['projectile']}` | {fmt_num(st['direct'])} | {fmt_num(st['splash'])} | "
                f"{fmt_num(st['radius'])} | {fmt_num(st['force'])} | {fmt_num(st['aa_hp'])} | {st['notes']} |"
            )
        lines.append("")

    if override_notes:
        lines.append("### Special per-weapon Three Fires overrides")
        lines.append("")
        for wname, note_txt in override_notes:
            lines.append(f"- **{wname}:** {note_txt}")
        lines.append("")

    lines.append("### Three Fires material multipliers (not x1)")
    lines.append("")
    lines.append("| Weapon | Multipliers against the guide's materials (not x1) |")
    lines.append("|---|---|")
    for wname, mstr in mult_rows:
        lines.append(f"| {wname} | {mstr} |")
    lines.append("")

    if excluded_beams:
        lines.append(
            "No Three Fires projectile exists in the data for these beams: "
            + ", ".join(sorted(excluded_beams))
            + ". `MakeBlackVersion` (line 526 of `3607511060/weapons/projectile_list.lua`) skips beams and projectiles with `dlc2_orbital` set."
        )
        lines.append("")

    # Mod labels
    lines.append("## Mod labels")
    lines.append("")
    mismatches = []
    unmapped = []
    for w in weapons:
        ws = snap_weapons.get(w["id"])
        if not ws:
            unmapped.append(w["name"])
            continue
        actual = w.get("mod", "")
        expected = ws["expected_mod"]
        if actual != expected:
            mismatches.append((w["name"], actual, expected))
    if not mismatches and not unmapped:
        lines.append(
            f"All {len(weapons)} weapon charts in `counterplay.json` match their verified mod source label in `mod_data_snapshot.json` "
            "(including the 12 labels fixed in PR #1: **Orbital BFG9000 Ammunition** & **Nighthawk (B61)** -> `AEU: Super Weapons`, "
            "and the 10 Dev Patch 120 renamed items -> `AEU (Dev Patch 120)`)."
        )
    else:
        if mismatches:
            lines.append("Mod label mismatches found against `mod_data_snapshot.json`:")
            lines.append("")
            lines.append("| Chart | Current `mod` | Expected `mod` |")
            lines.append("|---|---|---|")
            for wname, actual, expected in mismatches:
                lines.append(f"| {wname} | `{actual}` | `{expected}` |")
        if unmapped:
            lines.append("")
            lines.append("Charts without a snapshot mapping yet: " + ", ".join(unmapped) + ".")
    lines.append("")

    # Things noticed in the data
    lines.append("## Things noticed in the data")
    lines.append("")
    lines.append(
        "- **AEU: Super Weapons** `weapons/weapon_list.lua` line 369 calls `FindWeapon(\"howitzerflak\").CompatibleGroupTypes`. "
        "Dev Patch 120's `weapons/weapon_list.lua` does not define `howitzerflak` (Patch 119's does), causing a Lua error in the log "
        "when both mods are loaded (the Deckgun, Nuclear Beam, and B61 ammunition still appear in the game's device list)."
    )
    lines.append(
        "- **Dev Patch 120** `scripts/alex_projectiles_utility.lua` line 779: `CopyDamageMultipliers` sets `projto.DamageMultiplier = projfrom.DamageMultiplier` "
        "(shared table reference, not a deep copy). Adding `Splash` x7.5 entries to `howitzermag` therefore leaks those multipliers back onto "
        "`howitzer4`, `howitzer`, and `nuclearhowiz` — explaining why Nuclear Howitzer's Instant Armour and Pillar rows change between Patch 119 and Dev Patch 120."
    )
    lines.append(
        "- **`splashbfgproj` does not exist:** the Orbital BFG9000 has no Splash Beamed or Splash + Nuclear projectile variant, "
        "though Extra Blackfirebeam explicitly defines `Blacknuclearbfgproj` (via `BlacknuclearoSW_marker`)."
    )
    lines.append(
        "- **Extra Blackfirebeam `nuclearhowiz` -> `schowiz` quirk:** line 403 calls `MakeNuclearVersion(\"newhowiz\")` (a typo for `\"schowiz\"`), "
        "which is harmlessly papered over by the generic loop at lines 477-500 calling `MakeNuclearVersion(\"schowiz\")`. "
        "Also note `MakeBlackVersion` multiplies `ProjectileSplashDamageMaxForce` on lines 101 & 313, whereas line 397 multiplies `ProjectileSplashMaxForce` — "
        "that is why `Blacknuclearsplashschowiz` gets Force `1,320,000` (`1,100,000 * 1.2`) rather than `1,452,000`."
    )
    lines.append("")

    # Limits
    lines.append("## Limits")
    lines.append("")
    lines.append("- The data holds values, not the game's rules; the arithmetic above is a plain reading of those values, not how the game itself resolves a hit.")
    lines.append("- Layer counts are given as a range, because the data does not say how penetration and splash add in the game.")
    lines.append("- A blast is one number on one piece at its centre: no fall-off, radius, structural force or link strain.")
    lines.append("- The tested results come from play and are the reference. Counters that depend on play (Anti-Air, reflection, Energy Absorber, Return to Sender, Decoy Ammunition, smoke, magnets) are not in the data.")
    lines.append("- Sandbox tests drop one projectile on a small 31-node test fort and read the first seconds after the hit; larger/stiffer forts may behave differently.")
    lines.append("- Snapshot data is offline-cached in `guides/mod_data_snapshot.json`; update the snapshot if a future mod patch alters weapon stats or multipliers.")
    lines.append("")

    # Promotional footer with funny quip (kept per user request!)
    lines.append(
        "Original data check prepared with [forts-tools](https://forts-tools.com) — now dynamically rebuilt from "
        "`guides/counterplay.json` on every edit (no calculators were harmed, though several test forts were atomized by B61s "
        "and one Three Fires Nuclear Howitzer got angrier every time AA shot it)."
    )
    lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def main() -> None:
    p = generate_data_check()
    print(f"Generated data check: {p}")


if __name__ == "__main__":
    main()
