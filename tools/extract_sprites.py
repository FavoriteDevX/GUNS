#!/usr/bin/env python3
"""Turn the upscaled weapon artwork in art/source/ into native-resolution
Minecraft item textures.

The source pictures are pixel art that was scaled up by a non-integer factor
and saved on a white background. This script:

1. finds the pixel grid (cell size + offset) on each axis automatically,
2. samples the median colour of the centre of every cell,
3. turns the white background into transparency,
4. writes the result to the resource pack at its native resolution.

The artwork is NOT redrawn or recoloured: every output pixel is a pixel of the
original picture. The only optional change is a horizontal mirror (see
MIRROR below), because Minecraft renders the right-hand edge of an item
sprite as the "front" when the item is held. Without the mirror, the
muzzle of each gun would point back at the player.

Usage:  python3 tools/extract_sprites.py [--no-mirror]
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art", "source")
OUT = os.path.join(ROOT, "packs", "GUNS_RP", "textures", "items", "guns")
PREVIEW = os.path.join(ROOT, "art", "preview")

# name -> (expected cell size range in source pixels, final canvas size)
SPRITES = {
    "assault_rifle": ((14.0, 18.0), 16),
    "revolver": ((24.0, 30.0), 16),
    "sniper_rifle": ((9.0, 13.0), 32),
}

MIRROR = "--no-mirror" not in sys.argv


def load_rgba(path):
    im = Image.open(path).convert("RGBA")
    a = np.array(im).astype(float)
    # Composite over white so transparent and white backgrounds look alike.
    alpha = a[:, :, 3:4] / 255.0
    rgb = a[:, :, :3] * alpha + 255.0 * (1 - alpha)
    return rgb, a[:, :, 3]


def axis_cost(lum, size, offset, axis):
    """Sum of squared deviations from each cell's mean along one axis."""
    n = lum.shape[1] if axis == 1 else lum.shape[0]
    idx = np.floor((np.arange(n) - offset) / size).astype(int)
    total = 0.0
    for c in np.unique(idx):
        m = idx == c
        seg = lum[:, m] if axis == 1 else lum[m, :]
        mean = seg.mean(axis=axis, keepdims=True)
        total += ((seg - mean) ** 2).sum()
    return total


def detect_grid(lum, axis, size_range):
    best = None
    lo, hi = size_range
    size = lo
    while size <= hi:
        off = 0.0
        while off < size:
            cost = axis_cost(lum, size, off, axis)
            if best is None or cost < best[0]:
                best = (cost, size, off)
            off += 0.5
        size = round(size + 0.05, 2)
    return best[1], best[2]


def sample(rgb, alpha, sx, ox, sy, oy):
    h, w, _ = rgb.shape
    # first cell index may be -1 when the offset leaves a partial cell
    i0 = int(np.floor((0 - ox) / sx))
    i1 = int(np.ceil((w - ox) / sx))
    j0 = int(np.floor((0 - oy) / sy))
    j1 = int(np.ceil((h - oy) / sy))
    cols, rows = [], []
    for i in range(i0, i1):
        x0, x1 = ox + i * sx, ox + (i + 1) * sx
        cx0, cx1 = max(0, x0), min(w, x1)
        if cx1 - cx0 >= sx * 0.5:  # keep cells that are at least half visible
            cols.append((cx0, cx1))
    for j in range(j0, j1):
        y0, y1 = oy + j * sy, oy + (j + 1) * sy
        cy0, cy1 = max(0, y0), min(h, y1)
        if cy1 - cy0 >= sy * 0.5:
            rows.append((cy0, cy1))
    out = np.zeros((len(rows), len(cols), 4), dtype=np.uint8)
    for r, (y0, y1) in enumerate(rows):
        for c, (x0, x1) in enumerate(cols):
            mx, my = (x1 - x0) * 0.25, (y1 - y0) * 0.25
            xa, xb = int(round(x0 + mx)), int(round(x1 - mx))
            ya, yb = int(round(y0 + my)), int(round(y1 - my))
            patch = rgb[ya:yb, xa:xb].reshape(-1, 3)
            apatch = alpha[ya:yb, xa:xb].reshape(-1)
            color = np.median(patch, axis=0)
            a = np.median(apatch)
            if a < 128 or (color > 236).all():
                out[r, c] = (0, 0, 0, 0)
            else:
                out[r, c, :3] = np.clip(np.round(color), 0, 255).astype(np.uint8)
                out[r, c, 3] = 255
    return out


def fit_canvas(sprite, size):
    """Trim empty borders, then centre the sprite on a size x size canvas."""
    ys, xs = np.nonzero(sprite[:, :, 3])
    sprite = sprite[ys.min(): ys.max() + 1, xs.min(): xs.max() + 1]
    h, w, _ = sprite.shape
    if h > size or w > size:
        raise SystemExit(f"sprite {w}x{h} does not fit a {size}px canvas")
    canvas = np.zeros((size, size, 4), dtype=np.uint8)
    y = (size - h) // 2
    x = (size - w) // 2
    canvas[y: y + h, x: x + w] = sprite
    return canvas


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    for name, (size_range, canvas) in SPRITES.items():
        rgb, alpha = load_rgba(os.path.join(SRC, name + ".png"))
        lum = rgb.mean(axis=2)
        sx, ox = detect_grid(lum, 1, size_range)
        sy, oy = detect_grid(lum, 0, size_range)
        sprite = sample(rgb, alpha, sx, ox, sy, oy)
        print(f"{name}: cell {sx:.2f}x{sy:.2f} offset ({ox:.1f},{oy:.1f}) -> grid {sprite.shape[1]}x{sprite.shape[0]}")
        sprite = fit_canvas(sprite, canvas)
        if MIRROR:
            sprite = sprite[:, ::-1]
        img = Image.fromarray(sprite, "RGBA")
        img.save(os.path.join(OUT, name + ".png"))
        # 16x nearest-neighbour preview for humans
        img.resize((canvas * (256 // canvas),) * 2, Image.NEAREST).save(
            os.path.join(PREVIEW, name + "_preview.png"))


if __name__ == "__main__":
    main()
