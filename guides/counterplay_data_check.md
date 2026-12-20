# A Lesson on AEU Counterplay - Data Check

A cross-check of 211 entries of the tested results in [`counterplay.json`](counterplay.json) against the
weapon and material values in the mods' own data files, covering all 31 weapon charts and the Normal,
Splash Beamed and Splash + Nuclear schemes. Your tested results are the reference: this page does not
change any of them, and where the data and a test differ, the test is the one to trust (see Limits).
Use any of this however you like, or not at all.

## Scope

- Checked: every entry of every chart that is about a material (Heavy Armor, Composite Armor, Instant
  and Heavy Energy Shield, Instant Bracing, Instant Armour, Pillar), the Wind Turbine entries, the
  Return to Sender entry about active portals, and, for the anti-air entries, whether the data lets the
  projectile be shot down. A row is one entry of a chart against one weapon item.
- Game and mods: Forts 1.40.0 (build r23208) with **Alex Extra Upgrades [Dev Patch 120]** (Workshop 3740891685)
  and **AEU: Super Weapons** (Workshop 2447980297) loaded over the base game. Your chart names are the
  Dev Patch 120 names, so it is the reference. Every row was read again with **Alex Extra Upgrades**
  Patch 119 (Workshop 2189600200); the rows that change are listed under "Patch 119 and Dev Patch 120".
- Not checked: 139 entries about play, not data (Energy Absorber, Return to Sender, Decoy
  Ammunition, Missile Returning Smoke Bombs, Magna Dropping, Magnet Launcher). They are listed under
  "Entries the data cannot speak to".
- Three Fires: `counterplay.json` has no counter entries for it yet (its page is a layout template), so there
  are no tested results and no verdicts. Its projectile values are listed under "Three Fires: values for
  when its counters are written".

## Result

| Verdict | Normal | Splash Beamed | Splash + Nuclear | All |
|---|---:|---:|---:|---:|
| Agrees | 35 | 15 | 9 | 59 |
| Agrees, inside the bounds the data allows | 5 | 2 | 2 | 9 |
| Consistent (the data gives no number to compare) | 30 | 14 | 12 | 56 |
| Differs (a limit of this check, see below) | 3 | 6 | 5 | 14 |
| Not comparable (depends on the whole fort, on rounds fired, or on play) | 34 | 23 | 16 | 73 |
| Rows checked | 107 | 60 | 44 | 211 |

## How the values were read

