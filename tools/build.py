#!/usr/bin/env python3
"""Packages the add-on for Minecraft Bedrock.

Creates in dist/:
  GUNS-Depths-of-Danger.mcaddon      (both packs, double-click to import)
  GUNS-Depths-of-Danger_BP.mcpack
  GUNS-Depths-of-Danger_RP.mcpack

Usage: python3 tools/build.py
"""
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


def main():
    os.makedirs(DIST, exist_ok=True)
    bp, rp = os.path.join(PACKS, "GUNS_BP"), os.path.join(PACKS, "GUNS_RP")
    with zipfile.ZipFile(os.path.join(DIST, NAME + ".mcaddon"), "w") as zf:
        add_dir(zf, bp, "GUNS_BP")
        add_dir(zf, rp, "GUNS_RP")
    for folder, suffix in ((bp, "_BP"), (rp, "_RP")):
        with zipfile.ZipFile(os.path.join(DIST, NAME + suffix + ".mcpack"), "w") as zf:
            add_dir(zf, folder, "")
    for f in sorted(os.listdir(DIST)):
        print(f"dist/{f}  {os.path.getsize(os.path.join(DIST, f)) // 1024} KiB")


if __name__ == "__main__":
    main()
