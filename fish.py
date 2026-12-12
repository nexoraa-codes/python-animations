import multiprocessing
import os
import sys
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import numpy as np

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

TAU = np.pi * 2

# letters by density, dark -> bright
POOLS = ["1il!;:", "rtfjcvxz=+", "aeoun0{}[]<>", "08B$#&%Q"]
CHARS = " .,:~+*^01|/\\-_#()x" + "".join(POOLS)
AT = {c: i for i, c in enumerate(CHARS)}
FILL = np.array([[AT[p[k % len(p)]] for k in range(12)] for p in POOLS])


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def camera(eye, target):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    fwd = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(fwd, [0, 1.0, 0])
    if np.linalg.norm(right) < 1e-4:
        right = np.array([1.0, 0.0, 0.0])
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


def raster(t, cols, rows, aspect, P, shade, T, K, look, *, F=2.9, gap=0.03, edge_min=0.48):
    x, y, z, _ = look(P)
    zz = np.maximum(z, 0.2)
    sx = (0.5 + x / zz * F * 0.5) * cols
    sy = (0.5 - y / zz * F * 0.5 * aspect) * rows
    order = np.argsort(-z)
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
    fill = FILL[level, (h + (t * 3 + h % 11).astype(int)) % 12]
    char = np.where(body, np.where(edge, outline_letter(gx, gy), fill), 0)
    lum = np.where(body, np.where(edge, np.maximum(edge_min, lum), np.clip(0.42 + 0.58 * lum / 0.92, 0.40, 1.0)), 0)

    # translucent fin tips, water swirls, and golden sparkles
    fx = ok & (K < 0) & (shade > 0.02)
    hidden = body[iy[fx], ix[fx]] & (depth[iy[fx], ix[fx]] < z[fx])
    fi, fj, fs, ft = (a[fx][~hidden] for a in (iy, ix, shade, T))
    keep = ~body[fi, fj]
    fi, fj, fs, ft = fi[keep], fj[keep], fs[keep], ft[keep]

    fin_ch = np.where(fs > 0.62, AT["="], np.where(fs > 0.36, AT["-"], AT[":"]))
    w_ch = np.where(fs > 0.38, AT["~"], np.where(fs > 0.22, AT["-"], AT["."]))
    g_ch = np.where(fs > 0.62, AT["~"], np.where(fs > 0.36, AT[":"], AT["."]))
    s_ch = np.where(fs > 0.65, AT["*"], np.where(fs > 0.35, AT["+"], AT["."]))
    is_fin = (ft == W_FIN) | (ft == W_RAY) | (ft == B_FIN) | (ft == B_RAY)
    pch = np.where(is_fin, fin_ch,
                   np.where(ft == WATER_TEAL, w_ch,
                            np.where(ft == WATER_GOLD, g_ch, s_ch)))
    char[fi, fj], lum[fi, fj], tag[fi, fj] = pch, np.clip(fs, 0, 1), ft
    return SimpleNamespace(char=char, lum=lum, tag=tag, count=int(body.sum()))


CELL = (6, 10, 11)                                                  # crisp high-detail 180x96 ASCII grid
LOOP = 32.0                                                         # slow, serene 360-deg loop (s)
OMEGA = TAU / LOOP
SWIM_W = 8 * OMEGA                                                  # gentle slow tail swish (integer harmonic)
RIP_W = 5 * OMEGA
GLOW = 0.62
TRAIL = 0.32

(W_BODY, W_SPOT, W_FIN, W_RAY,
 B_BODY, B_SCALE, B_FIN, B_RAY,
 EYE_DARK, EYE_GOLD, WATER_TEAL, WATER_GOLD, SPARK_GOLD) = range(13)

TAG_COLOR = [
    [255, 250, 240],   # W_BODY: bright pearl-white koi
    [250, 118, 32],    # W_SPOT: rich tangerine-orange kohaku patches
    [255, 234, 192],   # W_FIN: luminous ivory-gold fin membrane
    [255, 250, 224],   # W_RAY: bright sunlit fin rays
    [126, 66, 36],     # B_BODY: rich deep chocolate-umber koi
    [244, 182, 96],    # B_SCALE: warm golden-bronze scales & wet sheen
    [164, 98, 52],     # B_FIN: translucent bronze fins
    [252, 204, 118],   # B_RAY: golden-lit fin rays on brown koi
    [20, 14, 12],      # EYE_DARK
    [255, 222, 138],   # EYE_GOLD
    [68, 126, 138],    # WATER_TEAL: realistic teal-slate caustic filaments
    [250, 188, 76],    # WATER_GOLD: warm golden ripple arcs
    [255, 242, 174],   # SPARK_GOLD: crisp golden water droplets
]
LIGHT = np.array([-0.36, 0.86, 0.36]) / np.linalg.norm([-0.36, 0.86, 0.36])


