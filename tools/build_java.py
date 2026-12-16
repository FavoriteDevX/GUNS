#!/usr/bin/env python3
"""Generates the Java Edition version of GUNS: Depths of Danger.

Writes two packs next to the Bedrock ones:
  java/GUNS_DP   data pack     (items, recipes, shooting logic as functions)
  java/GUNS_RP   resource pack (models, textures, sounds, English names)

Textures and sounds are copied from the Bedrock resource pack, so both
editions always ship the same art and audio. Every function, recipe and
model is generated from the GUNS table below: edit the table, not the
generated files, then run

    python3 tools/build_java.py

Target: Java Edition 26.4 (data pack format 129, resource pack format 104).
"""
import json
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEDROCK_RP = os.path.join(ROOT, "packs", "GUNS_RP")
DP = os.path.join(ROOT, "java", "GUNS_DP")
RP = os.path.join(ROOT, "java", "GUNS_RP")

DATA_FORMAT = 129
RESOURCE_FORMAT = 104

STEP = 0.25  # ray step in blocks

# ---------------------------------------------------------------- weapons
# Damage is in half-hearts, times are in game ticks (20 ticks = 1 second),
# spread is in hundredths of a degree, headshot is a percentage.
GUNS = {
    "assault_rifle": {
        "num": 1,
        "mag_obj": "guns.mag_ar",
        "name": "Assault Rifle",
        "base": "minecraft:poisonous_potato",
        "ammo": "rifle",
        "ammo_name": "5.56mm",
        "ammo_item": "rifle_rounds",
        "magazine": 30,
        "damage": 4,
        "headshot": 150,
        "range": 80,
        "delay": 2,
        "burst": 3,
        "spread": 260,
        "spread_aim": 90,
        "pierce": 0,
        "recoil": 0.4,
        "fire": "assault_rifle.fire",
        "fire_volume": 6,
        "equip": "assault_rifle.equip",
        "reload_ticks": 46,
        "reload_sounds": [(2, "assault_rifle.mag_out"), (22, "assault_rifle.mag_in"), (34, "assault_rifle.charge")],
        "casing": 12,
        "cycle": None,
        "rarity": "rare",
        "use_effects": {"can_sprint": False, "speed_multiplier": 0.7},
        "lore": ["Full auto • 30-round magazine", "Ammo: 5.56mm Rifle Rounds",
                 "Hold Use to fire • Double-tap Sneak to reload"],
        "hint": "Hold Use: full auto • Sneak: steady aim • Double-tap Sneak: reload",
    },
    "revolver": {
        "num": 2,
        "mag_obj": "guns.mag_rv",
        "name": "Revolver",
        "base": "minecraft:poisonous_potato",
        "ammo": "revolver",
        "ammo_name": ".357",
        "ammo_item": "revolver_rounds",
        "magazine": 6,
        "damage": 9,
        "headshot": 200,
        "range": 64,
        "delay": 7,
        "burst": 1,
        "spread": 140,
        "spread_aim": 35,
        "pierce": 0,
        "recoil": 2.5,
        "fire": "revolver.fire",
        "fire_volume": 6,
        "equip": "revolver.cock",
        "reload_ticks": 56,
        "reload_sounds": [(0, "revolver.open"), (8, "revolver.eject"), (28, "revolver.insert"),
                          (42, "revolver.close"), (51, "revolver.cock")],
        "casing": None,  # a revolver keeps its brass until you reload
        "cycle": None,
        "rarity": "uncommon",
        "use_effects": {"can_sprint": True, "speed_multiplier": 0.9},
        "lore": ["Semi-auto • 6-round cylinder", "Ammo: .357 Magnum Rounds",
                 "Use to fire • Double-tap Sneak to reload"],
        "hint": "Use: fire • Sneak: steady aim • Double-tap Sneak: reload",
    },
    "sniper_rifle": {
        "num": 3,
        "mag_obj": "guns.mag_sn",
        "name": "Sniper Rifle",
        # A spyglass underneath gives the sniper the real spyglass zoom.
        "base": "minecraft:spyglass",
        "ammo": "sniper",
        "ammo_name": ".50 BMG",
        "ammo_item": "sniper_rounds",
        "magazine": 5,
        "damage": 28,
        "headshot": 200,
        "range": 220,
        "delay": 30,
        "burst": 1,
        "spread": 600,
        "spread_aim": 0,
        "pierce": 2,
        "recoil": 4.0,
        "fire": "sniper.fire",
        "fire_volume": 12,
        "equip": "sniper.equip",
        "reload_ticks": 64,
        "reload_sounds": [(0, "sniper.bolt_open"), (12, "sniper.mag_out"), (34, "sniper.mag_in"),
                          (52, "sniper.bolt_close")],
        "casing": 22,
        "cycle": 8,
        "rarity": "epic",
        "use_effects": None,  # keep the spyglass defaults
        "lore": ["Bolt action • 5-round magazine • Pierces 2 targets", "Ammo: .50 BMG Sniper Rounds",
                 "Hold Use to scope, release to fire • Double-tap Sneak to reload"],
        "hint": "Hold Use: scope • Release: fire • Double-tap Sneak: reload",
    },
}

AMMO = {
    "rifle_rounds": {"ammo": "rifle", "name": "5.56mm Rifle Rounds", "lore": "Assault Rifle ammunition"},
    "revolver_rounds": {"ammo": "revolver", "name": ".357 Magnum Rounds", "lore": "Revolver ammunition"},
    "sniper_rounds": {"ammo": "sniper", "name": ".50 BMG Sniper Rounds", "lore": "Sniper Rifle ammunition"},
}

# Same patterns as the Bedrock recipes. Guns: iron ingots + flint (the
# sniper also needs a spyglass). Ammunition: iron nuggets.
RECIPES = {
    "revolver": {"pattern": ["II", "FI", "I "], "key": {"I": "minecraft:iron_ingot", "F": "minecraft:flint"},
                 "count": 1, "unlock": ["minecraft:flint", "minecraft:iron_ingot"]},
    "assault_rifle": {"pattern": [" II", "IFI", "II "], "key": {"I": "minecraft:iron_ingot", "F": "minecraft:flint"},
                      "count": 1, "unlock": ["minecraft:flint", "minecraft:iron_ingot"]},
    "sniper_rifle": {"pattern": [" S ", "III", "IFI"],
                     "key": {"S": "minecraft:spyglass", "I": "minecraft:iron_ingot", "F": "minecraft:flint"},
                     "count": 1, "unlock": ["minecraft:spyglass"]},
    "revolver_rounds": {"pattern": ["N", "N"], "key": {"N": "minecraft:iron_nugget"}, "count": 8,
                        "unlock": ["minecraft:iron_nugget"]},
    "rifle_rounds": {"pattern": ["NN", "NN"], "key": {"N": "minecraft:iron_nugget"}, "count": 24,
                     "unlock": ["minecraft:iron_nugget"]},
    "sniper_rounds": {"pattern": ["N", "N", "N"], "key": {"N": "minecraft:iron_nugget"}, "count": 4,
                      "unlock": ["minecraft:iron_nugget"]},
}

