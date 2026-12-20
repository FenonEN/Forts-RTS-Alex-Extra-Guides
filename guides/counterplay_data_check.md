# A Lesson on AEU Counterplay - Data Check

A cross-check of 19 of the tested results in [`counterplay.json`](counterplay.json) against the
weapon and material values in the mods' own data files. Your tested results are the reference:
this page does not change any of them, and where the data and a test differ, the test is the
one to trust (see Limits). Use any of this however you like, or not at all.

## Scope

- Checked: **Orbital BFG9000 Ammunition**, **Nighthawk (B61)**, **162mm APHE Deckgun**,
  **100mm Autoreloaded Cannon** and **Nuclear Howitzer**, Normal scheme only (the `counters` list).
- Game and mods: Forts 1.40.0 (build r23208) with **Alex Extra Upgrades** (Patch 119) and
  **AEU: Super Weapons** loaded over the base game.
- Not checked: the other 26 weapon charts (two of them, R.A.P.P.E.R and Nuclear EMP Warhead,
  only exist in Dev Patch 120) and the Splash Beamed, Splash + Nuclear and Three Fires schemes.

## Result

| Verdict | Rows |
|---|---:|
| Agrees | 10 |
| Agrees, inside the bounds the data allows | 2 |
| Consistent (the data gives no number to compare) | 1 |
| Differs (a limit of this check, see below) | 4 |
| Not comparable (depends on the whole fort, or on play) | 2 |

## How the values were read

