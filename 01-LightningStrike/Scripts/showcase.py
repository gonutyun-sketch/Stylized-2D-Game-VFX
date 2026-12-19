"""Showcase frames: 60 fps, two strikes at the same frames as the 3D Lightning Strike (start 13 and 193, impact 49 and 229).

python showcase.py <out_dir> <width> [--glow 0|1] [--env 0|1] [--frames a-b] [--bg dark|bright|game]
Each 1/30 s drawing is held for two frames. Writes frame_0001.png ...
SPDX-License-Identifier: GPL-3.0-or-later. Copyright (C) 2026 Dotmoss.
"""
import sys, argparse, math
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy import ndimage
import ls2d as L

STRIKES = ((13, 7), (193, 23))          # (start frame, seed)
FRAMES = 360

def background(W, H, ground, kind):
    y = np.linspace(0, 1, H)[:, None, None]; x = np.linspace(-0.5, 0.5, W)[None, :, None]
    if kind == 'bright':
        bg = np.broadcast_to(np.array([0.80, 0.83, 0.87]) * (1.0 - 0.12 * y), (H, W, 3)).copy()
        bg[int(ground):] = [0.62, 0.64, 0.67]; return bg
    if kind == 'game':                     # simple side-scroller scene made of flat shapes, for readability tests
        bg = np.broadcast_to(np.array([0.30, 0.42, 0.58]) * (1 - 0.35 * y) + np.array([0.05, 0.05, 0.08]) * y, (H, W, 3)).copy()
        xx = np.arange(W)
        for amp, base, col, f in ((0.07, 0.52, (0.20, 0.27, 0.36), 2.3), (0.05, 0.6, (0.14, 0.19, 0.25), 4.1)):
            top = (base + amp * np.sin(xx / W * f * math.pi + base * 9)) * H
            for i in range(W): bg[int(top[i]):int(ground), i] = col
        bg[int(ground):] = [0.24, 0.19, 0.15]
        for i in range(0, W, max(W // 12, 1)): bg[int(ground):int(ground) + max(H // 160, 2), i:i + max(W // 24, 2)] = [0.32, 0.26, 0.2]
        return bg
    bg = np.broadcast_to(np.array([0.072, 0.075, 0.086]) * (1 - 0.35 * y) + 0.012, (H, W, 3)).copy()
    g = int(ground); fl = bg[g:]
    fl[:] = np.array([0.060, 0.063, 0.072]) - 0.03 * np.linspace(0, 1, H - g)[:, None, None]
    step = max(W // 14, 8)
    for i in range(W // 2 % step, W, step): fl[:, i:i + 1] += 0.012            # flat 2D grid, no perspective
    rows = (np.arange(1, 12) ** 1.6 * (H - g) / 11 ** 1.6).astype(int)
    for r in rows[rows < H - g]: fl[r:r + 1] += 0.012
    bg[g:g + max(H // 960, 1)] += 0.05                                          # crisp ground line
    return np.clip(bg, 0, 1)

def render_drawing(args):
    seed, n, W, H, scale, ground, ss, glow_on = args
    S = render_drawing.cache.get(seed) or render_drawing.cache.setdefault(seed, L.Strike(seed=seed))
    D = S.drawing(n); V = L.View(W, H, scale, ground, ss=ss)
    ly = L.raster(D, V, L.HEX); G = L.glow(ly, V, D.glow if glow_on else 0, L.HEX)
    C = sum(ly[k][0] for k in L.LAYERS) + G
    return np.clip(C, 0, 1).astype(np.float32), D.env
render_drawing.cache = {}

def frame(C, env, bg, W, H, scale, ground, env_on, refl_on, kind):
    img = bg.copy(); g = int(ground)
    if env_on and env > 0:                 # environment light: back wall around the bolt, the floor around the impact
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx = W / 2
        wall = np.exp(-((xx - cx) / (0.32 * scale)) ** 2) * np.clip((yy - (ground - scale * 1.0)) / (scale * 1.0), 0, 1) ** 1.5
        flo = np.exp(-np.abs(xx - cx) / (0.28 * scale)) * np.exp(-np.maximum(yy - ground, 0) / (0.18 * scale)) * (yy >= ground)
        light = (0.05 * wall + 0.16 * flo)[..., None] * L.rgb('2266FF') * env + (0.06 * flo)[..., None] * L.rgb('46E6FF') * env
        img = img + light * (0.6 if kind == 'bright' else 1.0)
    if refl_on and kind == 'dark':         # soft 2D floor reflection: flipped, squashed, blurred with distance
        h = H - g; src = C[max(0, g - int(h / 0.55)):g][::-1]
        r = np.asarray(Image.fromarray((np.clip(src, 0, 1) * 255).astype(np.uint8)).resize((W, h), Image.BILINEAR), np.float32) / 255
        r = ndimage.gaussian_filter(r, (6 * scale / 1229, 3 * scale / 1229, 0))
        fall = np.exp(-np.arange(h) / (0.22 * scale))[:, None, None] * 0.34
        img[g:] += r * fall
    if kind == 'bright':
        return img                         # caller composites the alpha version instead
    return np.clip(img + C, 0, 1)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('width', type=int)
    ap.add_argument('--glow', type=int, default=1); ap.add_argument('--env', type=int, default=1); ap.add_argument('--refl', type=int, default=1)
    ap.add_argument('--frames', default='1-360'); ap.add_argument('--bg', default='dark'); ap.add_argument('--ss', type=int, default=2)
    a = ap.parse_args(); W = a.width; H = W * 16 // 9; scale = H * 0.64; ground = H * 0.70
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); f0, f1 = map(int, a.frames.split('-'))
    bg = background(W, H, ground, a.bg)
    need = {}
    for f in range(f0, f1 + 1):
        for st, seed in STRIKES:
            n = (f - st) // 2
            if 0 <= n < L.FRAMES: need[(seed, n)] = None
    with Pool(6) as p:
        res = p.map(render_drawing, [(s, n, W, H, scale, ground, a.ss, a.glow) for s, n in need])
    cache = dict(zip(need, res)); blank = (np.zeros((H, W, 3), np.float32), 0.0)
    for f in range(f0, f1 + 1):
        C, env = blank
        for st, seed in STRIKES:
            n = (f - st) // 2
            if (seed, n) in cache: C, env = cache[(seed, n)]
        img = frame(C, env, bg, W, H, scale, ground, a.env, a.refl, a.bg)
        Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(out / f'frame_{f:04d}.png', compress_level=1)
    print('FRAMES', f1 - f0 + 1, W, H)

if __name__ == '__main__':
    main()