# Blocks a bullet flies through (plants, liquids, thin decorations).
PASSABLE_BLOCKS = [
    "#minecraft:replaceable", "#minecraft:flowers", "#minecraft:saplings", "#minecraft:crops",
    "#minecraft:rails", "#minecraft:buttons", "#minecraft:pressure_plates", "#minecraft:wool_carpets",
    "#minecraft:fire", "#minecraft:all_signs", "#minecraft:banners",
    "minecraft:light", "minecraft:structure_void", "minecraft:bubble_column", "minecraft:moss_carpet",
    "minecraft:pale_moss_carpet", "minecraft:torch", "minecraft:wall_torch", "minecraft:soul_torch",
    "minecraft:soul_wall_torch", "minecraft:redstone_torch", "minecraft:redstone_wall_torch",
    "minecraft:copper_torch", "minecraft:copper_wall_torch", "minecraft:redstone_wire",
    "minecraft:tripwire", "minecraft:tripwire_hook", "minecraft:lever", "minecraft:ladder",
    "minecraft:cobweb", "minecraft:sugar_cane", "minecraft:kelp", "minecraft:kelp_plant",
    "minecraft:sweet_berry_bush", "minecraft:cave_vines", "minecraft:cave_vines_plant",
    "minecraft:twisting_vines", "minecraft:twisting_vines_plant", "minecraft:weeping_vines",
    "minecraft:weeping_vines_plant", "minecraft:spore_blossom", "minecraft:small_dripleaf",
    "minecraft:big_dripleaf_stem", "minecraft:pink_petals", "minecraft:wildflowers",
    "minecraft:leaf_litter", "minecraft:sea_pickle", "minecraft:lily_pad", "minecraft:frogspawn",
    "minecraft:powder_snow", "minecraft:nether_wart", "minecraft:pitcher_crop", "minecraft:torchflower_crop",
]

GLASS_COLORS = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray",
                "cyan", "purple", "blue", "brown", "green", "red", "black"]
SHATTERABLE_BLOCKS = (["minecraft:glass", "minecraft:glass_pane", "minecraft:tinted_glass"]
                      + [f"minecraft:{c}_stained_glass" for c in GLASS_COLORS]
                      + [f"minecraft:{c}_stained_glass_pane" for c in GLASS_COLORS])

# Entities bullets fly through.
IGNORED_ENTITIES = [
    "item", "experience_orb", "marker", "item_display", "block_display", "text_display", "interaction",
    "arrow", "spectral_arrow", "trident", "snowball", "egg", "ender_pearl", "eye_of_ender", "splash_potion",
    "lingering_potion", "experience_bottle", "fishing_bobber", "area_effect_cloud", "lightning_bolt",
    "falling_block", "tnt", "leash_knot", "painting", "item_frame", "glow_item_frame", "evoker_fangs",
    "firework_rocket", "llama_spit", "shulker_bullet", "small_fireball", "fireball", "dragon_fireball",
    "wither_skull", "wind_charge", "breeze_wind_charge", "ominous_item_spawner", "ice_ball",
]

# Mobs that can belong to a player; bullets never hurt the shooter's own pets.
TAMEABLE_ENTITIES = ["wolf", "cat", "parrot", "horse", "donkey", "mule", "llama", "trader_llama",
                     "skeleton_horse", "zombie_horse", "camel", "camel_husk", "nautilus", "zombie_nautilus"]

# sound events, taken from the Bedrock sound_definitions.json
SUBTITLES = {
    "assault_rifle.fire": "Assault rifle fires",
    "assault_rifle.mag_out": "Magazine removed",
    "assault_rifle.mag_in": "Magazine inserted",
    "assault_rifle.charge": "Rifle charged",
    "assault_rifle.equip": "Rifle readied",
    "revolver.fire": "Revolver fires",
    "revolver.open": "Cylinder opens",
    "revolver.eject": "Casings ejected",
    "revolver.insert": "Rounds loaded",
    "revolver.close": "Cylinder closes",
    "revolver.cock": "Hammer cocks",
    "sniper.fire": "Sniper rifle fires",
    "sniper.bolt": "Bolt cycles",
    "sniper.bolt_open": "Bolt opens",
    "sniper.bolt_close": "Bolt closes",
    "sniper.mag_out": "Magazine removed",
    "sniper.mag_in": "Magazine inserted",
    "sniper.equip": "Rifle shouldered",
    "dry_fire": "Gun clicks empty",
    "casing": "Casing clinks",
    "impact": "Bullet impacts",
    "ricochet": "Bullet ricochets",
    "hit": "Bullet hits",
    "headshot": "Headshot",
    "craft.gun": "Gun assembled",
    "craft.ammo": "Rounds pressed",
}

# ---------------------------------------------------------------- helpers
files = {}


def put(path, content):
    files[path] = content


