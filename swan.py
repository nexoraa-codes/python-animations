import multiprocessing
import os
import sys
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

TAU = np.pi * 2

# letters by density, dark -> bright; FILL[level, k] cycles through one pool
POOLS = ["1il!;:", "rtfjcvxz=+", "aeoun0{}[]<>", "08B$#&%Q"]
CHARS = " .,:~+*^01|/\\-_#()x" + "".join(POOLS)
AT = {c: i for i, c in enumerate(CHARS)}
FILL = np.array([[AT[p[k % len(p)]] for k in range(12)] for p in POOLS])


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def rot_y(p, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([c * p[:, 0] + s * p[:, 2], p[:, 1], -s * p[:, 0] + c * p[:, 2]], 1)


def camera(eye, target):
    """fixed camera; look(P) -> x, y, z, view vector"""
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    fwd = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(fwd, [0, 1.0, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)

    def look(P):
        rel = P - eye
        return rel @ right, rel @ up, rel @ fwd, -fwd
    return look


def outline_letter(gx, gy):
    ax, ay = np.abs(gx), np.abs(gy)
    c = np.where(ax > 2 * ay, AT["|"], np.where(ay > 2 * ax, np.where(gy > 0, AT["_"], AT["-"]),
                 np.where(gx * gy > 0, AT["/"], AT["\\"])))
    return np.where((ax + ay) == 0, AT["+"], c)


def raster(t, cols, rows, aspect, P, shade, T, K, look, inner, particle, *, F=2.9, gap=0.035, edge_min=0.0):
    """project points into a letter grid.
    K >= 0: solid part id (drawn with an outline), K < 0: particle (drawn by `particle`)."""
    x, y, z, _ = look(P)
    zz = np.maximum(z, 0.2)
    sx = (0.5 + x / zz * F * 0.5) * cols
    sy = (0.5 - y / zz * F * 0.5 * aspect) * rows
    order = np.argsort(-z)                              # far to near
    sx, sy, z, shade, T, K = sx[order], sy[order], z[order], shade[order], T[order], K[order]
    ix, iy = sx.astype(int), sy.astype(int)
    ok = (ix >= 0) & (ix < cols) & (iy >= 0) & (iy < rows) & (z > 0.2)

    part = np.full((rows, cols), -1)
    depth = np.full((rows, cols), 99.0)
    lum = np.zeros((rows, cols))
    tag = np.zeros((rows, cols), int)
    b = ok & (K >= 0)
    part[iy[b], ix[b]], depth[iy[b], ix[b]] = K[b], z[b]
    lum[iy[b], ix[b]], tag[iy[b], ix[b]] = shade[b], T[b]
    body = part >= 0

    # outline: cells next to empty space or to another part further back
    pp = np.pad(part, 1, constant_values=-1)
    pd = np.pad(depth, 1, constant_values=99)
    edge = np.zeros_like(body)
    gx = np.zeros((rows, cols))
    gy = np.zeros((rows, cols))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == dy == 0:
                continue
            nb = pp[1 + dy:rows + 1 + dy, 1 + dx:cols + 1 + dx]
            nz = pd[1 + dy:rows + 1 + dy, 1 + dx:cols + 1 + dx]
            out = body & ((nb < 0) | ((nb != part) & (nz > depth + gap)))
            gx += dx * out
            gy += dy * out
            if dx == 0 or dy == 0:
                edge |= out

    r, c = np.mgrid[0:rows, 0:cols]
    h = (r * 7919 + c * 104729) % 9973
    level = np.clip((lum * 3.2).astype(int), 0, 3)
    fill = FILL[level, (h + (t * 4 + h % 11).astype(int)) % 12]
    char = np.where(body, np.where(edge, outline_letter(gx, gy), fill), 0)
    lum = np.where(body, np.where(edge, np.maximum(edge_min, lum), inner(lum)), 0)

    # particles go only where nothing solid is in front
    fx = ok & (K < 0) & (shade > 0.02)
    hidden = body[iy[fx], ix[fx]] & (depth[iy[fx], ix[fx]] < z[fx])
    fi, fj, fs, ft = (a[fx][~hidden] for a in (iy, ix, shade, T))
    keep = ~body[fi, fj]
    fi, fj, fs, ft = fi[keep], fj[keep], fs[keep], ft[keep]
    char[fi, fj], lum[fi, fj], tag[fi, fj] = particle(ft, fs, fi, fj), np.clip(fs, 0, 1), ft
    return SimpleNamespace(char=char, lum=lum, tag=tag, count=int(body.sum()))


CELL = (9, 14, 15)                                                  # letter cell: width px, height px, font px
LOOP = 15.0                                                         # stops smoothly at the heart formation
GLOW = 1.08
TRAIL = 0.48
TAG_COLOR = [
    [252, 250, 255], [178, 192, 222], [132, 166, 214], [255, 242, 206],
    [195, 205, 245], [255, 122, 186], [255, 186, 222],
]   # swan, reflection, water, sparkle, starlight, pink heart, heart glow
SWAN, REFL, WATER, SPARK, STAR, HEART_SP, HEART_PINK = range(7)

LIGHT = np.array([-0.3, 0.7, 0.65]) / np.linalg.norm([-0.3, 0.7, 0.65])
PX = 1 / 150                                                        # shape units -> world units

# neck rig: centre line control points (shape units, y down) and bend presets, one angle per bone
CTRL = np.array([(268, 275), (278, 235), (292, 200), (302, 165), (300, 130), (282, 106), (255, 115), (242, 150), (227, 190)], float)
HEAD_FROM = 4.6                                                     # bones past this index move as one rigid head
STRAIGHT = np.array([0, 0, -0.12, -0.28, -0.40, 0.0, 0, 0])          # stretch: unbends the curl and lifts the head
DIP = np.array([0, 0.62, 0.32, 0.14, 0.0, -0.78, 0, 0])              # dip: leans the neck forward from the root


def load_shape():
    """swan point cloud from swan_shape.npz. one side is stored; the far side is mirrored in z.
    per point: x y z, normal n, brightness tex, nearest neck sample j, offset along/across the neck,
    neck weight w (1 = moves with the neck, 0 = body) and wing weight ww.
    also the neck centre line C, its tangents T and the bone index of each sample."""
    f = np.load(Path(__file__).with_name("swan_shape.npz"))
    d = {k: f[k] for k in ("x", "y", "z", "n", "tex", "j", "along", "across", "w", "ww")}
    half = len(d["x"])
    d = {k: np.concatenate([v, v]) for k, v in d.items()}
    d["z"][half:] *= -1
    d["n"][half:, 2] *= -1
    return dict(d, C=f["C"], T=f["T"], bone=f["bone"])


S = load_shape()
TIP = int(np.argmax(S["j"] * (S["w"] > 0.9)))                       # beak tip point

# precomputed deterministic masks & water grid so ripples/reflections flow smoothly without random flicker
_RNG = np.random.default_rng(17)
REFL_KEEP = _RNG.random(len(S["x"])) < 0.50
_GX, _GZ = np.meshgrid(np.linspace(-9, 9, 320), np.linspace(-8, 4.5, 190))
WATER_X, WATER_Z = _GX.ravel(), _GZ.ravel()
WATER_KEEP_PROB = np.clip(1.3 - 0.09 * (4.5 - WATER_Z), 0.45, 1.0)
WATER_RAND = _RNG.random(len(WATER_X))
_SP = np.random.default_rng(8)
FLECK_N = 1300
FLECK_X = _SP.uniform(-9, 9, FLECK_N)
FLECK_Z = _SP.uniform(-8, 4.5, FLECK_N)
FLECK_PH = _SP.uniform(0, TAU, FLECK_N)
FLECK_SP = 1.5 + 2.0 * _SP.random(FLECK_N)
_SKY = np.random.default_rng(42)
STAR_N = 52
STAR_Y = _SKY.integers(1, 22, STAR_N)
STAR_X = _SKY.integers(3, 117, STAR_N)
STAR_SP = _SKY.uniform(1.1, 2.6, STAR_N)
STAR_PH = _SKY.uniform(0, TAU, STAR_N)

# precomputed small, light pink heart boundary above the swans
def _make_heart_outline(n, cy, scale, z0):
    th = np.linspace(0, TAU, n, endpoint=False)
    hx = 16 * np.sin(th) ** 3
    hy = 13 * np.cos(th) - 5 * np.cos(2 * th) - 2 * np.cos(3 * th) - np.cos(4 * th)
    px = hx * scale
    py = hy * scale + cy
    pz = np.full(n, z0)
    prog = np.abs(np.arctan2(np.sin(th), np.cos(th))) / np.pi        # 0 at top cleft -> 1 at bottom tip
    return np.stack([px, py, pz], 1), prog

HP_PTS, HP_PROG = _make_heart_outline(360, cy=1.50, scale=0.020, z0=0.55)


def pose(stretch, down, sway):
    """rotate the neck centre line bone by bone; returns the new line, its tangents and the turn per sample"""
    ang = STRAIGHT * stretch + DIP * down + np.array([0, 0.3, 0.5, 0.3, 0, 0.6, 0, 0]) * sway
    C, T, bone = S["C"], S["T"], S["bone"]
    i = np.minimum(np.floor(bone).astype(int), 4)
    cum = np.r_[0, np.cumsum(ang)]
    turn = cum[i] + np.clip(bone - i, 0, 1) * ang[i]                 # angle accumulates along the bones
    turn = turn + ang[5] * np.clip((bone - HEAD_FROM) / 0.4, 0, 1)   # head tilt, blended in near the crown
    seg = np.diff(C, axis=0, prepend=0)
    c, s = np.cos(turn), np.sin(turn)
    seg = np.stack([seg[:, 0] * c + seg[:, 1] * s, -seg[:, 0] * s + seg[:, 1] * c], 1)   # y points down here
    return np.cumsum(seg, axis=0), np.stack([T[:, 0] * c + T[:, 1] * s, -T[:, 0] * s + T[:, 1] * c], 1), turn


def swan(t, stretch, down, look_at, sway, wing=0.0):
    """one swan in its own frame: head toward -x, waterline y = 0, camera side +z"""
    C, T, turn = pose(stretch, down, sway)
    j, w = S["j"], S["w"]
    nrm = np.stack([-T[j, 1], T[j, 0]], 1)
    moved = C[j] + S["along"][:, None] * T[j] + S["across"][:, None] * nrm
    px = S["x"] * (1 - w) + moved[:, 0] * w
    py = S["y"] * (1 - w) + moved[:, 1] * w
    py = py - S["ww"] * (24 * wing + (2 + 8 * wing) * np.sin(S["x"] * 0.05 + t * 3.5))   # wing lift and feather ripple
    a = turn[j] * w
    n = S["n"].copy()
    n[:, 0], n[:, 1] = n[:, 0] * np.cos(a) + n[:, 1] * np.sin(a), -n[:, 0] * np.sin(a) + n[:, 1] * np.cos(a)
    P = np.stack([(px - 400) * PX, (283 - py) * PX, S["z"] * PX], 1)
    n[:, 1] *= -1                                                   # shape y down -> world y up
    yaw = look_at * np.clip(S["bone"][j] / 4, 0, 1) ** 1.5 * w        # head turn, stronger toward the head
    rx = (CTRL[0, 0] - 400) * PX
    c, s = np.cos(yaw), np.sin(yaw)
    P = np.stack([rx + (P[:, 0] - rx) * c + P[:, 2] * s, P[:, 1], -(P[:, 0] - rx) * s + P[:, 2] * c], 1)
    n = np.stack([n[:, 0] * c + n[:, 2] * s, n[:, 1], -n[:, 0] * s + n[:, 2] * c], 1)
    return P, n, P[TIP]


def shade(n):
    return 0.720222 + 0.28 * np.clip(n @ LIGHT, 0, 1) + 0.15 * (1 - np.abs(n[:, 2])) ** 2


def ease(t, a, b):
    return smooth((t - a) / (b - a))


def pulse(t, a, b, c, d):
    return ease(t, a, b) * (1 - ease(t, c, d))


# two swans. way: (time, x, z) waypoints, x to the right, z toward the camera.
# the other entries are motion curves over time: neck stretch, neck dip, head turn, wing lift,
# paddle (speed variation), sway2 (extra body sway) and yaw (heading limit).
FREE = lambda t: 0.3 + 3.0 * smooth((t - 12.5) / 2.0)                # heading limit of the second swan: small until 12.5 s, then free
SWANS = [
    dict(face=1, scale=0.95, phase=0.0,
         way=[(0, 3.8, 0.5), (7, 1.3, 0.5), (16.0, 1.3, 0.5)],
         stretch=lambda t: 0.22 + 0.18 * np.sin(t * 0.5 + 1.0) * SETTLE(t) + 0.35 * pulse(t, 2.5, 4.0, 5.5, 7.0),
         down=lambda t: 0.1 + 0.08 * np.sin(t * 0.73 + 2.0) * SETTLE(t),
         look=lambda t: 0.3 * pulse(t, 4.8, 6.2, 7.6, 8.8),
         wing=lambda t: 0.55 * pulse(t, 6.5, 8.2, 9.2, 10.6) + 0.38 * ease(t, 8.4, 10.4) * (0.65 + 0.35 * SETTLE(t)),
         paddle=lambda t: 0.07 * np.sin(t * 1.1) * (1.0 - HEART_HOLD(t)), sway2=lambda t: 0.0,
         yaw=lambda t, v: float(np.clip(v, -0.3, 0.3))),
    dict(face=-1, scale=0.95, phase=2.4,
         way=[(0, -3.3, -3.2), (2, -3.25, -3.1), (4.5, -2.7, -2.0), (6.5, -1.9, -0.6), (8.5, -1.3, 0.5), (16.0, -1.3, 0.5)],
         stretch=lambda t: 0.28 + 0.1 * np.sin(t * 0.45) * SETTLE(t) + 0.3 * pulse(t, 2.0, 4.0, 7.5, 9.0),
         down=lambda t: 0.08 + 0.06 * np.sin(t * 0.6) * SETTLE(t),
         look=lambda t: 0.0,
         wing=lambda t: 0.38 * ease(t, 8.4, 10.4) * (0.65 + 0.35 * SETTLE(t)),
         paddle=lambda t: 0.07 * np.sin(t * 1.1 + 2.4) * (1.0 - HEART_HOLD(t)),
         sway2=lambda t: 0.0,
         yaw=lambda t, v: float(np.clip(v, -0.35, 0.35))),
]
HEART = lambda t: 0.22 * ease(t, 7.0, 9.4)                            # smoothly glide into the heart pose and hold
NUZZLE = lambda t: ease(t, 8.6, 10.2)                                 # gently bring the beaks together and hold
HEART_HOLD = lambda t: ease(t, 7.6, 9.2)                              # calm neck/water settle into stillness
SETTLE = lambda t: 1.0 - ease(t, 12.2, 14.5)                          # smoothly ease residual motion to rest before stop
for _c in SWANS:
    _w = np.array(_c["way"], float)
    _c["spl"] = PchipInterpolator(_w[:, 0], _w[:, 1:], axis=0)


def position(t, c):
    """position on the path and heading; the heading fades in with speed and is clipped by c['yaw']"""
    tt = t + c["paddle"](t)
    end = c["spl"].x[-1]
    x, z = c["spl"](np.clip(tt, 0, end))
    x1, z1 = c["spl"](np.clip(tt + 0.4, 0, end))
    ux, uz = (x1 - x) * c["face"], (z1 - z) * c["face"] - 1e-4
    speed = np.hypot(ux, uz) / 0.4
    yaw = np.arctan2(uz, -ux) * smooth((speed - 0.04) / 0.15)
    return x, z, c["yaw"](t, yaw)


def place(t, c):
    """one swan in world space: points, normals, beak tip and its (x, z) on the water"""
    x, z, yaw = position(t, c)
    hold = HEART_HOLD(t)
    sway = 0.12 * np.sin(t * 0.9 + c["phase"]) * (1.0 - 0.72 * hold) + 0.045 * np.sin(t * 1.4 + c["phase"]) * NUZZLE(t) + c["sway2"](t)
    P, n, tip = swan(t, c["stretch"](t), c["down"](t) + HEART(t), c["look"](t), sway, c["wing"](t))
    P, n = rot_y(P * [c["face"], 1, 1] * c["scale"], yaw), rot_y(n * [c["face"], 1, 1], yaw)
    bob = 0.012 * np.sin(t * 1.3 + c["phase"]) * (1.0 - 0.65 * hold)
    off = np.array([x, bob, z])
    return P + off, n, tip * [c["face"], 1, 1] * c["scale"] + off, x, z


def frame(t, cols, rows, aspect):
    parts, lums, tags, kids = [], [], [], []
    tips = []
    for k, c in enumerate(SWANS):
        P, n, tip, sx, sz = place(t, c)
        tips.append(tip)
        L = (0.8 + 0.2 * S["tex"]) * shade(n)
        keep = P[:, 1] > -0.005                                                 # nothing below the waterline
        P_s, L_s = P[keep], L[keep]
        parts.append(P_s); lums.append(L_s); tags.append(np.full(len(P_s), SWAN)); kids.append(np.full(len(P_s), k))
        R = P * [1, -1, 1]                                                      # reflection, displaced smoothly by ripples
        R[:, 0] += 0.04 * np.sin(R[:, 1] * 20 + t * 2.4) + 0.012 * np.sin(R[:, 1] * 66 - t * 4)
        rk = (P[:, 1] > -0.005) & REFL_KEEP & (np.sin(R[:, 1] * 38 + t * 1.6) > -0.45)
        parts.append(R[rk]); lums.append(L[rk] * 0.36 * np.clip(1 + R[rk][:, 1] / 2.0, 0, 1))
        tags.append(np.full(rk.sum(), REFL)); kids.append(np.full(rk.sum(), -1))
        c["at"] = (sx, sz)
    X, Z = WATER_X, WATER_Z
    rip = np.sin(X * 1.3 + Z * 4.5 - t * 1.1) + 0.6 * np.sin(X * 2.6 - Z * 7 + t * 1.6) + 0.3 * np.sin(X * 5 + Z * 11 + t * 2.3)
    wl = 0.05 + 0.4 * np.clip(rip / 1.9, 0, 1) ** 2.5
    # soft moonlight path shimmering down the center-left water
    wl += 0.14 * np.exp(-((X + 0.8) / 1.6) ** 2) * (0.6 + 0.4 * np.sin(Z * 3.0 - t * 1.2))
    for c in SWANS:                                                             # brighter water around each swan, V wake behind it
        sx, sz = c["at"]
        wl += 0.12 * np.exp(-(((X - sx) / 1.4) ** 2 + ((Z - sz - 0.5) / 0.5) ** 2))
        back = X - (sx + 0.9)
        wake = np.abs(Z - sz + 0.1) - back * 0.28
        wl += 0.28 * np.exp(-(wake / 0.1) ** 2) * np.exp(-back / 2.5) * (back > 0)
    for c in SWANS:                                                             # rings pushed out by the breast every 2.3 s
        for k in range(12):
            t0 = 1.2 + 2.3 * k
            age = t - t0
            if 0 < age < 4.5:
                px0, pz0, _ = position(t0, c)
                cx = px0 - 1.15 * c["face"] * c["scale"]
                rr = np.hypot(X - cx, (Z - pz0) * 1.6)
                wl += 0.45 * np.exp(-((rr - 0.7 * age) / 0.1) ** 2) * np.exp(-age * 0.75)
    mid = (tips[0] + tips[1]) / 2
    age = t - 8.4                                                               # smooth ring where the beaks meet
    if 0 < age < 5.5:
        rr = np.hypot(X - mid[0], (Z - mid[2]) * 1.6)
        wl += 0.55 * smooth(age / 0.55) * np.exp(-((rr - 0.55 * age) / 0.14) ** 2) * np.exp(-age * 0.55)
    wk = (wl > 0.13) & (WATER_RAND < WATER_KEEP_PROB)
    parts.append(np.stack([X, np.zeros_like(X), Z], 1)[wk]); lums.append(np.clip(wl[wk] * 1.6, 0, 0.82))
    tags.append(np.full(wk.sum(), WATER)); kids.append(np.full(wk.sum(), -1))

    tw = np.clip(np.sin(t * FLECK_SP + FLECK_PH), 0, 1) ** 10
    parts.append(np.stack([FLECK_X + 0.03 * np.sin(t + FLECK_PH), np.zeros(FLECK_N), FLECK_Z], 1)); lums.append(tw)
    tags.append(np.full(FLECK_N, SPARK)); kids.append(np.full(FLECK_N, -1))

    # small, light pink outline heart formed gently above the swans
    hp = ease(t, 8.8, 12.2)
    if hp > 0.01:
        m_out = HP_PROG <= hp
        if m_out.any():
            pts_o = HP_PTS[m_out]
            lum_o = np.full(len(pts_o), 0.54 * smooth(hp * 1.15))
            parts.append(pts_o); lums.append(lum_o); tags.append(np.full(len(pts_o), HEART_PINK)); kids.append(np.full(len(pts_o), -1))

    P, L, T, K = (np.concatenate(a) for a in (parts, lums, tags, kids))

    def letters(ft, fs, fi, fj):
        water = np.where(fs > 0.32, AT["~"], np.where(fs > 0.16, AT["-"], AT["_"]))
        refl = FILL[np.clip((fs * 6).astype(int), 0, 2), (fi * 31 + fj) % 12]
        heart_ch = np.where((fi + fj) % 2 == 0, AT[":"], AT["."])
        sp = np.where(fs > 0.6, AT["*"], AT["+"])
        return np.where(ft == WATER, water, np.where(ft == REFL, refl, np.where(ft == HEART_PINK, heart_ch, sp)))

    cam = camera(eye=(0, 1.0, 8.2 - 0.45 * smooth(t / 13.5)), target=(0, 0.5, 0))
    g = raster(t, cols, rows, aspect, P, L, T, K, cam, lambda l: np.clip(0.5 + 0.5 * l, 0, 1), letters)

    # twinkling night sky stars + subtle crescent moon in empty upper sky
    char, lum, tag = g.char, g.lum, g.tag
    for i in range(STAR_N):
        sy, sx = int(STAR_Y[i]), int(STAR_X[i])
        if 0 <= sy < rows and 0 <= sx < cols and char[sy, sx] == 0:
            tw_s = 0.14 + 0.22 * (0.5 + 0.5 * np.sin(t * STAR_SP[i] + STAR_PH[i]))
            char[sy, sx] = AT["+" if (i % 6 == 0 and tw_s > 0.28) else "."]
            lum[sy, sx], tag[sy, sx] = tw_s, STAR

    # delicate crescent moon at upper-left sky (row ~ 8, col ~ 17)
    mr, mc = 8, 17
    for dy in range(-3, 4):
        for dx in range(-4, 5):
            yy, xx = mr + dy, mc + dx
            if not (0 <= yy < rows and 0 <= xx < cols) or char[yy, xx] != 0:
                continue
            d1 = np.hypot(dy, dx * 0.65)
            d2 = np.hypot(dy + 0.5, (dx - 1.3) * 0.65)
            if d1 <= 2.7 and d2 >= 2.1:
                char[yy, xx] = AT[":" if d1 > 2.2 else "o"]
                lum[yy, xx], tag[yy, xx] = 0.55 + 0.1 * np.sin(t * 0.8), STAR

    # smooth fade-in at start, hold crisp at the heart formation
    lum = lum * smooth(t / 0.8)
    return char, lum, tag, {"swans": len(SWANS)}, g.count


def HUD(info):
    return f"swans {info.get('swans', 0)}"


# window

TITLE = "SWAN · @nexora"
SIGN = "@nexora"
CW, CH, FONT_PX = CELL
W, H = 1080, 960
COLS, ROWS = W // CW, H // CH
ASPECT = (COLS * CW) / (ROWS * CH)
COLOR = np.array(TAG_COLOR, np.float32) / 255
DIM, PINK, BRAND = (120, 112, 128), (255, 122, 182), (226, 206, 246)


def glyphs():
    font = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew,monospace", FONT_PX)
    atlas = []
    for ch in CHARS:
        s = pygame.Surface((CW, CH))
        g = font.render(ch, True, (255, 255, 255))
        s.blit(g, ((CW - g.get_width()) // 2, (CH - g.get_height()) // 2))
        atlas.append(pygame.surfarray.array3d(s)[:, :, 0].T.astype(np.float32) / 255)
    return np.stack(atlas)


class Canvas:
    # glyph mask x colour x brightness, over a fading copy of the previous frame

    def __init__(self, atlas):
        self.atlas = (atlas * 255).astype(np.uint8)
        self.shape = pygame.Surface((COLS * CW, ROWS * CH))
        self.trail = pygame.Surface((W, H))
        self.fade = (int(TRAIL * 255),) * 3

    def reset(self):
        self.trail.fill((0, 0, 0))

    def draw(self, res):
        char, lum, tag, info, count = res
        mask = self.atlas[char.T].transpose(0, 3, 1, 2).reshape(COLS * CW, ROWS * CH)
        pygame.surfarray.blit_array(self.shape, np.repeat(mask[..., None], 3, 2))
        col = (COLOR[np.clip(tag, 0, len(COLOR) - 1)] * np.clip(lum, 0, 1)[..., None] * 255).astype(np.uint8)
        tint = pygame.transform.scale(pygame.surfarray.make_surface(col.transpose(1, 0, 2)), self.shape.get_size())
        self.shape.blit(tint, (0, 0), special_flags=pygame.BLEND_MULT)
        self.trail.fill(self.fade, special_flags=pygame.BLEND_MULT)
        self.trail.blit(self.shape, (0, 0), special_flags=pygame.BLEND_MAX)
        return self.trail, info, count


def blur(surf, k, radius):
    small = pygame.transform.smoothscale(surf, (W // k, H // k))
    if hasattr(pygame.transform, "gaussian_blur"):
        small = pygame.transform.gaussian_blur(small, max(1, radius // k))
    return pygame.transform.smoothscale(small, (W, H))


def glow_layer(surf, amount):
    layer = surf.copy()
    layer.fill((int(255 * amount),) * 3, special_flags=pygame.BLEND_MULT)
    return layer


def window_size():
    # shrink to fit small or scaled screens
    info = pygame.display.Info()
    k = 1.0
    if info.current_w > 0 and info.current_h > 0:
        k = min(1.0, 0.85 * info.current_h / H, 0.95 * info.current_w / W)
    return int(W * k), int(H * k)


FPS = 40


def render(t):
    char, lum, tag, info, count = frame(t, COLS, ROWS, ASPECT)
    return char.astype(np.uint8), lum.astype(np.float32), tag.astype(np.uint8), info, count


class Frames:
    # frames are computed ahead on several CPU cores, then shown in order at FPS

    def __init__(self):
        n = max(1, min(8, (os.cpu_count() or 2) - 1))
        self.pool = multiprocessing.Pool(n) if n > 1 else None
        self.ahead = 6 * n
        self.queue = deque()
        self.restart()

    def restart(self):
        self.queue.clear()
        self.k = 0
        self.fill()
        if self.pool:
            for _, job in list(self.queue)[:min(8, len(self.queue))]:
                job.wait(0.35)

    def fill(self):
        total = int(LOOP * FPS)
        while len(self.queue) < self.ahead and self.k < total:
            t = self.k / FPS
            job = self.pool.apply_async(render, (t,)) if self.pool else None
            self.queue.append((t, job))
            self.k += 1

    @property
    def done(self):
        return not self.queue and self.k >= int(LOOP * FPS)

    def next(self):
        # the next frame, or None if finished / waiting
        if not self.queue:
            return None
        t, job = self.queue[0]
        if job is not None and not job.ready():
            return None
        self.queue.popleft()
        self.fill()
        return t, (job.get() if job is not None else render(t))

    def close(self):
        if self.pool:
            self.pool.terminate()


def main():
    pygame.init()
    size = window_size()
    window = pygame.display.set_mode(size)
    pygame.display.set_caption(TITLE)
    screen = pygame.Surface((W, H))
    small = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew,monospace", 17)
    brand_font = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew,monospace", 22, bold=True)
    canvas, clock = Canvas(glyphs()), pygame.time.Clock()
    frames = Frames()
    t, paused, stopped, art, hud_mode = 0.0, False, False, None, 0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                frames.close()
                pygame.quit()
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                paused = not paused
            if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                stopped, paused = False, False
                frames.restart()
                canvas.reset()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_h:
                hud_mode = (hud_mode + 1) % 3
            if e.type == pygame.KEYDOWN and e.key == pygame.K_s:
                pygame.image.save(screen, str(Path(__file__).with_name(f"nexora_swan_{int(time.time())}.png")))
        clock.tick(FPS)
        if not paused and not stopped:
            nxt = frames.next()
            if nxt is not None:
                t, res = nxt
                if t == 0.0:
                    canvas.reset()
                art, info, count = canvas.draw(res)
            elif frames.done:
                stopped = True
        if art is None:
            screen.fill((0, 0, 0))
            loading = small.render("loading...", True, DIM)
            screen.blit(loading, ((W - loading.get_width()) // 2, H // 2))
            window.blit(screen if size == (W, H) else pygame.transform.smoothscale(screen, size), (0, 0))
            pygame.display.flip()
            continue
        screen.fill((0, 0, 0))
        screen.blit(art, (0, 0))
        screen.blit(glow_layer(blur(art, 4, 5), 0.78 * GLOW), (0, 0), special_flags=pygame.BLEND_ADD)
        screen.blit(glow_layer(blur(art, 8, 22), 0.48 * GLOW), (0, 0), special_flags=pygame.BLEND_ADD)
        if hud_mode < 2:
            brand = brand_font.render(SIGN, True, BRAND)
            bx = (W - brand.get_width()) // 2
            screen.blit(brand, (bx, H - 56))
        if hud_mode == 0:
            y = H - 70
            screen.blit(small.render(HUD(info), True, DIM), (64, y))
            screen.blit(small.render(f"letters {count:05,d}", True, DIM), (64, y + 26))
            tt = small.render(f"{'●' if int(t * 2) % 2 == 0 else ' '} t {t:05.2f}s", True, PINK)
            screen.blit(tt, (W - 64 - tt.get_width(), 32))
        window.blit(screen if size == (W, H) else pygame.transform.smoothscale(screen, size), (0, 0))
        pygame.display.flip()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())