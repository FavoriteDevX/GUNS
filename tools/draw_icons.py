#!/usr/bin/env python3
"""Draws the 16x16 pixel-art textures for everything that is NOT a gun
(ammunition and the Gun Workbench block) plus the pack icons.

The gun textures themselves come from art/source/ via extract_sprites.py.

Usage: python3 tools/draw_icons.py
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = os.path.join(ROOT, "packs", "GUNS_RP")
BP = os.path.join(ROOT, "packs", "GUNS_BP")
ITEMS = os.path.join(RP, "textures", "items", "guns")
BLOCKS = os.path.join(RP, "textures", "blocks", "guns")


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# palette
BRASS = [hexc("ffe9a0"), hexc("e8b84a"), hexc("b8862a"), hexc("7a5414")]
COPPER = [hexc("f6b07c"), hexc("d27a42"), hexc("98502a")]
LEAD = [hexc("c4c8cf"), hexc("8e939b"), hexc("5d626a")]
STEEL = [hexc("a7abb0"), hexc("6f7378"), hexc("4a4d52"), hexc("2a2c30"), hexc("16171a")]
WOOD = [hexc("b98450"), hexc("94633a"), hexc("71482a"), hexc("4e301a")]
RED = [hexc("ff5a4a"), hexc("b3221a")]


def canvas(n=16):
    return np.zeros((n, n, 4), dtype=np.uint8)


def put(img, x, y, c):
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
        img[y, x] = c


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img, "RGBA").save(path)


def cartridge(img, x, top, h, w, tip_h, tip, body=BRASS, empty=False):
    """Upright cartridge, w px wide, h px tall, starting at row `top`."""
    for r in range(h):
        y = top + r
        last = r == h - 1
        for c in range(w):
            if r < tip_h:
                # tapered bullet tip
                inset = max(0, (tip_h - 1 - r) - (w - 2) // 2) if w > 2 else 0
                if r == 0 and w >= 3 and (c == 0 or c == w - 1):
                    continue
                if inset and (c < inset or c >= w - inset):
                    continue
                if empty:
                    continue
                col = tip[0] if c == 0 else (tip[2] if c == w - 1 else tip[1])
            elif last:
                col = body[3]
            else:
                col = body[0] if c == 0 else (body[2] if c == w - 1 else body[1])
                if empty and r == tip_h:
                    col = STEEL[4] if 0 < c < w - 1 else body[2]
            put(img, x + c, y, col)


def rifle_rounds():
    img = canvas()
    cartridge(img, 2, 2, 11, 3, 3, COPPER)
    cartridge(img, 6, 4, 11, 3, 3, COPPER)
    cartridge(img, 10, 1, 11, 3, 3, COPPER)
    save(img, os.path.join(ITEMS, "rifle_rounds.png"))


def revolver_rounds():
    img = canvas()
    cartridge(img, 1, 5, 7, 3, 3, LEAD)
    cartridge(img, 5, 7, 7, 3, 3, LEAD)
    cartridge(img, 9, 4, 7, 3, 3, LEAD)
    cartridge(img, 12, 8, 7, 3, 3, LEAD)
    save(img, os.path.join(ITEMS, "revolver_rounds.png"))


def sniper_rounds():
    img = canvas()
    cartridge(img, 2, 1, 14, 4, 5, COPPER)
    cartridge(img, 9, 2, 13, 4, 5, COPPER)
    save(img, os.path.join(ITEMS, "sniper_rounds.png"))


# ---------------------------------------------------------------- blocks

def planks(img, rows, rng):
    for y in rows:
        for x in range(16):
            band = (x // 4) % 2
            base = WOOD[1] if band else WOOD[2]
            if x % 4 == 0:
                base = WOOD[3]
            elif rng.random() < 0.12:
                base = WOOD[0] if band else WOOD[1]
            put(img, x, y, base)


def workbench_textures():
    rng = np.random.default_rng(7)
    # top: steel plate inside a wooden frame, with a vise and a pistol outline
    top = canvas()
    for y in range(16):
        for x in range(16):
            edge = x in (0, 15) or y in (0, 15)
            if edge:
                top[y, x] = WOOD[2] if (x + y) % 3 else WOOD[3]
            else:
                top[y, x] = STEEL[1] if rng.random() > 0.15 else STEEL[0]
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 14)):
        put(top, x, y, STEEL[4])  # rivets
    for x in range(2, 7):  # vise jaws
        for y in range(2, 5):
            put(top, x, y, STEEL[3])
    put(top, 4, 3, STEEL[4])
    for x in range(3, 6):
        put(top, x, 5, STEEL[2])
    gun = [
        "..........",
        "kkkkkkkkkk",
        "kmmmmmmmmk",
        "kkkkkmkkkk",
        "....kmk...",
        "....kmk...",
        "....kkk...",
    ]
    for y, row in enumerate(gun):
        for x, ch in enumerate(row):
            if ch == "k":
                put(top, 4 + x, 7 + y, STEEL[4])
            elif ch == "m":
                put(top, 4 + x, 7 + y, STEEL[3])
    put(top, 12, 3, RED[0])
    put(top, 13, 3, RED[1])
    save(top, os.path.join(BLOCKS, "gun_workbench_top.png"))

    # side: steel top rim, wooden body, tool rack with a wrench and hammer
    side = canvas()
    planks(side, range(3, 16), rng)
    for x in range(16):
        put(side, x, 0, STEEL[0])
        put(side, x, 1, STEEL[1])
        put(side, x, 2, STEEL[3])
    for x in (1, 5, 10, 14):
        put(side, x, 1, STEEL[4])
    for x in range(3, 13):  # dark opening between the legs
        for y in range(11, 16):
            put(side, x, y, WOOD[3] if y > 11 else WOOD[2])
    # wrench
    for k in range(6):
        put(side, 3 + k, 9 - k, STEEL[0])
    put(side, 9, 3, STEEL[0]); put(side, 9, 4, STEEL[1]); put(side, 10, 4, STEEL[0])
    put(side, 2, 9, STEEL[1]); put(side, 2, 10, STEEL[0]); put(side, 3, 10, STEEL[1])
    # hammer
    for y in range(5, 10):
        put(side, 12, y, WOOD[0])
    for x in range(11, 14):
        put(side, x, 4, STEEL[2])
    save(side, os.path.join(BLOCKS, "gun_workbench_side.png"))

    bottom = canvas()
    planks(bottom, range(16), rng)
    save(bottom, os.path.join(BLOCKS, "gun_workbench_bottom.png"))


# ---------------------------------------------------------------- pack icon

def pack_icon():
    size = 256
    icon = np.zeros((size, size, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size / 1.4)
    icon[..., 0] = np.clip(52 - 30 * d, 0, 255)
    icon[..., 1] = np.clip(40 - 22 * d, 0, 255)
    icon[..., 2] = np.clip(30 - 18 * d, 0, 255)
    icon[..., 3] = 255
    img = Image.fromarray(icon, "RGBA")
    guns = os.path.join(ITEMS)
    placements = [("sniper_rifle", (10, -38), 176), ("assault_rifle", (-58, 66), 112), ("revolver", (66, 70), 100)]
    for name, (dx, dy), px in placements:
        g = Image.open(os.path.join(guns, name + ".png")).convert("RGBA")
        g = g.resize((px, px), Image.NEAREST)
        # drop shadow
        sh = Image.new("RGBA", g.size, (0, 0, 0, 0))
        sh.putalpha(g.getchannel("A").point(lambda a: 110 if a else 0))
        cx, cy = size // 2 + dx - px // 2, size // 2 + dy - px // 2
        img.alpha_composite(sh, (cx + 6, cy + 6))
        img.alpha_composite(g, (cx, cy))
    # brass bullet accent in the top-left corner
    b = canvas()
    cartridge(b, 6, 1, 14, 4, 5, COPPER)
    bi = Image.fromarray(b, "RGBA").resize((96, 96), Image.NEAREST)
    img.alpha_composite(bi, (-14, -4))
    for path in (os.path.join(RP, "pack_icon.png"), os.path.join(BP, "pack_icon.png")):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path)


def main():
    rifle_rounds()
    revolver_rounds()
    sniper_rounds()
    workbench_textures()
    pack_icon()
    print("icons written")


if __name__ == "__main__":
    main()
