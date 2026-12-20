# A Lesson on AEU Counterplay - Data Check

A cross-check of 199 entries of the tested results in [`counterplay.json`](counterplay.json) against the weapon and material values in the mods' own data files (stored offline in [`mod_data_snapshot.json`](mod_data_snapshot.json) and regenerated automatically by [`build_data_check.py`](../build_data_check.py) on every rebuild), covering all 31 weapon charts and the Normal, Splash Beamed and Splash + Nuclear schemes. Your tested results are the reference: this page does not change any of them, and where the data and a test differ, the test is the one to trust (see Limits).

## Scope

- Checked: every entry of every chart that is about a material (Heavy Armor, Composite Armor, Instant and Heavy Energy Shield, Instant Bracing, Instant Armour, Pillar), the Wind Turbine entries, the Return to Sender entry about active portals, and, for the anti-air entries, whether the data lets the projectile be shot down. A row is one entry of a chart against one weapon item.
- Game and mods: Forts 1.40.0 (build r23208) with **Alex Extra Upgrades [Dev Patch 120]** (Workshop 3740891685), **AEU: Super Weapons** (Workshop 2447980297), and **AEU: Extra Blackfirebeam** (Workshop 3607511060) loaded over the base game. Every row is also cross-checked against **Alex Extra Upgrades** Patch 119 (Workshop 2189600200); the rows that change are listed under "Patch 119 and Dev Patch 120".
- Not checked: 133 entries about play, not data (Energy Absorber, Return to Sender, Decoy Ammunition, Missile Returning Smoke Bombs, Magna Dropping, Magnet Launcher). They are listed under "Entries the data cannot speak to".
- Three Fires: `counterplay.json` has no counter entries for it yet (its page is a layout template), so there are no tested results and no verdicts yet. Its true `Blacknuclearsplash*` projectile values — including Nuclear Howitzer's `Blacknuclearsplashschowiz` and 3 escalating AA-upgrade stages — are listed under "Three Fires: values for when its counters are written". Once you add Three Fires counters in `edit_guides.py` and rebuild, this file will automatically add a `The rows: Three Fires` section and summary column.
- Metal Shredder fix: the chart `metal_shredder` (previously misnamed `metal_mower`) maps solely to `kaotikbuzzsaw` ("Metal Shredder", projectile `explosivebuzzsaw`). The separate Dev Patch 120 weapon `buzzsawmetal` ("Metal Mower") is no longer duplicated into these rows.

## Result

| Verdict | Normal | Splash Beamed | Splash + Nuclear | All |
|---|---:|---:|---:|---:|
| Agrees | 34 | 14 | 8 | 56 |
| Agrees, inside the bounds the data allows | 3 | 2 | 2 | 7 |
| Consistent (the data gives no number to compare) | 30 | 13 | 12 | 55 |
| Differs (a limit of this check, see below) | 3 | 4 | 3 | 10 |
| Not comparable (depends on the whole fort, on rounds fired, or on play) | 33 | 23 | 15 | 71 |
| Rows checked | 103 | 56 | 40 | 199 |

## How the values were read

Every number below is a field in the mods' Lua, cached in [`mod_data_snapshot.json`](mod_data_snapshot.json) so this check stays fast and reproducible offline without requiring Steam Workshop folders.

- The weapon's projectile gives `ProjectileDamage` (direct), `PenetrationDamage`, `ProjectileSplashDamage`, `StructureSplashDamage`, `DestroyShields`, `DeflectedByShields` and `ProjectileType`. The projectile's `DamageMultiplier` entry for the material (`Direct` or `Splash`) is applied when it has one.
- Splash Beamed uses `splash<name>`, Splash + Nuclear uses `nuclearsplash<name>` (or `splashnuclearhowiz` for Nuclear Howitzer), and **Three Fires** uses `Blacknuclearsplash<name>` (NOT `Black<name>`, which is Blackfirebeam-only — see the Three Fires section). The Orbital BFG9000 has no `splashbfgproj`, so its Splash Beamed and Splash + Nuclear variants are missing while Three Fires uses `Blacknuclearbfgproj`.
- The material gives `HitPoints` and `ReflectsBeams`:

| Material | `HitPoints` Dev Patch 120 | `HitPoints` Patch 119 | `ReflectsBeams` (Dev Patch 120) |
|---|---:|---:|---|
| Heavy Armor (`heavyarmour`) | 1000 | 1000 | false |
| Composite Armor (`atsplash`) | 2000 | 2000 | not set |
| Instant Energy Shield (`instantshield`) | 40 | 60 | true |
| Heavy Energy Shield (`heavyshield`) | 1000 | 1000 | true |
| Instant Bracing (`instantbracing`) | 150 | 150 | false |
| Instant Armour (`instantarmour`) | 400 | 400 | false |
| Pillar / Rigid Support (`pillar`) | 700 | 700 | false |

- Layers = rounds x damage / `HitPoints`. Rounds is 1, except the 100mm Autoreloaded Cannon at full reload (`ReloadBank` `Max` = 6). Low end counts `ProjectileDamage` only; high end adds `PenetrationDamage`, `ProjectileSplashDamage`, and `StructureSplashDamage`.
- Burst weapons and beams are not compared on layer counts. Shields reflect when `DeflectedByShields` is true and `DestroyShields` is false (or beam + `ReflectsBeams`).
- Wind Turbine: the mods' own turbine levels have `HitPoints` 125, 150, 200; the base game's own turbine is not in the data tables.
- Anti-air rows report `AntiAirHitpoints` and `CanBeShotDown` (and, for Three Fires Nuclear Howitzer, its AA-triggered upgrade chain).

## The rows: Normal (103)