Every number below is a field in the mods' Lua, so anyone with the mods can read it in the `.lua` files.
Where a mod copies a base-game definition (for example the B61 bomb copies the base game's `paveway`),
the field is the base game's value.

- The weapon's projectile gives `ProjectileDamage` (direct), `PenetrationDamage`, `ProjectileSplashDamage`,
  `StructureSplashDamage`, `DestroyShields`, `DeflectedByShields` and `ProjectileType`. The projectile's
  `DamageMultiplier` entry for the material (`Direct` or `Splash`) is applied when it has one; when a
  projectile lists a material more than once, the last entry that sets the field is used. The `Splash`
  multiplier is applied to `StructureSplashDamage` as well, which is an assumption.
- Splash Beamed and Splash + Nuclear use the projectile variants the mods generate: `splash` in front of the
  projectile's name (for example `splashturret250`), and `nuclearsplash` in front for Splash + Nuclear
  (`splash` in front where the projectile is already a nuclear one, as `nuclearhowiz`). The Orbital BFG9000
  has no variant, so its Splash Beamed and Splash + Nuclear rows are not comparable.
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

- Layers = rounds x damage / `HitPoints`. Rounds is 1, except the 100mm Autoreloaded Cannon at full reload
  (`ReloadBank` `Max` = 6). The low end counts `ProjectileDamage` only; the high end adds `PenetrationDamage`
  and `ProjectileSplashDamage`. Both are shown because the data does not say how the game adds them.
  "Destroys" counts are compared after rounding down, "Destroys/damages" counts after rounding up. A count
  above what one round reaches is not comparable (it takes several rounds and the guide does not say how many);
  a count equal to the number of layers built is a minimum.
- Weapons that fire a burst of rounds are not compared on layer counts: how many rounds of the burst hit is
  not in the data. Beams are not compared on hit-piece or layer counts: a beam damages a piece over the time
  it stays on it.
- Shields count as destroyed when the projectile has `DestroyShields` set or its damage is at least the
  shield's `HitPoints`. A hard counter on a shield is read as consistent when the projectile has
  `DeflectedByShields` set and `DestroyShields` not set, or is a beam and the shield has `ReflectsBeams`.
- Splash rows compare one piece at the centre of the blast with the material's `HitPoints`.
- Wind Turbine: the mods' own turbine levels have `HitPoints` 125, 150, 200;
  the base game's own turbine is not in the data tables. "Little damage" is consistent when the splash is below
  the lowest of those, "destroys" when it reaches the highest; otherwise the row is not comparable.
- Anti-air rows only say whether the projectile has `AntiAirHitpoints` and `CanBeShotDown`; whether
  anti-air is the counter is play.

## The rows: Normal (107)

| Weapon | Counter | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Terrabeamomutron 2000 | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Terrabeamomutron 2000 | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Ultraconcentrated Laser | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 400 against 40 `HitPoints` | Consistent |
| Ultraconcentrated Laser | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 400 against 1000 `HitPoints` | Consistent |
| Hydraconcentrated Laser | Instant Energy Shield | Destroys hit piece | `ProjectileDamage` 0.19 per tick (a beam damages a piece over the time it stays on it, which is not in the data) | Not comparable |
| Hydraconcentrated Laser | Heavy Energy Shield | Damages hit piece | `ProjectileDamage` 2 per tick (a beam damages a piece over the time it stays on it, which is not in the data) | Not comparable |
| Ultramagnetic Traction Beam | Pillar / Rigid Support | Can be tanked with a strong and rigid base | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 0, `Impact` 0 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Ultramagnetic Traction Beam | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Ultramagnetic Traction Beam | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Cannon MkV | Instant Energy Shield | Splash DMG destroys instant shields | splash 60, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 2010, splash 60, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Composite Armor | Destroys hit piece | `ProjectileDamage` 2010, splash 60, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts destroyed | Agrees |
| HEPF Cannon | Instant Bracing | Does very little damage to structures | splash 48, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| HEPF Cannon | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 60 (radius 230), `ProjectileDamage` 450, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| HEPF Cannon | Instant Energy Shield | Splash DMG destroys instant shields | splash 60, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| HEPF Cannon | Heavy Energy Shield | Splash DMG destroys heavy shields | splash 60, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| AP (Amour Piercing) Cannon | Instant Energy Shield | Destroys hit piece | `ProjectileDamage` 450, splash 30, `StructureSplashDamage` 0 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| AP (Amour Piercing) Cannon | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 450, splash 30, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| AP (Amour Piercing) Cannon | Heavy Armor | Penetrates 1 layer (2 built) | 0 to 2 layers: (450 direct, +1600 penetration, +30 splash) against 1000 `HitPoints` = 0.45 to 2.08, rounded down | Agrees, inside bounds |
| AP (Amour Piercing) Cannon | Composite Armor | Damages hit piece | `ProjectileDamage` 450, splash 30, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts survives | Agrees |
| Cannon MkII | Instant Energy Shield | Destroys hit piece | `ProjectileDamage` 850, splash 40, `StructureSplashDamage` 0 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkII | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 850, splash 40, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkII | Heavy Armor | Damages hit piece | `ProjectileDamage` 850, splash 40, `StructureSplashDamage` 0 against 1000 `HitPoints`: predicts survives | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | Destroys 2 layers at full reload (3 built) | 1 to 2 layers: 6 x (500 direct, +0 penetration, +200 splash) against 2000 `HitPoints` = 1.5 to 2.1, rounded down | Agrees, inside bounds |
| 100mm HE | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 150 (radius 450), `ProjectileDamage` 500, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| 100mm HE | Instant Bracing | Does little damage to structures | splash 105, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| 100mm HE | Instant Energy Shield | Splash DMG destroys instant shields | splash 150, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 100mm HE | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 500, splash 150, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 20mm Gatling | Heavy Armor | Destroys 1 layer (2 built) | 50 rounds per burst; per round `ProjectileDamage` 60, splash 12 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Composite Armor | Damages 1 layer (1 built) | 50 rounds per burst; per round `ProjectileDamage` 60, splash 12 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 40 `HitPoints` | Consistent |
| 20mm Gatling | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 1000 `HitPoints` | Consistent |
| 30mm Pintashot Cannon | Heavy Armor | Destroys 2 layers (3 built) | 0 layers: (120 direct, +0 penetration, +20 splash) against 1000 `HitPoints` = 0.12 to 0.14, rounded down (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide) | Not comparable |
| 30mm Pintashot Cannon | Composite Armor | Destroys 1 layer (2 built) | 0 layers: (120 direct, +0 penetration, +20 splash) against 2000 `HitPoints` = 0.06 to 0.07, rounded down (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide) | Not comparable |
| 30mm Pintashot Cannon | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 120 against 40 `HitPoints` | Consistent |
| 30mm Pintashot Cannon | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 120 against 1000 `HitPoints` | Consistent |
| 20mm Preloaded Cannon | Heavy Armor | Destroys 1 layer (2 built) | 3 rounds per burst; per round `ProjectileDamage` 100, splash 20 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Preloaded Cannon | Composite Armor | Damages 1 layer (1 built) | 3 rounds per burst; per round `ProjectileDamage` 100, splash 20 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Preloaded Cannon | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 40 `HitPoints` | Consistent |
| 20mm Preloaded Cannon | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 1000 `HitPoints` | Consistent |
| 20mm Cannon Extended Cap | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 40 `HitPoints` | Consistent |
| 20mm Cannon Extended Cap | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 100 against 1000 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 40 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 1000 `HitPoints` | Consistent |
| Fragminigun | Heavy Armor | Needs to be angled | the angle of the piece is a matter of building, not a field of the data | Not comparable |
| Fragminigun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 40 `HitPoints` | Consistent |
| Fragminigun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 1000 `HitPoints` | Consistent |
| Metal Shredder (Metal Shredder) | Heavy Armor | Destroys/damages 1 layer (1 built) | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 120 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Pillar / Rigid Support | Destroys/damages 1 layer (1 built) | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 120 against 700 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Composite Armor | Damages 1 layer (1 built) | 6 rounds per burst; per round `ProjectileDamage` 13.334, splash 120 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 13.334 against 1000 `HitPoints` | Consistent |
| Metal Shredder (Metal Mower) | Heavy Armor | Destroys/damages 1 layer (1 built) | 2 to 3 layers: (2000 direct, +0 penetration, +50 splash) against 1000 `HitPoints` = 2 to 2.05, rounded up | Agrees, inside bounds |
| Metal Shredder (Metal Mower) | Pillar / Rigid Support | Destroys/damages 1 layer (1 built) | 3 layers: (2000 direct, +0 penetration, +50 splash) against 700 `HitPoints` = 2.85714 to 2.92857, rounded up | Agrees, inside bounds |
| Metal Shredder (Metal Mower) | Composite Armor | Damages 1 layer (1 built) | 0.25 to 0.275 of one layer's 2000 `HitPoints` per round | Agrees |
| Metal Shredder (Metal Mower) | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 500 against 1000 `HitPoints` | Consistent |
| Sprayer | Composite Armor | Destroys/damages 2 layers with diverging fire (2 built) | 30 rounds per burst; per round `ProjectileDamage` 90, splash 100 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Sprayer | Automatic Anti-Air | Hard counter | automortar `AntiAirHitpoints` 8, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Wind Turbine | Splash damage destroys weapons and devices | `ProjectileSplashDamage` 100 (radius 1000), `ProjectileDamage` 1000, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Instant Energy Shield | Splash damage destroys instant shields | splash 100, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Impulsive Rocket Launcher | Instant Bracing | Does little damage to structures | splash 50, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| Nuclear Impulsive Rocket Launcher | Automatic Anti-Air | Hard counter | sberocket `AntiAirHitpoints` 24, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Instant Energy Shield | Explosion destroys instant shields | splash 130, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear EMP Warhead | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 130 (radius 850), `ProjectileDamage` 300, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| Nuclear EMP Warhead | Manual Anti-Air | Hard counter | missileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Automatic Anti-Air | Hard counter | missileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 80 (radius 800), `ProjectileDamage` 450, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear Howitzer | Instant Bracing | Destroys instant bracing within its explosion radius | splash 240, structure splash 0 (centre value, no falloff) against 150 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Armour | Destroys instant armour within its explosion radius | splash 600, structure splash 0 (centre value, no falloff) against 400 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Energy Shield | Destroys instant shields within its explosion radius | splash 80, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nuclear Howitzer | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 450 against 700 `HitPoints`, `ProjectileSplashMaxForce` 550000, `Impact` 100000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nuclear Howitzer | Manual Anti-Air | Hard counter | nuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Automatic Anti-Air | Hard counter | nuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Magnetic Loaded Howitzer | Heavy Armor | Destroys hit piece | `ProjectileDamage` 1700, splash 300, `StructureSplashDamage` 0 against 1000 `HitPoints`: predicts destroyed | Agrees |
| Magnetic Loaded Howitzer | Instant Energy Shield | Destroys hit piece | `ProjectileDamage` 1700, splash 40, `StructureSplashDamage` 0 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Magnetic Loaded Howitzer | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 1700, splash 40, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Magnetic Loaded Howitzer | Composite Armor | Damages hit piece | `ProjectileDamage` 1700, splash 40, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts survives | Agrees |
| Submunitions Incendiary Howitzer | Instant Energy Shield | Explosion destroys instant shields | splash 25, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Submunitions Incendiary Howitzer | Heavy Energy Shield | Explosion destroys heavy shields | splash 25, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Submunitions Incendiary Howitzer | Heavy Armor | Destroys 2 layers (3 built) | 0 to 1 layers: (900 direct, +0 penetration, +187.5 splash) against 1000 `HitPoints` = 0.9 to 1.0875, rounded down (the guide's count is above what one round reaches; it takes several rounds, and how many were fired is not in the guide) | Not comparable |
| Submunitions Incendiary Howitzer | Composite Armor | Damages 1 layer (1 built) | 0.45 to 0.4625 of one layer's 2000 `HitPoints` per round | Agrees |
| Submunitions Incendiary Howitzer | Automatic Anti-Air | Hard counter | howitzer4 `AntiAirHitpoints` 120, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| 162mm APHE Deckgun | Composite Armor | Destroys 3 layers (4 built) | 2 to 4 layers: (4000 direct, +4000 penetration, +200 splash) against 2000 `HitPoints` = 2 to 4.1, rounded down | Agrees, inside bounds |
| 162mm APHE Deckgun | Return to Sender | Destroys active portals | `ProjectileDamage` 4000 against the portal's `HitPoints` 60 | Agrees |
| 162mm APHE Deckgun | Instant Energy Shield | Splash damage destroys instant shields | splash 200, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 4000, splash 200, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Automatic Anti-Air | Hard counter | turret250 `AntiAirHitpoints` 350, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital Firebeam Ammunition | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Firebeam Ammunition | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Firebeam Ammunition | Automatic Anti-Air | Hard counter | ofirebeam_marker `AntiAirHitpoints` 50, `CanBeShotDown` true; ofirebeam has no `AntiAirHitpoints` (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital Tractor Ammunition | Instant Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Tractor Ammunition | Heavy Energy Shield | Hard counter | the projectile is a beam and the material has `ReflectsBeams` true | Consistent |
| Orbital Tractor Ammunition | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 0, `Impact` 50000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Orbital Tractor Ammunition | Automatic Anti-Air | Hard counter | ostrike_marker `AntiAirHitpoints` 50, `CanBeShotDown` true; otractor has no `AntiAirHitpoints` (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital BFG9000 Ammunition | Heavy Armor | Destroys 10 layers (11 built) | 10 layers: (10000 direct, +0 penetration, +500 splash) against 1000 `HitPoints` = 10 to 10.5, rounded down | Agrees |
| Orbital BFG9000 Ammunition | Composite Armor | Destroys 5 layers (6 built) | 5 layers: (10000 direct, +0 penetration, +500 splash) against 2000 `HitPoints` = 5 to 5.25, rounded down | Agrees |
| Orbital BFG9000 Ammunition | Instant Energy Shield | Splash DMG destroys instant shields | splash 500, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Orbital BFG9000 Ammunition | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 10000, splash 500, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Orbital BFG9000 Ammunition | Pillar / Rigid Support | Requires a strong and rigid fort to tank | `ProjectileDamage` 10000 against 700 `HitPoints`, `ProjectileSplashMaxForce` 1e+06, `Impact` 20000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Hard counter | oSW_marker `AntiAirHitpoints` 50, `CanBeShotDown` true; bfgproj has no `AntiAirHitpoints` (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nighthawk (B61) | Wind Turbine | Does little damage to weapons and devices | `ProjectileSplashDamage` 1 (radius 450), `ProjectileDamage` 0, `WeaponDamageBonus` 12; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nighthawk (B61) | Instant Bracing | Does little damage to structures. Main threat is kinetic DMG | splash 0.7, structure splash 168 against 150 `HitPoints`: predicts destroyed | Differs |
| Nighthawk (B61) | Instant Energy Shield | Destroys hit piece | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nighthawk (B61) | Composite Armor | Destroys hit piece | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | Differs |
| Nighthawk (B61) | Heavy Energy Shield | Bounces and detonates mid air | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| Nighthawk (B61) | Instant Armour | Damages hit piece | `ProjectileDamage` 0, splash 0.7, `StructureSplashDamage` 168 against 400 `HitPoints`: predicts survives | Agrees |
| Nighthawk (B61) | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 5e+06, `Impact` 20000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nighthawk (B61) | Automatic Anti-Air | Hard counter | nighthawkB61 `AntiAirHitpoints` 150, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |

## The rows: Splash Beamed (60)

| Weapon | Counter | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Cannon MkV | Instant Energy Shield | Splash DMG destroys instant shields | splash 78, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 2010, splash 78, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Composite Armor | Destroys hit piece | `ProjectileDamage` 2010, splash 78, `StructureSplashDamage` 0 against 2000 `HitPoints`: predicts destroyed | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | Destroys 2 layers at full reload (3 built) | 1 to 2 layers: 6 x (500 direct, +0 penetration, +220 splash) against 2000 `HitPoints` = 1.5 to 2.16, rounded down | Agrees, inside bounds |
| 100mm HE | Wind Turbine | Does decent damage to weapons and devices | `ProjectileSplashDamage` 165 (radius 517.5), `ProjectileDamage` 500, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| 100mm HE | Instant Bracing | Does decent damage to structures | splash 115.5, structure splash 0 against 150 `HitPoints` | Consistent |
| 100mm HE | Instant Energy Shield | Splash DMG destroys instant shields | splash 165, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 100mm HE | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 500, splash 165, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 20mm Gatling | Heavy Armor | Destroys 1 layer (2 built) | 50 rounds per burst; per round `ProjectileDamage` 60, splash 15.6 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Composite Armor | Destroys/damages 1 layer (2 built) | 50 rounds per burst; per round `ProjectileDamage` 60, splash 15.6 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 40 `HitPoints` | Consistent |
| 20mm Gatling | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 1000 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 40 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 1000 `HitPoints` | Consistent |
| Fragminigun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 40 `HitPoints` | Consistent |
| Fragminigun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 1000 `HitPoints` | Consistent |
| Metal Shredder (Metal Shredder) | Heavy Armor | Destroys/damages 1 layer (2 built) | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 132 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Pillar / Rigid Support | Destroys/damages 1 layer (2 built) | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 132 against 700 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Composite Armor | Damages 1 layer (1 built) | 6 rounds per burst; per round `ProjectileDamage` 13.334, splash 132 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 13.334 against 1000 `HitPoints` | Consistent |
| Metal Shredder (Metal Mower) | Heavy Armor | Destroys/damages 1 layer (2 built) | 2 to 3 layers: (2000 direct, +0 penetration, +65 splash) against 1000 `HitPoints` = 2 to 2.065, rounded up | Differs |
| Metal Shredder (Metal Mower) | Pillar / Rigid Support | Destroys/damages 1 layer (2 built) | 3 layers: (2000 direct, +0 penetration, +65 splash) against 700 `HitPoints` = 2.85714 to 2.95, rounded up | Differs |
| Metal Shredder (Metal Mower) | Composite Armor | Damages 1 layer (1 built) | 0.25 to 0.2825 of one layer's 2000 `HitPoints` per round | Agrees |
| Metal Shredder (Metal Mower) | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 500 against 1000 `HitPoints` | Consistent |
| Sprayer | Composite Armor | Destroys/damages 2 layers with diverging fire (2 built) | 30 rounds per burst; per round `ProjectileDamage` 90, splash 120 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Sprayer | Automatic Anti-Air | Hard counter | splashautomortar `AntiAirHitpoints` 8, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Wind Turbine | Splash damage destroys weapons and devices | `ProjectileSplashDamage` 120 (radius 1150), `ProjectileDamage` 1000, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 (the base game's own Wind Turbine HitPoints are not in the data tables, and the guide does not say which level was used) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Instant Energy Shield | Splash damage destroys instant shields | splash 120, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Impulsive Rocket Launcher | Instant Bracing | Does little damage to structures | splash 60, structure splash 0 against 150 `HitPoints`: predicts survives | Consistent |
| Nuclear Impulsive Rocket Launcher | Automatic Anti-Air | Hard counter | splashsberocket `AntiAirHitpoints` 24, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Instant Energy Shield | Explosion destroys instant shields | splash 143, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear EMP Warhead | Wind Turbine | Does decent damage to weapons and devices | `ProjectileSplashDamage` 143 (radius 977.5), `ProjectileDamage` 300, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear EMP Warhead | Manual Anti-Air | Hard counter | splashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Automatic Anti-Air | Hard counter | splashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Wind Turbine | Does relatively little damage to weapons and devices | `ProjectileSplashDamage` 96 (radius 920), `ProjectileDamage` 450, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear Howitzer | Instant Bracing | Destroys instant bracing within its explosion radius | splash 288, structure splash 0 (centre value, no falloff) against 150 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Armour | Destroys instant armour within its explosion radius | splash 720, structure splash 0 (centre value, no falloff) against 400 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Instant Energy Shield | Destroys instant shields within its explosion radius | splash 96, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nuclear Howitzer | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 450 against 700 `HitPoints`, `ProjectileSplashMaxForce` 550000, `Impact` 100000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nuclear Howitzer | Manual Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Automatic Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| 162mm APHE Deckgun | Composite Armor | Destroys 3 layers (4 built) | 2 to 4 layers: (4000 direct, +4000 penetration, +220 splash) against 2000 `HitPoints` = 2 to 4.11, rounded down | Agrees, inside bounds |
| 162mm APHE Deckgun | Return to Sender | Destroys active portals | `ProjectileDamage` 4000 against the portal's `HitPoints` 60 | Agrees |
| 162mm APHE Deckgun | Instant Energy Shield | Explosion destroys instant shields | splash 220, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Heavy Energy Shield | Bounces and detonates | `ProjectileDamage` 4000, splash 220, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| 162mm APHE Deckgun | Automatic Anti-Air | Hard counter | splashturret250 `AntiAirHitpoints` 350, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital BFG9000 Ammunition | Heavy Armor | Destroys 10 layers (11 built) | the data has no projectile for this scheme (projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Composite Armor | Destroys 5 layers (6 built) | the data has no projectile for this scheme (projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Instant Energy Shield | Splash DMG destroys instant shields | the data has no projectile for this scheme (projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Heavy Energy Shield | Destroys hit piece | the data has no projectile for this scheme (projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Pillar / Rigid Support | Requires a strong and rigid fort to tank | the data has no projectile for this scheme (projectile splashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Hard counter | the data has no projectile for this scheme (projectile splashbfgproj) | Not comparable |
| Nighthawk (B61) | Wind Turbine | Does little damage to weapons and devices | `ProjectileSplashDamage` 1.3 (radius 517.5), `ProjectileDamage` 0, `WeaponDamageBonus` 12; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nighthawk (B61) | Instant Bracing | Does little damage to structures. Main threat is kinetic DMG | splash 0.91, structure splash 168 against 150 `HitPoints`: predicts destroyed | Differs |
| Nighthawk (B61) | Instant Energy Shield | Destroys hit piece | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Nighthawk (B61) | Composite Armor | Destroys hit piece | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | Differs |
| Nighthawk (B61) | Heavy Energy Shield | Bounces and detonates mid air | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| Nighthawk (B61) | Instant Armour | Damages hit piece | `ProjectileDamage` 0, splash 0.91, `StructureSplashDamage` 168 against 400 `HitPoints`: predicts survives | Agrees |
| Nighthawk (B61) | Pillar / Rigid Support | Can be tanked with a strong and rigid fort | `ProjectileDamage` 0 against 700 `HitPoints`, `ProjectileSplashMaxForce` 5e+06, `Impact` 20000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nighthawk (B61) | Automatic Anti-Air | Hard counter | nighthawkB61 `AntiAirHitpoints` 150, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |

## The rows: Splash + Nuclear (44)

| Weapon | Counter | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Cannon MkV | Instant Energy Shield | Splash DMG destroys instant shields | splash 144, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Heavy Energy Shield | Destroys hit piece | `ProjectileDamage` 2010, splash 144, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| Cannon MkV | Composite Armor | Destroys 1 layer (2 built) | 1 layers: (2010 direct, +0 penetration, +144 splash) against 2000 `HitPoints` = 1.005 to 1.077, rounded down | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | Destroys 2.5 layers at full reload (3 built) | 1 to 2 layers: 6 x (500 direct, +0 penetration, +360 splash) against 2000 `HitPoints` = 1.5 to 2.58, rounded down | Agrees, inside bounds |
| 100mm HE | Wind Turbine | Explosion destroys weapons and devices | `ProjectileSplashDamage` 270 (radius 877.5), `ProjectileDamage` 500, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| 100mm HE | Instant Armour | Does decent damage to structures | splash 189, structure splash 0 against 400 `HitPoints` | Consistent |
| 100mm HE | Instant Energy Shield | Splash DMG destroys instant shields | splash 270, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 20mm Gatling | Heavy Armor | Destroys 2 layers (3 built) | 50 rounds per burst; per round `ProjectileDamage` 60, splash 28.8 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Composite Armor | Destroys 1 layer (2 built) | 50 rounds per burst; per round `ProjectileDamage` 60, splash 28.8 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| 20mm Gatling | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 40 `HitPoints` | Consistent |
| 20mm Gatling | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 60 against 1000 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 40 `HitPoints` | Consistent |
| Huge Caliber Shotgun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 90 against 1000 `HitPoints` | Consistent |
| Fragminigun | Instant Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 40 `HitPoints` | Consistent |
| Fragminigun | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 50 against 1000 `HitPoints` | Consistent |
| Metal Shredder (Metal Shredder) | Heavy Armor | Destroys/damages 1 layer (2 built) | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 252 against 1000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Pillar / Rigid Support | Destroys/damages 1 layer (2 built) | 6 rounds per burst; per round `ProjectileDamage` 26.668, splash 252 against 700 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Composite Armor | Damages 1 layer (1 built) | 6 rounds per burst; per round `ProjectileDamage` 13.334, splash 252 against 2000 `HitPoints` (how many rounds of a burst hit the piece is not in the guide or the data) | Not comparable |
| Metal Shredder (Metal Shredder) | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 13.334 against 1000 `HitPoints` | Consistent |
| Metal Shredder (Metal Mower) | Heavy Armor | Destroys/damages 1 layer (2 built) | 2 to 3 layers: (2000 direct, +0 penetration, +120 splash) against 1000 `HitPoints` = 2 to 2.12, rounded up | Differs |
| Metal Shredder (Metal Mower) | Pillar / Rigid Support | Destroys/damages 1 layer (2 built) | 3 to 4 layers: (2000 direct, +0 penetration, +120 splash) against 700 `HitPoints` = 2.85714 to 3.02857, rounded up | Differs |
| Metal Shredder (Metal Mower) | Composite Armor | Damages 1 layer (1 built) | 0.25 to 0.31 of one layer's 2000 `HitPoints` per round | Agrees |
| Metal Shredder (Metal Mower) | Heavy Energy Shield | Hard counter | `DeflectedByShields` true, `DestroyShields` false; `ProjectileDamage` 500 against 1000 `HitPoints` | Consistent |
| Sprayer | Automatic Anti-Air | Hard counter | nuclearsplashautomortar `AntiAirHitpoints` 8, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Impulsive Rocket Launcher | Wind Turbine | Splash damage destroys weapons and devices in a large radius | `ProjectileSplashDamage` 210 (radius 1950), `ProjectileDamage` 1000, `WeaponDamageBonus` None; the mods' own wind turbines have `HitPoints` 125, 150, 200 | Consistent |
| Nuclear Impulsive Rocket Launcher | Instant Energy Shield | Splash damage destroys instant shields | splash 210, structure splash 0 (centre value, no falloff) against 40 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Impulsive Rocket Launcher | Instant Bracing | Does decent damage to structures | splash 105, structure splash 0 against 150 `HitPoints` | Consistent |
| Nuclear Impulsive Rocket Launcher | Automatic Anti-Air | Hard counter | nuclearsplashsberocket `AntiAirHitpoints` 24, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Heavy Energy Shield | Explosion destroys heavy shields, weapons, and devices | splash 273, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`: predicts survives | Differs |
| Nuclear EMP Warhead | Pillar / Rigid Support | Requires a strong and rigid fort to tank | `ProjectileDamage` 300 against 700 `HitPoints`, `ProjectileSplashMaxForce` 2.2e+06, `Impact` 120000 (outcome depends on the whole fort's structure, not on one piece's HP) | Not comparable |
| Nuclear EMP Warhead | Manual Anti-Air | Hard counter | nuclearsplashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear EMP Warhead | Automatic Anti-Air | Hard counter | nuclearsplashmissileh2 `AntiAirHitpoints` 100, `CanBeShotDown` not set (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Pillar / Rigid Support | Explosion destroys pillars | splash 720, structure splash 0 (centre value, no falloff) against 700 `HitPoints`: predicts destroyed | Agrees |
| Nuclear Howitzer | Manual Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Nuclear Howitzer | Automatic Anti-Air | Hard counter | splashnuclearhowiz `AntiAirHitpoints` 1500, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| 162mm APHE Deckgun | Composite Armor | Destroys 3 layers (4 built) | 2 to 4 layers: (4000 direct, +4000 penetration, +360 splash) against 2000 `HitPoints` = 2 to 4.18, rounded down | Agrees, inside bounds |
| 162mm APHE Deckgun | Return to Sender | Destroys active portals | `ProjectileDamage` 4000 against the portal's `HitPoints` 60 | Agrees |
| 162mm APHE Deckgun | Instant Energy Shield | Explosion destroys instant shields | splash 360, structure splash 0 (centre value, no falloff) against 40 `HitPoints`, `DestroyShields` is set: predicts destroyed | Agrees |
| 162mm APHE Deckgun | Heavy Energy Shield | Bounces and detonates | `ProjectileDamage` 4000, splash 360, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | Differs |
| 162mm APHE Deckgun | Automatic Anti-Air | Hard counter | nuclearsplashturret250 `AntiAirHitpoints` 350, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |
| Orbital BFG9000 Ammunition | Pillar / Rigid Support | Requires a strong and rigid fort to tank | the data has no projectile for this scheme (no projectile nuclearsplashbfgproj) | Not comparable |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Hard counter | the data has no projectile for this scheme (no projectile nuclearsplashbfgproj) | Not comparable |
| Nighthawk (B61) | Pillar / Rigid Support | Explosion destroys pillars | splash 2.4, structure splash 240 (centre value, no falloff) against 700 `HitPoints`: predicts survives | Differs |
| Nighthawk (B61) | Automatic Anti-Air | Hard counter | nighthawkB61 `AntiAirHitpoints` 150, `CanBeShotDown` true (the data says whether the projectile can be shot down; whether anti-air is the counter is play, not data) | Not comparable |

## The 14 rows that differ

These are limits of how simply the data was read here, not errors in the tested results. The reading above
treats a blast as one number on one piece, with no fall-off over distance, no blast radius, no structural
force or link strain, and no reflection. The game applies more than that, and your results from play are
the judge. They are listed so you can see where the data alone does not explain what you observed:

- Metal Shredder (Metal Mower) against Heavy Armor (Splash Beamed): 2 to 3 layers: (2000 direct, +0 penetration, +65 splash) against 1000 `HitPoints` = 2 to 2.065, rounded up.
- Metal Shredder (Metal Mower) against Pillar / Rigid Support (Splash Beamed): 3 layers: (2000 direct, +0 penetration, +65 splash) against 700 `HitPoints` = 2.85714 to 2.95, rounded up.
- Metal Shredder (Metal Mower) against Heavy Armor (Splash + Nuclear): 2 to 3 layers: (2000 direct, +0 penetration, +120 splash) against 1000 `HitPoints` = 2 to 2.12, rounded up.
- Metal Shredder (Metal Mower) against Pillar / Rigid Support (Splash + Nuclear): 3 to 4 layers: (2000 direct, +0 penetration, +120 splash) against 700 `HitPoints` = 2.85714 to 3.02857, rounded up.
- Nuclear EMP Warhead against Heavy Energy Shield (Splash + Nuclear): splash 273, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`: predicts survives.
- 162mm APHE Deckgun against Heavy Energy Shield (Splash Beamed): `ProjectileDamage` 4000, splash 220, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- 162mm APHE Deckgun against Heavy Energy Shield (Splash + Nuclear): `ProjectileDamage` 4000, splash 360, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- Nighthawk (B61) against Instant Bracing (Normal): splash 0.7, structure splash 168 against 150 `HitPoints`: predicts destroyed.
- Nighthawk (B61) against Composite Armor (Normal): `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives.
- Nighthawk (B61) against Heavy Energy Shield (Normal): `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- Nighthawk (B61) against Instant Bracing (Splash Beamed): splash 0.91, structure splash 168 against 150 `HitPoints`: predicts destroyed.
- Nighthawk (B61) against Composite Armor (Splash Beamed): `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives.
- Nighthawk (B61) against Heavy Energy Shield (Splash Beamed): `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data.
- Nighthawk (B61) against Pillar / Rigid Support (Splash + Nuclear): splash 2.4, structure splash 240 (centre value, no falloff) against 700 `HitPoints`: predicts survives.

Each of these 14 rows was then tried in the game; "Tested in the game" below gives what the game did.

## Tested in the game

The 14 rows that differ were tried in the game, in a sandbox with the mods loaded. For each row, a projectile of its weapon was dropped onto a
link of a small test fort whose material had been changed to the row's material, and the game's own numbers were read frame by frame: the
health of the piece, what broke it, and what the projectile did. The table gives the result next to your tested result and what the data
gives. These are single drops on a small fort, not a replacement for your tests, so each reading says what the result shows and what it does not.

In short:

- Nighthawk (B61) against Instant Bracing, Composite Armor and Pillar (5 rows): the hit itself took at most 1% of the piece's health, and then the
  blast's structural force broke the piece and every other link of the small test fort within a frame. The damage numbers the data uses are small in
  the game too; what destroyed the pieces was a force the reading of the data does not have. That matches your notes for Composite Armor and
  Pillar. It does not match your note for Instant Bracing, and that stays unexplained.
- Nuclear EMP Warhead against Heavy Energy Shield (1 row): the hit took 57% of the shield's health and disabled it, and a frame later the blast
  broke it with the rest of the fort. The data's "survives" holds for the hit, and your note (destroys heavy shields) for the outcome.
- Heavy Energy Shield against the B61 and the Deckgun shells (4 rows): in every case the shield took its full 1000 hit points in the hit and was
  destroyed, the projectile still bounced and burst in the air, as you noted, and the data's "destroyed" holds too.
- Metal Mower against Heavy Armor (2 rows): one layer destroyed and the next damaged, as you noted; the data's 2 to 3 layers is not reached.
- Metal Mower against Pillar (2 rows): both layers were destroyed, which is not what you noted and is closer to the data. Unexplained.

**Which mods define the Deckgun and the B61.** With **Alex Extra Upgrades [Dev Patch 120]** and **AEU: Super Weapons** loaded, the game lists the
162mm Deckgun (`turret250mm`), the Nuclear Howitzer, the Nuclear Beam, the Metal Mower and the B61 ammunition (`ammo_nighthawkSW`) among the
device types, for both players, although its log shows the line 369 error of Super Weapons' `weapons/weapon_list.lua` and the message
`CompatibleGroupType howitzerflak of nuclearhowiz not found`; `howitzerflak` itself is not in that list. With **Alex Extra Upgrades** Patch 119
and AEU: Super Weapons the same devices are listed, `howitzerflak` is listed too, and the log has no such error. Four of the B61 cases were also run on both
stacks and gave the same numbers. So the Deckgun and B61 rows are read on the same stack as the rest of this page (Dev Patch 120 with Super
Weapons) and their results do not depend on that choice. What the error costs, for example the Nuclear Beam's prerequisite and cost lines that
come after line 369, was not tested in the game; that stays a reading of the file.

| Weapon | Counter | Scheme | Your tested result | What the data gives | In the game | Reading |
|---|---|---|---|---|---|---|
| Nighthawk (B61) | Instant Bracing | Normal | Does little damage to structures. Main threat is kinetic DMG | splash 0.7, structure splash 168 against 150 `HitPoints`: predicts destroyed | The B61 hit the piece. Right after the hit the piece had lost only 0.5% of its health. One frame later it broke from structural stress, together with the other links of the test fort (58 links in all). | The hit itself did almost no damage, as the data's small numbers say; the piece was destroyed by the blast's structural force, which also broke the whole small test fort. So the data's "destroyed" holds for the outcome, not for the reason. Your note (little damage to structures) does not match this result and we do not know why. Whether a larger or stiffer fort than the test fort would hold was not tested. Listed as unexplained. |
| Nighthawk (B61) | Instant Bracing | Splash Beamed | Does little damage to structures. Main threat is kinetic DMG | splash 0.91, structure splash 168 against 150 `HitPoints`: predicts destroyed | The Splash Beamed B61 hit the piece. Right after the hit the piece had lost only 0.6% of its health. One frame later it broke from structural stress, together with the other links of the test fort (61 links in all). | The hit itself did almost no damage, as the data's small numbers say; the piece was destroyed by the blast's structural force, which also broke the whole small test fort. So the data's "destroyed" holds for the outcome, not for the reason. Your note (little damage to structures) does not match this result and we do not know why. Whether a larger or stiffer fort than the test fort would hold was not tested. Listed as unexplained. |
| Nighthawk (B61) | Composite Armor | Normal | Destroys hit piece | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | The B61 hit the piece. Right after the hit the piece had lost only 0.1% of its health. One frame later it broke from structural stress, together with the other links of the test fort (61 links in all). | The data's "survives" compares the splash damage with the piece's hit points, and the game agrees on that point (the hit took almost nothing). The piece was destroyed anyway by the blast's structural force, which matches your note (destroys hit piece). Explained: the reading of the data has no structural force (see Limits). |
| Nighthawk (B61) | Composite Armor | Splash Beamed | Destroys hit piece | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 2000 `HitPoints`: predicts survives | The Splash Beamed B61 hit the piece. Right after the hit the piece had lost only 0.1% of its health. One frame later it broke from structural stress, together with the other links of the test fort (61 links in all). | The data's "survives" compares the splash damage with the piece's hit points, and the game agrees on that point (the hit took almost nothing). The piece was destroyed anyway by the blast's structural force, which matches your note (destroys hit piece). Explained: the reading of the data has no structural force (see Limits). |
| Nighthawk (B61) | Heavy Energy Shield | Normal | Bounces and detonates mid air | `ProjectileDamage` 0, splash 1, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The B61 hit the shield and the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the bomb went back up and burst 6 frames later, about 20 units above the piece. The burst then broke 65 other links of the test fort. | Matches your note (bounces and detonates mid air) and the data's "destroyed": the shield was destroyed by the hit and the bomb still bounced. The data does not say whether it reflects; in this test it did, at the speed of this test (about 1,190 units per second at the hit, from a drop of 800 units). Other speeds were not tested. |
| Nighthawk (B61) | Heavy Energy Shield | Splash Beamed | Bounces and detonates mid air | `ProjectileDamage` 0, splash 1.3, `StructureSplashDamage` 240 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The Splash Beamed B61 hit the shield and the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the bomb went back up and burst 6 frames later, about 20 units above the piece. The burst then broke 64 other links of the test fort. | Matches your note (bounces and detonates mid air) and the data's "destroyed": the shield was destroyed by the hit and the bomb still bounced. The data does not say whether it reflects; in this test it did, at the speed of this test (about 1,190 units per second at the hit, from a drop of 800 units). Other speeds were not tested. |
| Nighthawk (B61) | Pillar / Rigid Support | Splash + Nuclear | Explosion destroys pillars | splash 2.4, structure splash 240 (centre value, no falloff) against 700 `HitPoints`: predicts survives | The Splash + Nuclear B61 touched the pillar (the game reports this hit as a hit on a device, not on a link). Right after the hit the piece had lost only 0.3% of its health. One frame later it broke from structural stress, together with the other links of the test fort (66 links in all). | Matches your note (explosion destroys pillars) in the outcome. The data's "survives" compares 240 with the pillar's 700 hit points and the hit's damage was small in the game too; the pillar was destroyed by the blast's structural force. A plain B61 on a pillar link also destroyed it in the test fort, so "can be tanked with a strong and rigid fort" is not reproduced by this small fort (a limit of the test). |
| Nuclear EMP Warhead | Heavy Energy Shield | Splash + Nuclear | Explosion destroys heavy shields, weapons, and devices | splash 273, structure splash 0 (centre value, no falloff) against 1000 `HitPoints`: predicts survives | The warhead hit the shield. The shield took 300 direct damage and about 273 splash, leaving 42.7% of its health, and its state turned to disabled. One frame later it was gone, together with the other links of the test fort (63 links broken by the blast, which reaches 1,657 units). | The data's "survives" holds for the hit frame (the shield had 42.7% left), and your note (the explosion destroys heavy shields) holds for the outcome: the shield was lost one frame later with the rest of the test fort, and it was disabled by the hit first. The data reads the splash as one number on one piece and has neither the disabling nor the radius. |
| 162mm APHE Deckgun | Heavy Energy Shield | Splash Beamed | Bounces and detonates | `ProjectileDamage` 4000, splash 220, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The Splash Beamed shell hit the shield at 2,000 and at 3,000 units per second and each time the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the shell went back up and burst 6 frames later, about 72 units above the piece at 2,000 and about 96 at 3,000. The burst broke 24 (2,000) and 23 (3,000) other links of the test fort. | Matches your note (bounces and detonates) and the data's "destroyed": the shield was destroyed and the shell still bounced. The data leaves open whether it reflects; at the two speeds the weapon can fire (its minimum and maximum) it did. |
| 162mm APHE Deckgun | Heavy Energy Shield | Splash + Nuclear | Bounces and detonates | `ProjectileDamage` 4000, splash 360, `StructureSplashDamage` 0 against 1000 `HitPoints`, `DestroyShields` is set: predicts destroyed; whether it reflects depends on impact speed, which is not in the data | The Splash + Nuclear shell hit the shield at 2,000 and at 3,000 units per second and each time the shield took 1000 damage, its full hit points, and was destroyed in the frame of the hit. The game's shield reflection event fired, the shell went back up and burst 6 frames later, about 72 units above the piece at 2,000 and about 96 at 3,000. The burst broke 66 (2,000) and 64 (3,000) other links of the test fort. | Matches your note (bounces and detonates) and the data's "destroyed": the shield was destroyed and the shell still bounced. The data leaves open whether it reflects; at the two speeds the weapon can fire (its minimum and maximum) it did. |
| Metal Shredder (Metal Mower) | Heavy Armor | Splash Beamed | Destroys/damages 1 layer (2 built) | 2 to 3 layers: (2000 direct, +0 penetration, +65 splash) against 1000 `HitPoints` = 2 to 2.065, rounded up | The Splash Beamed Metal Mower projectile (fired at 10,000 units per second, the weapon's firing speed) passed through two Heavy Armor layers built 103 units apart. It hit the first layer for 1896 damage, which destroyed it, and the second for 791, which did not: the second layer was left with 20.9% of its health. The projectile stopped there. | Matches your note (destroys/damages 1 layer, 2 built): one layer destroyed and the next one damaged. The data's 2 to 3 layers counts the full direct damage against each layer; in the game the damage left for the second layer was lower than its 1000 hit points, because the projectile had already cut a bracing link above the first layer, gone through the first layer and cut another bracing link between the layers. The Splash Beamed and Splash + Nuclear variants gave the same numbers, since their direct damage is the same. |
| Metal Shredder (Metal Mower) | Heavy Armor | Splash + Nuclear | Destroys/damages 1 layer (2 built) | 2 to 3 layers: (2000 direct, +0 penetration, +120 splash) against 1000 `HitPoints` = 2 to 2.12, rounded up | The Splash + Nuclear Metal Mower projectile (fired at 10,000 units per second, the weapon's firing speed) passed through two Heavy Armor layers built 103 units apart. It hit the first layer for 1896 damage, which destroyed it, and the second for 791, which did not: the second layer was left with 20.9% of its health. The projectile stopped there. | Matches your note (destroys/damages 1 layer, 2 built): one layer destroyed and the next one damaged. The data's 2 to 3 layers counts the full direct damage against each layer; in the game the damage left for the second layer was lower than its 1000 hit points, because the projectile had already cut a bracing link above the first layer, gone through the first layer and cut another bracing link between the layers. The Splash Beamed and Splash + Nuclear variants gave the same numbers, since their direct damage is the same. |
| Metal Shredder (Metal Mower) | Pillar / Rigid Support | Splash Beamed | Destroys/damages 1 layer (2 built) | 3 layers: (2000 direct, +0 penetration, +65 splash) against 700 `HitPoints` = 2.85714 to 2.95, rounded up | The Splash Beamed Metal Mower projectile (fired at 10,000 units per second) passed through two Pillar layers built 103 units apart. It hit the first for 1896 damage and the second for 1091, and destroyed both. It hit 8 links in all (bracing links above, between and below the two layers) before it stopped. | Does not match your note (destroys/damages 1 layer, 2 built): in the game both of the 2 layers built were destroyed, which fits the data (3 layers or more) and not your note. The reason is not known. Inference, not tested: the layers here are 103 units apart and sit in a small fort, and the weapon's real shots arrive at other angles and in other places in a match. |
| Metal Shredder (Metal Mower) | Pillar / Rigid Support | Splash + Nuclear | Destroys/damages 1 layer (2 built) | 3 to 4 layers: (2000 direct, +0 penetration, +120 splash) against 700 `HitPoints` = 2.85714 to 3.02857, rounded up | The Splash + Nuclear Metal Mower projectile (fired at 10,000 units per second) passed through two Pillar layers built 103 units apart. It hit the first for 1896 damage and the second for 1091, and destroyed both. It hit 8 links in all (bracing links above, between and below the two layers) before it stopped. | Does not match your note (destroys/damages 1 layer, 2 built): in the game both of the 2 layers built were destroyed, which fits the data (3 layers or more) and not your note. The reason is not known. Inference, not tested: the layers here are 103 units apart and sit in a small fort, and the weapon's real shots arrive at other angles and in other places in a match. |

How it was tested:

- Forts 1.40.0 (build r23208), single player against the computer on the Abyss map, offline; no multiplayer. Each game is a fresh start.
- Mods loaded: Moonshot Weapons, Portal, High Seas and the game's other built-in packs, Alex Extra Upgrades [Dev Patch 120] (ItemVersion 16) and AEU: Super Weapons (ItemVersion 36); the files of the two Workshop items were loaded from folders. Four of the B61 cases (Instant Bracing, Heavy Energy Shield, Splash Beamed against Heavy Energy Shield, and Splash + Nuclear against Pillar) and the list of devices were also run with Alex Extra Upgrades Patch 119 (ItemVersion 136) in place of Dev Patch 120.
- The test fort is the map's own starting fort (31 nodes, on the cliff wall). The computer's building was switched off, and nothing was rebuilt during a case (checked in the 150 frames after each hit). The link under test is a link of that fort whose material was changed to the row's material (an upgrade of the existing link), and the test waited until the new material was fully built. Each game ran two cases at once, one on each of the two forts, which are about 3,700 units apart.
- The projectile is the one of the row's weapon, created directly above the piece and let fall (the bomb from 800 units up, starting at rest; the shells from 600 units up at 2,000 and at 3,000 units per second, the weapon's minimum and maximum; the Metal Mower projectile from 500 units up at 10,000 units per second, the weapon's firing speed; the warhead from 150 units up at 1,500). The Splash Beamed and Splash + Nuclear projectiles are the variants the mods make, created directly.
- The game's own numbers were read every frame: the health of the piece, what broke it (the game names the cause: projectile, splash or structural stress), the projectile's track and the shield reflection event. One frame is 1/25 of a second.

What the test does not cover:

- The test fort is small: 31 nodes. The bombs and warheads broke every link of it within a frame or two (by structural stress or by splash), so for the pieces they hit, the result is "destroyed" in every material. This says nothing about a larger or stiffer fort, which may hold where this one does not; that was not tested.
- One drop per case. The numbers are the game's, but the drop height, the starting speed and the point of impact (the middle of the piece) are the test's own choices, not what a Nighthawk, a Deckgun or a Metal Mower would produce in a match.
- The Splash Beamed and Splash + Nuclear projectiles were created directly as the variants the mods generate; the beam that makes them in play was not used. Firebird was not loaded.
- Dev Patch 120 and Super Weapons were loaded from a folder copy of the Workshop items' files. The check of which devices the game lists was also made with Patch 119 and Super Weapons; the four B61 cases run with Patch 119 gave the same numbers as with Dev Patch 120.
- The top-row link of the fort carries a weapon and its material cannot be changed, so the cases with two armour layers use the neighbouring bay, whose top-row link is free. The two layers there are 103 units apart.

## Patch 119 and Dev Patch 120

Of the 211 rows, 94 give the same numbers and verdict with Patch 119, 30 differ in a number
(3 of them in the verdict), and 87 are for items that Patch 119 names differently or does not have,
so they are not compared. Dev Patch 120 changes damage values and the `DamageMultiplier` lists, for
example the Nuclear Howitzer has `Splash` x7.5 against Instant Armour, Heavy Armor and Pillar there (see "Things
noticed in the data"). The rows
whose verdict changes:

| Weapon | Counter | Scheme | Your tested result | Dev Patch 120 | Patch 119 |
|---|---|---|---|---|---|
| Nuclear Howitzer | Instant Armour | Normal | Destroys instant armour within its explosion radius | Agrees | Differs |
| Nuclear Howitzer | Instant Armour | Splash Beamed | Destroys instant armour within its explosion radius | Agrees | Differs |
| Nuclear Howitzer | Pillar / Rigid Support | Splash + Nuclear | Explosion destroys pillars | Agrees | Differs |

## Entries the data cannot speak to

These are about play (reflection, absorption, decoys, smoke, magnets), not a field of the data. They are
listed, not guessed:

| Counter | Entries | Charts |
|---|---:|---|
| Energy Absorber | 62 | 27 charts |
| Return to Sender | 63 | 30 charts |
| Decoy Ammunition | 3 | Nuclear EMP Warhead |
| Missile Returning Smoke Bombs | 3 | Nuclear EMP Warhead |
| Magna Dropping | 3 | Nuclear EMP Warhead |
| Magnet Launcher | 5 | Magnetic Loaded Howitzer, Nuclear Howitzer, Submunitions Incendiary Howitzer |

## Three Fires: values for when its counters are written

`counterplay.json` has no counter entries for Three Fires yet, so there are no tested results to compare and this
section gives no verdicts. It lists the values each chart's Three Fires projectile has in the data, read the same way
as above, so they are at hand when the counters are written.

- Mods: Alex Extra Upgrades [Dev Patch 120], AEU: Super Weapons and **AEU: Extra Blackfirebeam** (Workshop 3607511060, ItemVersion 173) loaded over the base game.
- The Three Fires projectile is the one the Extra Blackfirebeam mod generates: `Black` in front of the weapon projectile's name,
  for example `Blackturret250`. `MakeBlackVersion` in the mod's `scripts/ProjectilesVersionFonctions.lua` (line 56) copies the `nuclearsplash` variant (the
  `nuclear` variant where there is none), then multiplies `ProjectileSplashDamage` by 1.1 and `ProjectileSplashDamageMaxRadius` by 1.2.
  (Checked on every copy of a `nuclearsplash` variant; the Orbital BFG9000 is copied from `nuclearbfgproj`, which has no splash variant.)
- The first table gives the projectile's own fields. The second gives the effective `Direct` and `Splash` multipliers against the
  guide's seven materials (the last entry that sets the field), only where they are not x1.

| Weapon | Projectile | Built from | `ProjectileDamage` | `PenetrationDamage` | `ProjectileSplashDamage` (radius) | `StructureSplashDamage` | `DestroyShields` |
|---|---|---|---:|---:|---|---:|---|
| Ultraconcentrated Laser | `Blacklaseroneshot` | `nuclearsplashlaseroneshot` | 400 | 0 | 2.64 (421.2) | 0 | false |
| R.A.P.P.E.R | `Blackrappersniper` | `nuclearsplashrappersniper` | 50 | 5000 | 132 (156) | 0 | false |
| Scrapper | `Blackscrapper` | `nuclearsplashscrapper` | 700 | 0 | 105.6 (538.2) | 0 | true |
| Cannon MkV | `Blackcannon4` | `nuclearsplashcannon4` | 2010 | 0 | 158.4 (842.4) | 0 | true |
| HEPF Cannon | `Blackcannon3` | `nuclearsplashcannon3` | 450 | 0 | 158.4 (538.2) | 0 | true |
| AP (Amour Piercing) Cannon | `Blackcannon2` | `nuclearsplashcannon2` | 450 | 1600 | 79.2 (538.2) | 0 | true |
| Cannon MkII | `Blackcannon_1` | `nuclearsplashcannon_1` | 850 | 0 | 105.6 (702) | 0 | true |
| 100mm Autoreloaded Cannon | `Black150mm` | `nuclearsplash150mm` | 500 | 0 | 396 (585) | 0 | true |
| 100mm HE | `Blackcannon20mmoneshot` | `nuclearsplashcannon20mmoneshot` | 500 | 0 | 297 (1053) | 0 | true |
| 20mm Gatling | `Blackcannon20mm4` | `nuclearsplashcannon20mm4` | 60 | 0 | 31.68 (315.9) | 0 | false |
| 30mm Pintashot Cannon | `Blackcannon20mm3` | `nuclearsplashcannon20mm3` | 120 | 0 | 52.8 (315.9) | 0 | false |
| 20mm Preloaded Cannon | `Blackcannon20mm2` | `nuclearsplashcannon20mm2` | 100 | 0 | 52.8 (315.9) | 0 | false |
| 20mm Cannon Extended Cap | `Blackcannon20mm1` | `nuclearsplashcannon20mm1` | 100 | 0 | 52.8 (280.8) | 0 | false |
| Huge Caliber Shotgun | `Blackhugecshotgun` | `nuclearsplashhugecshotgun` | 90 | 451 | 66 (234) | 0 | false |
| Fragminigun | `Blackminigunii` | `nuclearsplashminigunii` | 50 | 0 | 132 (156) | 0 | false |
| Metal Shredder (Metal Shredder) | `Blackexplosivebuzzsaw` | `nuclearsplashexplosivebuzzsaw` | 13.334 | 0 | 277.2 (514.8) | 0 | false |
| Metal Shredder (Metal Mower) | `Blackmetalcounterbuzzsaw` | `nuclearsplashmetalcounterbuzzsaw` | 500 | 0 | 132 (187.2) | 0 | false |
| Sprayer | `Blackautomortar` | `nuclearsplashautomortar` | 90 | 0 | 231 (409.5) | 0 | false |
| Nuclear Impulsive Rocket Launcher | `Blacksberocket` | `nuclearsplashsberocket` | 1000 | 0 | 231 (2340) | 0 | false |
| Nuclear EMP Warhead | `Blackmissileh2` | `nuclearsplashmissileh2` | 300 | 0 | 300.3 (1989) | 0 | false |
| Magnetic Loaded Howitzer | `Blackhowitzermag` | `nuclearsplashhowitzermag` | 1700 | 0 | 105.6 (702) | 0 | true |
| Submunitions Incendiary Howitzer | `Blackhowitzer4` | `nuclearsplashhowitzer4` | 900 | 0 | 66 (936) | 0 | true |
| 162mm APHE Deckgun | `Blackturret250` | `nuclearsplashturret250` | 4000 | 4000 | 396 (702) | 0 | true |
| Orbital BFG9000 Ammunition | `Blackbfgproj` | `nuclearbfgproj` | 10000 | 0 | 825 (1800) | 0 | true |
| Nighthawk (B61) | `BlackB61` | `nuclearsplashB61` | 0 | 0 | 2.64 (1053) | 240 | true |
| Flashbang | `Blackflash` | `nuclearsplashflash` | 0 | 0 | 66 (156) | 0 | false |

| Weapon | Multipliers against the guide's materials (not x1) |
|---|---|
| Ultraconcentrated Laser | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| R.A.P.P.E.R | Heavy Armor Direct x7; Instant Bracing Direct x1.3; Instant Armour Direct x3 |
| Scrapper | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| Cannon MkV | Instant Bracing Direct x1.3; Instant Armour Direct x1.3 |
| HEPF Cannon | Instant Bracing Direct x1.3, Splash x0.8; Instant Armour Direct x1.3, Splash x0.8 |
| AP (Amour Piercing) Cannon | Instant Bracing Direct x1.3, Splash x0.8; Instant Armour Direct x1.3, Splash x0.8 |
| Cannon MkII | Instant Bracing Direct x1.3, Splash x0.8; Instant Armour Direct x1.3, Splash x0.8 |
| 100mm Autoreloaded Cannon | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| 100mm HE | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| 20mm Gatling | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| 30mm Pintashot Cannon | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| 20mm Preloaded Cannon | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| 20mm Cannon Extended Cap | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| Huge Caliber Shotgun | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| Fragminigun | Instant Bracing Direct x1.3; Instant Armour Direct x1.3 |
| Metal Shredder (Metal Shredder) | Heavy Armor Direct x2; Instant Bracing Direct x15.2, Splash x0.7; Instant Armour Direct x2, Splash x0.7; Pillar / Rigid Support Direct x2 |
| Metal Shredder (Metal Mower) | Heavy Armor Direct x4; Instant Bracing Direct x7.2, Splash x0.7; Instant Armour Direct x4, Splash x0.7; Pillar / Rigid Support Direct x4 |
| Sprayer | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| Nuclear Impulsive Rocket Launcher | Instant Bracing Direct x1.3, Splash x0.5; Instant Armour Direct x1.3, Splash x0.5 |
| Nuclear EMP Warhead | Instant Bracing Direct x1.3, Splash x0.5; Instant Armour Direct x1.3, Splash x0.5 |
| Magnetic Loaded Howitzer | Heavy Armor Splash x7.5; Instant Bracing Direct x1.3, Splash x3; Instant Armour Direct x1.3, Splash x7.5; Pillar / Rigid Support Splash x7.5 |
| Submunitions Incendiary Howitzer | Heavy Armor Splash x7.5; Instant Bracing Direct x1.3, Splash x3; Instant Armour Direct x1.3, Splash x7.5; Pillar / Rigid Support Splash x7.5 |
| 162mm APHE Deckgun | none |
| Orbital BFG9000 Ammunition | none |
| Nighthawk (B61) | Instant Bracing Direct x1.3, Splash x0.7; Instant Armour Direct x1.3, Splash x0.7 |
| Flashbang | none |

No Three Fires projectile exists in the data for: Hydraconcentrated Laser, Nuclear Howitzer, Orbital Firebeam Ammunition, Orbital Tractor Ammunition, Terrabeamomutron 2000, Ultramagnetic Traction Beam. The mod's loop that calls `MakeBlackVersion` (line 526 of its `weapons/projectile_list.lua`) skips beams, any name that contains `nuclear`, and projectiles with `dlc2_orbital` set.

The mod makes these in an apply-mods function (`CommanderApplyModBase`) that builds effect file names from the global `path` and, at line 318 of its
`weapons/projectile_list.lua`, uses the global `nuclearhowiz` as the Nuclear Howitzer's projectile. AEU: Super Weapons' `weapons/weapon_list.lua` (line 109) assigns the weapon of
that name to the same global. The values above assume the global holds the projectile at that point and `path` is the mod's own folder; no number
in the tables depends on `path`.

## Mod labels

`counterplay.json` labels **Orbital BFG9000 Ammunition** and **Nighthawk (B61)** with
`"mod": "Alex Extra Upgrades"`. The Lua that defines them (`ammo_orbitalSW` and `bfgproj` for the BFG9000;
`ammo_nighthawkSW`, `nighthawkB61` and `B61` for the Nighthawk) is in **AEU: Super Weapons**: none of these
names occurs in any `.lua` file of Alex Extra Upgrades (Patch 119), and each occurs in AEU: Super Weapons. The
repo's own `Weapon Sprites/manifest_ammo.txt` also lists both ammunition devices as `SW`. This change sets both
labels to `AEU: Super Weapons` in `counterplay.json` and in the copy embedded in `counterplay.html` (the label
shows on the weapon card and in search).

The same check on the other charts: 10 charts labelled `Alex Extra Upgrades` have a name that only Dev
Patch 120 gives their item. The names are in each mod's `mods/language-English/weapons/strings.lua`, keyed by the
item's `SaveName`. R.A.P.P.E.R and Nuclear EMP Warhead already carry `AEU (Dev Patch 120)` (Patch 119 names them
"Rigid Amour ..." and "Semi Nuclear/EMP Warhead"). This change gives these charts the same label:

| Chart | Item (`SaveName`) | Name in Dev Patch 120 | Name in Patch 119 |
|---|---|---|---|
| HEPF Cannon | `cannoniii` | HEPF (High Explosive Proximity Fuse) Cannon | Cannon MkIV |
| AP (Amour Piercing) Cannon | `cannonii` | AP (Amour Piercing) Cannon | Cannon MkIII |
| 20mm Gatling | `cannon20mmiiii` | 20mm Gatling | 20mm Extended cap MkIV |
| 30mm Pintashot Cannon | `cannon20mmiii` | 30mm Pintashot Cannon | 20mm Extended Cap MkIII |
| 20mm Preloaded Cannon | `cannon20mmii` | 20mm Preloaded Cannon | 20mm Extended Cap MkII |
| 20mm Cannon Extended Cap | `cannon20mmi` | 20mm Cannon Extended Cap | 20mm Extended Cap |
| Metal Shredder | `kaotikbuzzsaw` | Metal Shredder | Kaotic Buzzsaw |
| Metal Shredder | `buzzsawmetal` | Metal Mower | Anti-Metal Buzzsaw |
| Nuclear Impulsive Rocket Launcher | `sberocket` | Nuclear Impulsive Rocket Launcher | Semi Nuclear/Impulsive Rocket Launcher |
| Magnetic Loaded Howitzer | `howitzermag` | Magnetic Loaded Howitzer | (no item of that name) |
| Submunitions Incendiary Howitzer | `howitzeriiii` | Submunitions Incendiary Howitzer | Flammed Howitzer |

## Things noticed in the data

- The chart "Metal Shredder" (id `metal_mower`) uses the sprite of the Metal Mower. Dev Patch 120 has two
  items, `kaotikbuzzsaw` ("Metal Shredder") and `buzzsawmetal` ("Metal Mower"). Both are read, so its entries
  appear once for each item.
- AEU: Super Weapons `weapons/weapon_list.lua` line 369 calls `FindWeapon("howitzerflak").CompatibleGroupTypes`.
  Dev Patch 120's `weapons/weapon_list.lua` does not define `howitzerflak` (Patch 119's does). If the game
  raises a Lua error there, the rest of that Super Weapons file, which includes the Nuclear Beam's
  prerequisite and cost lines, would not run. The game's log shows that error when both mods are loaded, and the Deckgun, the
  Nuclear Beam and the B61 ammunition are still among the device types the game lists (see "Tested in the game").
- Dev Patch 120 `scripts/alex_projectiles_utility.lua` line 779: `CopyDamageMultipliers` sets
  `projto.DamageMultiplier = projfrom.DamageMultiplier`, so both projectiles then hold the same table, not a copy.
  `weapons/projectile_list.lua` does this from `howitzer` down to `howitzer4` (line 2601 on) and from `howitzer4` to
  `howitzermag` (line 2606); line 2608 and the lines after it add `Splash` x7.5 entries to `howitzermag`. By
  that reading the other howitzer projectiles hold those entries too, and so does the Nuclear Howitzer's, which
  copies `howitzer`. That is why its rows against Instant Armour and Pillar change between Patch 119 and Dev
  Patch 120. Whether that is intended is for the mod's author.
- `splashbfgproj` does not exist: the Orbital BFG9000's projectile has no Splash Beamed variant in the data.

## Limits

- The data holds values, not the game's rules; the arithmetic above is a plain reading of those values, not
  how the game itself resolves a hit.
- Layer counts are given as a range, because the data does not say how penetration and splash add in the game.
- A blast is one number on one piece at its centre: no fall-off, radius, structural force or link strain.
- The tested results come from play and are the reference. Counters that depend on play (Anti-Air,
  reflection, Energy Absorber, Return to Sender, Decoy Ammunition, smoke, magnets) are not in the data.
- Three Fires values are the projectile's fields and multipliers only; with no tested results there is nothing they are compared with.
- Which version you tested on is not in `counterplay.json`; both are shown, and the chart names point to
  Dev Patch 120.
- The tests in the game drop one projectile on a small test fort and read the first seconds after the hit; "Tested in the game"
  says what that shows and what it does not.

Prepared with forts-tools (https://forts-tools.com).
