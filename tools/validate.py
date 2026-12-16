#!/usr/bin/env python3
"""Static checks for the GUNS add-on: every file parses and every reference
(textures, sounds, particles, recipe items, pack dependencies) resolves.

Usage: python3 tools/validate.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(ROOT, "packs", "GUNS_BP")
RP = os.path.join(ROOT, "packs", "GUNS_RP")
errors = []


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        errors.append(f"{os.path.relpath(path, ROOT)}: invalid JSON ({e})")
        return None


def check(cond, msg):
    if not cond:
        errors.append(msg)


jsons = {p: load(p) for p in glob.glob(os.path.join(ROOT, "packs", "**", "*.json"), recursive=True)}

# manifests reference each other
bp_m, rp_m = jsons[os.path.join(BP, "manifest.json")], jsons[os.path.join(RP, "manifest.json")]
bp_deps = {d.get("uuid") for d in bp_m["dependencies"]}
rp_deps = {d.get("uuid") for d in rp_m["dependencies"]}
check(rp_m["header"]["uuid"] in bp_deps, "BP manifest does not depend on the RP")
check(bp_m["header"]["uuid"] in rp_deps, "RP manifest does not depend on the BP")
uuids = [bp_m["header"]["uuid"], rp_m["header"]["uuid"]] + [m["uuid"] for m in bp_m["modules"] + rp_m["modules"]]
check(len(set(uuids)) == len(uuids), "duplicate UUIDs in manifests")

# items -> icons -> png
item_tex = jsons[os.path.join(RP, "textures", "item_texture.json")]["texture_data"]
items = set()
for p in glob.glob(os.path.join(BP, "items", "*.json")):
    d = jsons[p]["minecraft:item"]
    items.add(d["description"]["identifier"])
    icon = d["components"]["minecraft:icon"]
    check(icon in item_tex, f"{os.path.basename(p)}: icon '{icon}' missing from item_texture.json")
for key, v in item_tex.items():
    check(os.path.exists(os.path.join(RP, v["textures"] + ".png")), f"item texture {key} -> missing PNG")

# blocks -> terrain textures
terrain = jsons[os.path.join(RP, "textures", "terrain_texture.json")]["texture_data"]
blocks = set()
for p in glob.glob(os.path.join(BP, "blocks", "*.json")):
    d = jsons[p]["minecraft:block"]
    blocks.add(d["description"]["identifier"])
    for face, inst in d["components"]["minecraft:material_instances"].items():
        check(inst["texture"] in terrain, f"{os.path.basename(p)}: {face} texture '{inst['texture']}' not in terrain_texture.json")
for key, v in terrain.items():
    check(os.path.exists(os.path.join(RP, v["textures"] + ".png")), f"terrain texture {key} -> missing PNG")

# recipes
known = items | blocks
for p in glob.glob(os.path.join(BP, "recipes", "*.json")):
    r = jsons[p]
    body = r.get("minecraft:recipe_shaped") or r.get("minecraft:recipe_shapeless")
    check(body is not None, f"{os.path.basename(p)}: unknown recipe type")
    if not body:
        continue
    res = body["result"]["item"]
    check(res in known, f"{os.path.basename(p)}: result {res} is not defined by the add-on")
    if "pattern" in body:
        chars = set("".join(body["pattern"])) - {" "}
        check(chars == set(body["key"]), f"{os.path.basename(p)}: pattern keys {chars} != key map {set(body['key'])}")
        check(len(body["pattern"]) <= 3 and all(len(row) <= 3 for row in body["pattern"]), f"{os.path.basename(p)}: pattern larger than 3x3")
    for ing in body.get("key", {}).values():
        item = ing["item"] if isinstance(ing, dict) else ing
        check(item.startswith("minecraft:") or item in known, f"{os.path.basename(p)}: unknown ingredient {item}")
    check(body.get("tags"), f"{os.path.basename(p)}: no tags")

# sounds
sdefs = jsons[os.path.join(RP, "sounds", "sound_definitions.json")]["sound_definitions"]
for sid, d in sdefs.items():
    for s in d["sounds"]:
        name = s["name"] if isinstance(s, dict) else s
        check(os.path.exists(os.path.join(RP, name + ".ogg")), f"sound {sid}: missing {name}.ogg")

# scripts -> sounds / particles
particles = set()
for p in glob.glob(os.path.join(RP, "particles", "*.json")):
    particles.add(jsons[p]["particle_effect"]["description"]["identifier"])
script = ""
for p in glob.glob(os.path.join(BP, "scripts", "*.js")):
    script += open(p, encoding="utf-8").read()
for sid in sorted(set(re.findall(r'"(guns\.[a-z_.]+)"', script))):
    check(sid in sdefs, f"script uses undefined sound '{sid}'")
for pid in sorted(set(re.findall(r'"(guns:[a-z_]+)"', script))):
    check(pid in particles or pid in known, f"script references unknown id '{pid}'")

# block sounds + lang
check(os.path.exists(os.path.join(RP, "texts", "en_US.lang")), "missing en_US.lang")

if errors:
    print("FAILED:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print(f"OK: {len(jsons)} JSON files, {len(items)} items, {len(blocks)} block(s), "
      f"{len(sdefs)} sound events, {len(particles)} particles")
