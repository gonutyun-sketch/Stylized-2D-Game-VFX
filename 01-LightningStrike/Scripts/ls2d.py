"""2D Lightning Strike: vector drawings, one per 1/30 s, rasterised into separate layers.

World units: the impact point is (0, 0), y points up, the strike origin is at y = 1.
Every drawing is a list of filled polygons per layer and colour band. Nothing is a bitmap until raster().
SPDX-License-Identifier: GPL-3.0-or-later. Copyright (C) 2026 Dotmoss. The images it produces are covered by the asset license in LICENSE.md.
"""
import math, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

FPS = 30                    # one drawing every 1/30 s; the 60 fps showcase holds each drawing for two frames
FRAMES = 75                 # 2.5 s
IMPACT = 18                 # drawing 18 = 0.600 s, the same moment as the 3D Lightning Strike
RESTRIKE = 37               # drawing 37 = 1.233 s: second strike down the same channel (3D restrike 1.215-1.27 s)
LAYERS = ('Residual', 'Shockwave', 'GroundDischarge', 'Branches', 'MainLightning', 'ImpactBurst', 'Sparks')
ROLES = ('res', 'acc', 'out', 'inn', 'core')          # drawn back to front inside each layer
HEX = dict(core='EAFBFF', inn='46E6FF', out='2266FF', acc='8C52FF', res='0B1D5C', line='06102E')

def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

DEFAULTS = dict(seed=7, palette=HEX, glow=1.0, shockwave=True, sparks=True, ground_discharge=True,
                impact_scale=1.0, branch_count=8)

# ----------------------------------------------------------------- geometry helpers
def displace(a, b, amp, levels, rng, decay=0.56, kick=0.18):
    """Midpoint displacement between a and b. Occasional larger kicks give sharp turns, not an even zig-zag."""
    pts = [np.asarray(a, float), np.asarray(b, float)]
    for _ in range(levels):
        out = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            d = q - p; L = np.hypot(*d) + 1e-9; n = np.array([-d[1], d[0]]) / L
            k = rng.uniform(-1, 1) * (2.2 if rng.random() < kick else 1.0)
            out += [(p + q) / 2 + n * k * amp * L, q]
        pts = out; amp *= decay ** 0.35
    return np.array(pts)

def arclen(P):
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); return s / max(s[-1], 1e-9)

def cut(P, w, s, a, b):
    """Part of a path between normalised lengths a and b (with interpolated end points)."""
    if b <= a: return None, None
    keep = (s > a) & (s < b)
    def at(x):
        i = int(np.clip(np.searchsorted(s, x) - 1, 0, len(s) - 2)); f = (x - s[i]) / max(s[i + 1] - s[i], 1e-9)
        return P[i] * (1 - f) + P[i + 1] * f, w[i] * (1 - f) + w[i + 1] * f
    pa, wa = at(a); pb, wb = at(b)
    return np.vstack([pa, P[keep], pb]), np.concatenate([[wa], w[keep], [wb]])

def normals(P):
    d = np.diff(P, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-12
    t = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]]); t /= np.hypot(*t.T)[:, None] + 1e-12
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    cosh = np.ones(len(P)); cosh[1:-1] = np.clip(np.einsum('ij,ij->i', d[:-1], t[1:-1]), 0.5, 1)   # miter, limited
    turn = np.zeros(len(P)); turn[1:-1] = d[:-1, 0] * d[1:, 1] - d[:-1, 1] * d[1:, 0]
    return n / cosh[:, None], turn

class Drawing:
    """Polygons of one drawing, sorted later so brighter shapes win where they overlap."""
    def __init__(self): self.p = {L: [] for L in LAYERS}; self.glow = 1.0; self.env = 0.0
    def poly(self, layer, role, pts, v):
        if v > 0.004 and len(pts) >= 3: self.p[layer].append((role, float(min(v, 1)), np.asarray(pts, float)))

    def stroke(self, layer, P, w, bands, rng=None, spikes=0.0, tip=True):
        """A tapered stroke drawn as quads (no self-intersection holes). bands: (role, width scale, value, jag)."""
        if P is None or len(P) < 2: return
        n, turn = normals(P)
        for role, sc, v, jag in bands:
            hw = w * sc
            if jag and rng is not None: hw = hw * (1 + jag * rng.uniform(-0.45, 1.0, len(P)))
            L = P + n * hw[:, None]; R = P - n * hw[:, None]
            for i in range(len(P) - 1):
                self.poly(layer, role, [L[i], L[i + 1], R[i + 1], R[i]], v)
            if jag >= 0.3 and spikes and rng is not None:
                # barbs on the outside of sharp turns: what makes the edge read as energy, not as a tube
                for i in np.where(np.abs(turn) > 0.22)[0]:
                    if rng.random() > spikes: continue
                    side = -np.sign(turn[i]); t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.hypot(*t) + 1e-12
                    base = hw[i] * 0.55; apex = P[i] + n[i] * side * hw[i] * rng.uniform(1.3, 2.6) + t * hw[i] * rng.uniform(-0.8, 0.8)
                    self.poly(layer, role, [P[i] - t * base, apex, P[i] + t * base], v)

    def dart(self, layer, head, tail, w, bands):
        """Spark or shard: sharp at the tail, widest just behind the head."""
        head, tail = np.asarray(head, float), np.asarray(tail, float); d = head - tail; L = np.hypot(*d) + 1e-12
        t = d / L; n = np.array([-t[1], t[0]])
        for role, sc, v in bands:
            ww = w * sc; m = head - t * min(L * 0.18, ww * 2.5)
            self.poly(layer, role, [head + t * ww * 0.8, m + n * ww, tail, m - n * ww], v)