Every number below is a field in the mods' Lua, so anyone with the mods can read it in the
`.lua` files. Where a mod copies a base-game definition (for example the B61 bomb copies the
base game's `paveway`), the field is the base game's value.

- The weapon's projectile gives `ProjectileDamage` (direct), `PenetrationDamage`,
  `ProjectileSplashDamage`, `StructureSplashDamage` and `DestroyShields`. The projectile's
  `DamageMultiplier` entry for the material (`Direct` or `Splash`) is applied when it has one.
  Alex Extra Upgrades sets these in `weapons/projectile_list.lua` with
  `SetDamageMultiplierSpecific`: for example splash against Instant Bracing and Instant Armour
  is x0.7 for a projectile that is not a missile, and the howitzer has x3 against Instant
  Bracing (the Nuclear Howitzer projectile is a copy of it). The `Splash` multiplier is applied
  to `StructureSplashDamage` as well, which is an assumption.
- The material gives `HitPoints`: Heavy Armor (`heavyarmour`) 1000, Composite Armor
  (`atsplash`) 2000, Instant Energy Shield (`instantshield`) 60, Heavy Energy Shield
  (`heavyshield`) 1000, Instant Bracing (`instantbracing`) 150, Instant Armour
  (`instantarmour`) 400, Pillar (`pillar`) 700.
- Layers = rounds x damage / `HitPoints`, rounded down. Rounds is 1, except the 100mm
  Autoreloaded Cannon at full reload (`ReloadBank` `Max` = 6). The low end counts
  `ProjectileDamage` only; the high end adds `PenetrationDamage` and `ProjectileSplashDamage`.
  Both are shown because the data does not say how the game adds them.
- Shields count as destroyed when the projectile has `DestroyShields` set or its damage is at
  least the shield's `HitPoints`.
- Splash rows compare one piece at the centre of the blast with the material's `HitPoints`.

## The 19 rows

| Weapon | Material | Your tested result | What the data gives | Verdict |
|---|---|---|---|---|
| Orbital BFG9000 Ammunition | Heavy Armor | Destroys 10 layers (11 built) | 10000 / 1000 = 10 layers; splash 500 does not add a whole layer (10.5) | Agrees |
| Orbital BFG9000 Ammunition | Composite Armor | Destroys 5 layers (6 built) | 10000 / 2000 = 5 layers; with splash 500, 5.25 | Agrees |
| Orbital BFG9000 Ammunition | Instant Shield | Splash DMG destroys instant shields | `ProjectileSplashDamage` 500 against 60 `HitPoints`; `DestroyShields` is set | Agrees |
| Orbital BFG9000 Ammunition | Heavy Shield | Destroys hit piece | `ProjectileDamage` 10000 against 1000; `DestroyShields` is set | Agrees |
| Orbital BFG9000 Ammunition | Pillar | Requires a strong and rigid fort to tank | `ProjectileDamage` 10000 against 700, `ProjectileSplashMaxForce` 1000000, `Impact` 20000; the outcome depends on the whole fort, not one piece | Not comparable |
| Orbital BFG9000 Ammunition | Automatic Anti-Air | Automatic Anti Air (hard counter) | the marker projectile has `AntiAirHitpoints` 50 and `CanBeShotDown` set, so it can be shot down; whether that is the counter in play is not in the data | Not comparable |
| Nighthawk (B61) | Wind Turbine | Does little damage to weapons and devices | `ProjectileSplashDamage` 1 (radius 450), `ProjectileDamage` 0; a small number, nothing to compare it with | Consistent |
| Nighthawk (B61) | Instant Bracing | Does little damage to structures; main threat is kinetic DMG | `StructureSplashDamage` 240 (from the base game's `paveway`, which the B61 copies) x 0.7 = 168 against 150 `HitPoints`, so one piece would be destroyed | Differs |
| Nighthawk (B61) | Instant Shield | Destroys hit piece | `DestroyShields` is set | Agrees |
| Nighthawk (B61) | Composite Armor | Destroys hit piece | `StructureSplashDamage` 240 against 2000 `HitPoints`, so one piece would survive | Differs |
| Nighthawk (B61) | Heavy Shield | Bounces and detonates mid air | `DestroyShields` is set, which predicts the shield destroyed; the shield's `ReflectionMomentumThreshold` is 100000 and the bomb's `ProjectileMass` is 16, and whether the bomb reflects depends on its impact speed, which is not in the data | Differs |
| Nighthawk (B61) | Instant Armour | Damages hit piece | `StructureSplashDamage` 240 x 0.7 = 168 against 400 `HitPoints`: damaged, not destroyed | Agrees |
| 162mm APHE Deckgun | Composite Armor | Destroys 3 layers (4 built) | 2 to 4 layers: 4000 / 2000 = 2 with direct damage only, (4000 + 4000 + 200) / 2000 = 4.1 with penetration and splash | Agrees, inside the bounds |
| 162mm APHE Deckgun | Instant Shield | Splash damage destroys instant shields | `ProjectileSplashDamage` 200 against 60; `DestroyShields` is set | Agrees |
| 162mm APHE Deckgun | Heavy Shield | Destroys hit piece | `ProjectileDamage` 4000 against 1000; `DestroyShields` is set | Agrees |
| 100mm Autoreloaded Cannon | Composite Armor | Destroys 2 layers at full reload (3 built) | 1 to 2 layers: 6 x 500 / 2000 = 1.5 with direct damage only, 6 x (500 + 200) / 2000 = 2.1 with splash | Agrees, inside the bounds |
| Nuclear Howitzer | Instant Bracing | Destroys instant bracing within its explosion radius | `ProjectileSplashDamage` 80 x 3 = 240 against 150 `HitPoints` | Agrees |
| Nuclear Howitzer | Instant Armour | Destroys instant armour within its explosion radius | `ProjectileSplashDamage` 80 x 0.7 = 56 against 400 `HitPoints`, so one piece would survive | Differs |
| Nuclear Howitzer | Instant Shield | Destroys instant shields within its explosion radius | `ProjectileSplashDamage` 80 against 60; `DestroyShields` is set | Agrees |

## The four rows that differ

These are limits of how simply the data was read here, not errors in the tested results. The
reading above treats a blast as one number on one piece, with no fall-off over distance, no
blast radius, no structural force or link strain, and no reflection. The game applies more than
that, and your results from play are the judge. They are listed so you can see where the data
alone does not explain what you observed:

- Nighthawk (B61) against Instant Bracing and against Composite Armor: the data's
  `StructureSplashDamage` number points the other way from what you saw. How structure splash
  and kinetic damage combine is not something the data states.
- Nighthawk (B61) against Heavy Shield: `DestroyShields` is set, yet you saw it bounce. A
  reflection by momentum would explain it, but needs the impact speed.
- Nuclear Howitzer against Instant Armour: a single piece in the radius takes 56 against 400
  `HitPoints`, so your result needs more than the per-piece splash number.

## Mod label

`counterplay.json` labels **Orbital BFG9000 Ammunition** and **Nighthawk (B61)** with
`"mod": "Alex Extra Upgrades"`. The Lua that defines them (`ammo_orbitalSW` and `bfgproj` for
the BFG9000; `ammo_nighthawkSW`, `nighthawkB61` and `B61` for the Nighthawk) is in
**AEU: Super Weapons**: none of these names occurs in any `.lua` file of Alex Extra Upgrades
(Patch 119), and each occurs in AEU: Super Weapons. The repo's own
`Weapon Sprites/manifest_ammo.txt` also lists both ammunition devices as `SW`. This change sets
both labels to `AEU: Super Weapons` in `counterplay.json` and in the copy embedded in
`counterplay.html` (the label shows on the weapon card and in search).

## Limits

- Only the Normal scheme is compared, and only 5 of the 31 charts.
- Counts of layers are given as a range, because the data does not say how penetration and splash
  add in the game.
- The data holds values, not the game's rules; the arithmetic above is a plain reading of those
  values, not how the game itself resolves a hit.
- The tested results come from play and are the reference. Counters that depend on play (Anti-Air,
  reflection, Energy Absorber, Return to Sender, and so on) are not in the data.
- Dev Patch 120 was not read, so a weapon or label that changed there is not covered.

Prepared with forts-tools (https://forts-tools.com).