def _body_width(s):
    # sleek natural koi taper: rounded snout -> muscular shoulder at s=0.18 -> long slender tail stem at s=0.64
    u = np.clip(s / 0.64, 0.0, 1.0)
    snout = np.sqrt(np.clip(u / 0.24, 0.0, 1.0))
    taper = np.power(np.clip(1.0 - (u - 0.22) / 0.78, 0.0, 1.0), 1.08)
    return np.where(u < 0.22, 0.135 * snout, 0.135 * taper * 0.90 + 0.016 * (1.0 - u))


def build_koi(fish_id):
    rng = np.random.default_rng(200 + fish_id)
    S_all, LAT_all, VERT_all, N_all, T_all, PID_all, FIN_all, SH_all = [], [], [], [], [], [], [], []
    is_brown = fish_id == 1
    base_pid = fish_id * 10

    def add(s, lat, vert, nrm, tag, pid, fin, sh=1.0):
        S_all.append(s); LAT_all.append(lat); VERT_all.append(vert); N_all.append(nrm)
        T_all.append(np.broadcast_to(tag, len(s)))
        PID_all.append(np.full(len(s), -1 if pid is None else base_pid + pid))
        FIN_all.append(np.broadcast_to(fin, len(s)))
        SH_all.append(np.broadcast_to(sh, len(s)).astype(float))

    # 1. sleek sculpted koi torso with realistic gill curve and diamond scales
    n_b = 20000
    s = (rng.random(n_b) ** 0.94) * 0.635
    w = _body_width(s)
    h = w * 1.02
    th = rng.uniform(0, TAU, n_b)
    # subtle raised gill cover flare near s ~ 0.15
    gill = np.exp(-((s - 0.155) / 0.022) ** 2) * 0.008 * np.abs(np.cos(th))
    lat = (w + gill) * np.cos(th)
    vert = h * np.sin(th) * np.where(np.sin(th) > 0, 1.0, 0.72)
    nrm = np.stack([np.zeros(n_b), np.sin(th), np.cos(th)], 1)

    sr = s / 0.024
    sc = (th / TAU) * 26.0 + 0.5 * (np.floor(sr) % 2)
    scale_edge = np.clip(1.0 - np.hypot((sr % 1) - 0.5, (sc % 1) - 0.5) * 1.9, 0, 1)
    gill_crease = np.exp(-((s - 0.165) / 0.009) ** 2) * (np.abs(np.cos(th)) > 0.3)

    if not is_brown:
        # creamy pearl-white koi with clean Kohaku orange-gold dorsal islands
        p1 = np.sin(s * 16.0 - 0.5) + 0.5 * np.cos(th * 1.2 - s * 4.0)
        head_mark = (s > 0.04) & (s < 0.13) & (np.abs(np.cos(th)) < 0.55)
        spot = (s > 0.15) & (s < 0.56) & (np.sin(th) > 0.05) & (p1 > 0.35)
        tag = np.where(head_mark | spot, W_SPOT, W_BODY)
        sh_b = (0.86 + 0.14 * scale_edge) * (1.0 - 0.22 * gill_crease)
    else:
        # deep chocolate-brown koi with shimmering golden-bronze scale ridges
        scale_hi = (np.sin(th) > 0.18) & (scale_edge > 0.38)
        rim_gold = np.abs(np.cos(th)) > 0.78
        tag = np.where(scale_hi | rim_gold, B_SCALE, B_BODY)
        sh_b = (0.64 + 0.40 * scale_edge) * (1.0 - 0.24 * gill_crease)
    add(s, lat, vert, nrm, tag, 0, 0.0, sh_b)

    # 2. delicate koi barbels (whiskers) + glossy eyes
    for side in (-1, 1):
        nb = 40
        tb = np.linspace(0, 1, nb)
        add(0.015 - 0.028 * tb,
            side * (0.042 + 0.055 * tb),
            np.full(nb, 0.015),
            np.tile([0.0, 1.0, 0.0], (nb, 1)),
            B_SCALE if is_brown else W_FIN, None, 0.1 * tb, 0.75)

        ne = 110
        a, b = rng.uniform(0, TAU, ne), rng.random(ne)
        q = np.sqrt(b)
        rr = 0.022
        ring = q > 0.68
        add(np.full(ne, 0.068) + rr * q * np.cos(a) * 0.75,
            np.full(ne, side * 0.084) + rr * q * np.sin(a) * 0.48,
            np.full(ne, 0.056) + rr * np.sqrt(1 - b) * 0.5,
            np.tile([0.0, 1.0, 0.0], (ne, 1)),
            np.where(ring, EYE_GOLD, EYE_DARK), 0, 0.0, np.where(ring, 1.0, 0.22))

    # 3. graceful swept-back teardrop pectoral fins
    for idx_s, side in enumerate((-1, 1)):
        nf = 3800
        u = rng.random(nf) ** 0.78
        v = rng.random(nf)
        sweep = 0.17 * (u ** 1.15)
        sf = 0.175 + 0.11 * v + sweep
        span = (0.015 + 0.145 * u) * np.sin(np.pi * (0.12 + 0.78 * v))
        lat_f = side * (_body_width(np.full(nf, 0.19)) * 0.80 + span)
        vert_f = -0.018 - 0.022 * u + 0.012 * np.sin(v * np.pi * 2.5) * u
        nrm_f = np.tile([0.0, 0.96, side * 0.25], (nf, 1))
        ray = (np.clip(np.cos(v * 11 * TAU), 0, 1) ** 6) * np.clip(u * 2.5, 0, 1)
        solid = u < 0.52
        ftag = np.where(ray > 0.45, B_RAY if is_brown else W_RAY, B_FIN if is_brown else W_FIN)
        sh_f = (0.90 - 0.26 * u + 0.24 * ray)
        add(sf[solid], lat_f[solid], vert_f[solid], nrm_f[solid], ftag[solid], 3 + idx_s, u[solid], sh_f[solid])
        keep = rng.random(nf) < (0.24 + 0.70 * np.clip(1 - (u - 0.52) / 0.50, 0, 1) ** 1.15 + 0.28 * ray)
        tip = (~solid) & keep
        add(sf[tip], lat_f[tip], vert_f[tip], nrm_f[tip], ftag[tip], None, u[tip], (0.32 + 0.54 * (1 - u) + 0.24 * ray)[tip])

    # 4. subtle undulating dorsal ridge ribbon along spine
    nd = 1600
    vd = rng.random(nd)
    ud = rng.random(nd) ** 0.8
    sd = 0.25 + 0.30 * vd
    hb = _body_width(sd) * 0.92
    ray_d = (np.clip(np.cos(vd * 14 * TAU), 0, 1) ** 6) * ud
    dtag = np.where(ray_d > 0.4, B_RAY if is_brown else W_RAY, B_FIN if is_brown else W_FIN)
    add(sd, 0.022 * np.sin(vd * 10.0) * ud, hb + (0.02 + 0.06 * np.sin(np.pi * vd ** 0.72)) * ud,
        np.tile([0.0, 0.90, 0.42], (nd, 1)), dtag, 5, 0.45 * ud, 0.82 + 0.22 * ray_d)

    # 5. symmetrical silky swallowtail koi tail (graceful curved crescent notch)
    nt = 9500
    u_raw = rng.random(nt) ** 0.80
    v = rng.uniform(-1, 1, nt)
    notch = 1.0 - 0.26 * (1.0 - v * v)
    u = u_raw * notch
    st = 0.59 + 0.36 * u
    spread = 0.024 + 0.185 * (u ** 0.72)
    lat_t = v * spread + 0.012 * np.sin(u * 5.0 + v * 1.5) * u
    vert_t = 0.014 * (v ** 2) * u
    nrm_t = np.tile([0.0, 0.98, 0.18], (nt, 1))
    ray_t = (np.clip(np.cos(v * 9 * TAU), 0, 1) ** 6) * np.clip(u_raw * 2.5, 0, 1)
    solid = u_raw < 0.56
    ttag = np.where(ray_t > 0.42, B_RAY if is_brown else W_RAY, B_FIN if is_brown else W_FIN)
    sh_t = 0.92 - 0.22 * u_raw + 0.24 * ray_t
    add(st[solid], lat_t[solid], vert_t[solid], nrm_t[solid], ttag[solid], 6, 0.45 + 0.85 * u[solid], sh_t[solid])
    keep = rng.random(nt) < (0.22 + 0.74 * np.clip(1 - (u_raw - 0.56) / 0.46, 0, 1) ** 1.15 + 0.28 * ray_t)
    tip = (~solid) & keep
    add(st[tip], lat_t[tip], vert_t[tip], nrm_t[tip], ttag[tip], None, 0.45 + 0.85 * u[tip],
        (0.28 + 0.58 * (1 - u_raw) + 0.24 * ray_t)[tip])

    return dict(
        s=np.concatenate(S_all),
        lat=np.concatenate(LAT_all),
        vert=np.concatenate(VERT_all),
        nrm=np.concatenate(N_all),
        tag=np.concatenate(T_all).astype(int),
        pid=np.concatenate(PID_all).astype(int),
        fin=np.concatenate(FIN_all),
        sh=np.concatenate(SH_all),
        kid=fish_id,
    )