# ----------------------------------------------------------------- the strike
def ease_out(x): x = np.clip(x, 0, 1); return 1 - (1 - x) ** 3
def bump(n, a, b): return float(np.clip((n - a) / max(b - a, 1e-9), 0, 1))

class Strike:
    def __init__(self, **kw):
        self.cfg = {**DEFAULTS, **kw}; self.seed = int(self.cfg['seed']); R = np.random.default_rng(self.seed)
        # main channel: a few designed bends, then fractal detail
        top = np.array([R.uniform(-0.06, 0.02), 1.0]); bends = [top]
        for s, dx in ((0.24, R.uniform(0.02, 0.05)), (0.5, -R.uniform(0.02, 0.05)), (0.74, R.uniform(0.01, 0.04)), (0.9, -R.uniform(0.0, 0.02))):
            bends.append(np.array([top[0] * (1 - s) + dx, 1 - s]))
        bends.append(np.array([0.0, 0.0]))
        P = [bends[0]]
        for a, b in zip(bends[:-1], bends[1:]): P += list(displace(a, b, 0.30, 6, R, kick=0.22)[1:])
        self.M = np.array(P); self.Ms = arclen(self.M)
        s = self.Ms
        knots = sum(a * np.exp(-((s - c) / 0.035) ** 2) for c, a in ((0.18, 0.5), (0.41, 0.75), (0.63, 0.55), (0.86, 0.9)))
        self.Mw = 0.0062 * (0.55 + 0.6 * s) * (1 + knots) * np.clip(s / 0.06, 0.15, 1)
        # primary branches spread over top, middle and bottom; each its own timing
        nb = int(self.cfg['branch_count']); roots = np.sort(np.clip(np.linspace(0.1, 0.84, nb) + R.uniform(-0.04, 0.04, nb), 0.06, 0.9))
        self.B = []
        for k, r in enumerate(roots):
            i = int(np.searchsorted(s, r)); p0 = self.M[i]; side = 1 if (k % 3 != 1) ^ (R.random() < 0.3) else -1
            side = side if k % 2 else -side
            ang = math.radians(R.uniform(28, 62)); L = R.uniform(0.07, 0.13) + 0.12 * math.sin(math.pi * r)
            end = p0 + np.array([side * math.sin(ang), -math.cos(ang)]) * L
            BP = displace(p0, end, 0.24, 5, R); bs = arclen(BP)
            bw = self.Mw[i] * R.uniform(0.38, 0.55) * (1 - bs) ** 1.2 + 0.0004
            subs = []
            for _ in range(R.integers(1, 3)):
                q = R.uniform(0.3, 0.7); j = int(np.searchsorted(bs, q)); a2 = ang + R.uniform(0.3, 0.8) * R.choice([-1, 1])
                e2 = BP[j] + np.array([side * math.sin(a2), -math.cos(a2)]) * L * R.uniform(0.25, 0.45)
                SP = displace(BP[j], e2, 0.28, 4, R); subs.append((SP, bw[j] * 0.55 * (1 - arclen(SP)) + 0.0003, q))
            self.B.append(dict(P=BP, w=bw, s=bs, root=r, subs=subs, die=IMPACT + 2 + R.integers(0, 9), leader=R.random() < 0.7))
        # ground arms, asymmetric
        self.G = []
        for side, n_ in ((-1, 3), (1, 4)):
            for k in range(n_):
                L = R.uniform(0.17, 0.27) * (1.0 if k == 0 else R.uniform(0.55, 0.92))
                xs = side * L; GP = displace((side * 0.012, 0.0), (xs, R.uniform(-0.002, 0.012)), 0.30, 5, R, kick=0.25)
                GP[:, 1] = np.abs(GP[:, 1]) * R.uniform(0.35, 0.8) + 0.0015 * (k > 0)    # hugs the ground line
                gs = arclen(GP); gw = 0.0056 * (1 - 0.8 * gs) * R.uniform(0.7, 1.1)
                ups = [(R.uniform(0.25, 0.85), R.uniform(0.025, 0.07), IMPACT + 3 + R.integers(0, 9)) for _ in range(R.integers(1, 3))]
                self.G.append(dict(P=GP, w=gw, s=gs, birth=IMPACT + 1 + R.integers(0, 3), dur=R.integers(3, 7), die=IMPACT + 12 + R.integers(0, 10), ups=ups, k=k))
        # sparks: three tiers, simulated once at 30 Hz and cut before they leave the canvas
        self.S = []
        if self.cfg['sparks']:
            for tier, cnt, sp, life, w, born in (('primary', 14, (0.9, 1.7), (0.22, 0.5), 0.0055, (IMPACT + 1, IMPACT + 2)),
                                                 ('secondary', 18, (0.35, 0.9), (0.25, 0.65), 0.0036, (IMPACT + 2, IMPACT + 12)),
                                                 ('micro', 22, (0.08, 0.35), (0.4, 1.0), 0.0018, (IMPACT + 1, IMPACT + 26)),
                                                 ('primary', 9, (0.7, 1.3), (0.2, 0.42), 0.0045, (RESTRIKE + 1, RESTRIKE + 2)),
                                                 ('secondary', 8, (0.3, 0.7), (0.25, 0.55), 0.003, (RESTRIKE + 1, RESTRIKE + 6))):
                for _ in range(cnt):
                    b = int(R.integers(*born)) if born[1] > born[0] else born[0]
                    a = math.radians(R.uniform(12, 168)); v = R.uniform(*sp)
                    if tier == 'primary': a = math.radians(R.choice([R.uniform(14, 62), R.uniform(118, 166), R.uniform(70, 110)]))
                    p0 = np.array([R.uniform(-0.01, 0.01), 0.004])
                    if tier != 'primary' and self.G:
                        g = self.G[R.integers(len(self.G))]; p0 = g['P'][int(R.uniform(0.2, 0.9) * (len(g['P']) - 1))].copy()
                    if tier == 'micro': p0 = p0 + np.array([R.uniform(-0.04, 0.04), R.uniform(0.0, 0.12)])
                    vel = np.array([math.cos(a), math.sin(a)]) * v; drag = R.uniform(2.0, 4.0); grav = -2.0 if tier != 'micro' else 0.35
                    path = [p0.copy()]; p = p0.copy(); dt = 1 / FPS
                    for _ in range(int(R.uniform(*life) * FPS) + 1):
                        vel = vel * math.exp(-drag * dt) + np.array([0, grav * dt]); p = p + vel * dt
                        if p[1] < 0: p[1] = -p[1] * 0.3; vel = vel * np.array([0.6, -0.35])
                        if abs(p[0]) > 0.27 or p[1] > 0.95: break
                        path.append(p.copy())
                    self.S.append(dict(tier=tier, born=b, path=np.array(path), w=w * R.uniform(0.7, 1.3), dim=R.uniform(0.7, 1.0)))
        # residue: the channel breaks into pieces that live and fade on their own clocks
        cuts = np.sort(R.uniform(0.18, 0.98, 11)); self.F = []
        for a, b in zip(np.concatenate([[0.12], cuts[:-1]]), cuts):
            if b - a < 0.025: continue
            self.F.append(dict(a=a + 0.006, b=b - 0.006, die=40 + int(R.uniform(0, 1) ** 0.8 * 32), drift=R.uniform(-0.03, 0.03, 2) * [1, 0.5] + [0, 0.012], hue=R.random()))
        self.motes = [dict(p=np.array([R.uniform(-0.18, 0.18), R.uniform(0.0, 0.35)]), v=R.uniform(0.02, 0.07), born=38 + R.integers(0, 24), life=R.integers(10, 26), w=R.uniform(0.0012, 0.0024)) for _ in range(16)]
        self.shards = [dict(a=math.radians(R.uniform(10, 170)), v=R.uniform(0.25, 0.6), L=R.uniform(0.012, 0.035)) for _ in range(9)]
        self.star = [(math.radians(a + R.uniform(-6, 6)), R.uniform(0.35, 1.0)) for a in np.linspace(-8, 188, 13)]

    # ............................................................. one drawing
    def drawing(self, n):
        D = Drawing(); c = self.cfg; seed = self.seed
        rng = lambda k: np.random.default_rng([seed, n, k])          # boil: fine detail redrawn on every drawing
        M, Mw, Ms = self.M, self.Mw, self.Ms
        main = lambda P, w, v, sc=1.0, r=None, sp=0.5: D.stroke('MainLightning', P, w * sc, (('out', 2.25, v * 0.72, 0.38), ('inn', 1.45, v, 0.12), ('core', 0.66, min(1, v * 1.15), 0.0)), r, spikes=sp)

        # A. anticipation: ground crackle, energy gathering, first sky arcs
        if n < IMPACT:
            R = rng(1); k = n / IMPACT
            for j in range(int(1 + 5 * k)):
                x0 = R.uniform(-0.07, 0.07) * (1.2 - k); L = R.uniform(0.015, 0.05) * (0.5 + k)
                a = math.radians(R.uniform(50, 130)); P = displace((x0, 0.0), (x0 + math.cos(a) * L, math.sin(a) * L), 0.35, 3, R)
                D.stroke('GroundDischarge', P, 0.0016 * (1 - arclen(P)) + 0.0004, (('out', 2.4, 0.45 + 0.4 * k, 0.4), ('inn', 1.3, 0.55 + 0.4 * k, 0.1), ('core', 0.5, 0.4 + 0.5 * k, 0)), R)
            for j in range(7):                                       # shards drawn in toward the impact point
                ph = (n / 10 + j / 7) % 1
                if n < 4 or ph > 0.8: continue
                a = math.radians(15 + j * 25); r = 0.16 * (1 - ph) + 0.01; p = np.array([math.cos(a) * r, math.sin(a) * r * 0.55])
                D.dart('ImpactBurst', p * 0.9, p * 1.25, 0.0022, (('out', 2.2, 0.5 * k + 0.2), ('inn', 1.0, 0.6 * k + 0.2)))
            if 6 <= n:                                               # charge at the origin
                for j in range(2 + n // 4):
                    a = math.radians(R.uniform(200, 340)); L = R.uniform(0.03, 0.09)
                    p0 = M[0] + [R.uniform(-0.02, 0.02), 0]; P = displace(p0, p0 + [math.cos(a) * L, math.sin(a) * L * 0.6], 0.3, 3, R)
                    D.stroke('Branches', P, 0.0014 * (1 - arclen(P)) + 0.0003, (('acc' if j % 3 == 0 else 'out', 2.4, 0.6, 0.4), ('inn', 1.3, 0.7, 0.1), ('core', 0.5, 0.5, 0)), R)
            D.env = 0.12 * k; D.glow = 0.35 + 0.3 * k

        # B. formation: the stepped leader comes down in steps with its own forks
        front = {12: 0.16, 13: 0.33, 14: 0.5, 15: 0.67, 16: 0.86}.get(n)
        if front is not None:
            R = rng(2); P, w = cut(M, Mw, Ms, 0, front)
            main(P, w, 0.55, 0.45, R, 0.3)
            P, w = cut(M, Mw, Ms, front - 0.07, front); main(P, w, 1.0, 0.9, R, 0.6)       # hot tip
            for b in self.B:
                if b['leader'] and b['root'] < front:
                    g = min(1, (front - b['root']) / 0.25); P, w = cut(b['P'], b['w'], b['s'], 0, g)
                    D.stroke('Branches', P, w * 0.6, (('out', 2.5, 0.5, 0.45), ('inn', 1.4, 0.6, 0.1), ('core', 0.55, 0.45, 0)), R, spikes=0.3)
            if n >= 14:                                              # upward streamer from the ground
                L = (n - 13) * 0.03; P = displace((0, 0), (0.004, L), 0.3, 3, R)
                main(P, 0.004 * (1 - arclen(P)) + 0.001, 0.8, 1.0, R)
            D.glow = 0.6 + 0.08 * (n - 12); D.env = 0.18 + 0.05 * (n - 12)

        # C. smear: one drawing where the bolt is a single stretched stroke with speed lines
        if n == IMPACT - 1:
            R = rng(3); idx = np.linspace(0, len(M) - 1, 18).astype(int); P = M[idx]; s = Ms[idx]
            w = 0.002 + 0.017 * s ** 2.4
            D.stroke('MainLightning', P, w, (('out', 1.9, 0.9, 0.35), ('inn', 1.25, 1.0, 0.1), ('core', 0.7, 1.0, 0)), R, spikes=0.3)
            for j in range(9):
                x = R.uniform(-0.05, 0.05); y0 = R.uniform(0.05, 0.6); L = R.uniform(0.15, 0.45)
                D.dart('MainLightning', (x * 0.5, y0), (x, y0 + L), R.uniform(0.0015, 0.0035), (('out', 2.0, 0.55), ('inn', 1.0, 0.8), ('core', 0.4, 0.7)))
            D.glow = 1.1; D.env = 0.6

        # D. impact frame and return strokes
        lit = {IMPACT: (1.0, 1.45), IMPACT + 1: (0.96, 1.3), IMPACT + 2: (0.82, 1.1), IMPACT + 3: (1.0, 1.3), IMPACT + 4: (0.8, 1.05)}
        if IMPACT <= n < IMPACT + 12 or n in lit:
            v, sc = lit.get(n, (0.75 - 0.05 * (n - IMPACT - 5), 1.0 - 0.03 * (n - IMPACT - 5)))
            R = rng(4); main(M, Mw, v, sc, R, 0.55 if n > IMPACT else 0.8)
            for k, b in enumerate(self.B):
                if n <= b['die']:
                    bv = v * (1 if n < b['die'] - 1 else 0.55); P, w = b['P'], b['w']
                    if n == b['die']: P, w = cut(P, w, b['s'], 0, R.uniform(0.35, 0.7))
                    D.stroke('Branches', P, w * (1.15 if n == IMPACT else 1), (('acc' if k % 3 == 2 else 'out', 2.6, bv * 0.8, 0.5), ('inn', 1.5, bv, 0.15), ('core', 0.6, bv, 0)), R, spikes=0.4)
                    for SP, sw, q in b['subs']:
                        if n < b['die'] - 1:
                            D.stroke('Branches', SP, sw, (('out', 2.5, bv * 0.7, 0.5), ('inn', 1.4, bv * 0.85, 0.15), ('core', 0.55, bv * 0.8, 0)), R, spikes=0.3)
                    if n <= IMPACT + 2:                              # micro arcs at the fork
                        p0 = b['P'][0]
                        for j in range(2):
                            a = R.uniform(0, 2 * math.pi); L = R.uniform(0.008, 0.022)
                            P2 = displace(p0, p0 + [math.cos(a) * L, math.sin(a) * L], 0.4, 2, R)
                            D.stroke('Branches', P2, np.full(len(P2), 0.0008), (('out', 2.4, 0.6, 0.3), ('inn', 1.3, 0.85, 0)), R)
            D.glow = {IMPACT: 1.6, IMPACT + 1: 1.3, IMPACT + 3: 1.15}.get(n, max(0.4, 1.0 - 0.06 * (n - IMPACT))); D.env = D.glow * 0.8
        if n == IMPACT:                                              # anime impact frame: hard star, radial lines, ground flash
            R = rng(5); s_ = c['impact_scale']
            for role, sc, v in (('out', 1.0, 0.9), ('inn', 0.8, 1.0), ('core', 0.55, 1.0)):
                pts = []
                for a, r in self.star:
                    pts += [(math.cos(a) * 0.11 * r * sc * s_, math.sin(a) * 0.11 * r * sc * s_ * 0.9 + 0.002), (math.cos(a + 0.12) * 0.014 * sc * s_, math.sin(a + 0.12) * 0.02 * sc * s_ + 0.002)]
                D.poly('ImpactBurst', role, pts, v)
            for j in range(16):
                a = math.radians(R.uniform(5, 175)); r0 = R.uniform(0.06, 0.1); L = R.uniform(0.06, 0.16)
                D.dart('ImpactBurst', (math.cos(a) * r0 * s_, math.sin(a) * r0 * s_ * 0.8), (math.cos(a) * (r0 + L) * s_, math.sin(a) * (r0 + L) * s_ * 0.8), R.uniform(0.0016, 0.003), (('out', 2.2, 0.7), ('inn', 1.0, 0.9)))
            for role, sc, v in (('out', 1.5, 0.9), ('inn', 1.15, 1.0), ('core', 0.8, 1.0)):   # white-hot lens on the ground
                D.poly('ImpactBurst', role, [(-0.07 * sc * s_, 0.002), (-0.02 * sc * s_, 0.016 * sc * s_), (0.0, 0.03 * sc * s_), (0.025 * sc * s_, 0.014 * sc * s_), (0.08 * sc * s_, 0.002), (0, -0.006 * sc)], v)
            D.poly('ImpactBurst', 'inn', [(-0.25, 0.0015), (0, 0.006), (0.25, 0.0015), (0, -0.0025)], 0.8)
            D.poly('ImpactBurst', 'core', [(-0.16, 0.0008), (0, 0.003), (0.16, 0.0008), (0, -0.001)], 1.0)
        if IMPACT < n <= IMPACT + 5:                                 # burst opens, then flies apart into shards
            R = rng(6); k = (n - IMPACT) / 5; s_ = c['impact_scale']
            if n <= IMPACT + 2:
                kk = 1 - k * 1.6
                for role, sc, v in (('out', 1.4, 0.85 * kk), ('inn', 1.1, 0.95 * kk), ('core', 0.7, kk)):
                    D.poly('ImpactBurst', role, [(-0.075 * sc * s_ * (1 + k), 0.002), (-0.02 * sc * s_, 0.013 * sc * s_), (0.0, 0.022 * sc * s_ * kk), (0.025 * sc * s_, 0.012 * sc * s_), (0.085 * sc * s_ * (1 + k), 0.002), (0, -0.005 * sc)], v)
                for role, sc, v in (('out', 1.05 + 0.25 * k, 0.85 - 0.3 * k), ('inn', 0.8, 0.95 - 0.3 * k), ('core', 0.45 - 0.15 * k, 0.9)):
                    pts = []
                    for a, r in self.star:
                        rr = 0.11 * (0.6 + 0.6 * r * R.uniform(0.85, 1.1)) * sc * s_
                        pts += [(math.cos(a) * rr, math.sin(a) * rr * 0.75 + 0.002), (math.cos(a + 0.13) * 0.018 * sc * s_, math.sin(a + 0.13) * 0.016 * sc * s_)]
                    D.poly('ImpactBurst', role, pts, v)
            for sh in self.shards:
                r = 0.05 + sh['v'] * (n - IMPACT) / FPS * 2.2; h = np.array([math.cos(sh['a']) * r, math.sin(sh['a']) * r * 0.85]) * s_
                t = h - np.array([math.cos(sh['a']), math.sin(sh['a']) * 0.85]) * sh['L'] * (1.6 - k) * s_
                D.dart('ImpactBurst', h, t, 0.004 * (1 - 0.6 * k), (('out', 2.0, 0.85 * (1 - k)), ('inn', 1.0, 1 - k), ('core', 0.45, 1 - k)))

        # E. ground discharge with pulses and upward discharges
        if c['ground_discharge']:
            for gi, g in enumerate(self.G):
                if n < g['birth'] or n > g['die'] + 6: continue
                R = rng(10 + gi); grow = ease_out((n - g['birth'] + 1) / g['dur'])
                fade = 1 - bump(n, g['die'] - 2, g['die'] + 6)
                tail = bump(n, g['die'] - 4, g['die'] + 6) ** 1.5 * 0.9      # outer part goes first
                P, w = cut(g['P'], g['w'], g['s'], 0, grow * (1 - tail))
                if P is None: continue
                pulse = 0.25 * np.exp(-((arclen(P) * grow - ((n - g['birth']) * 0.22) % 1.2) / 0.12) ** 2)
                v = (0.95 - 0.04 * g['k']) * fade
                D.stroke('GroundDischarge', P, w * (1 + pulse), (('acc' if gi % 4 == 3 else 'out', 2.7, v * 0.8, 0.55), ('inn', 1.5, v, 0.18), ('core', 0.6, v, 0)), R, spikes=0.5)
                for q, L, t0 in g['ups']:
                    if t0 <= n <= t0 + 2 and q < grow * (1 - tail):
                        i = int(q * (len(g['P']) - 1)); p0 = g['P'][i]
                        P2 = displace(p0, p0 + [R.uniform(-0.015, 0.015), L * (1 - 0.3 * (n - t0))], 0.35, 3, R)
                        D.stroke('GroundDischarge', P2, 0.0022 * (1 - arclen(P2)) + 0.0004, (('out', 2.5, 0.85 * fade, 0.45), ('inn', 1.4, fade, 0.12), ('core', 0.55, fade, 0)), R, spikes=0.4)

        # F. shockwave: a flat, torn ring on the ground plus two blades running out along it
        for w0, wsz, wv, wlen in ((IMPACT + 1, 0.21, 1.0, 10), (RESTRIKE + 1, 0.13, 0.6, 7)):
          if c['shockwave'] and w0 <= n <= w0 + wlen:
            R = np.random.default_rng([seed, 77 + w0]); k = (n - w0) / wlen; r = 0.035 + wsz * ease_out(k * 1.15)
            v = (0.75 * (1 - k) ** 1.3 + 0.08) * wv
            th = np.linspace(0, 2 * math.pi, 97); gaps = R.uniform(0, 2 * math.pi, 7)
            for back in (True, False):
                sel = (np.sin(th) > 0) if back else (np.sin(th) <= 0)
                P = np.stack([np.cos(th) * r, np.sin(th) * r * 0.16 + 0.003], 1)
                ok = sel & np.all(np.abs(((th[:, None] - gaps[None]) + math.pi) % (2 * math.pi) - math.pi) > 0.12 + 0.35 * k, 1)
                runs = np.split(np.arange(len(th)), np.where(np.diff(ok.astype(int)) != 0)[0] + 1)
                for run in runs:
                    if not ok[run[0]] or len(run) < 3: continue
                    q = P[run]; ww = 0.0026 * (0.6 + 0.8 * np.abs(np.cos(th[run]))) * (1.2 - 0.5 * k)
                    D.stroke('Shockwave', q, ww, (('out', 2.4, v * (0.55 if back else 0.85), 0.5), ('inn', 1.3, v * (0.6 if back else 1.0), 0.15), ('core', 0.45, v * (0.5 if back else 0.9), 0)), rng(30), spikes=0.25)
            for sd in (-1, 1):                                       # crescent blades leaning outward
                x = sd * r * 1.02; hgt = (0.055 * (1 - k) + 0.014) * (0.6 + 0.4 * wv); u = np.linspace(0, 1, 14)
                P = np.stack([x + sd * (0.012 * np.sin(np.pi * u) * (1 - 0.5 * k) - 0.01 * u ** 2), hgt * u], 1)
                ww = 0.0034 * np.sin(np.pi * np.clip(u * 0.92 + 0.04, 0, 1)) ** 0.7 * (1.2 - 0.6 * k) + 0.0002
                D.stroke('Shockwave', P, ww, (('out', 2.0, v * 0.75, 0.35), ('inn', 1.2, v * 0.95, 0.1), ('core', 0.45, v * 0.8, 0)), rng(31 + sd), spikes=0.3)
                if k > 0.35:                                         # fragments peel off the blade
                    for j in range(3):
                        y = hgt * (0.2 + 0.3 * j); xx = x - sd * (0.01 + 0.04 * (k - 0.35) * (j + 1))
                        D.dart('Shockwave', (xx + sd * 0.008, y), (xx - sd * 0.006, y + 0.003), 0.0018, (('out', 2.0, v * 0.7), ('inn', 1.0, v * 0.9)))

        # G. sparks
        for sp in self.S:
            a = n - sp['born']; path = sp['path']
            if a < 0 or a >= len(path) - 1: continue
            life = a / (len(path) - 1); v = sp['dim'] * (1 - life ** 1.6)
            head = path[a + 1]; tail = path[max(a - (2 if sp['tier'] == 'primary' else 1), 0)]
            if sp['tier'] == 'micro': tail = head - (path[a + 1] - path[a]) * 1.5
            bands = (('out', 2.2, v * 0.75), ('inn', 1.1, v), ('core', 0.45, v)) if sp['tier'] != 'micro' else (('out', 2.0, v * 0.6), ('inn', 1.0, v * 0.8))
            D.dart('Sparks', head, tail, sp['w'] * (1 - 0.4 * life), bands)

        # H. break-up, secondary discharge, residue
        if IMPACT + 12 <= n:
            R = rng(40); k = bump(n, IMPACT + 12, 74)
            restrike = {RESTRIKE: 1.0, RESTRIKE + 1: 0.88, RESTRIKE + 2: 0.68, RESTRIKE + 3: 0.45}.get(n, 0)
            after = max(0.0, 1 - (n - RESTRIKE - 3) / 7) if n > RESTRIKE + 3 else 0.0     # pieces glow hotter right after
            if RESTRIKE - 2 <= n < RESTRIKE:                         # dart leader runs back down the old channel
                Rl = rng(41); front = (0.5, 0.92)[n - RESTRIKE + 2]
                P, w = cut(M, Mw, Ms, 0, front); main(P, w, 0.5, 0.42, Rl, 0.25)
                P, w = cut(M, Mw, Ms, front - 0.06, front); main(P, w, 1.0, 0.85, Rl, 0.5)
            if restrike:                                             # second strike: the whole channel again, branches, flash
                Rr = rng(42); main(M, Mw, restrike, (1.3, 1.1, 0.95, 0.8)[n - RESTRIKE], Rr, 0.6)
                for bi, b in enumerate(self.B):
                    if bi % 2 == (0 if n == RESTRIKE else 1) or n - RESTRIKE > 2: continue
                    P, w = cut(b['P'], b['w'], b['s'], 0, 1.0 if n == RESTRIKE else 0.6)
                    D.stroke('Branches', P, w * 0.9, (('acc' if bi % 3 == 2 else 'out', 2.5, restrike * 0.8, 0.5), ('inn', 1.4, restrike, 0.15), ('core', 0.6, restrike, 0)), Rr, spikes=0.4)
                if n <= RESTRIKE + 1:                                # smaller impact star and ground flash
                    sc_ = (0.72, 0.6)[n - RESTRIKE] * c['impact_scale']
                    for role, sc, v in (('out', 1.0, 0.85), ('inn', 0.8, 0.95), ('core', 0.55, 1.0)):
                        pts = []
                        for a, r in self.star[::-1]:
                            pts += [(math.cos(a) * 0.1 * r * sc * sc_, math.sin(a) * 0.09 * r * sc * sc_ + 0.002), (math.cos(a + 0.12) * 0.014 * sc * sc_, math.sin(a + 0.12) * 0.013 * sc * sc_ + 0.002)]
                        D.poly('ImpactBurst', role, pts, v * restrike)
                    D.poly('ImpactBurst', 'inn', [(-0.18, 0.0012), (0, 0.005), (0.18, 0.0012), (0, -0.002)], 0.75 * restrike)
            for fi, f in enumerate(self.F):
                if n > f['die'] or RESTRIKE <= n <= RESTRIKE + 2: continue
                life = bump(n, IMPACT + 12, f['die']); P, w = cut(M, Mw, Ms, f['a'] + 0.02 * life, f['b'] - 0.02 * life)
                if P is None: continue
                P = P + f['drift'] * (n - IMPACT - 12) / FPS
                hot = restrike * 0.8 if restrike else 0
                v = max(hot, 0.55 * (1 - life) ** 0.8 + 0.06 + 0.35 * after)
                late = life > 0.55 and not after
                bands = (('res' if late else ('acc' if f['hue'] < 0.4 else 'out'), 2.6, v * 0.9, 0.45), ('acc' if late else 'inn', 1.4, v, 0.12), ('out' if late else 'core', 0.55, v * (0.6 if not hot else 1), 0))
                D.stroke('Residual' if not hot else 'MainLightning', P, w * (0.85 - 0.4 * life) * (1.15 if hot else 1), bands, R, spikes=0.35)
            for t0 in (45, 52, 58, 63):                              # short reconnections between neighbouring pieces
                if n == t0:
                    live = [f for f in self.F if n <= f['die']]
                    for f1, f2 in zip(live[:-1], live[1:]):
                        if R.random() < 0.5:
                            i1 = int(np.searchsorted(Ms, f1['b'])); i2 = int(np.searchsorted(Ms, f2['a']))
                            P = displace(M[min(i1, len(M) - 1)], M[min(i2, len(M) - 1)], 0.5, 3, R)
                            D.stroke('Residual', P, np.full(len(P), 0.0011), (('acc', 2.4, 0.5, 0.4), ('inn', 1.2, 0.6, 0.1)), R)
            if restrike:                                             # second ground discharge, shorter than the first
                for j in range(6):
                    sd = (-1, 1)[j % 2]; L = R.uniform(0.05, 0.15) * (1.0 if n == RESTRIKE else 0.8)
                    P = displace((0, 0), (sd * L, R.uniform(0.0, 0.01)), 0.35, 4, R); P[:, 1] = np.abs(P[:, 1])
                    D.stroke('GroundDischarge', P, 0.0026 * (1 - arclen(P)) + 0.0004, (('out', 2.5, restrike * 0.8, 0.5), ('inn', 1.4, restrike, 0.15), ('core', 0.55, restrike, 0)), R, spikes=0.4)
                for j in range(2):
                    p0 = np.array([R.uniform(-0.05, 0.05), 0]); P = displace(p0, p0 + [R.uniform(-0.02, 0.02), R.uniform(0.03, 0.06)], 0.35, 3, R)
                    D.stroke('GroundDischarge', P, 0.002 * (1 - arclen(P)) + 0.0004, (('out', 2.4, restrike * 0.7, 0.4), ('inn', 1.3, restrike * 0.9, 0.1)), R)
            if c['ground_discharge'] and IMPACT + 14 <= n <= 62:      # ground residue retreats from the outside in
                for gi, g in enumerate(self.G):
                    reach = 0.75 * (1 - bump(n, IMPACT + 14, 50 + 3 * gi)) ** 1.4
                    P, w = cut(g['P'], g['w'], g['s'], 0.08 + 0.1 * bump(n, 40, 62), reach)
                    if P is None: continue
                    vv = 0.4 * (1 - bump(n, 40, 62)) + 0.05
                    D.stroke('Residual', P, w * 0.7, (('res', 2.6, vv, 0.5), ('acc', 1.4, vv * 1.1, 0.15), ('out', 0.6, vv, 0)), R, spikes=0.3)
            for m in self.motes:
                a = n - m['born']
                if 0 <= a < m['life']:
                    p = m['p'] + [0.01 * math.sin(a * 0.7 + m['w'] * 900), m['v'] * a / FPS]; v = 0.7 * math.sin(math.pi * a / m['life'])
                    D.dart('Residual', p, p - [0, 0.012], m['w'], (('acc', 2.0, v * 0.7), ('inn', 1.0, v)))
            D.glow = 0.35 * (1 - k) + 0.05 + 0.25 * after
            if restrike: D.glow = (1.4, 1.15, 0.85, 0.6)[n - RESTRIKE]
            elif RESTRIKE - 2 <= n < RESTRIKE: D.glow = (0.55, 0.75)[n - RESTRIKE + 2]
            D.env = D.glow * 0.7
        D.glow *= c['glow']
        return D

# ----------------------------------------------------------------- rasterising
class View:
    """World to pixels. ground: pixel row of y = 0; scale: pixels per world unit."""
    def __init__(self, W, H, scale, ground, cx=None, ss=3):
        self.W, self.H, self.s, self.g, self.cx, self.ss = W, H, scale, ground, (W / 2 if cx is None else cx), ss
    def px(self, P): return np.stack([(self.cx + P[:, 0] * self.s) * self.ss, (self.g - P[:, 1] * self.s) * self.ss], 1)

def raster(D, V, pal):
    """Returns per layer: premultiplied colour (H, W, 3), coverage (H, W), energy (H, W) for the recolour mask."""
    out = {}; col = {r: rgb(pal[r]) for r in ROLES}; energy_of = dict(res=0.12, acc=0.3, out=0.42, inn=0.72, core=1.0)
    for L in LAYERS:
        masks = {}
        prims = sorted(D.p[L], key=lambda t: t[1])
        for r in ROLES:
            sel = [p for p in prims if p[0] == r]
            if not sel: continue
            im = Image.new('L', (V.W * V.ss, V.H * V.ss), 0); dr = ImageDraw.Draw(im)
            for _, v, pts in sel: dr.polygon([tuple(q) for q in V.px(pts)], fill=int(round(255 * v)))
            masks[r] = np.asarray(im.resize((V.W, V.H), Image.BOX), np.float32) / 255
        C = np.zeros((V.H, V.W, 3), np.float32); A = np.zeros((V.H, V.W), np.float32); E = np.zeros((V.H, V.W), np.float32)
        for r in ROLES:
            if r in masks:
                m = masks[r]; C = C * (1 - m[..., None]) + col[r] * m[..., None]; A = A * (1 - m) + m; E = E * (1 - m) + energy_of[r] * m
        out[L] = (C, A, E, masks)
    return out

def glow(layers, V, strength, pal):
    core = sum(l[3].get('core', 0) for l in layers.values()); inn = sum(l[3].get('inn', 0) for l in layers.values())
    outer = sum(l[3].get('out', 0) + 0.6 * l[3].get('acc', 0) for l in layers.values())
    z = np.zeros((V.H, V.W), np.float32); core = core + z; inn = inn + z; outer = outer + z
    s1, s2 = 0.006 * V.s, 0.03 * V.s
    g1 = ndimage.gaussian_filter(np.clip(core + 0.5 * inn, 0, 1.5), s1); g2 = ndimage.gaussian_filter(np.clip(core + inn + 0.4 * outer, 0, 2), s2)
    G = (g1[..., None] * rgb(pal['inn']) * 0.55 + g2[..., None] * rgb(pal['out']) * 0.9) * strength
    return np.clip(G, 0, 1)

def outline(A, px):
    """Dark rim for alpha blending: keeps the bolt readable on bright backgrounds. Not used for additive."""
    d = ndimage.grey_dilation(A, size=(2 * px + 1, 2 * px + 1))
    return np.clip(ndimage.gaussian_filter(d, 0.6) - A, 0, 1) * 0.9

def straight(C, A):
    a = np.clip(A, 0, 1); c = np.where(a[..., None] > 1e-4, C / np.maximum(a[..., None], 1e-4), 0)
    return np.dstack([np.clip(c, 0, 1), a])

def to_png(rgba, path):
    Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(path, optimize=True)

def compose(layers, G, V, pal, mode, rim_px=2):
    """mode 'additive': premultiplied light, alpha = brightest channel. mode 'alpha': opaque bands, dark rim, glow kept soft."""
    C = np.zeros((V.H, V.W, 3), np.float32); A = np.zeros((V.H, V.W), np.float32)
    for L in LAYERS:
        c, a = layers[L][0], layers[L][1]
        if mode == 'alpha':
            r = outline(a, rim_px)[..., None] * 1.0; c = c * (1 - r) + rgb(pal['line']) * r; a = np.clip(a + r[..., 0] * (1 - a), 0, 1)
            C = C * (1 - a[..., None]) + c; A = A * (1 - a) + a
        else:
            C = C + c
    if mode == 'alpha':
        ga = np.clip(G.max(2) * 0.9, 0, 1) * 0.75; C = C + G * 0.75 * (1 - A[..., None]); A = A + ga * (1 - A)
        return straight(C, A)
    C = np.clip(C + G, 0, 1); return straight(C, C.max(2))
