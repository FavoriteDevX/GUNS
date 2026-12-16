## GUNS! (Minecraft 26.6 Dephts of Danger missing addend)
<p align="center">
  <img width="149" height="165" alt="image" src="https://github.com/user-attachments/assets/d307c9a0-ecee-4c89-8868-e6648fdb8c01" />
</p>

---

# GUNS: Depths of Danger — Minecraft Bedrock Add-On

Three craftable firearms for **Minecraft Bedrock Edition** with procedurally designed, weapon-specific gunshots, staged reload sounds, ballistics, headshots, recoil, tracers and an ammo HUD. No experimental toggles required.

| | Weapon | Fire mode | Ammo | Magazine | Damage (headshot) | Special |
|---|---|---|---|---|---|---|
| <img src="art/preview/assault_rifle_preview.png" width="64"> | **Assault Rifle** | Automatic (3-round burst per click, full auto while held) | 5.56mm Rifle Rounds | 30 | 4 (6) | Fast fire rate, low recoil |
| <img src="art/preview/revolver_preview.png" width="64"> | **Revolver** | Semi-automatic | .357 Magnum Rounds | 6 | 9 (18) | Heavy hitter, strong knockback |
| <img src="art/preview/sniper_rifle_preview.png" width="64"> | **Sniper Rifle** | Bolt action | .50 BMG Sniper Rounds | 5 | 28 (56) | Scope zoom, pierces up to 3 targets, 220-block range |

Damage is in half-hearts (a zombie has 20).

## Installation

1. Download [`dist/GUNS-Depths-of-Danger.mcaddon`](dist/GUNS-Depths-of-Danger.mcaddon) and open it. Minecraft imports both packs automatically.
   (Separate packs are also available: `dist/GUNS-Depths-of-Danger_BP.mcpack` and `dist/GUNS-Depths-of-Danger_RP.mcpack`. If you install them one by one, import **both**.)
2. Create or edit a world and activate **GUNS: Depths of Danger** from either menu:
   - **Behavior Packs**, or
   - **Resource Packs**.

   The two packs depend on each other, so turning on one should turn on the other. If it does not, open the other menu and activate it there too.
3. Requires Minecraft Bedrock **1.21.90 or newer** (every 26.x release, including 26.6, qualifies). No experiments, no cheats.

> **Why both packs?** The resource pack only holds textures, sounds and particles. The guns, recipes and shooting script are in the behavior pack. This is a Minecraft rule: a resource pack on its own cannot add items or run scripts. For the same reason, **Settings → Global Resources** is not enough on its own: the add-on must be active **in the world**.

### Servers, Realms and hosting panels

- **Dedicated server / hosting panel** (Bedrock Dedicated Server, Aternos-style "Resource Packs" uploads and similar): use [`dist/GUNS-Depths-of-Danger_server.zip`](dist/GUNS-Depths-of-Danger_server.zip). It contains:
  - `behavior_packs/GUNS_BP` and `resource_packs/GUNS_RP`, ready to upload;
  - `world_behavior_packs.json` and `world_resource_packs.json` with the pack IDs already filled in;
  - an `INSTALL.txt` with the steps.

  Set `texturepack-required=true` in `server.properties` so every player downloads the sounds and textures.
- **Realms**: activate the add-on in the world on your device (step 2), then upload or replace the Realm world with it.

## Controls

| Action | Input |
|---|---|
| Fire | **Use** (right click / tap). Hold with the Assault Rifle for full auto |
| Reload | **Double-tap Sneak**. Guns also reload by themselves when the magazine runs dry |
| Steady aim | **Hold Sneak**: tighter spread |
| Scope (Sniper Rifle) | **Hold Sneak**: zooms in and removes spread. Unscoped shots are wildly inaccurate |

The action bar shows the weapon, rounds in the magazine, reserve ammo and reload progress.

## Crafting

Everything is made from **iron ingots and flint**. The Sniper Rifle also needs a **spyglass**, because it is the precision weapon. Bullets are made from **iron nuggets**.

### 1. Gun Workbench (optional, any Crafting Table)

```
[Iron Ingot] [Iron Ingot]     [Iron Ingot]
[Flint]      [Crafting Table] [Flint]
[Iron Ingot] [    empty     ] [Iron Ingot]
```

It is optional: every gun and every bullet can be made on a regular Crafting Table too. The workbench is a themed crafting station that plays gunsmith tool sounds when you open it.

### 2. Guns (regular Crafting Table or Gun Workbench)

**Revolver**: 4 Iron Ingots + 1 Flint
```
[Iron Ingot] [Iron Ingot]
[Flint]      [Iron Ingot]
[Iron Ingot] [  empty   ]
```

**Assault Rifle**: 6 Iron Ingots + 1 Flint
```
[  empty   ] [Iron Ingot] [Iron Ingot]
[Iron Ingot] [Flint]      [Iron Ingot]
[Iron Ingot] [Iron Ingot] [  empty   ]
```