KOIS = [build_koi(0), build_koi(1)]

# precomputed pond water mesh & golden swirl dust
_RNG = np.random.default_rng(77)
_GX, _GZ = np.meshgrid(np.linspace(-2.9, 2.9, 260), np.linspace(-2.5, 2.5, 220))
WX, WZ = _GX.ravel(), _GZ.ravel()
WR = np.hypot(WX, WZ)
WTH = np.arctan2(WZ, WX)
W_RAND = _RNG.random(len(WX))

DUST_N = 680
DUST_A = _RNG.uniform(0, TAU, DUST_N)
DUST_R = _RNG.uniform(0.30, 1.48, DUST_N)
DUST_PH = _RNG.uniform(0, TAU, DUST_N)
DUST_SP = _RNG.integers(1, 4, DUST_N) * OMEGA


def koi_world(t, k):
    """map local koi (s, lat, vert) onto the slow Yin-Yang circling embrace"""
    s, lat, vert, fin, kid = k["s"], k["lat"], k["vert"], k["fin"], k["kid"]
    R_orb = 0.70
    L_fish = 1.62
    theta0 = -0.82 + t * OMEGA + kid * np.pi
    # sleek S-curve embrace: head curves gently inward gazing at partner, tail sweeps smoothly back
    gaze = -0.11 * ((1.0 - np.clip(s, 0.0, 1.0)) ** 2.3) + 0.055 * np.sin(s * np.pi * 1.35)
    theta = theta0 - s * (L_fish / R_orb) * 0.72
    amp = 0.008 + 0.11 * (np.maximum(s, 0.0) ** 1.5) + 0.028 * fin
    wave = amp * np.sin(t * SWIM_W - s * 4.6 + kid * np.pi)
    r = R_orb + gaze + lat + wave
    y = vert + 0.015 * np.sin(t * 2 * OMEGA + s * 3.0 + kid * np.pi)

    ct, st = np.cos(theta), np.sin(theta)
    P = np.stack([r * ct, y, r * st], 1)
    nl, nv, ns = k["nrm"][:, 2], k["nrm"][:, 1], k["nrm"][:, 0]
    N = np.stack([nl * ct - ns * st, nv, nl * st + ns * ct], 1)
    d_l = np.clip(N @ LIGHT, 0, 1)
    lit = 0.52 + 0.44 * d_l + 0.24 * (d_l ** 4)
    shade = np.clip(lit * k["sh"], 0.44, 1.0)
    return P, shade, theta0


