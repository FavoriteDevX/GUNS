## GUNS! (Minecraft 26.6 Dephts of Danger missing addend)
<p align="center">
  <img width="149" height="165" alt="image" src="https://github.com/user-attachments/assets/d307c9a0-ecee-4c89-8868-e6648fdb8c01" />
</p>

---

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

## Java Edition

Bedrock add-ons cannot run on Java Edition, so this repository also ships a separate **Java Edition version**: a data pack plus a resource pack in `java/`. It has the same three guns, the same art and sounds, and the same recipes, and it uses no mods.

**Requires Minecraft Java Edition 26.4** (data pack format 129, resource pack format 104). Older 26.x releases use a different data format and are not supported.

### Installing

| File (in `dist/`) | What it is |
|---|---|
| `GUNS-Depths-of-Danger_Java_DataPack.zip` | Guns, ammo, recipes and the shooting logic |
| `GUNS-Depths-of-Danger_Java_ResourcePack.zip` | Gun models, textures, sounds and English names |

1. **Resource pack:** *Options → Resource Packs → Open Pack Folder*. Drop the zip into that folder and move the pack to *Selected*.
2. **Data pack, new world:** *Create New World → More → Data Packs*. Drag the zip into the window and move the pack to *Selected*.
3. **Data pack, existing world:** put the zip in `.minecraft/saves/<world>/datapacks/`, then run `/reload` in the world (cheats on) or reopen the world.

**Servers:** put the data pack zip in `world/datapacks/` and restart or `/reload`. Then do one of these:
- Host the resource pack zip and set `resource-pack=<download URL>` and `resource-pack-sha1=<sha1>` in `server.properties`. Add `require-resource-pack=true` if you want to force it.
- Let each player install the resource pack themselves.

Without the resource pack the guns still work, but they show the missing-texture icon and fire silently.

### Getting the guns

- **Crafting:** the same recipes as Bedrock (see [Crafting](#crafting)), all on the vanilla **Crafting Table**. Guns use iron ingots and flint, and the Sniper Rifle also needs a spyglass. Ammunition uses iron nuggets. The recipes appear in the recipe book once you pick up flint, iron ingots, a spyglass or iron nuggets.
- **Creative / operators:** custom items cannot appear in the creative inventory, so use:
  - `/function guns:give/all` for every gun plus a stack of each ammo;
  - `/function guns:give/assault_rifle` (likewise `revolver`, `sniper_rifle`, `rifle_rounds`, `revolver_rounds`, `sniper_rounds`) for a single item.

### Controls (Java)

| | Assault Rifle | Revolver | Sniper Rifle |
|---|---|---|---|
| **Fire** | Hold right-click for full auto. A single click fires a 3-round burst. | Right-click (one shot per click) | Hold right-click to raise the scope (real spyglass zoom), release to fire |
| **Aim** | Sneak to tighten the spread | Sneak to tighten the spread | Scope for at least 0.4 s for a perfectly accurate shot |
| **Reload** | Double-tap Sneak, or fire with an empty magazine | same | same |

- Every gun starts empty. The first trigger pull reloads if you carry the right ammunition.
- Right-clicking a block that opens (chest, door…) uses the block. Sneak + right-click to fire at it.
- The action bar shows the magazine, the ammunition you carry, reload progress and the controls.

### Differences from the Bedrock version

- **No Gun Workbench.** A data pack cannot add a block with its own crafting grid, so everything is crafted on the vanilla Crafting Table.
- **Particles** are vanilla ones: flames and smoke at the muzzle, dust tracers, sparks on stone and metal.
- **Recoil** kicks the camera up instead of shaking it.
- **Items** are vanilla items with custom data:
  - Assault Rifle and Revolver: a poisonous potato that can no longer be eaten.
  - Sniper Rifle: a spyglass, which is what gives it the real zoom.
  - Ammunition: a poisonous potato that can no longer be eaten.

  None of them is an ingredient in a vanilla recipe. The one exception: the sniper still counts as a spyglass in its own recipe, so keep it out of that crafting grid.
- **Death messages** read "*Player* was shot by *Shooter*" (with the resource pack).
- **Glass:** bullets break glass. To turn that off: `/scoreboard players set #break_glass guns.config 0`.
- **Uninstall:** run `/function guns:uninstall`, then disable the data pack.

### Notes

- **Tested in-game:** the gameplay was tested on Mojang's official GameTest server for 26.4 with a simulated player, 46 checks. They cover:
  - exact damage, headshots, piercing, glass, walls and pets;
  - full auto, bursts, semi-auto, scope-and-release and double-tap reloads;
  - every crafting recipe.

  Run them yourself with `tools/java_test/run_tests.py`.
- **Not tested in the game client:** how the guns sit in the hand. The display angles were calculated so the muzzle points forward. Adjust `display_for()` in `tools/build_java.py` if they look off.
- **Shared state:** magazines are stored per player and per weapon type, and the fire delay carries over when you swap guns. Swapping right after a sniper shot does not skip the bolt cycle.

### Building and testing the Java version

```bash
python3 tools/build_java.py          # regenerates java/GUNS_DP and java/GUNS_RP from the tables in the script
python3 tools/validate.py            # checks both editions
python3 tools/build.py               # also writes the two Java zips to dist/
python3 tools/java_test/run_tests.py # optional in-game tests (see below)
```

`run_tests.py` downloads Mojang's official 26.4 server and Java runtime into `.cache/` the first time. Running Minecraft server software means accepting the [Minecraft EULA](https://aka.ms/MinecraftEULA).

```
java/GUNS_DP/        Java data pack: recipes, loot tables, advancements, damage type, functions
java/GUNS_RP/        Java resource pack: item models, textures, sounds, en_us names
tools/build_java.py  generator for both Java packs (weapon stats live here)
tools/java_test/     GameTest data pack and mock-player harness
```
