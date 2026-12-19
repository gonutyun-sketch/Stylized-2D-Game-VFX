"""Game assets from the vector drawings: PNG sequences, sprite sheets, flipbooks, layers and the recolour mask.

python export_assets.py <assets_dir> <layer_dir_for_aseprite>
Canvas 512 x 1024 per frame, 30 fps, 75 frames. Pivot: x 0.5, y 0.12 from the bottom (the impact point).
SPDX-License-Identifier: GPL-3.0-or-later. Copyright (C) 2026 Dotmoss. The images it produces are covered by the asset license in LICENSE.md.
"""
import sys, json
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy import ndimage
import ls2d as L

W, H = 512, 1024
GROUND = H * 0.88; SCALE = 770
PIVOT = (0.5, 1 - GROUND / H)
SEED = 7

def bleed(rgba):
    """Copy the nearest visible colour into fully transparent pixels so texture filtering adds no dark fringe."""
    a = rgba[..., 3]; empty = a <= 0
    if empty.all() or not empty.any(): return rgba
    idx = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
    out = rgba.copy(); out[..., :3] = rgba[idx[0], idx[1], :3]; out[..., 3] = a; return out

def save(rgba, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(bleed(rgba), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(path, optimize=True)

def one(n):
    if one.S is None: one.S = L.Strike(seed=SEED)
    S = one.S
    V = L.View(W, H, SCALE, GROUND, ss=3); D = S.drawing(n); ly = L.raster(D, V, L.HEX); G = L.glow(ly, V, D.glow, L.HEX)
    res = {'alpha': L.compose(ly, G, V, L.HEX, 'alpha'), 'additive': L.compose(ly, G, V, L.HEX, 'additive')}
    for k in L.LAYERS:
        C, A = ly[k][0], ly[k][1]; res['layer_' + k] = L.straight(C, C.max(2))
    res['layer_Glow'] = L.straight(G, G.max(2))
    # recolour mask: grey = energy (1 core ... 0.12 residue), glow kept low; alpha = coverage
    E = np.zeros((H, W), np.float32); A = np.zeros((H, W), np.float32)
    for k in L.LAYERS: E = np.maximum(E, ly[k][2] * ly[k][1]); A = np.maximum(A, ly[k][1])
    g = np.clip(G.max(2), 0, 1); A2 = np.clip(A + g * 0.85 * (1 - A), 0, 1); E2 = np.where(A2 > 0, (E + 0.22 * g * (1 - A)) / np.maximum(A2, 1e-4), 0)
    res['mask'] = np.dstack([np.repeat(np.clip(E2, 0, 1)[..., None], 3, 2), A2])
    return n, {k: (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8) for k, v in res.items()}, D.env
one.S = None

def sheet(frames, cell, cols, rows):
    """frames: list of uint8 RGBA arrays at full size. Downsampled in premultiplied space."""
    w, h = cell; out = np.zeros((rows * h, cols * w, 4), np.float32)
    for i, f in enumerate(frames):
        a = f.astype(np.float32) / 255; pm = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
        if (w, h) != (W, H):
            pm = np.dstack([np.asarray(Image.fromarray(pm[..., c]).resize((w, h), Image.LANCZOS)) for c in range(4)])
        pm = np.clip(pm, 0, 1); A = pm[..., 3]; rgb = np.where(A[..., None] > 1e-4, pm[..., :3] / np.maximum(A[..., None], 1e-4), 0)
        r, c = divmod(i, cols); out[r * h:(r + 1) * h, c * w:(c + 1) * w] = bleed(np.dstack([np.clip(rgb, 0, 1), A]))
    return out

def main():
    out = Path(sys.argv[1]); lay = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    with Pool(6) as p: res = sorted(p.map(one, range(L.FRAMES)), key=lambda t: t[0])
    env = [round(float(e), 4) for _, _, e in res]; R = [r for _, r, _ in res]
    for n, r in enumerate(R):
        for mode, d in (('alpha', 'Alpha'), ('additive', 'Additive')):
            save(r[mode].astype(np.float32) / 255, out / 'PNGSequence' / d / f'LightningStrike_{n + 1:04d}.png')
        for k in list(L.LAYERS) + ['Glow']:
            (lay / k).mkdir(parents=True, exist_ok=True); Image.fromarray(r['layer_' + k], 'RGBA').save(lay / k / f'{n + 1:04d}.png')
    f = lambda key: [r[key] for r in R]
    meta = dict(frames=L.FRAMES, fps=L.FPS, impact_frame=L.IMPACT + 1, frame_size=[W, H], pivot=list(PIVOT), seed=SEED, sheets={}, light_curve=env)
    def put(name, key, cell, cols, rows, chunk=None):
        fr = f(key); parts = [fr] if chunk is None else [fr[i:i + chunk] for i in range(0, len(fr), chunk)]
        for j, part in enumerate(parts):
            nm = name if chunk is None else name.replace('.png', f'_{j + 1}of{len(parts)}.png')
            img = sheet(part, cell, cols, rows); save(img, out / nm)
            meta['sheets'][nm] = dict(cell=list(cell), cols=cols, rows=rows, frames=len(part), first_frame=1 + j * (chunk or 0), size=[cols * cell[0], rows * cell[1]])
    put('SpriteSheets/LightningStrike_Alpha_HQ_8x2.png', 'alpha', (512, 1024), 8, 2, chunk=16)
    put('SpriteSheets/LightningStrike_Alpha_Standard_15x5.png', 'alpha', (256, 512), 15, 5)
    put('SpriteSheets/LightningStrike_Alpha_Light_15x5.png', 'alpha', (128, 256), 15, 5)
    put('Flipbooks/LightningStrike_Additive_Standard_15x5.png', 'additive', (256, 512), 15, 5)
    put('Flipbooks/LightningStrike_Additive_Light_15x5.png', 'additive', (128, 256), 15, 5)
    put('Masks/LightningStrike_Mask_Standard_15x5.png', 'mask', (256, 512), 15, 5)
    for k in list(L.LAYERS) + ['Glow']:
        put(f'Layers/LightningStrike_{k}_Standard_15x5.png', 'layer_' + k, (256, 512), 15, 5)
    (out / 'LightningStrike_Assets.json').write_text(json.dumps(meta, indent=1))
    print('DONE', len(meta['sheets']), 'sheets')

if __name__ == '__main__':
    main()