def frame(t, cols, rows, aspect):
    parts, lums, tags, kids = [], [], [], []
    thetas = []
    for k in KOIS:
        P, sh, th0 = koi_world(t, k)
        thetas.append(th0)
        parts.append(P); lums.append(sh); tags.append(k["tag"]); kids.append(k["pid"])

    # interconnected teal-slate water caustic filaments across the pond
    c1 = np.sin(WX * 2.5 + WZ * 1.8 - t * RIP_W) + 0.65 * np.sin(WX * 3.6 - WZ * 2.7 + t * RIP_W)
    c2 = np.cos(WX * 1.9 - WZ * 3.1 + t * RIP_W) + 0.55 * np.sin(WX * 4.2 + WZ * 2.2 - t * RIP_W)
    caust_web = np.exp(-((np.abs(c1) / 0.36) ** 2)) * 0.55 + np.exp(-((np.abs(c2) / 0.32) ** 2)) * 0.45
    wl_teal = 0.08 + 0.42 * np.clip(caust_web, 0, 1)

    # clean concentric golden ripple arcs wrapping tightly around the Yin-Yang pair
    swirl = 0.0
    for th0 in thetas:
        dth = (th0 - WTH) % TAU
        wake_arc = np.exp(-dth * 1.20) * np.exp(-((WR - 0.72) / 0.36) ** 2)
        rings = np.exp(-((np.sin(WR * 11.0 - t * RIP_W * 0.5 - dth) ** 2) / 0.14))
        swirl += 0.80 * wake_arc * (0.28 + 0.72 * rings)
        nx, nz = 0.50 * np.cos(th0), 0.50 * np.sin(th0)
        nr = np.hypot(WX - nx, WZ - nz)
        swirl += 0.46 * np.exp(-(nr / 0.40) ** 2) * np.exp(-((np.sin(nr * 12.0 - t * RIP_W) ** 2) / 0.18))

    outer_ring = 0.34 * np.exp(-((WR - 1.15) / 0.28) ** 2) * np.exp(-((np.sin(WR * 9.0 - t * RIP_W * 0.5 + WTH) ** 2) / 0.18))
    wl_gold = swirl + outer_ring

    is_gold = (wl_gold > 0.22) & (W_RAND < 0.78)
    is_teal = (~is_gold) & (wl_teal > 0.22) & (W_RAND < 0.62)
    w_mask = is_gold | is_teal
    w_pts = np.stack([WX[w_mask], np.full(w_mask.sum(), -0.08), WZ[w_mask]], 1)
    w_lum = np.where(is_gold[w_mask], np.clip(wl_gold[w_mask] * 1.12, 0, 0.94), np.clip(wl_teal[w_mask] * 1.15, 0.22, 0.56))
    w_tag = np.where(is_gold[w_mask], WATER_GOLD, WATER_TEAL)
    parts.append(w_pts); lums.append(w_lum); tags.append(w_tag); kids.append(np.full(len(w_pts), -1))

    # glowing golden dust arcs flowing smoothly in the water current
    da = DUST_A + t * OMEGA * 0.75
    dr = DUST_R + 0.04 * np.sin(t * RIP_W + DUST_PH)
    dp = np.stack([dr * np.cos(da), np.full(DUST_N, -0.03), dr * np.sin(da)], 1)
    dl = np.clip(np.sin(t * DUST_SP + DUST_PH), 0, 1) ** 3 * 0.92
    parts.append(dp); lums.append(dl); tags.append(np.full(DUST_N, SPARK_GOLD)); kids.append(np.full(DUST_N, -1))

    P, L, T, K = (np.concatenate(a) for a in (parts, lums, tags, kids))
    cam = camera(eye=(0.0, 3.85, 0.72), target=(0.0, 0.0, 0.0))
    g = raster(t, cols, rows, aspect, P, L, T, K, cam)
    return g.char, g.lum, g.tag, {"koi": 2}, g.count