def put_json(path, obj):
    put(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def fn(name, lines):
    """Adds data/guns/function/<name>.mcfunction."""
    text = "\n".join(lines).strip() + "\n"
    put(f"{DP}/data/guns/function/{name}.mcfunction", text)


def txt(text, color=None, **extra):
    c = {"text": text}
    if color:
        c["color"] = color
    c.update(extra)
    return c


def comp(obj):
    """Text component for a command (SNBT accepts JSON syntax)."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def snd(event):
    return f"guns:{event}"


def ammo_pred(ammo):
    return f'*[custom_data~{{guns:{{ammo:"{ammo}"}}}}]'


def gun_pred(gun):
    return f'*[custom_data~{{guns:{{id:"{gun}"}}}}]'


def lore(lines):
    return [txt(line, "gray", italic=False) for line in lines]


def gun_components(gid, g):
    c = {
        "minecraft:item_model": f"guns:{gid}",
        "minecraft:item_name": {"translate": f"item.guns.{gid}", "fallback": g["name"]},
        "minecraft:custom_data": {"guns": {"id": gid, "kind": "gun"}},
        "minecraft:max_stack_size": 1,
        "minecraft:rarity": g["rarity"],
        "minecraft:lore": lore(g["lore"]),
    }
    if g["base"] == "minecraft:poisonous_potato":
        c["!minecraft:food"] = {}
        c["minecraft:consumable"] = {
            # never finishes: holding Use keeps the trigger pulled
            "consume_seconds": 100000,
            "animation": "none",
            "sound": {"sound_id": "guns:silence"},
            "has_consume_particles": False,
        }
    if g["use_effects"]:
        c["minecraft:use_effects"] = dict(g["use_effects"], interact_vibrations=True)
    return c


def ammo_components(aid, a):
    return {
        "minecraft:item_model": f"guns:{aid}",
        "minecraft:item_name": {"translate": f"item.guns.{aid}", "fallback": a["name"]},
        "minecraft:custom_data": {"guns": {"ammo": a["ammo"], "kind": "ammo"}},
        "minecraft:lore": lore([a["lore"]]),
        "!minecraft:food": {},
        "!minecraft:consumable": {},
    }


def item_base(item_id):
    return GUNS[item_id]["base"] if item_id in GUNS else "minecraft:poisonous_potato"


def item_components(item_id):
    return gun_components(item_id, GUNS[item_id]) if item_id in GUNS else ammo_components(item_id, AMMO[item_id])


# ---------------------------------------------------------------- data pack
def build_data_pack():
    put_json(f"{DP}/pack.mcmeta", {
        "pack": {
            "description": "GUNS: Depths of Danger - craftable firearms (data pack)",
            "min_format": DATA_FORMAT,
            "max_format": DATA_FORMAT,
        }
    })
    put_json(f"{DP}/data/minecraft/tags/function/load.json", {"values": ["guns:load"]})
    put_json(f"{DP}/data/minecraft/tags/function/tick.json", {"values": ["guns:tick"]})

    # damage type: ignores the half-second hurt cooldown so automatic fire
    # and piercing shots land every hit
    put_json(f"{DP}/data/guns/damage_type/bullet.json",
             {"message_id": "guns.bullet", "exhaustion": 0.1, "scaling": "never"})
    put_json(f"{DP}/data/minecraft/tags/damage_type/bypasses_cooldown.json", {"values": ["guns:bullet"]})

    put_json(f"{DP}/data/guns/tags/block/bullet_passable.json", {"values": PASSABLE_BLOCKS})
    put_json(f"{DP}/data/guns/tags/block/shatterable.json", {"values": SHATTERABLE_BLOCKS})
    put_json(f"{DP}/data/guns/tags/entity_type/bullet_ignores.json",
             {"values": [f"minecraft:{e}" for e in IGNORED_ENTITIES]})
    put_json(f"{DP}/data/guns/tags/entity_type/tameable.json",
             {"values": [f"minecraft:{e}" for e in TAMEABLE_ENTITIES]})

    put_json(f"{DP}/data/guns/predicate/sneaking.json", {
        "type": "minecraft:entity_properties", "entity": "this",
        "predicate": {"minecraft:flags": {"is_sneaking": True}}})
    put_json(f"{DP}/data/guns/predicate/unsteady.json", {
        "type": "minecraft:any_of", "terms": [
            {"type": "minecraft:entity_properties", "entity": "this",
             "predicate": {"minecraft:movement": {"horizontal_speed": {"min": 2.4}}}},
            {"type": "minecraft:entity_properties", "entity": "this",
             "predicate": {"minecraft:flags": {"is_on_ground": False}}},
        ]})
    put_json(f"{DP}/data/guns/predicate/ricochet.json", {"type": "minecraft:random_chance", "chance": 0.22})

    # items: recipes + loot tables (for /function guns:give/...)
    for rid, r in RECIPES.items():
        put_json(f"{DP}/data/guns/recipe/{rid}.json", {
            "type": "minecraft:crafting_shaped",
            "category": "equipment",
            "group": "guns_ammo" if rid in AMMO else "guns",
            "key": r["key"],
            "pattern": r["pattern"],
            "result": {"id": item_base(rid), "count": r["count"], "components": item_components(rid)},
        })
        crit = {f"has_{i.split(':')[1]}": {"trigger": "minecraft:inventory_changed",
                                            "conditions": {"items": [{"items": i}]}} for i in r["unlock"]}
        crit["has_the_recipe"] = {"trigger": "minecraft:recipe_unlocked", "conditions": {"recipes": f"guns:{rid}"}}
        put_json(f"{DP}/data/guns/advancement/recipes/{rid}.json", {
            "parent": "minecraft:recipes/root",
            "criteria": crit,
            "requirements": [list(crit)],
            "rewards": {"recipes": [f"guns:{rid}"]},
        })
    for iid in list(GUNS) + list(AMMO):
        functions = [{"type": "minecraft:set_components", "components": item_components(iid)}]
        if iid in AMMO:
            functions.append({"type": "minecraft:set_count", "count": 64})
        put_json(f"{DP}/data/guns/loot_table/items/{iid}.json", {
            "type": "minecraft:chest",
            "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": item_base(iid),
                                                "modifier": functions}]}],
        })

    # input: holding Use on a gun fires minecraft:using_item every tick
    put_json(f"{DP}/data/guns/advancement/input/use.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": {"guns": {"kind": "gun"}}}}}}},
        "rewards": {"function": "guns:input/use"},
    })
    for kind, ids in (("gun", list(GUNS)), ("ammo", list(AMMO))):
        crit = {i: {"trigger": "minecraft:recipe_crafted", "conditions": {"recipes": f"guns:{i}"}} for i in ids}
        put_json(f"{DP}/data/guns/advancement/input/crafted_{kind}.json", {
            "criteria": crit, "requirements": [list(crit)],
            "rewards": {"function": f"guns:input/crafted_{kind}"},
        })

    build_functions()


PLAYER_SCORES = {
    # objective: value for a new player
    "guns.mag_ar": 0, "guns.mag_rv": 0, "guns.mag_sn": 0,  # rounds loaded (guns start empty)
    "guns.next": 0,      # time the next shot is allowed
    "guns.use": -100,    # last tick Use was held
    "guns.aim": -1,      # sniper: tick the scope went up (-1 = not scoped)
    "guns.burst": -1,    # assault rifle: keep firing until this tick
    "guns.held": 0,      # gun in hand last tick (0 none, 1 AR, 2 revolver, 3 sniper)
    "guns.rgun": 0,      # gun being reloaded
    "guns.rld": 0,       # tick the reload started
    "guns.snk": 0,       # sneaking last tick
    "guns.tap": -100,    # tick of the last sneak press
    "guns.msg": 0,       # show the message until this tick
    "guns.msgid": 0,     # 1 no ammo, 2 fully loaded, 3 reload cancelled
    "guns.eq": -1000,    # tick the gun was equipped (controls hint)
    "guns.casing": -1,   # tick to play the casing clink
    "guns.cyc": -1,      # tick to cycle the sniper bolt
    "guns.auto": -1,     # tick to start an automatic reload
}
CONSTANTS = [3, 10, 16, 20, 70, 85, 100, 1000]


def build_functions():
    # -------- load / tick / uninstall
    load = ["# GUNS: Depths of Danger (Java Edition)",
            "scoreboard objectives add guns.data dummy",
            "scoreboard objectives add guns.config dummy",
            "scoreboard objectives add guns.init dummy"]
    load += [f"scoreboard objectives add {o} dummy" for o in PLAYER_SCORES]
    load += ["execute unless score #now guns.data matches -2147483648.. run scoreboard players set #now guns.data 0",
             "# set to 0 to stop bullets from breaking glass",
             "execute unless score #break_glass guns.config matches 0..1 run scoreboard players set #break_glass guns.config 1"]
    load += [f"scoreboard players set #c{n} guns.data {n}" for n in CONSTANTS]
    fn("load", load)

    fn("tick", [
        "scoreboard players add #now guns.data 1",
        "scoreboard players operation #hud guns.data = #now guns.data",
        "scoreboard players operation #hud guns.data %= #c3 guns.data",
        "execute as @a unless score @s guns.init matches 1 run function guns:player/init",
        "execute as @a[gamemode=!spectator] at @s run function guns:player/tick",
    ])

    fn("player/init", [f"scoreboard players set @s {o} {v}" for o, v in PLAYER_SCORES.items()]
       + ["scoreboard players set @s guns.init 1"])

    uninstall = ["# Removes every score and stops the pack. Disable the pack afterwards with",
                 "# /datapack disable \"file/GUNS_DP\" (or the zip name).",
                 "scoreboard objectives remove guns.data",
                 "scoreboard objectives remove guns.config",
                 "scoreboard objectives remove guns.init"]
    uninstall += [f"scoreboard objectives remove {o}" for o in PLAYER_SCORES]
    uninstall += ["tellraw @s " + comp(txt("GUNS scores removed. Disable the data pack now to finish uninstalling.",
                                           "yellow"))]
    fn("uninstall", uninstall)

    # -------- give (custom items do not appear in the creative inventory)
    for iid in list(GUNS) + list(AMMO):
        fn(f"give/{iid}", [f"loot give @s loot guns:items/{iid}"])
    fn("give/all", [f"loot give @s loot guns:items/{iid}" for iid in list(GUNS) + list(AMMO)])

    # -------- held gun detection (sets #held)
    held = ["scoreboard players set #held guns.data 0",
            f"execute unless items entity @s weapon.mainhand *[custom_data~{{guns:{{kind:\"gun\"}}}}] run return 0"]
    held += [f"execute if items entity @s weapon.mainhand {gun_pred(gid)} run scoreboard players set #held guns.data {g['num']}"
             for gid, g in GUNS.items()]
    fn("player/detect_held", held)

    # -------- player tick
    tick = ["function guns:player/detect_held",
            "execute unless score @s guns.held = #held guns.data run function guns:player/equip_changed",
            f"execute if score @s guns.casing = #now guns.data run playsound {snd('casing')} player @a ~ ~ ~ 0.7 1",
            f"execute if score @s guns.cyc = #now guns.data run playsound {snd('sniper.bolt')} player @a ~ ~1.5 ~ 1 1",
            "function guns:player/sneak",
            "execute if score #held guns.data matches 0 run return 0"]
    tick += [f"execute if score @s guns.rgun matches {g['num']} run function guns:gun/{gid}/reload_tick"
             for gid, g in GUNS.items()]
    tick += ["execute if score @s guns.auto = #now guns.data run function guns:reload/start_held",
             "execute if score #held guns.data matches 1 if score @s guns.burst >= #now guns.data run function guns:gun/assault_rifle/try_fire",
             "execute if score #held guns.data matches 3 if score @s guns.aim matches 0.. run function guns:gun/sniper_rifle/check_release",
             "execute if score #hud guns.data matches 0 run function guns:hud/tick"]
    fn("player/tick", tick)

    equip = ["execute if score @s guns.rgun matches 1.. unless score @s guns.rgun = #held guns.data run function guns:reload/cancel",
             "scoreboard players operation @s guns.held = #held guns.data",
             "scoreboard players set @s guns.burst -1",
             "scoreboard players set @s guns.auto -1",
             "scoreboard players set @s guns.aim -1",
             'execute if score #held guns.data matches 0 run return run title @s actionbar ""',
             "scoreboard players operation @s guns.eq = #now guns.data"]
    equip += [f"execute if score #held guns.data matches {g['num']} run playsound {snd(g['equip'])} player @a ~ ~1.5 ~ 0.75 1"
              for g in GUNS.values()]
    fn("player/equip_changed", equip)

    fn("player/sneak", [
        "scoreboard players set #snk guns.data 0",
        "execute if predicate guns:sneaking run scoreboard players set #snk guns.data 1",
        "execute if score #snk guns.data matches 1 if score @s guns.snk matches 0 run function guns:player/sneak_press",
        "scoreboard players operation @s guns.snk = #snk guns.data",
    ])
    fn("player/sneak_press", [
        "scoreboard players operation #d guns.data = #now guns.data",
        "scoreboard players operation #d guns.data -= @s guns.tap",
        "scoreboard players operation @s guns.tap = #now guns.data",
        "# two presses within 8 ticks: reload",
        "execute if score #d guns.data matches ..8 run function guns:player/double_tap",
    ])
    fn("player/double_tap", [
        "scoreboard players set @s guns.tap -100",
        "execute if score #held guns.data matches 1.. run function guns:reload/start_held",
    ])

    # -------- input
    fn("input/use", [
        "advancement revoke @s only guns:input/use",
        "execute unless score @s guns.init matches 1 run return 0",
        "function guns:player/detect_held",
        "execute if score #held guns.data matches 0 run return 0",
        "scoreboard players operation #gap guns.data = #now guns.data",
        "scoreboard players operation #gap guns.data -= @s guns.use",
        "scoreboard players operation @s guns.use = #now guns.data",
        "# #gap is 1 while Use is held down, 2 or more on a fresh click",
        "execute if score #held guns.data matches 1 run function guns:gun/assault_rifle/trigger",
        "execute if score #held guns.data matches 2 if score #gap guns.data matches 2.. run function guns:gun/revolver/try_fire",
        "execute if score #held guns.data matches 3 if score #gap guns.data matches 2.. run scoreboard players operation @s guns.aim = #now guns.data",
    ])
    fn("input/crafted_gun", ["advancement revoke @s only guns:input/crafted_gun",
                             f"playsound {snd('craft.gun')} ui @s ~ ~ ~ 1 1"])
    fn("input/crafted_ammo", ["advancement revoke @s only guns:input/crafted_ammo",
                              f"playsound {snd('craft.ammo')} ui @s ~ ~ ~ 1 1"])

    # -------- reload dispatch
    fn("reload/start_held", [f"execute if score #held guns.data matches {g['num']} run return run function guns:gun/{gid}/reload_start"
                             for gid, g in GUNS.items()] + ["return 0"])
    fn("reload/cancel", [
        "scoreboard players set @s guns.rgun 0",
        "scoreboard players set @s guns.msgid 3",
        "scoreboard players operation @s guns.msg = #now guns.data",
        "scoreboard players add @s guns.msg 25",
    ])
    for msgid, name, ticks in ((1, "no_ammo", 40), (2, "full", 25)):
        fn(f"hud/notify_{name}", [
            f"scoreboard players set @s guns.msgid {msgid}",
            "scoreboard players operation @s guns.msg = #now guns.data",
            f"scoreboard players add @s guns.msg {ticks}",
        ])
    fn("hud/tick", [f"execute if score #held guns.data matches {g['num']} run return run function guns:gun/{gid}/hud"
                    for gid, g in GUNS.items()])

    # -------- shot (shared)
    fn("shot/unsteady", [
        "# moving or airborne: wider spread",
        "execute if score #spr guns.data matches ..49 run scoreboard players set #spr guns.data 50",
        "scoreboard players operation #spr guns.data *= #c16 guns.data",
        "scoreboard players operation #spr guns.data /= #c10 guns.data",
    ])
    fn("shot/roll", [
        "# random point inside a circle of radius #spr (hundredths of a degree)",
        "execute store result score #rx guns.data run random value -1000..1000",
        "execute store result score #ry guns.data run random value -1000..1000",
        "scoreboard players operation #rr guns.data = #rx guns.data",
        "scoreboard players operation #rr guns.data *= #rx guns.data",
        "scoreboard players operation #t guns.data = #ry guns.data",
        "scoreboard players operation #t guns.data *= #ry guns.data",
        "scoreboard players operation #rr guns.data += #t guns.data",
        "execute if score #rr guns.data matches 1000001.. run return run function guns:shot/roll",
        "scoreboard players operation #rx guns.data *= #spr guns.data",
        "scoreboard players operation #rx guns.data /= #c1000 guns.data",
        "scoreboard players operation #ry guns.data *= #spr guns.data",
        "scoreboard players operation #ry guns.data /= #c1000 guns.data",
        "execute store result storage guns:shot yaw double 0.01 run scoreboard players get #rx guns.data",
        "execute store result storage guns:shot pitch double 0.01 run scoreboard players get #ry guns.data",
    ])

    # -------- ray
    fn("ray/start", [
        "# macro: yaw/pitch offsets from guns:shot",
        "$execute anchored eyes positioned ^ ^ ^ anchored feet rotated ~$(yaw) ~$(pitch) run function guns:ray/step",
    ])
    fn("ray/step", [
        "# entities whose hitbox contains this point",
        "execute positioned ~-0.99 ~-0.99 ~-0.99 as @e[dx=0,dy=0,dz=0,tag=!guns.shooter,tag=!guns.hit,type=!#guns:bullet_ignores] "
        "positioned ~0.98 ~0.98 ~0.98 if entity @s[dx=0,dy=0,dz=0] positioned ~0.01 ~0.01 ~0.01 run function guns:ray/hit_entity",
        "execute if score #stop guns.data matches 1 run return 0",
        "execute unless block ~ ~ ~ #guns:bullet_passable run function guns:ray/hit_block",
        "execute if score #stop guns.data matches 1 run return 0",
        "scoreboard players remove #trc guns.data 1",
        "execute if score #trc guns.data matches ..0 run function guns:ray/tracer",
        "scoreboard players remove #steps guns.data 1",
        f"execute if score #steps guns.data matches 1.. positioned ^ ^ ^{STEP} run function guns:ray/step",
    ])
    fn("ray/tracer", [
        "execute if score #gun guns.data matches 3 run particle minecraft:dust{color:[0.80,0.92,1.0],scale:0.7} ~ ~ ~ 0 0 0 0 1 force @a",
        "execute if score #gun guns.data matches 3 run return run scoreboard players set #trc guns.data 3",
        "particle minecraft:dust{color:[1.0,0.83,0.45],scale:0.5} ~ ~ ~ 0 0 0 0 1 force @a",
        "scoreboard players set #trc guns.data 8",
    ])
    fn("ray/hit_block", [
        "execute if score #break_glass guns.config matches 1 if block ~ ~ ~ #guns:shatterable run return run function guns:ray/shatter",
        "scoreboard players set #stop guns.data 1",
        f"execute positioned ^ ^ ^-{STEP} run function guns:fx/impact",
    ])
    fn("ray/shatter", [
        "setblock ~ ~ ~ minecraft:air destroy",
        "scoreboard players operation #mult guns.data *= #c85 guns.data",
        "scoreboard players operation #mult guns.data /= #c100 guns.data",
    ])
    fn("ray/hit_entity", [
        "# runs as the entity that was hit, at the hit point",
        "execute if score #stop guns.data matches 1 run return 0",
        "tag @s add guns.hit",
        "execute if entity @s[type=player,gamemode=creative] run return 0",
        "execute if entity @s[type=player,gamemode=spectator] run return 0",
        "execute if entity @s[type=#guns:tameable] if function guns:ray/check_pet run return 0",
        "# headshot: the hit point is at most 0.28 blocks below the eyes",
        "execute summon minecraft:marker run function guns:ray/marker_y",
        "scoreboard players operation #hy guns.data = #my guns.data",
        "execute at @s anchored eyes positioned ^ ^ ^ summon minecraft:marker run function guns:ray/marker_y",
        "scoreboard players remove #my guns.data 280",
        "scoreboard players set #hs guns.data 0",
        "execute if score #hy guns.data >= #my guns.data run scoreboard players set #hs guns.data 1",
        "scoreboard players operation #dmg guns.data = #base guns.data",
        "scoreboard players operation #dmg guns.data *= #mult guns.data",
        "scoreboard players operation #dmg guns.data /= #c100 guns.data",
        "execute if score #hs guns.data matches 1 run scoreboard players operation #dmg guns.data *= #hsm guns.data",
        "execute if score #hs guns.data matches 1 run scoreboard players operation #dmg guns.data /= #c100 guns.data",
        "execute store result storage guns:shot dmg double 0.01 run scoreboard players get #dmg guns.data",
        "function guns:ray/damage with storage guns:shot",
        "particle minecraft:crit ~ ~ ~ 0.1 0.1 0.1 0.2 6",
        "execute if score #hs guns.data matches 1 run particle minecraft:damage_indicator ~ ~ ~ 0.1 0.1 0.1 0.1 3",
        f"execute if score #hs guns.data matches 0 as @e[type=player,tag=guns.shooter,limit=1] at @s run playsound {snd('hit')} ui @s ~ ~ ~ 0.8 1",
        f"execute if score #hs guns.data matches 1 as @e[type=player,tag=guns.shooter,limit=1] at @s run playsound {snd('headshot')} ui @s ~ ~ ~ 1 1",
        "# pierce: next target takes 70% damage",
        "execute if score #pierce guns.data matches ..0 run scoreboard players set #stop guns.data 1",
        "scoreboard players remove #pierce guns.data 1",
        "scoreboard players operation #mult guns.data *= #c70 guns.data",
        "scoreboard players operation #mult guns.data /= #c100 guns.data",
    ])
    fn("ray/marker_y", [
        "execute store result score #my guns.data run data get entity @s Pos[1] 1000",
        "kill @s",
    ])
    fn("ray/damage", [
        "$damage @s $(dmg) guns:bullet by @e[tag=guns.shooter,limit=1]",
    ])
    fn("ray/check_pet", [
        "execute unless data storage guns:shot owner run data modify storage guns:shot owner set from entity @e[tag=guns.shooter,limit=1] UUID",
        "return run function guns:ray/own_pet with storage guns:shot",
    ])
    fn("ray/own_pet", [
        "$execute if entity @s[nbt={Owner:$(owner)}] run return 1",
        "return 0",
    ])

    # -------- effects
    fn("fx/muzzle", [
        "particle minecraft:small_flame ~ ~ ~ 0.02 0.02 0.02 0.01 3",
        "particle minecraft:flame ~ ~ ~ 0.01 0.01 0.01 0.005 1",
        "particle minecraft:smoke ~ ~ ~ 0.03 0.03 0.03 0.01 4",
    ])
    fn("fx/impact", [
        "particle minecraft:smoke ~ ~ ~ 0.04 0.04 0.04 0.01 4",
        f"playsound {snd('impact')} neutral @a ~ ~ ~ 2 1",
        f"execute if block ^ ^ ^{STEP} #minecraft:mineable/pickaxe run return run function guns:fx/impact_hard",
        "particle minecraft:poof ~ ~ ~ 0.05 0.05 0.05 0.02 3",
    ])
    fn("fx/impact_hard", [
        "particle minecraft:crit ~ ~ ~ 0.05 0.05 0.05 0.35 8",
        "particle minecraft:electric_spark ~ ~ ~ 0.05 0.05 0.05 0.4 3",
        f"execute if predicate guns:ricochet run playsound {snd('ricochet')} neutral @a ~ ~ ~ 2.5 1",
    ])

    for gid, g in GUNS.items():
        build_gun(gid, g)


def build_gun(gid, g):
    p = f"gun/{gid}"
    mag = g["mag_obj"]
    num = g["num"]
    pred = ammo_pred(g["ammo"])

    if gid == "assault_rifle":
        fn(f"{p}/trigger", [
            "# a fresh click fires a 3-round burst, holding Use keeps firing",
            f"execute if score #gap guns.data matches 2.. run function {'guns:' + p}/start_burst",
            f"function guns:{p}/try_fire",
        ])
        fn(f"{p}/start_burst", [
            "scoreboard players operation @s guns.burst = #now guns.data",
            f"scoreboard players add @s guns.burst {g['delay'] * (g['burst'] - 1) + 1}",
        ])
    if gid == "sniper_rifle":
        fn(f"{p}/check_release", [
            "# fires when the scope comes down (Use released)",
            "scoreboard players operation #d guns.data = #now guns.data",
            "scoreboard players operation #d guns.data -= @s guns.use",
            "execute if score #d guns.data matches ..1 run return 0",
            "scoreboard players operation #aimt guns.data = @s guns.use",
            "scoreboard players operation #aimt guns.data -= @s guns.aim",
            "scoreboard players set @s guns.aim -1",
            f"function guns:{p}/try_fire",
        ])

    fn(f"{p}/try_fire", [
        "execute if score @s guns.rgun matches 1.. run return 0",
        "execute if score @s guns.next > #now guns.data run return 0",
        f"execute if score @s {mag} matches ..0 run return run function guns:{p}/empty",
        f"scoreboard players remove @s {mag} 1",
        "scoreboard players operation @s guns.next = #now guns.data",
        f"scoreboard players add @s guns.next {g['delay']}",
        "scoreboard players set @s guns.eq -1000",
        f"function guns:{p}/shoot",
        f"execute if score @s {mag} matches ..0 run function guns:{p}/last_round",
    ])
    fn(f"{p}/last_round", [
        "scoreboard players set @s guns.burst -1",
        "scoreboard players operation @s guns.auto = #now guns.data",
        f"scoreboard players add @s guns.auto {max(8, g['delay'])}",
    ])
    fn(f"{p}/empty", [
        "scoreboard players operation @s guns.next = #now guns.data",
        "scoreboard players add @s guns.next 8",
        "scoreboard players set @s guns.burst -1",
        f"execute store result score #ok guns.data run function guns:{p}/reload_start",
        f"execute if score #ok guns.data matches 0 run playsound {snd('dry_fire')} player @a ~ ~1.5 ~ 0.8 1",
    ])

    if gid == "sniper_rifle":
        spread = [
            f"scoreboard players set #spr guns.data {g['spread']}",
            "# scoped for at least 8 ticks: dead accurate",
            f"execute if score #aimt guns.data matches 8.. run scoreboard players set #spr guns.data {g['spread_aim']}",
        ]
    else:
        spread = [
            f"scoreboard players set #spr guns.data {g['spread']}",
            f"execute if predicate guns:sneaking run scoreboard players set #spr guns.data {g['spread_aim']}",
        ]
    spread.append("execute if predicate guns:unsteady run function guns:shot/unsteady")
    fn(f"{p}/spread", spread)

    shoot = [
        f"function guns:{p}/spread",
        "function guns:shot/roll",
        f"scoreboard players set #gun guns.data {num}",
        f"scoreboard players set #base guns.data {g['damage'] * 100}",
        f"scoreboard players set #hsm guns.data {g['headshot']}",
        f"scoreboard players set #pierce guns.data {g['pierce']}",
        "scoreboard players set #mult guns.data 100",
        f"scoreboard players set #steps guns.data {int(g['range'] / STEP)}",
        "scoreboard players set #trc guns.data 5",
        "scoreboard players set #stop guns.data 0",
        "data remove storage guns:shot owner",
        f"playsound {snd(g['fire'])} player @a ~ ~1.5 ~ {g['fire_volume']} 1",
        "execute anchored eyes positioned ^-0.28 ^-0.2 ^0.9 run function guns:fx/muzzle",
        "tag @s add guns.shooter",
        "function guns:ray/start with storage guns:shot",
        "tag @s remove guns.shooter",
        "tag @e[tag=guns.hit] remove guns.hit",
        f"rotate @s ~ ~-{g['recoil']}",
    ]
    if g["casing"]:
        shoot += ["scoreboard players operation @s guns.casing = #now guns.data",
                  f"scoreboard players add @s guns.casing {g['casing']}"]
    if g["cycle"]:
        shoot += ["scoreboard players operation @s guns.cyc = #now guns.data",
                  f"scoreboard players add @s guns.cyc {g['cycle']}"]
    fn(f"{p}/shoot", shoot)

    # ---- reload
    start = [
        "execute if score @s guns.rgun matches 1.. run return 1",
        f"execute if score @s {mag} matches {g['magazine']}.. run function guns:hud/notify_full",
        f"execute if score @s {mag} matches {g['magazine']}.. run return 0",
        f"execute store result score #have guns.data run clear @s {pred} 0",
        "execute unless entity @s[gamemode=creative] if score #have guns.data matches 0 run function guns:hud/notify_no_ammo",
        "execute unless entity @s[gamemode=creative] if score #have guns.data matches 0 run return 0",
        f"scoreboard players set @s guns.rgun {num}",
        "scoreboard players operation @s guns.rld = #now guns.data",
        "scoreboard players set @s guns.burst -1",
        "scoreboard players set @s guns.auto -1",
        "scoreboard players set @s guns.aim -1",
    ]
    start += [f"playsound {snd(s)} player @a ~ ~1.5 ~ 0.9 1" for t, s in g["reload_sounds"] if t == 0]
    start.append("return 1")
    fn(f"{p}/reload_start", start)

    rtick = ["scoreboard players operation #el guns.data = #now guns.data",
             "scoreboard players operation #el guns.data -= @s guns.rld"]
    rtick += [f"execute if score #el guns.data matches {t} run playsound {snd(s)} player @a ~ ~1.5 ~ 0.9 1"
              for t, s in g["reload_sounds"] if t > 0]
    rtick.append(f"execute if score #el guns.data matches {g['reload_ticks']}.. run function guns:{p}/reload_finish")
    fn(f"{p}/reload_tick", rtick)

    fn(f"{p}/reload_finish", [
        "scoreboard players set @s guns.rgun 0",
        f"scoreboard players set #need guns.data {g['magazine']}",
        f"scoreboard players operation #need guns.data -= @s {mag}",
        f"execute if entity @s[gamemode=creative] run return run scoreboard players set @s {mag} {g['magazine']}",
        f"execute store result score #have guns.data run clear @s {pred} 0",
        "scoreboard players operation #need guns.data < #have guns.data",
        "execute store result storage guns:tmp n int 1 run scoreboard players get #need guns.data",
        f"function guns:{p}/take_ammo with storage guns:tmp",
        f"scoreboard players operation @s {mag} += #need guns.data",
    ])
    fn(f"{p}/take_ammo", [f"$clear @s {pred} $(n)"])

    build_hud(gid, g)


def build_hud(gid, g):
    p = f"gun/{gid}"
    mag = g["mag_obj"]
    name = g["name"]
    low = -(-g["magazine"] // 4)  # ceil(magazine / 4)
    sniper = gid == "sniper_rifle"

    hud = [
        f"execute if score @s guns.msg > #now guns.data run return run function guns:{p}/hud_message",
        f"execute if score @s guns.rgun matches 1.. run return run function guns:{p}/hud_reload",
        "scoreboard players operation #t guns.data = #now guns.data",
        "scoreboard players operation #t guns.data -= @s guns.eq",
        f"execute if score #t guns.data matches ..50 if score @s guns.aim matches ..-1 run return run title @s actionbar "
        + comp([txt(name + "  ", "white"), txt("• ", "dark_gray"), txt(g["hint"], "gray")]),
        f"execute store result score #res guns.data run clear @s {ammo_pred(g['ammo'])} 0",
        "scoreboard players set #st guns.data 2",
        f"execute if score @s {mag} matches ..{low} run scoreboard players set #st guns.data 1",
        f"execute if score @s {mag} matches ..0 run scoreboard players set #st guns.data 0",
        "execute if score #st guns.data matches 0 if score #res guns.data matches 0 unless entity @s[gamemode=creative] run scoreboard players set #st guns.data 3",
        "scoreboard players set #cr guns.data 0",
        "execute if entity @s[gamemode=creative] run scoreboard players set #cr guns.data 1",
        "scoreboard players set #sc guns.data 0",
    ]
    if sniper:
        hud += ["scoreboard players operation #t guns.data = #now guns.data",
                "scoreboard players operation #t guns.data -= @s guns.aim",
                "execute if score @s guns.aim matches 0.. if score #t guns.data matches 8.. run scoreboard players set #sc guns.data 1"]
    colors = {0: "red", 1: "gold", 2: "yellow", 3: "red"}
    for st in (0, 1, 2, 3):
        for cr in (0, 1):
            if st == 3 and cr == 1:
                continue
            for sc in ((0, 1) if sniper else (0,)):
                parts = [txt(name + "  ", "white"),
                         {"score": {"name": "@s", "objective": mag}, "color": colors[st]},
                         txt(f"/{g['magazine']}", "gray"),
                         txt("  |  ", "dark_gray"),
                         txt(f"{g['ammo_name']}: ", "gray")]
                parts.append(txt("∞", "white") if cr else
                             {"score": {"name": "#res", "objective": "guns.data"}, "color": "white"})
                if st == 0:
                    parts.append(txt("  [EMPTY]", "red"))
                if st == 3:
                    parts.append(txt("  [NO AMMO]", "red"))
                if sc:
                    parts.append(txt("  [SCOPED]", "green"))
                cond = f"execute if score #st guns.data matches {st} if score #cr guns.data matches {cr}"
                if sniper:
                    cond += f" if score #sc guns.data matches {sc}"
                hud.append(f"{cond} run return run title @s actionbar {comp(parts)}")
    fn(f"{p}/hud", hud)

    reload = [
        "scoreboard players operation #el guns.data = #now guns.data",
        "scoreboard players operation #el guns.data -= @s guns.rld",
        f"scoreboard players set #rt guns.data {g['reload_ticks']}",
        "scoreboard players operation #pct guns.data = #el guns.data",
        "scoreboard players operation #pct guns.data *= #c100 guns.data",
        "scoreboard players operation #pct guns.data /= #rt guns.data",
        "scoreboard players operation #seg guns.data = #el guns.data",
        "scoreboard players operation #seg guns.data *= #c20 guns.data",
        "scoreboard players operation #seg guns.data /= #rt guns.data",
    ]
    for seg in range(21):
        parts = [txt(f"Reloading {name}  ", "gold"), txt("|" * seg, "green"), txt("|" * (20 - seg), "dark_gray"),
                 txt("  ", "white"), {"score": {"name": "#pct", "objective": "guns.data"}, "color": "white"},
                 txt("%", "white")]
        rng = f"{seg}" if seg < 20 else "20.."
        reload.append(f"execute if score #seg guns.data matches {rng} run return run title @s actionbar {comp(parts)}")
    fn(f"{p}/hud_reload", reload)

    fn(f"{p}/hud_message", [
        "execute if score @s guns.msgid matches 1 run return run title @s actionbar "
        + comp([txt(f"No {g['ammo_name']} rounds! ", "red"), txt("Craft them from iron nuggets.", "gray")]),
        "execute if score @s guns.msgid matches 2 run return run title @s actionbar "
        + comp(txt(f"{name} is fully loaded", "gray")),
        "execute if score @s guns.msgid matches 3 run return run title @s actionbar " + comp(txt("Reload cancelled", "gray")),
    ])


# ---------------------------------------------------------------- resource pack
def display_for(scale_fp, scale_tp):
    """Holds the sprite (muzzle in the top-right corner) level, pointing forward."""
    return {
        "thirdperson_righthand": {"rotation": [0, -90, 48], "translation": [0, 3.5, 0.5],
                                  "scale": [scale_tp] * 3},
        "thirdperson_lefthand": {"rotation": [0, 90, -48], "translation": [0, 3.5, 0.5],
                                 "scale": [scale_tp] * 3},
        "firstperson_righthand": {"rotation": [0, -90, -40], "translation": [1.13, 3.2, 1.13],
                                  "scale": [scale_fp] * 3},
        "firstperson_lefthand": {"rotation": [0, 90, 40], "translation": [1.13, 3.2, 1.13],
                                 "scale": [scale_fp] * 3},
    }


def build_resource_pack():
    put_json(f"{RP}/pack.mcmeta", {
        "pack": {
            "description": "GUNS: Depths of Danger - textures, sounds and names",
            "min_format": RESOURCE_FORMAT,
            "max_format": RESOURCE_FORMAT,
        }
    })
    scales = {"assault_rifle": (0.75, 0.9), "revolver": (0.6, 0.7), "sniper_rifle": (0.85, 1.0)}
    for iid in list(GUNS) + list(AMMO):
        put_json(f"{RP}/assets/guns/items/{iid}.json",
                 {"model": {"type": "minecraft:model", "model": f"guns:item/{iid}"}})
        model = {"parent": "minecraft:item/generated", "textures": {"layer0": f"guns:item/{iid}"}}
        if iid in GUNS:
            model["display"] = display_for(*scales[iid])
        put_json(f"{RP}/assets/guns/models/item/{iid}.json", model)

    lang = {f"item.guns.{gid}": g["name"] for gid, g in GUNS.items()}
    lang.update({f"item.guns.{aid}": a["name"] for aid, a in AMMO.items()})
    lang.update({
        "death.attack.guns.bullet": "%1$s was shot",
        "death.attack.guns.bullet.player": "%1$s was shot by %2$s",
        "death.attack.guns.bullet.item": "%1$s was shot by %2$s using %3$s",
    })
    lang.update({f"subtitles.guns.{k}": v for k, v in SUBTITLES.items()})
    put_json(f"{RP}/assets/guns/lang/en_us.json", lang)

    with open(os.path.join(BEDROCK_RP, "sounds", "sound_definitions.json"), encoding="utf-8") as fh:
        bedrock = json.load(fh)["sound_definitions"]
    sounds = {}
    for event, d in bedrock.items():
        key = event[len("guns."):]
        if key not in SUBTITLES:
            continue  # Bedrock-only (workbench, scope)
        entries = []
        for s in d["sounds"]:
            path = s["name"][len("sounds/guns/"):]
            e = {"name": f"guns:{path}"}
            if s.get("volume", 1.0) != 1.0:
                e["volume"] = s["volume"]
            entries.append(e)
        sounds[key] = {"sounds": entries, "subtitle": f"subtitles.guns.{key}"}
    sounds["silence"] = {"sounds": [{"name": "guns:common/silence"}]}
    put_json(f"{RP}/assets/guns/sounds.json", sounds)


def copy_assets():
    tex_src = os.path.join(BEDROCK_RP, "textures", "items", "guns")
    tex_dst = os.path.join(RP, "assets", "guns", "textures", "item")
    os.makedirs(tex_dst, exist_ok=True)
    for iid in list(GUNS) + list(AMMO):
        shutil.copyfile(os.path.join(tex_src, iid + ".png"), os.path.join(tex_dst, iid + ".png"))

    snd_src = os.path.join(BEDROCK_RP, "sounds", "guns")
    snd_dst = os.path.join(RP, "assets", "guns", "sounds")
    for sub in ("assault_rifle", "revolver", "sniper", "common"):
        os.makedirs(os.path.join(snd_dst, sub), exist_ok=True)
        for f in sorted(os.listdir(os.path.join(snd_src, sub))):
            if f.endswith(".ogg") and not f.startswith("scope_"):
                shutil.copyfile(os.path.join(snd_src, sub, f), os.path.join(snd_dst, sub, f))
    silence = os.path.join(snd_dst, "common", "silence.ogg")
    if not os.path.exists(silence):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=44100:cl=mono", "-t", "0.05", "-c:a", "libvorbis", "-q:a", "0", silence],
                       check=True)

    icon = os.path.join(BEDROCK_RP, "pack_icon.png")
    shutil.copyfile(icon, os.path.join(RP, "pack.png"))
    os.makedirs(DP, exist_ok=True)
    shutil.copyfile(icon, os.path.join(DP, "pack.png"))


def main():
    for folder in (os.path.join(DP, "data"), os.path.join(RP, "assets", "guns", "models"),
                   os.path.join(RP, "assets", "guns", "items")):
        shutil.rmtree(folder, ignore_errors=True)
    build_data_pack()
    build_resource_pack()
    for path, content in files.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    copy_assets()
    n_fn = sum(1 for p in files if p.endswith(".mcfunction"))
    print(f"java/GUNS_DP + java/GUNS_RP: {len(files)} files written ({n_fn} functions)")


if __name__ == "__main__":
    main()
