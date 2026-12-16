#!/usr/bin/env python3
"""In-game tests for the Java Edition data pack.

Downloads Mojang's official Minecraft 26.4 server and Java runtime into
.cache/java_test (once), then runs the data pack on Mojang's GameTest server:

  * guns_test data pack (generated below): shoots armor-stand "shooters" at
    husks and checks exact damage, headshots, glass, piercing, walls, pets,
    the give/loot tables and leftover entities;
  * Harness.java: a mock player that right-clicks, holds, releases and
    double-taps sneak with each gun, plus every crafting recipe.

Usage:  python3 tools/java_test/run_tests.py
Exit code 0 when every check passes.

Running Minecraft server software means accepting the Minecraft EULA
(https://aka.ms/MinecraftEULA). Do not run this if you do not accept it.
"""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(ROOT, ".cache", "java_test")
VERSION = "26.4"
MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
RUNTIMES = "https://launchermeta.mojang.com/v1/products/java-runtime/2ec0cc96c44e5a76b9c8b7c39df7210883d12871/all.json"


def fetch(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def fetch_json(url):
    return json.loads(fetch(url))


def download(url, path, sha1=None):
    if os.path.exists(path):
        return
    data = fetch(url)
    if sha1 and hashlib.sha1(data).hexdigest() != sha1:
        raise SystemExit(f"checksum mismatch for {url}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def runtime_platform():
    system, machine = platform.system(), platform.machine().lower()
    if system == "Linux":
        return "linux"
    if system == "Darwin":
        return "mac-os-arm64" if machine in ("arm64", "aarch64") else "mac-os"
    if system == "Windows":
        return "windows-arm64" if machine in ("arm64", "aarch64") else "windows-x64"
    raise SystemExit(f"unsupported platform {system}")


def get_server():
    versions = fetch_json(MANIFEST)["versions"]
    meta = fetch_json(next(v["url"] for v in versions if v["id"] == VERSION))
    server = meta["downloads"]["server"]
    jar = os.path.join(CACHE, f"server-{VERSION}.jar")
    print("server jar:", "cached" if os.path.exists(jar) else "downloading")
    download(server["url"], jar, server["sha1"])
    return jar, meta["javaVersion"]["component"]


def get_java(component):
    home = os.path.join(CACHE, component)
    exe = "java.exe" if os.name == "nt" else "java"
    java = os.path.join(home, "bin", exe)
    if os.path.exists(java):
        return java, os.path.join(home, "bin", "javac.exe" if os.name == "nt" else "javac")
    print("java runtime: downloading", component)
    entry = fetch_json(RUNTIMES)[runtime_platform()][component][0]
    files = fetch_json(entry["manifest"]["url"])["files"]
    for path, info in files.items():
        target = os.path.join(home, path)
        if info["type"] == "directory":
            os.makedirs(target, exist_ok=True)
        elif info["type"] == "file":
            raw = info["downloads"]["raw"]
            download(raw["url"], target, raw["sha1"])
            if info.get("executable"):
                os.chmod(target, 0o755)
        elif info["type"] == "link" and not os.path.lexists(target):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.symlink(info["target"], target)
    return java, os.path.join(home, "bin", "javac.exe" if os.name == "nt" else "javac")


def unpack_bundler(jar):
    """The server jar is a bundler: pull out the game jar and its libraries."""
    out = os.path.join(CACHE, "lib")
    if not os.path.isdir(out):
        with zipfile.ZipFile(jar) as zf:
            for listing, folder in (("META-INF/libraries.list", "libraries"), ("META-INF/versions.list", "versions")):
                for line in zf.read(listing).decode().splitlines():
                    path = line.split("\t")[2]
                    target = os.path.join(out, folder, path)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target, "wb") as fh:
                        fh.write(zf.read(f"META-INF/{folder}/{path}"))
    jars = []
    for base, _, files in os.walk(out):
        jars += [os.path.join(base, f) for f in files if f.endswith(".jar")]
    return os.pathsep.join(sorted(jars))


# ---------------------------------------------------------------- test pack
def write_test_pack(out):
    shutil.rmtree(out, ignore_errors=True)

    def w(path, content):
        path = os.path.join(out, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content if isinstance(content, str) else json.dumps(content, indent=1))

    w("pack.mcmeta", {"pack": {"description": "GUNS tests", "min_format": 129, "max_format": 129}})
    w("data/guns_test/test_environment/env.json", {"type": "minecraft:all_of", "definitions": []})
    # setup_ticks keeps the server alive while the checks and the harness run
    w("data/guns_test/test_instance/run.json", {
        "type": "minecraft:function", "environment": "guns_test:env", "function": "minecraft:always_pass",
        "max_ticks": 400, "setup_ticks": 700, "structure": "minecraft:empty"})
    w("data/minecraft/tags/function/tick.json", {"values": ["guns_test:tick"]})

    def expect_health(label, sel, lo, hi):
        return [f"execute store result score #v t run data get entity {sel} Health 100",
                f"execute if score #v t matches {lo}..{hi} run say [T] PASS {label}",
                f"execute unless score #v t matches {lo}..{hi} run say [T] FAIL {label}",
                f"execute unless score #v t matches {lo}..{hi} run function guns_test:dump"]

    def shooter(tag, x, y, small):
        return [f'summon minecraft:armor_stand {x} {y} 0.5 {{Tags:["{tag}","t.any"],Rotation:[-90f,0f],'
                f'NoGravity:1b,Small:{"1b" if small else "0b"}}}',
                f"execute as @e[tag={tag}] run function guns:player/init"]

    def husk(tag, x, hp=20):
        return [f'summon minecraft:husk {x} 200 0.5 {{Tags:["{tag}","t.any"],NoAI:1b,PersistenceRequired:1b,Silent:1b}}',
                f"attribute @e[tag={tag},limit=1] minecraft:armor base set 0",
                f"attribute @e[tag={tag},limit=1] minecraft:max_health base set {hp}",
                f"data merge entity @e[tag={tag},limit=1] {{Health:{hp}f}}"]

    run = ["say [T] run start",
           "execute unless loaded 0 200 0 run say [T] FAIL chunk not loaded",
           "kill @e[tag=t.any]",
           "fill -3 194 -6 30 199 6 minecraft:stone",
           "fill -3 200 -6 30 210 6 minecraft:air",
           "scoreboard players set #aimt guns.data 100"]
    # assault rifle: 4 damage body, 6 headshot (no armor)
    run += shooter("t.s1", 0.5, 200, True) + husk("t.z1", 3.5)
    run += ["loot replace entity @e[tag=t.s1,limit=1] weapon.mainhand loot guns:items/assault_rifle",
            "scoreboard players set @e[tag=t.s1] guns.mag_ar 30",
            "execute as @e[tag=t.s1] at @s run function guns:gun/assault_rifle/try_fire"]
    run += expect_health("assault rifle body shot = 4", "@e[tag=t.z1,limit=1]", 1595, 1605)
    run += ["execute if score @e[tag=t.s1,limit=1] guns.mag_ar matches 29 run say [T] PASS magazine 30 -> 29",
            "execute unless score @e[tag=t.s1,limit=1] guns.mag_ar matches 29 run say [T] FAIL magazine 30 -> 29",
            "kill @e[tag=t.s1]", "kill @e[tag=t.z1]"]
    run += shooter("t.s2", 0.5, 200, False) + husk("t.z2", 2.5)
    run += ["loot replace entity @e[tag=t.s2,limit=1] weapon.mainhand loot guns:items/assault_rifle",
            "scoreboard players set @e[tag=t.s2] guns.mag_ar 30",
            "execute as @e[tag=t.s2] at @s run function guns:gun/assault_rifle/try_fire"]
    run += expect_health("assault rifle headshot = 6", "@e[tag=t.z2,limit=1]", 1395, 1405)
    run += ["kill @e[tag=t.s2]", "kill @e[tag=t.z2]"]
    # revolver: 9 damage, second shot blocked by the fire delay
    run += shooter("t.s3", 0.5, 200, True) + husk("t.z3", 4.5)
    run += ["loot replace entity @e[tag=t.s3,limit=1] weapon.mainhand loot guns:items/revolver",
            "scoreboard players set @e[tag=t.s3] guns.mag_rv 6",
            "execute as @e[tag=t.s3] at @s run function guns:gun/revolver/try_fire",
            "execute as @e[tag=t.s3] at @s run function guns:gun/revolver/try_fire"]
    run += expect_health("revolver body shot = 9, fire delay respected", "@e[tag=t.z3,limit=1]", 1095, 1105)
    run += ["kill @e[tag=t.s3]", "kill @e[tag=t.z3]"]
    # sniper: glass (x0.85), three targets (x0.7 each), wall, target behind the wall
    # a small armor stand's eyes are 0.9875 above its feet: sink it so they sit mid-glass,
    # because a NoGravity stand counts as airborne and gets the small "unsteady" spread
    run += shooter("t.s4", 0.5, 199.5125, True)
    run += ["setblock 3 200 0 minecraft:glass"] + husk("t.a", 6.5, 100) + husk("t.b", 8.5, 100) + husk("t.c", 10.5, 100)
    run += ["fill 12 200 -2 12 203 2 minecraft:stone"] + husk("t.d", 14.5, 100)
    run += ["loot replace entity @e[tag=t.s4,limit=1] weapon.mainhand loot guns:items/sniper_rifle",
            "scoreboard players set @e[tag=t.s4] guns.mag_sn 5",
            "execute as @e[tag=t.s4] at @s run function guns:gun/sniper_rifle/try_fire",
            "execute if block 3 200 0 minecraft:air run say [T] PASS bullet shatters glass",
            "execute unless block 3 200 0 minecraft:air run say [T] FAIL bullet shatters glass"]
    run += expect_health("sniper 1st target = 23.8", "@e[tag=t.a,limit=1]", 7615, 7625)
    run += expect_health("sniper 2nd target = 16.52", "@e[tag=t.b,limit=1]", 8343, 8353)
    run += expect_health("sniper 3rd target = 11.48", "@e[tag=t.c,limit=1]", 8847, 8857)
    run += expect_health("wall stops the bullet", "@e[tag=t.d,limit=1]", 10000, 10000)
    run += ["kill @e[tag=t.s4]", "kill @e[tag=t.a]", "kill @e[tag=t.b]", "kill @e[tag=t.c]", "kill @e[tag=t.d]",
            "fill 12 200 -2 12 203 2 minecraft:air"]
    # pets: the shooter's own wolf is never hurt, a stray one is
    run += shooter("t.s5", 0.5, 199.6, True)
    run += ['summon minecraft:wolf 2.5 200 0.5 {Tags:["t.pet","t.any"],NoAI:1b,Silent:1b}',
            "data modify entity @e[tag=t.pet,limit=1] Owner set from entity @e[tag=t.s5,limit=1] UUID",
            "loot replace entity @e[tag=t.s5,limit=1] weapon.mainhand loot guns:items/revolver",
            "scoreboard players set @e[tag=t.s5] guns.mag_rv 6",
            "execute as @e[tag=t.s5] at @s run function guns:gun/revolver/try_fire"]
    run += expect_health("own pet is not hurt", "@e[tag=t.pet,limit=1]", 800, 800)
    run += ["kill @e[tag=t.pet]",
            'summon minecraft:wolf 2.5 200 0.5 {Tags:["t.stray","t.any"],NoAI:1b,Silent:1b}',
            "scoreboard players set @e[tag=t.s5] guns.next 0",
            "execute as @e[tag=t.s5] at @s run function guns:gun/revolver/try_fire",
            "execute unless entity @e[tag=t.stray] run say [T] PASS stray wolf is shot",
            "execute if entity @e[tag=t.stray] run say [T] FAIL stray wolf is shot",
            "kill @e[tag=t.s5]", "kill @e[tag=t.stray]"]
    # loot tables used by /function guns:give/...
    run += ['summon minecraft:armor_stand 0.5 200 3 {Tags:["t.g","t.any"],NoGravity:1b}']
    for i in ["assault_rifle", "revolver", "sniper_rifle", "rifle_rounds", "revolver_rounds", "sniper_rounds"]:
        run += [f"loot replace entity @e[tag=t.g,limit=1] weapon.mainhand loot guns:items/{i}",
                f"execute if items entity @e[tag=t.g,limit=1] weapon.mainhand *[custom_data~{{guns:{{}}}}] run say [T] PASS loot table {i}",
                f"execute unless items entity @e[tag=t.g,limit=1] weapon.mainhand *[custom_data~{{guns:{{}}}}] run say [T] FAIL loot table {i}"]
    run += ["kill @e[tag=t.g]", "say [T] run end"]

    tick = ["scoreboard objectives add t dummy",
            "scoreboard players add #t t 1",
            "execute if score #t t matches 1 run forceload add -16 -16 48 16",
            "execute if score #t t matches 80 run function guns_test:run",
            "execute if score #t t matches 82 if entity @e[type=minecraft:marker] run say [T] FAIL helper markers left behind",
            "execute if score #t t matches 82 unless entity @e[type=minecraft:marker] run say [T] PASS no helper markers left"]
    dump = [f"execute if score #v t matches {a}..{a + 49} run say [T] (health*100 was {a}..{a + 49})"
            for a in range(0, 10050, 50)]
    for name, lines in (("run", run), ("tick", tick), ("dump", dump)):
        w(f"data/guns_test/function/{name}.mcfunction", "\n".join(lines) + "\n")


def main():
    os.makedirs(CACHE, exist_ok=True)
    jar, component = get_server()
    java, javac = get_java(component)
    classpath = unpack_bundler(jar)

    packs = os.path.join(CACHE, "packs")
    shutil.rmtree(packs, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "java", "GUNS_DP"), os.path.join(packs, "GUNS_DP"))
    write_test_pack(os.path.join(packs, "guns_test"))

    classes = os.path.join(CACHE, "harness")
    os.makedirs(classes, exist_ok=True)
    subprocess.run([javac, "-d", classes, "-cp", classpath, os.path.join(HERE, "Harness.java")], check=True)

    work = os.path.join(CACHE, "run")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    print("running the GameTest server ...")
    proc = subprocess.run([java, "-Xmx2G", "-cp", classes + os.pathsep + classpath, "Harness",
                           "--packs", packs, "--universe", "universe"],
                          cwd=work, capture_output=True, text=True, timeout=900)
    log = proc.stdout + proc.stderr
    with open(os.path.join(CACHE, "last_run.log"), "w", encoding="utf-8") as fh:
        fh.write(log)

    results = re.findall(r"\[(?:T|H)\] (PASS|FAIL) (.*)", log)
    problems = [line for line in log.splitlines()
                if re.search(r"(ERROR|WARN)\]", line) and ("guns" in line.lower() or "Registry" in line)]
    for status, what in results:
        print(f"  {status}  {what}")
    for line in re.findall(r"\[T\] \(health.*", log):
        print("        ", line)
    for line in problems:
        print("  LOG ", line)
    failed = sum(1 for s, _ in results if s == "FAIL")
    print(f"{len(results) - failed} passed, {failed} failed, {len(problems)} log problems "
          f"(full log: {os.path.relpath(os.path.join(CACHE, 'last_run.log'), ROOT)})")
    sys.exit(0 if results and not failed and not problems else 1)


if __name__ == "__main__":
    main()