def HUD(info):
    return f"koi {info.get('koi', 0)} · yin-yang"


# window

TITLE = "KOI · @nexora"
SIGN = "@nexora"
CW, CH, FONT_PX = CELL
W, H = 1080, 960
COLS, ROWS = W // CW, H // CH
ASPECT = (COLS * CW) / (ROWS * CH)
COLOR = np.array(TAG_COLOR, np.float32) / 255
DIM, GOLD_UI, BRAND = (116, 128, 134), (248, 196, 108), (242, 224, 196)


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
        while len(self.queue) < self.ahead:
            t = (self.k % int(LOOP * FPS)) / FPS
            job = self.pool.apply_async(render, (t,)) if self.pool else None
            self.queue.append((t, job))
            self.k += 1

    def next(self):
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
    t, paused, art, hud_mode = 0.0, False, None, 0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                frames.close()
                pygame.quit()
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                paused = not paused
            if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                frames.restart()
                canvas.reset()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_h:
                hud_mode = (hud_mode + 1) % 3
            if e.type == pygame.KEYDOWN and e.key == pygame.K_s:
                pygame.image.save(screen, str(Path(__file__).with_name(f"nexora_fish_{int(time.time())}.png")))
        clock.tick(FPS)
        if not paused:
            nxt = frames.next()
            if nxt is not None:
                t, res = nxt
                art, info, count = canvas.draw(res)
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
            screen.blit(brand, ((W - brand.get_width()) // 2, H - 56))
        if hud_mode == 0:
            y = H - 70
            screen.blit(small.render(HUD(info), True, DIM), (64, y))
            screen.blit(small.render(f"letters {count:05,d}", True, DIM), (64, y + 26))
            tt = small.render(f"{'●' if int(t * 2) % 2 == 0 else ' '} t {t:05.2f}s", True, GOLD_UI)
            screen.blit(tt, (W - 64 - tt.get_width(), 32))
        window.blit(screen if size == (W, H) else pygame.transform.smoothscale(screen, size), (0, 0))
        pygame.display.flip()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
