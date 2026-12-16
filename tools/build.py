#!/usr/bin/env python3
"""Packages the add-on for Minecraft Bedrock.

Creates in dist/:
  GUNS-Depths-of-Danger.mcaddon      (both packs, double-click to import)
  GUNS-Depths-of-Danger_BP.mcpack
  GUNS-Depths-of-Danger_RP.mcpack
  GUNS-Depths-of-Danger_server.zip   (folder layout for dedicated servers
                                      and hosting panels, with the world
                                      pack lists already filled in)
  GUNS-Depths-of-Danger_Java_DataPack.zip      (Java Edition data pack)
  GUNS-Depths-of-Danger_Java_ResourcePack.zip  (Java Edition resource pack)

Run tools/build_java.py first if you changed the Java tables.

Usage: python3 tools/build.py
"""
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS = os.path.join(ROOT, "packs")
DIST = os.path.join(ROOT, "dist")
NAME = "GUNS-Depths-of-Danger"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # reproducible archives


def add_dir(zf, folder, prefix):
    for base, dirs, files in os.walk(folder):
        dirs.sort()
        for f in sorted(files):
            path = os.path.join(base, f)
            arc = os.path.join(prefix, os.path.relpath(path, folder)).replace(os.sep, "/")
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(path, "rb") as fh:
                zf.writestr(info, fh.read())


SERVER_README = """GUNS: Depths of Danger - server install
=========================================

1. Upload the folder behavior_packs/GUNS_BP into the server's behavior_packs folder.
2. Upload the folder resource_packs/GUNS_RP into the server's resource_packs folder.
3. Copy world_behavior_packs.json and world_resource_packs.json into
   worlds/<your world name>/  (merge the entries if the files already exist).
4. Optional: set texturepack-required=true in server.properties so every
   player downloads the textures and sounds.
5. Restart the server.

Both packs are required: the resource pack only holds textures, sounds and
particles. Items, recipes and the shooting script live in the behavior pack.
"""


def add_text(zf, arc, text):
    info = zipfile.ZipInfo(arc, FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    zf.writestr(info, text)


def main():
    os.makedirs(DIST, exist_ok=True)
    bp, rp = os.path.join(PACKS, "GUNS_BP"), os.path.join(PACKS, "GUNS_RP")
    with zipfile.ZipFile(os.path.join(DIST, NAME + ".mcaddon"), "w") as zf:
        add_dir(zf, bp, "GUNS_BP")
        add_dir(zf, rp, "GUNS_RP")
    for folder, suffix in ((bp, "_BP"), (rp, "_RP")):
        with zipfile.ZipFile(os.path.join(DIST, NAME + suffix + ".mcpack"), "w") as zf:
            add_dir(zf, folder, "")
    # dedicated server / hosting panel layout
    def entry(folder):
        with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as fh:
            header = json.load(fh)["header"]
        return [{"pack_id": header["uuid"], "version": header["version"]}]

    with zipfile.ZipFile(os.path.join(DIST, NAME + "_server.zip"), "w") as zf:
        add_dir(zf, bp, "behavior_packs/GUNS_BP")
        add_dir(zf, rp, "resource_packs/GUNS_RP")
        add_text(zf, "world_behavior_packs.json", json.dumps(entry(bp), indent=2) + "\n")
        add_text(zf, "world_resource_packs.json", json.dumps(entry(rp), indent=2) + "\n")
        add_text(zf, "INSTALL.txt", SERVER_README)
    # Java Edition: pack.mcmeta must sit at the root of each zip
    java = os.path.join(ROOT, "java")
    for folder, suffix in (("GUNS_DP", "_Java_DataPack"), ("GUNS_RP", "_Java_ResourcePack")):
        with zipfile.ZipFile(os.path.join(DIST, NAME + suffix + ".zip"), "w") as zf:
            add_dir(zf, os.path.join(java, folder), "")
    for f in sorted(os.listdir(DIST)):
        print(f"dist/{f}  {os.path.getsize(os.path.join(DIST, f)) // 1024} KiB")


if __name__ == "__main__":
    main()
