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

# ---------------------------------------------------------------- Java Edition
JDP = os.path.join(ROOT, "java", "GUNS_DP")
JRP = os.path.join(ROOT, "java", "GUNS_RP")
jjson = {}
for base in (JDP, JRP):
    for p in glob.glob(os.path.join(base, "**", "*.json"), recursive=True) + [os.path.join(base, "pack.mcmeta")]:
        jjson[p] = load(p)
functions = {}
for p in glob.glob(os.path.join(JDP, "data", "*", "function", "**", "*.mcfunction"), recursive=True):
    rel = os.path.relpath(p, os.path.join(JDP, "data"))
    ns, _, rest = rel.split(os.sep, 2)
    functions[f"{ns}:{rest[:-len('.mcfunction')].replace(os.sep, '/')}"] = open(p, encoding="utf-8").read()
java_sounds = jjson[os.path.join(JRP, "assets", "guns", "sounds.json")]
for sid, d in java_sounds.items():
    for s in d["sounds"]:
        name = (s["name"] if isinstance(s, dict) else s).split(":", 1)[1]
        check(os.path.exists(os.path.join(JRP, "assets", "guns", "sounds", name + ".ogg")),
              f"java sound {sid}: missing {name}.ogg")
refs = " ".join(functions.values()) + " ".join(json.dumps(v) for v in jjson.values())
for fid in sorted(set(re.findall(r"function (guns:[a-z_/]+)", refs)) | set(re.findall(r'"function": "(guns:[a-z_/]+)"', refs))):
    check(fid in functions, f"java: unknown function {fid}")
for sid in sorted(set(re.findall(r"playsound guns:([a-z_.]+)", refs)) | set(re.findall(r'"sound_id": "guns:([a-z_.]+)"', refs))):
    check(sid in java_sounds, f"java: undefined sound guns:{sid}")
for tag in ("load", "tick"):
    for fid in jjson[os.path.join(JDP, "data", "minecraft", "tags", "function", tag + ".json")]["values"]:
        check(fid in functions, f"java: #{tag} lists unknown function {fid}")
for model_id in sorted(set(re.findall(r'"minecraft:item_model": "guns:([a-z_]+)"', refs))):
    item = os.path.join(JRP, "assets", "guns", "items", model_id + ".json")
    check(os.path.exists(item), f"java: no item model definition for guns:{model_id}")
    if os.path.exists(item):
        model = jjson[item]["model"]["model"].split(":", 1)[1]
        mpath = os.path.join(JRP, "assets", "guns", "models", model + ".json")
        check(os.path.exists(mpath), f"java: missing model {model}")
        if os.path.exists(mpath):
            tex = jjson[mpath]["textures"]["layer0"].split(":", 1)[1]
            check(os.path.exists(os.path.join(JRP, "assets", "guns", "textures", tex + ".png")),
                  f"java: missing texture {tex}.png")
for p in glob.glob(os.path.join(JDP, "data", "guns", "recipe", "*.json")):
    r = jjson[p]
    used = set("".join(r["pattern"])) - {" "}
    check(used == set(r["key"]), f"java recipe {os.path.basename(p)}: pattern/key mismatch")
    check(len({len(row) for row in r["pattern"]}) == 1, f"java recipe {os.path.basename(p)}: rows differ in width")
lang = jjson[os.path.join(JRP, "assets", "guns", "lang", "en_us.json")]
for key in sorted(set(re.findall(r'"translate": "([a-z_.]+)"', refs))):
    check(key in lang, f"java: missing translation {key}")

if errors:
    print("FAILED:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print(f"OK: {len(jsons)} JSON files, {len(items)} items, {len(blocks)} block(s), "
      f"{len(sdefs)} sound events, {len(particles)} particles")
print(f"OK (Java): {len(jjson)} JSON files, {len(functions)} functions, {len(java_sounds)} sound events")