| Weapon | Counter | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Terrabeamomutron 2000 | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Terrabeamomutron 2000 | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Ultraconcentrated Laser | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 400 against 40 `HitPoints` | Consistent |
| Ultraconcentrated Laser | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 400 against 1000 `HitPoints` | Consistent |
| Hydraconcentrated Laser | Instant Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 0.19 per tick (a beam damages a piece over the time it stays on it, which is not in the data) | Not comparable |
| Hydraconcentrated Laser | Heavy Energy Shield | 1x — Damages hit piece | `ProjectileDamage` 2 per tick (a beam damages a piece over the time it stays on it, which is not in the data) | Not comparable |
| Ultramagnetic Traction Beam | Pillar / Rigid Support | Can be tanked with a strong and rigid base | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 0, `Impact` 0 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Ultramagnetic Traction Beam | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Ultramagnetic Traction Beam | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Cannon MkV | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 60, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 2010, splash 60, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Composite Armor | 1x — Destroys hit piece | `ProjectileDamage` 2010, splash 60, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts destroyed | Agrees |
| HEPF Cannon | Instant Bracing | 1x — Does very little damage to structures | splash 48, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| HEPF Cannon | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 60 (radius 230), `ProjectileDamage` 450, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| HEPF Cannon | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 60, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| HEPF Cannon | Heavy Energy Shield | 1x — Splash DMG destroys heavy shields | splash 60, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| AP (Amour Piercing) Cannon | Instant Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 450, splash 30, `StructureSplashDamage` 0 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| AP (Amour Piercing) Cannon | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 450, splash 30, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| AP (Amour Piercing) Cannon | Heavy Armor | 2x — Penetrates 1 layer | 0 to 2 layers: (450 direct, +1600 penetration, +30 splash) against 1000 `HitPoints` = 0.45 to 2.08, rounded down | Agrees, inside bounds |
| AP (Amour Piercing) Cannon | Composite Armor | 1x — Damages hit piece | `ProjectileDamage` 450, splash 30, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts survives | Agrees |
| Cannon MkII | Instant Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 850, splash 40, `StructureSplashDamage` 0 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkII | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 850, splash 40, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkII | Heavy Armor | 1x — Damages hit piece | `ProjectileDamage` 850, splash 40, `StructureSplashDamage` 0 against 1000 `HitPoints`: predicts survives | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | 3x — Destroys 2 layers at full reload | 1 to 2 layers: 6 x (500 direct, +0 penetration, +200 splash) against 2000 `HitPoints` = 1.5 to 2.1, rounded down | Agrees, inside bounds |
| 100mm HE | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 150 (radius 450), `ProjectileDamage` 500, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| 100mm HE | Instant Bracing | 1x — Does little damage to structures | splash 105, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| 100mm HE | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 150, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 100mm HE | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 500, splash 150, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 20mm Gatling | Heavy Armor | 2 — Destroys 1 layer | 50 rounds per burst; per round `ProjectileDamage` 60, splash 12 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Composite Armor | Damages 1 layer | 50 rounds per burst; per round `ProjectileDamage` 60, splash 12 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 40 `HitPoints` | Consistent |
| 20mm Gatling | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 1000 `HitPoints` | Consistent |
| 30mm Pintashot Cannon | Heavy Armor | 3x — Destroys 2 layers | 0 layers: (120 direct, +0 penetration, +20 splash) against 1000 `HitPoints` = 0.12 to 0.14, rounded down (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide) | Not comparable |
| 30mm Pintashot Cannon | Composite Armor | 2x — Destroys 1 layer | 0 layers: (120 direct, +0 penetration, +20 splash) against 2000 `HitPoints` = 0.06 to 0.07, rounded down (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide) | Not comparable |
| 30mm Pintashot Cannon | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 120 against 40 `HitPoints` | Consistent |
| 30mm Pintashot Cannon | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 120 against 1000 `HitPoints` | Consistent |
| 20mm Preloaded Cannon | Heavy Armor | 2x — Destroys 1 layer | 3 rounds per burst; per round `ProjectileDamage` 100, splash 20 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Preloaded Cannon | Composite Armor | 1x — Damages 1 layer | 3 rounds per burst; per round `ProjectileDamage` 100, splash 20 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Preloaded Cannon | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 40 `HitPoints` | Consistent |
| 20mm Preloaded Cannon | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 1000 `HitPoints` | Consistent |
| 20mm Cannon Extended Cap | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 40 `HitPoints` | Consistent |
| 20mm Cannon Extended Cap | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 1000 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 40 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 1000 `HitPoints` | Consistent |
| Fragminigun | Heavy Armor | Needs to be angled | the angle of the piece is a matter of building, not a field of the data | Not comparable |
| Fragminigun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 40 `HitPoints` | Consistent |
| Fragminigun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 1000 `HitPoints` | Consistent |
| Metal Shredder | Heavy Armor | 1x — Destroys/damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 120 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Pillar / Rigid Support | 1x — Destroys/damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 120 against 700 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Composite Armor | 1x — Damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 13.334, splash 120 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 13.334 against 1000 `HitPoints` | Consistent |
| Sprayer | Composite Armor | 2x — Destroys/damages 2 layers with diverging fire | 30 rounds per burst; per round `ProjectileDamage` 90, splash 100 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Sprayer | Automatic Anti-Air | Hard counter | automortar `AntiAirHitpoints` 8, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Wind Turbine | Splash damage destroys weapons and devices | `ProjectileSplashDamage` 100 (radius 1000), `ProjectileDamage` 1000, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Instant Energy Shield | 1x — Splash damage destroys instant shields | splash 100, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Impulsive Rocket Launcher | Instant Bracing | 1x — Does little damage to structures | splash 50, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| Nuclear Impulsive Rocket Launcher | Automatic Anti-Air | Hard counter | sberocket `AntiAirHitpoints` 24, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Instant Energy Shield | 1x — Explosion destroys instant shields | splash 130, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear EMP Warhead | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 130 (radius 850), `ProjectileDamage` 300, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| Nuclear EMP Warhead | Manual Anti-Air | Hard counter | missileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Automatic Anti-Air | Hard counter | missileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 80 (radius 800), `ProjectileDamage` 450, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear Howitzer | Instant Bracing | 4x — Destroys instant bracing within its explosion radius | splash 240, structure splash 0 (centre value, no falloff) against 150 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Armour | 2x — Destroys instant armour within its explosion radius | splash 600, structure splash 0 (centre value, no falloff) against 400 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Energy Shield | 1x — Destroys instant shields within its explosion radius | splash 80, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nuclear Howitzer | Pillar / Rigid Support | 1x — Can be tanked with a strong and rigid fort | `ProjectileDamage` 450 against 700 `HitPoints`, `ProjectileSplashMaxForce` 550000, `Impact` 100000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nuclear Howitzer | Manual Anti-Air | Hard counter | nuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Automatic Anti-Air | Hard counter | nuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Magnetic Loaded Howitzer | Heavy Armor | 2x — Destroys hit piece | `ProjectileDamage` 1700, splash 300, `StructureSplashDamage` 0 against 1000 `HitPoints`: predicts destroyed | Agrees |
| Magnetic Loaded Howitzer | Instant Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 1700, splash 40, `StructureSplashDamage` 0 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Magnetic Loaded Howitzer | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 1700, splash 40, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Magnetic Loaded Howitzer | Composite Armor | 1x — Damages hit piece | `ProjectileDamage` 1700, splash 40, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts survives | Agrees |
| Submunitions Incendiary Howitzer | Instant Energy Shield | Explosion destroys instant shields | splash 25, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Submunitions Incendiary Howitzer | Heavy Energy Shield | Explosion destroys heavy shields | splash 25, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Submunitions Incendiary Howitzer | Heavy Armor | 3 — Destroys 2 layers | 0 to 1 layers: (900 direct, +0 penetration, +187.5 splash) against 1000 `HitPoints` = 0.9 to 1.0875, rounded down (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide) | Not comparable |
| Submunitions Incendiary Howitzer | Composite Armor | Damages 1 layer | 0.45 to 0.4625 of one layer's 2000 `HitPoints` per round | Agrees |
| Submunitions Incendiary Howitzer | Automatic Anti-Air | Hard counter | howitzer4 `AntiAirHitpoints` 120, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| 162mm APHE Deckgun | Composite Armor | 4x — Destroys 3 layers | 2 to 4 layers: (4000 direct, +4000 penetration, +200 splash) against 2000 `HitPoints` = 2 to 4.1, rounded down | Agrees, inside bounds |
| 162mm APHE Deckgun | Return to Sender | Destroys active portals | `ProjectileDamage` 4000 against the portal's `HitPoints` 60 | Agrees |
| 162mm APHE Deckgun | Instant Energy Shield | 1x — Splash damage destroys instant shields | splash 200, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 4000, splash 200, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Automatic Anti-Air | Hard counter | turret250 `AntiAirHitpoints` 350, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital Firebeam Ammunition | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Firebeam Ammunition | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Firebeam Ammunition | Automatic Anti-Air | Hard counter | ofirebeam_marker `AntiAirHitpoints` 50, `CanBeShotDown` true; ofirebeam has no `AntiAirHitpoints` (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital Tractor Ammunition | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Tractor Ammunition | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Tractor Ammunition | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 0, `Impact` 50000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Orbital Tractor Ammunition | Automatic Anti-Air | Hard counter | ostrike_marker `AntiAirHitpoints` 50, `CanBeShotDown` true; otractor has no `AntiAirHitpoints` (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital BFG9000 Ammunition | Heavy Armor | 11x — Destroys 10 layers | 10 layers: (10000 direct, +0 penetration, +500 splash) against 1000 `HitPoints` = 10 to 10.5, rounded down | Agrees |
| Orbital BFG9000 Ammunition | Composite Armor | 6x — Destroys 5 layers | 5 layers: (10000 direct, +0 penetration, +500 splash) against 2000 `HitPoints` = 5 to 5.25, rounded down | Agrees |
| Orbital BFG9000 Ammunition | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 500, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Orbital BFG9000 Ammunition | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 10000, splash 500, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Orbital BFG9000 Ammunition | Pillar / Rigid Support | Requires a strong and rigid fort to tank | `ProjectileDamage` 10000, splash 500, `StructureSplashDamage` 0 against 700 `HitPoints` | Consistent |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Hard counter | oSW_marker `AntiAirHitpoints` 50, `CanBeShotDown` true; bfgproj has no `AntiAirHitpoints` (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nighthawk (B61) | Wind Turbine | Does little damage to weapons and devices | `ProjectileSplashDamage` 1 (radius 450), `ProjectileDamage` 0, `WeaponDamageBonus` 12; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nighthawk (B61) | Instant Bracing | 1x — Does little damage to structures. Main threat is kinetic DMG | splash 0.7, structure splash 168 against 150 `HitPoints`: predicts destroyed | Differs |
| Nighthawk (B61) | Instant Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nighthawk (B61) | Composite Armor | 1x — Destroys hit piece | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | Differs |
| Nighthawk (B61) | Heavy Energy Shield | 1x — Bounces and detonates mid air | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| Nighthawk (B61) | Instant Armour | 1x — Damages hit piece | `ProjectileDamage` 0, splash 0.7, `StructureSplashDamage` 168 against 400 `HitPoints`: predicts survives | Agrees |
| Nighthawk (B61) | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 5e+06, `Impact` 20000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nighthawk (B61) | Automatic Anti-Air | Hard counter | nighthawkB61 `AntiAirHitpoints` 150, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |

## The rows: Splash Beamed (56)

| Weapon | Counter | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Cannon MkV | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 78, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 2010, splash 78, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Composite Armor | 1x — Destroys hit piece | `ProjectileDamage` 2010, splash 78, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts destroyed | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | 3x — Destroys 2 layers at full reload | 1 to 2 layers: 6 x (500 direct, +0 penetration, +220 splash) against 2000 `HitPoints` = 1.5 to 2.16, rounded down | Agrees, inside bounds |
| 100mm HE | Wind Turbine | Does decent damage to weapons and devices | `ProjectileSplashDamage` 165 (radius 517.5), `ProjectileDamage` 500, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| 100mm HE | Instant Bracing | 1x — Does decent damage to structures | splash 115.5, structure splash 0 against 150 `HitPoints` | Consistent |
| 100mm HE | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 165, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 100mm HE | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 500, splash 165, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 20mm Gatling | Heavy Armor | 2 — Destroys 1 layer | 50 rounds per burst; per round `ProjectileDamage` 60, splash 15.6 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Composite Armor | 2 — Destroys/damages 1 layer | 50 rounds per burst; per round `ProjectileDamage` 60, splash 15.6 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 40 `HitPoints` | Consistent |
| 20mm Gatling | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 1000 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 40 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 1000 `HitPoints` | Consistent |
| Fragminigun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 40 `HitPoints` | Consistent |
| Fragminigun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 1000 `HitPoints` | Consistent |
| Metal Shredder | Heavy Armor | 2x — Destroys/damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 132 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Pillar / Rigid Support | 2x — Destroys/damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 132 against 700 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Composite Armor | 1x — Damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 13.334, splash 132 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 13.334 against 1000 `HitPoints` | Consistent |
| Sprayer | Composite Armor | 2x — Destroys/damages 2 layers with diverging fire | 30 rounds per burst; per round `ProjectileDamage` 90, splash 120 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Sprayer | Automatic Anti-Air | Hard counter | splashautomortar `AntiAirHitpoints` 8, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Wind Turbine | Splash damage destroys weapons and devices | `ProjectileSplashDamage` 120 (radius 1150), `ProjectileDamage` 1000, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Instant Energy Shield | 1x — Splash damage destroys instant shields | splash 120, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Impulsive Rocket Launcher | Instant Bracing | 1x — Does little damage to structures | splash 60, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| Nuclear Impulsive Rocket Launcher | Automatic Anti-Air | Hard counter | splashsberocket `AntiAirHitpoints` 24, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Instant Energy Shield | 1x — Explosion destroys instant shields | splash 143, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear EMP Warhead | Wind Turbine | Does decent damage to weapons and devices | `ProjectileSplashDamage` 143 (radius 977.5), `ProjectileDamage` 300, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear EMP Warhead | Manual Anti-Air | Hard counter | splashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Automatic Anti-Air | Hard counter | splashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 96 (radius 920), `ProjectileDamage` 450, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear Howitzer | Instant Bracing | 4x — Destroys instant bracing within its explosion radius | splash 288, structure splash 0 (centre value, no falloff) against 150 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Armour | 2x — Destroys instant armour within its explosion radius | splash 720, structure splash 0 (centre value, no falloff) against 400 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Energy Shield | 1x — Destroys instant shields within its explosion radius | splash 96, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nuclear Howitzer | Pillar / Rigid Support | 1x — Can be tanked with a strong and rigid fort | `ProjectileDamage` 450 against 700 `HitPoints`, `ProjectileSplashMaxForce` 550000, `Impact` 100000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nuclear Howitzer | Manual Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Automatic Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| 162mm APHE Deckgun | Composite Armor | 4x — Destroys 3 layers | 2 to 4 layers: (4000 direct, +4000 penetration, +220 splash) against 2000 `HitPoints` = 2 to 4.11, rounded down | Agrees, inside bounds |
| 162mm APHE Deckgun | Return to Sender | Destroys active portals | `ProjectileDamage` 4000 against the portal's `HitPoints` 60 | Agrees |
| 162mm APHE Deckgun | Instant Energy Shield | 1x — Explosion destroys instant shields | splash 220, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Heavy Energy Shield | 1x — Bounces and detonates | `ProjectileDamage` 4000, splash 220, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| 162mm APHE Deckgun | Automatic Anti-Air | Hard counter | splashturret250 `AntiAirHitpoints` 350, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital BFG9000 Ammunition | Heavy Armor | 11x — Destroys 10 layers | the data has no projectile for this scheme (no projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Composite Armor | 6x — Destroys 5 layers | the data has no projectile for this scheme (no projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Instant Energy Shield | 1x — Splash DMG destroys instant shields | the data has no projectile for this scheme (no projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Heavy Energy Shield | 1x — Destroys hit piece | the data has no projectile for this scheme (no projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Pillar / Rigid Support | Requires a strong and rigid fort to tank | the data has no projectile for this scheme (no projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Hard counter | the data has no projectile for this scheme (no projectile splashbfgproj) | Not comparable |
| Nighthawk (B61) | Wind Turbine | Does little damage to weapons and devices | `ProjectileSplashDamage` 1.3 (radius 517.5), `ProjectileDamage` 0, `WeaponDamageBonus` 12; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nighthawk (B61) | Instant Bracing | 1x — Does little damage to structures. Main threat is kinetic DMG | splash 0.91, structure splash 168 against 150 `HitPoints`: predicts destroyed | Differs |
| Nighthawk (B61) | Instant Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nighthawk (B61) | Composite Armor | 1x — Destroys hit piece | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | Differs |
| Nighthawk (B61) | Heavy Energy Shield | 1x — Bounces and detonates mid air | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| Nighthawk (B61) | Instant Armour | 1x — Damages hit piece | `ProjectileDamage` 0, splash 0.91, `StructureSplashDamage` 168 against 400 `HitPoints`: predicts survives | Agrees |
| Nighthawk (B61) | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 5e+06, `Impact` 20000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nighthawk (B61) | Automatic Anti-Air | Hard counter | nighthawkB61 `AntiAirHitpoints` 150, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |

## The rows: Splash + Nuclear (40)

| Weapon | Counter | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Cannon MkV | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 144, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Heavy Energy Shield | 1x — Destroys hit piece | `ProjectileDamage` 2010, splash 144, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Composite Armor | 2x — Destroys 1 layer | 1 layers: (2010 direct, +0 penetration, +144 splash) against 2000 `HitPoints` = 1.005 to 1.077, rounded down | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | 3x — Destroys 2.5 layers at full reload | 1 to 2 layers: 6 x (500 direct, +0 penetration, +360 splash) against 2000 `HitPoints` = 1.5 to 2.58, rounded down | Agrees, inside bounds |
| 100mm HE | Wind Turbine | Explosion destroys weapons and devices | `ProjectileSplashDamage` 270 (radius 877.5), `ProjectileDamage` 500, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| 100mm HE | Instant Armour | 1x — Does decent damage to structures | splash 189, structure splash 0 against 400 `HitPoints` | Consistent |
| 100mm HE | Instant Energy Shield | 1x — Splash DMG destroys instant shields | splash 270, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 20mm Gatling | Heavy Armor | 3 — Destroys 2 layers | 50 rounds per burst; per round `ProjectileDamage` 60, splash 28.8 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Composite Armor | 2 — Destroys 1 layer | 50 rounds per burst; per round `ProjectileDamage` 60, splash 28.8 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 40 `HitPoints` | Consistent |
| 20mm Gatling | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 1000 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 40 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 1000 `HitPoints` | Consistent |
| Fragminigun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 40 `HitPoints` | Consistent |
| Fragminigun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 1000 `HitPoints` | Consistent |
| Metal Shredder | Heavy Armor | 2x — Destroys/damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 252 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Pillar / Rigid Support | 2x — Destroys/damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 252 against 700 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Composite Armor | 1x — Damages 1 layer | 6 rounds per burst; per round `ProjectileDamage` 13.334, splash 252 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 13.334 against 1000 `HitPoints` | Consistent |
| Sprayer | Automatic Anti-Air | Hard counter | nuclearsplashautomortar `AntiAirHitpoints` 8, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Wind Turbine | Splash damage destroys weapons and devices in a large radius | `ProjectileSplashDamage` 210 (radius 1950), `ProjectileDamage` 1000, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear Impulsive Rocket Launcher | Instant Energy Shield | 1x — Splash damage destroys instant shields | splash 210, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Impulsive Rocket Launcher | Instant Bracing | 1x — Does decent damage to structures | splash 105, structure splash 0 against 150 `HitPoints` | Consistent |
| Nuclear Impulsive Rocket Launcher | Automatic Anti-Air | Hard counter | nuclearsplashsberocket `AntiAirHitpoints` 24, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Heavy Energy Shield | 1x — Explosion destroys heavy shields, weapons, and devices | splash 273, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`: predicts survives | Differs |
| Nuclear EMP Warhead | Pillar / Rigid Support | Requires a strong and rigid fort to tank | `ProjectileDamage` 300, splash 273, `StructureSplashDamage` 0 against 700 `HitPoints` | Consistent |
| Nuclear EMP Warhead | Manual Anti-Air | Hard counter | nuclearsplashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Automatic Anti-Air | Hard counter | nuclearsplashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Pillar / Rigid Support | 1x — Explosion destroys pillars | splash 720, structure splash 0 (centre value, no falloff) against 700 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Manual Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Automatic Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| 162mm APHE Deckgun | Composite Armor | 4x — Destroys 3 layers | 2 to 4 layers: (4000 direct, +4000 penetration, +360 splash) against 2000 `HitPoints` = 2 to 4.18, rounded down | Agrees, inside bounds |
| 162mm APHE Deckgun | Return to Sender | Destroys active portals | `ProjectileDamage` 4000 against the portal's `HitPoints` 60 | Agrees |
| 162mm APHE Deckgun | Instant Energy Shield | 1x — Explosion destroys instant shields | splash 360, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Heavy Energy Shield | 1x — Bounces and detonates | `ProjectileDamage` 4000, splash 360, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| 162mm APHE Deckgun | Automatic Anti-Air | Hard counter | nuclearsplashturret250 `AntiAirHitpoints` 350, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital BFG9000 Ammunition | Pillar / Rigid Support | Requires a strong and rigid fort to tank | the data has no projectile for this scheme (no projectile nuclearsplashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Hard counter | the data has no projectile for this scheme (no projectile nuclearsplashbfgproj) | Not comparable |
| Nighthawk (B61) | Pillar / Rigid Support | Explosion destroys pillars | splash 2.4, structure splash 240 (centre value, no falloff) against 700 `HitPoints`: predicts survives | Differs |
| Nighthawk (B61) | Automatic Anti-Air | Hard counter | nighthawkB61 `AntiAirHitpoints` 150, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |

## The 10 rows that differ

These are limits of how simply the data was read here, not errors in the tested results. The reading above treats a blast as one number on one piece, with no fall-off over distance, no blast radius, no structural force or link strain, and no reflection. The game applies more than that, and your results from play are the judge.

- Nighthawk (B61) against Instant Bracing (Normal): splash 0.7, structure splash 168 against 150 `HitPoints`: predicts destroyed.
- Nighthawk (B61) against Composite Armor (Normal): `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives.
- Nighthawk (B61) against Heavy Energy Shield (Normal): `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- 162mm APHE Deckgun against Heavy Energy Shield (Splash Beamed): `ProjectileDamage` 4000, splash 220, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- Nighthawk (B61) against Instant Bracing (Splash Beamed): splash 0.91, structure splash 168 against 150 `HitPoints`: predicts destroyed.
- Nighthawk (B61) against Composite Armor (Splash Beamed): `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives.
- Nighthawk (B61) against Heavy Energy Shield (Splash Beamed): `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- Nuclear EMP Warhead against Heavy Energy Shield (Splash + Nuclear): splash 273, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`: predicts survives.
- 162mm APHE Deckgun against Heavy Energy Shield (Splash + Nuclear): `ProjectileDamage` 4000, splash 360, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- Nighthawk (B61) against Pillar / Rigid Support (Splash + Nuclear): splash 2.4, structure splash 240 (centre value, no falloff) against 700 `HitPoints`: predicts survives.

## Tested in the game

The differing rows originally found by IAmDestructoman (PR #1) were tried in a Forts sandbox with the mods loaded. Each row below is matched dynamically against the current `counterplay.json` — if a note is later edited, the original tested note is flagged. *(Note: the 4 `Metal Mower` / `buzzsawmetal` test drops from PR #1 are omitted here now that the chart is corrected to `Metal Shredder` / `kaotikbuzzsaw`.)*

| Weapon | Counter | Scheme | Your tested result | What the data gives | In the game | Reading |
|---|---|---|---|---|---|---|
| Nighthawk (B61) | Instant Bracing | Normal | 1x — Does little damage to structures. Main threat is kinetic DMG *(originally tested: "Does little damage to structures. Main threat is kinetic DMG")* | splash 0.7, structure splash 168 against 150 `HitPoints`: predicts destroyed | The B61 hit the piece. Right after the hit the piece had lost only 0.5% of its health. One frame later it broke from structural stress, together with the other links of the test fort (58 links in all). | The hit itself did almost no damage, as the data's small numbers say; the piece was destroyed by the blast's structural force, which also broke the whole small test fort. So the data's "destroyed" holds for the outcome, not for the reason. Your note (little damage to structures) does not match this result and we do not know why. Whether a larger or stiffer fort than the test fort would hold was not tested. Listed as unexplained. |
| Nighthawk (B61) | Instant Bracing | Splash Beamed | 1x — Does little damage to structures. Main threat is kinetic DMG *(originally tested: "Does little damage to structures. Main threat is kinetic DMG")* | splash 0.91, structure splash 168 against 150 `HitPoints`: predicts destroyed | The Splash Beamed B61 hit the piece. Right after the hit the piece had lost only 0.6% of its health. One frame later it broke from structural stress, together with the other links of the test fort (61 links in all). | The hit itself did almost no damage, as the data's small numbers say; the piece was destroyed by the blast's structural force, which also broke the whole small test fort. So the data's "destroyed" holds for the outcome, not for the reason. Your note (little damage to structures) does not match this result and we do not know why. Whether a larger or stiffer fort than the test fort would hold was not tested. Listed as unexplained. |
| Nighthawk (B61) | Composite Armor | Normal | 1x — Destroys hit piece *(originally tested: "Destroys hit piece")* | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | The B61 hit the piece. Right after the hit the piece had lost only 0.1% of its health. One frame later it broke from structural stress, together with the other links of the test fort (61 links in all). | The data's "survives" compares the splash damage with the piece's hit points, and the game agrees on that point (the hit took almost nothing). The piece was destroyed anyway by the blast's structural force, which matches your note (destroys hit piece). Explained: the reading of the data has no structural force (see Limits). |
| Nighthawk (B61) | Composite Armor | Splash Beamed | 1x — Destroys hit piece *(originally tested: "Destroys hit piece")* | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | The Splash Beamed B61 hit the piece. Right after the hit the piece had lost only 0.1% of its health. One frame later it broke from structural stress, together with the other links of the test fort (61 links in all). | The data's "survives" compares the splash damage with the piece's hit points, and the game agrees on that point (the hit took almost nothing). The piece was destroyed anyway by the blast's structural force, which matches your note (destroys hit piece). Explained: the reading of the data has no structural force (see Limits). |
| Nighthawk (B61) | Heavy Energy Shield | Normal | 1x — Bounces and detonates mid air *(originally tested: "Bounces and detonates mid air")* | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The B61 hit the shield and the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the bomb went back up and burst 6 frames later, about 20 units above the piece. The burst then broke 65 other links of the test fort. | Matches your note (bounces and detonates mid air) and the data's "destroyed": the shield was destroyed by the hit and the bomb still bounced. The data does not say whether it reflects; in this test it did, at the speed of this test (about 1,190 units per second at the hit, from a drop of 800 units). Other speeds were not tested. |
| Nighthawk (B61) | Heavy Energy Shield | Splash Beamed | 1x — Bounces and detonates mid air *(originally tested: "Bounces and detonates mid air")* | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The Splash Beamed B61 hit the shield and the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the bomb went back up and burst 6 frames later, about 20 units above the piece. The burst then broke 64 other links of the test fort. | Matches your note (bounces and detonates mid air) and the data's "destroyed": the shield was destroyed by the hit and the bomb still bounced. The data does not say whether it reflects; in this test it did, at the speed of this test (about 1,190 units per second at the hit, from a drop of 800 units). Other speeds were not tested. |
| Nighthawk (B61) | Pillar / Rigid Support | Splash + Nuclear | Explosion destroys pillars | splash 2.4, structure splash 240 (centre value, no falloff) against 700 `HitPoints`: predicts survives | The Splash + Nuclear B61 touched the pillar (the game reports this hit as a hit on a device, not on a link). Right after the hit the piece had lost only 0.3% of its health. One frame later it broke from structural stress, together with the other links of the test fort (66 links in all). | Matches your note (explosion destroys pillars) in the outcome. The data's "survives" compares 240 with the pillar's 700 hit points and the hit's damage was small in the game too; the pillar was destroyed by the blast's structural force. A plain B61 on a pillar link also destroyed it in the test fort, so "can be tanked with a strong and rigid fort" is not reproduced by this small fort (a limit of the test). |
| Nuclear EMP Warhead | Heavy Energy Shield | Splash + Nuclear | 1x — Explosion destroys heavy shields, weapons, and devices *(originally tested: "Explosion destroys heavy shields, weapons, and devices")* | splash 273, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`: predicts survives | The warhead hit the shield. The shield took 300 direct damage and about 273 splash, leaving 42.7% of its health, and its state turned to disabled. One frame later it was gone, together with the other links of the test fort (63 links broken by the blast, which reaches 1,657 units). | The data's "survives" holds for the hit frame (the shield had 42.7% left), and your note (the explosion destroys heavy shields) holds for the outcome: the shield was lost one frame later with the rest of the test fort, and it was disabled by the hit first. The data reads the splash as one number on one piece and has neither the disabling nor the radius. |
| 162mm APHE Deckgun | Heavy Energy Shield | Splash Beamed | 1x — Bounces and detonates *(originally tested: "Bounces and detonates")* | `ProjectileDamage` 4000, splash 220, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The Splash Beamed shell hit the shield at 2,000 and at 3,000 units per second and each time the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the shell went back up and burst 6 frames later, about 72 units above the piece at 2,000 and about 96 at 3,000. The burst broke 24 (2,000) and 23 (3,000) other links of the test fort. | Matches your note (bounces and detonates) and the data's "destroyed": the shield was destroyed and the shell still bounced. The data leaves open whether it reflects; at the two speeds the weapon can fire (its minimum and maximum) it did. |
| 162mm APHE Deckgun | Heavy Energy Shield | Splash + Nuclear | 1x — Bounces and detonates *(originally tested: "Bounces and detonates")* | `ProjectileDamage` 4000, splash 360, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The Splash + Nuclear shell hit the shield at 2,000 and at 3,000 units per second and each time the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the shell went back up and burst 6 frames later, about 72 units above the piece at 2,000 and about 96 at 3,000. The burst broke 66 (2,000) and 64 (3,000) other links of the test fort. | Matches your note (bounces and detonates) and the data's "destroyed": the shield was destroyed and the shell still bounced. The data leaves open whether it reflects; at the two speeds the weapon can fire (its minimum and maximum) it did. |

**Which mods define the Deckgun and the B61.** With **Alex Extra Upgrades [Dev Patch 120]** and **AEU: Super Weapons** loaded, the game lists the 162mm Deckgun (`turret250mm`), the Nuclear Howitzer, the Nuclear Beam, and the B61 ammunition (`ammo_nighthawkSW`) among the device types, although its log shows the line 369 error of Super Weapons' `weapons/weapon_list.lua` (`howitzerflak` not found). Four of the B61 cases were run on both Patch 119 and Dev Patch 120 stacks and gave the same numbers.

## Patch 119 and Dev Patch 120

Of the 199 rows, 97 give the same numbers and verdict with Patch 119, 25 differ in a number (3 of them in the verdict), and 77 are for items that Patch 119 names differently or does not have, so they are not compared. Dev Patch 120 changes damage values and `DamageMultiplier` lists (for example the Nuclear Howitzer inherits `Splash` x7.5 against Instant Armour, Heavy Armor and Pillar via `CopyDamageMultipliers`).

| Weapon | Counter | Scheme | Your tested result | Dev Patch 120 | Patch 119 |
|---|---|---|---|---|---|
| Nuclear Howitzer | Instant Armour | Normal | 2x — Destroys instant armour within its explosion radius | Agrees | Differs |
| Nuclear Howitzer | Instant Armour | Splash Beamed | 2x — Destroys instant armour within its explosion radius | Agrees | Differs |
| Nuclear Howitzer | Pillar / Rigid Support | Splash + Nuclear | 1x — Explosion destroys pillars | Agrees | Differs |

## Entries the data cannot speak to

These are about play (reflection, absorption, decoys, smoke, magnets), not a field of the data. They are listed, not guessed:

| Counter | Entries | Charts |
|---|---:|---|
| Energy Absorber | 59 | 27 charts |
| Return to Sender | 60 | 30 charts |
| Decoy Ammunition | 3 | Nuclear EMP Warhead |
| Missile Returning Smoke Bombs | 3 | Nuclear EMP Warhead |
| Magna Dropping | 3 | Nuclear EMP Warhead |
| Magnet Launcher | 5 | Magnetic Loaded Howitzer, Nuclear Howitzer, Submunitions Incendiary Howitzer |

## Three Fires: values for when its counters are written

`counterplay.json` has no counter entries for Three Fires yet, so there are no tested results to compare yet. Below are the **true Three Fires** (`Blacknuclearsplash*`) projectile values read from **AEU: Extra Blackfirebeam** (Workshop 3607511060, ItemVersion 173) — ready for when you fill out Three Fires counters in `edit_guides.py`.

> **Correction from PR #1:** `Black<saveName>` is the **Blackfirebeam-only** conversion (it copies `nuclearsplash` with Splash x1.1 and Radius x1.2). The actual **Three Fires** (Splash + Nuclear + Blackfirebeam) projectile generated in `scripts/ProjectilesVersionFonctions.lua` (lines 391-481) is **`Blacknuclearsplash<saveName>`**, which stacks on top of `Black*` for **Splash = `nuclearsplash` x 1.452** (`1.1 * 1.1 * 1.2`), **Radius = `nuclearsplash` x 1.728** (`1.2^3`), and **Force = `nuclearsplash` x 1.2** (plus per-weapon overrides below).

| Weapon | True Three Fires Projectile | `Black*` Only (for comparison) | Direct | Pen | Three Fires Splash (radius) | Force | `DestroyShields` |
|---|---|---|---:|---:|---|---:|---|
| Ultraconcentrated Laser | `Blacknuclearsplashlaseroneshot` | `Blacklaseroneshot` (2.64 / 421.2) | 400 | 0 | 3.4848 (606.528) | 480000 | false |
| R.A.P.P.E.R | `Blacknuclearsplashrappersniper` | `Blackrappersniper` (132 / 156) | 50 | 5000 | 174.24 (224.64) | 480000 | false |
| Scrapper | `Blacknuclearsplashscrapper` | `Blackscrapper` (105.6 / 538.2) | 700 | 0 | 139.392 (775.008) | 480000 | true |
| Cannon MkV | `Blacknuclearsplashcannon4` | `Blackcannon4` (158.4 / 842.4) | 2010 | 0 | 209.088 (1213.056) | 480000 | true |
| HEPF Cannon | `Blacknuclearsplashcannon3` | `Blackcannon3` (158.4 / 538.2) | 450 | 0 | 209.088 (775.008) | 480000 | true |
| AP (Amour Piercing) Cannon | `Blacknuclearsplashcannon2` | `Blackcannon2` (79.2 / 538.2) | 450 | 1600 | 104.544 (775.008) | 480000 | true |
| Cannon MkII | `Blacknuclearsplashcannon_1` | `Blackcannon_1` (105.6 / 702) | 850 | 0 | 139.392 (1010.88) | 480000 | true |
| 100mm Autoreloaded Cannon | `Blacknuclearsplash150mm` | `Black150mm` (396 / 585) | 500 | 0 | 52.272 (842.4) | 480000 | true |
| 100mm HE | `Blacknuclearsplashcannon20mmoneshot` | `Blackcannon20mmoneshot` (297 / 1053) | 500 | 0 | 392.04 (1516.32) | 480000 | true |
| 20mm Gatling | `Blacknuclearsplashcannon20mm4` | `Blackcannon20mm4` (31.68 / 315.9) | 60 | 0 | 41.8176 (454.896) | 480000 | false |
| 30mm Pintashot Cannon | `Blacknuclearsplashcannon20mm3` | `Blackcannon20mm3` (52.8 / 315.9) | 120 | 0 | 69.696 (454.896) | 480000 | false |
| 20mm Preloaded Cannon | `Blacknuclearsplashcannon20mm2` | `Blackcannon20mm2` (52.8 / 315.9) | 100 | 0 | 69.696 (454.896) | 480000 | false |
| 20mm Cannon Extended Cap | `Blacknuclearsplashcannon20mm1` | `Blackcannon20mm1` (52.8 / 280.8) | 100 | 0 | 69.696 (404.352) | 480000 | false |
| Huge Caliber Shotgun | `Blacknuclearsplashhugecshotgun` | `Blackhugecshotgun` (66 / 234) | 90 | 451 | 87.12 (336.96) | 480000 | false |
| Fragminigun | `Blacknuclearsplashminigunii` | `Blackminigunii` (132 / 156) | 50 | 0 | 174.24 (224.64) | 480000 | false |
| Metal Shredder | `Blacknuclearsplashexplosivebuzzsaw` | `Blackexplosivebuzzsaw` (277.2 / 514.8) | 13.334 | 0 | 365.904 (741.312) | 480000 | false |
| Sprayer | `Blacknuclearsplashautomortar` | `Blackautomortar` (231 / 409.5) | 90 | 0 | 304.92 (589.68) | 480000 | false |
| Nuclear Impulsive Rocket Launcher | `Blacknuclearsplashsberocket` | `Blacksberocket` (231 / 2340) | 1000 | 0 | 234.5538 (1684.8) | 480000 | false |
| Nuclear EMP Warhead | `Blacknuclearsplashmissileh2` | `Blackmissileh2` (300.3 / 1989) | 300 | 0 | 396.396 (2864.16) | 2.6e+06 | false |
| Nuclear Howitzer | `Blacknuclearsplashschowiz` | `Blackschowiz` (211.2 / 1872) | 450 | 0 | 278.784 (2695.68) | 1.3e+06 | true |
| Magnetic Loaded Howitzer | `Blacknuclearsplashhowitzermag` | `Blackhowitzermag` (105.6 / 702) | 1700 | 0 | 139.392 (1010.88) | 480000 | true |
| Submunitions Incendiary Howitzer | `Blacknuclearsplashhowitzer4` | `Blackhowitzer4` (66 / 936) | 900 | 0 | 87.12 (1347.84) | 480000 | true |
| 162mm APHE Deckgun | `Blacknuclearsplashturret250` | `Blackturret250` (396 / 702) | 4000 | 4000 | 522.72 (1010.88) | 480000 | true |
| Orbital BFG9000 Ammunition | `Blacknuclearbfgproj` | `Blackbfgproj` (825 / 1800) | 10000 | 0 | 1179.75 (2808) | 5000000 | true |
| Nighthawk (B61) | `BlacknuclearsplashB61` | `BlackB61` (2.64 / 1053) | 0 | 0 | 3.4848 (1516.32) | 1.2e+07 | true |
| Flashbang | `Blacknuclearsplashflash` | `Blackflash` (66 / 156) | 0 | 0 | 87.12 (224.64) | 480000 | false |

### Nuclear Howitzer Three Fires (`Blacknuclearsplashschowiz`) — AA Upgrade Stages

Contrary to PR #1 (which checked only the main `MakeBlackVersion` loop), **Nuclear Howitzer DOES have a Three Fires projectile!** In `3607511060/weapons/projectile_list.lua` (lines 307-331, 389-397, 526, and 534-620), `nuclearhowiz.Effects.Age.t10` converts the shell in flight into `schowiz` (which does not contain the word `nuclear`), so `MakeSplashVersion`, `MakeNuclearVersion`, and `MakeBlackVersion` all run on it — creating `Blacknuclearsplashschowiz`. Even worse for defenders: **shooting it with Anti-Air upgrades it through 3 escalating `superhowiz` stages instead of killing it:**

| Stage | Projectile | Direct | Splash | Radius | Force | AA HP | Notes |
|---|---|---:|---:|---:|---:|---:|---|
| Base (0 AA hits) | `Blacknuclearsplashschowiz` | 450 | 278.784 | 2695.68 | 1320000 | 2000 | Attracts magnetic projectiles (FieldType 2, R=15000, Strength=100000); laser AA mult 0, while `Impact['laser']` triggers `BOOM`. |
| Stage 1 (1 AA hit) | `blacknuclearsplashsuperhowiz` | 495 | 306.662 | 2830.46 | 1320000 | 2400 | x1.05 radius, x1.1 splash, x1.1 direct, x1.2 AA HP. |
| Stage 2 (2 AA hits) | `blacknuclearsplashsuperhowizi` | 643.5 | 398.661 | 3113.51 | 1320000 | 5760 | x1.1 radius, x1.3 splash, x1.3 direct, x2.4 AA HP; **immune to bullet AA**. |
| Stage 3 (3 AA hits) | `blacknuclearsplashsuperhowizii` | 965.25 | 597.992 | 4047.56 | 5016000 | 2400 | x1.3 radius, x1.5 splash, x1.5 direct, x3.8 force; `MagneticModifierEnemy = 0`, `FieldType = 0`, `Impact = H2Explode`. |

### Special per-weapon Three Fires overrides

- **R.A.P.P.E.R:** Sets `Effects.Impact = { ['default'] = BlackDomain }` (creates a Black Domain on impact).
- **100mm Autoreloaded Cannon:** Extra Blackfirebeam line 757 multiplies `Blacknuclearsplash150mm.ProjectileSplashDamage` by `0.1` (`52.272`, down from `522.72`).
- **Nuclear Impulsive Rocket Launcher:** Extra Blackfirebeam lines 445-450 divide radius by `2`, splash by `1.3`, force by `2`, and spawn 8 `seb_splash_bullet` on impact.
- **Nuclear EMP Warhead:** Sets `Effects.Impact['default'] = H2Explode`.
- **Nuclear Howitzer:** Shooting `Blacknuclearsplashschowiz` with AA **upgrades** it through 3 escalating `superhowiz` stages instead of destroying it!
- **Orbital BFG9000 Ammunition:** No `splashbfgproj` exists; Three Fires uses `Blacknuclearbfgproj` (spawns 12 `blackspy`, `weapon` Splash x2, Force x2.5).
- **Flashbang:** Sets `EMPRadius = 0`, `EnemyCanTeleport = false`, spawns `blockbuildflash2`.

### Three Fires material multipliers (not x1)

| Weapon | Multipliers against the guide's materials (not x1) |
|---|---|
| Ultraconcentrated Laser | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| R.A.P.P.E.R | Heavy Armor Direct x7; Instant Bracing Direct x1.3; Instant Armour Direct x3; Composite Armor Splash x0.8 |
| Scrapper | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| Cannon MkV | Instant Bracing Direct x1.3; Instant Armour Direct x1.3; Composite Armor Splash x0.8 |
| HEPF Cannon | Instant Bracing Direct x1.3, Splash x0.8; Instant Armour Direct x1.3, Splash x0.8; Composite Armor Splash x0.8 |
| AP (Amour Piercing) Cannon | Instant Bracing Direct x1.3, Splash x0.8; Instant Armour Direct x1.3, Splash x0.8; Composite Armor Splash x0.8 |
| Cannon MkII | Instant Bracing Direct x1.3, Splash x0.8; Instant Armour Direct x1.3, Splash x0.8; Composite Armor Splash x0.8 |
| 100mm Autoreloaded Cannon | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| 100mm HE | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| 20mm Gatling | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| 30mm Pintashot Cannon | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| 20mm Preloaded Cannon | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| 20mm Cannon Extended Cap | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| Huge Caliber Shotgun | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| Fragminigun | Instant Bracing Direct x1.3; Instant Armour Direct x1.3; Composite Armor Splash x0.8 |
| Metal Shredder | Heavy Armor Direct x2; Instant Bracing Direct x15.2, Splash x0.7; Instant Armour Direct x2, Splash x0.7; Pillar / Rigid Support Direct x2; Composite Armor Splash x0.8 |
| Sprayer | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| Nuclear Impulsive Rocket Launcher | Instant Bracing Direct x1.3, Splash x0.5; Instant Armour Direct x1.3, Splash x0.5; Composite Armor Splash x0.8 |
| Nuclear EMP Warhead | Instant Bracing Direct x1.3, Splash x0.5; Instant Armour Direct x1.3, Splash x0.5; Composite Armor Splash x0.8 |
| Nuclear Howitzer | Heavy Armor Splash x7.5; Instant Bracing Direct x1.3, Splash x3; Instant Armour Direct x1.3, Splash x7.5; Pillar / Rigid Support Splash x7.5; Composite Armor Splash x0.8 |
| Magnetic Loaded Howitzer | Heavy Armor Splash x7.5; Instant Bracing Direct x1.3, Splash x3; Instant Armour Direct x1.3, Splash x7.5; Pillar / Rigid Support Splash x7.5; Composite Armor Splash x0.8 |
| Submunitions Incendiary Howitzer | Heavy Armor Splash x7.5; Instant Bracing Direct x1.3, Splash x3; Instant Armour Direct x1.3, Splash x7.5; Pillar / Rigid Support Splash x7.5; Composite Armor Splash x0.8 |
| 162mm APHE Deckgun | Composite Armor Splash x0.8 |
| Orbital BFG9000 Ammunition | `weapon` Splash x2 |
| Nighthawk (B61) | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7; Composite Armor Splash x0.8 |
| Flashbang | Composite Armor Splash x0.8 |

No Three Fires projectile exists in the data for these beams: Hydraconcentrated Laser, Orbital Firebeam Ammunition, Orbital Tractor Ammunition, Terrabeamomutron 2000, Ultramagnetic Traction Beam. `MakeBlackVersion` (line 526 of `3607511060/weapons/projectile_list.lua`) skips beams and projectiles with `dlc2_orbital` set.

## Mod labels

All 31 weapon charts in `counterplay.json` match their verified mod source label in `mod_data_snapshot.json` (including the 12 labels fixed in PR #1: **Orbital BFG9000 Ammunition** & **Nighthawk (B61)** -> `AEU: Super Weapons`, and the 10 Dev Patch 120 renamed items -> `AEU (Dev Patch 120)`).

## Things noticed in the data

- **AEU: Super Weapons** `weapons/weapon_list.lua` line 369 calls `FindWeapon("howitzerflak").CompatibleGroupTypes`. Dev Patch 120's `weapons/weapon_list.lua` does not define `howitzerflak` (Patch 119's does), causing a Lua error in the log when both mods are loaded (the Deckgun, Nuclear Beam, and B61 ammunition still appear in the game's device list).
- **Dev Patch 120** `scripts/alex_projectiles_utility.lua` line 779: `CopyDamageMultipliers` sets `projto.DamageMultiplier = projfrom.DamageMultiplier` (shared table reference, not a deep copy). Adding `Splash` x7.5 entries to `howitzermag` therefore leaks those multipliers back onto `howitzer4`, `howitzer`, and `nuclearhowiz` — explaining why Nuclear Howitzer's Instant Armour and Pillar rows change between Patch 119 and Dev Patch 120.
- **`splashbfgproj` does not exist:** the Orbital BFG9000 has no Splash Beamed or Splash + Nuclear projectile variant, though Extra Blackfirebeam explicitly defines `Blacknuclearbfgproj` (via `BlacknuclearoSW_marker`).
- **Extra Blackfirebeam `nuclearhowiz` -> `schowiz` quirk:** line 403 calls `MakeNuclearVersion("newhowiz")` (a typo for `"schowiz"`), which is harmlessly papered over by the generic loop at lines 477-500 calling `MakeNuclearVersion("schowiz")`. Also note `MakeBlackVersion` multiplies `ProjectileSplashDamageMaxForce` on lines 101 & 313, whereas line 397 multiplies `ProjectileSplashMaxForce` — that is why `Blacknuclearsplashschowiz` gets Force `1,320,000` (`1,100,000 * 1.2`) rather than `1,452,000`.

## Limits

- The data holds values, not the game's rules; the arithmetic above is a plain reading of those values, not how the game itself resolves a hit.
- Layer counts are given as a range, because the data does not say how penetration and splash add in the game.
- A blast is one number on one piece at its centre: no fall-off, radius, structural force or link strain.
- The tested results come from play and are the reference. Counters that depend on play (Anti-Air, reflection, Energy Absorber, Return to Sender, Decoy Ammunition, smoke, magnets) are not in the data.
- Sandbox tests drop one projectile on a small 31-node test fort and read the first seconds after the hit; larger/stiffer forts may behave differently.
- Snapshot data is offline-cached in `guides/mod_data_snapshot.json`; update the snapshot if a future mod patch alters weapon stats or multipliers.

Original data check prepared with [forts-tools](https://forts-tools.com) — now dynamically rebuilt from `guides/counterplay.json` on every edit (no calculators were harmed, though several test forts were atomized by B61s and one Three Fires Nuclear Howitzer got angrier every time AA shot it).