**Sniper Rifle**: 5 Iron Ingots + 1 Flint + 1 Spyglass
```
[  empty   ] [Spyglass]   [  empty   ]
[Iron Ingot] [Iron Ingot] [Iron Ingot]
[Iron Ingot] [Flint]      [Iron Ingot]
```

### 3. Ammunition (regular Crafting Table or Gun Workbench)

| Result | Recipe |
|---|---|
| 8 × .357 Magnum Rounds | 2 Iron Nuggets stacked vertically |
| 24 × 5.56mm Rifle Rounds | 4 Iron Nuggets in a 2×2 square |
| 4 × .50 BMG Sniper Rounds | 3 Iron Nuggets stacked vertically |

Bedrock also accepts the horizontally mirrored version of every shaped recipe.

## Sound design

Each weapon has its own sound set:

| Weapon | Shot | Reload sequence | Other |
|---|---|---|---|
| Assault Rifle | Sharp supersonic crack, short blast, bolt-carrier clank, short echo (3 variations) | Magazine out → magazine in → charging handle | Ejected casings bounce on the ground |
| Revolver | Deep boom with frame ring and a longer echo (2 variations) | Cylinder swings open → six casings ejected → speedloader → cylinder snaps shut and spins → hammer cocked | Hammer cock when equipped |
| Sniper Rifle | Massive report with a heavy pressure thump and a long rolling echo, audible ~190 blocks away (2 variations) | Bolt open → magazine out → magazine in → bolt closed | Bolt cycle + casing after every shot, scope in/out |

Shared sounds: dry-fire click, bullet impacts, ricochet whine, hit marker and headshot "ding" (only the shooter hears these), gun-assembled and ammo-jingle sounds when you craft, and the Gun Workbench tool sounds.

All sounds are **synthesized from scratch** by `tools/generate_sounds.py` (no third-party recordings, so no licensing issues). They model the parts of a real shot: firing-pin click, supersonic N-wave crack, muzzle blast, pressure thump, mechanical action, outdoor echoes and reverb. To use real recordings instead, drop `.ogg` files with the same names into `packs/GUNS_RP/sounds/guns/`.

## Gameplay details

- **Hitscan bullets** with random spread. Spread is tighter while sneaking or scoped, and looser while moving or jumping.
- **Headshots**: ×1.5 (rifle) or ×2 (revolver, sniper).
- **Sniper rounds pierce** up to 2 extra targets, losing 30% damage each time.
- **Glass shatters** when shot and the bullet keeps going. Turn this off with `BREAK_GLASS` in `packs/GUNS_BP/scripts/config.js`.
- Tamed pets of the shooter, and players in Creative or Spectator mode, are never hit.
- Rapid hits are not swallowed by Minecraft's 10-tick hurt cooldown, so full-auto damage counts. Kills are credited to the shooter (XP and drops).
- **Creative mode**: reloading does not consume ammo.
- All balance values (damage, fire rate, magazine size, spread, range, recoil, reload timing) live in `packs/GUNS_BP/scripts/config.js`.

## Notes and limitations

- **Textures**: the gun textures are the original pixel art from `art/source/`, extracted pixel by pixel at native resolution (16×16 for the rifle and revolver, 32×32 for the sniper). They are **mirrored horizontally** because Minecraft treats the right edge of an item sprite as the front of a held item; unmirrored, the muzzles would point at the player. Run `python3 tools/extract_sprites.py --no-mirror` to get the original orientation.
- The magazine count is stored per player and per weapon type, not per individual gun item.
- The scope zoom uses a short Slowness effect, so the setting **"FOV can be altered by gameplay"** must be on (it is on by default).
- If your version of Minecraft does not report "hold to use" for custom items, the Assault Rifle still fires a 3-round burst on every click.
- The gameplay script was checked against the official `@minecraft/server` 2.0.0 type definitions and exercised against a simulated API. Report anything that behaves differently in-game.

## Building from source

Requirements: Python 3, `numpy`, `Pillow` and `ffmpeg` with `libvorbis`.

```bash
python3 tools/extract_sprites.py   # art/source/*.png  -> gun textures
python3 tools/draw_icons.py        # ammo, workbench and pack icons
python3 tools/generate_sounds.py   # all .ogg sounds
python3 tools/validate.py          # checks every reference resolves
python3 tools/build.py             # dist/*.mcaddon, *.mcpack and the server zip
```

## Project layout

```
art/source/          original weapon artwork
art/preview/         enlarged previews of the in-game textures
packs/GUNS_BP/       behavior pack: items, Gun Workbench block, recipes, scripts
packs/GUNS_RP/       resource pack: textures, sounds, particles, language files
tools/               texture extraction, icon drawing, sound synthesis, validation, packaging
dist/                ready-to-install .mcaddon / .mcpack files and a server bundle
```
