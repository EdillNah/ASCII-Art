# Glowing Pink Tulip in Night Meadow - ASCII Art Short Video
# Ajetz_ · @aidildn_ · 2026.
#
#   pip install -r requirements.txt
#   python tulip.py
#
# Space pause, R restart, S screenshot, Esc quit

import gc
import math
import sys
import time
from pathlib import Path

import numpy as np
import pygame

TAU = np.pi * 2
LOOP = 24.0          # durasi satu putaran video singkat (detik)
TIME_SCALE = 1.25    # laju animasi (gerak tetap lincah walau render 60 FPS)
GLIMMER_START = 4.5  # saat bunga tulip mulai memancarkan cahaya redup
BLOOM_PEAK = 8.0     # saat bunga tulip tiba-tiba bercahaya terang

POOLS = ["1il!;:", "rtfjcvxz=+", "aeoun0{}[]<>", "08B$#&%Q"]   # dark -> bright
CHARS = " .,:~+*^01|/\\-_#()x@" + "".join(POOLS)
AT = {c: i for i, c in enumerate(CHARS)}
FILL = np.array([[AT[p[k % len(p)]] for k in range(12)] for p in POOLS])


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# Palet warna pemandangan malam & bunga tulip pink
TAG_COLOR = [
    [130, 155, 235],  # 0: SKY_STAR (bintang & langit malam)
    [225, 238, 255],  # 1: MOON_LIGHT (bulan 3D hidup & meteor)
    [62, 105, 205],   # 2: SKY_GLOW (pendaran atmosfer langit malam biru)
    [58, 86, 155],    # 3: CLOUD_LIGHT (awan malam biru gelap, tidak terlalu abu-abu)
    [28, 34, 52],     # 4: TREELINE (siluet hutan cemara di cakrawala)
    [28, 115, 58],    # 5: GRASS_DIM (rumput malam redup)
    [48, 175, 110],   # 6: GRASS_LIT (rumput terkena pantulan cahaya / kunang-kunang)
    [215, 236, 226],  # 7: GRASS_WHITE (aksen agak putihan di rumput sekitar glow tulip)
    [52, 165, 205],   # 8: FIELD_GLOW (aksen glow cyan-biru malam pada hamparan)
    [72, 98, 172],    # 8: HORIZON_MIST (kabut malam bercahaya tipis di cakrawala)
    [130, 145, 195],  # 9: FLW_BLUE (bunga liar biru/indigo malam)
    [185, 178, 155],  # 10: FLW_CREAM (bunga aster putih-krem redup)
    [138, 118, 178],  # 11: FLW_LAVENDER (bunga lavender ungu redup)
    [84, 58, 74],     # 12: TULIP_DARK (tulip pink sebelum bercahaya, menyatu dgn malam)
    [255, 95, 175],   # 13: TULIP_PINK (kelopak luar tulip pink bercahaya)
    [255, 168, 224],  # 14: TULIP_ROSE (kelopak dalam tulip pink terang)
    [255, 240, 252],  # 15: TULIP_CORE (inti cahaya putih-pink tak terkalahkan)
    [70, 145, 92],    # 16: STEM_LIT (batang & daun tulip)
    [255, 180, 200],  # 17: FLW_PINK
    [180, 220, 255],  # 18: FLW_LIGHTBLUE
]
(
    SKY_STAR,
    MOON_LIGHT,
    SKY_GLOW,
    CLOUD_LIGHT,
    TREELINE,
    GRASS_DIM,
    GRASS_LIT,
    GRASS_WHITE,
    FIELD_GLOW,
    HORIZON_MIST,
    FLW_BLUE,
    FLW_CREAM,
    FLW_LAVENDER,
    TULIP_DARK,
    TULIP_PINK,
    TULIP_ROSE,
    TULIP_CORE,
    STEM_LIT,
    FLW_PINK,
    FLW_LIGHTBLUE,
) = range(20)

_grid = {}
_meadow = {}
_static = {}
_flw = {}


def grid(cols, rows, aspect):
    key = (cols, rows)
    if key not in _grid:
        rng = np.random.default_rng(77)
        x = (((np.arange(cols) + 0.5) / cols - 0.5) * aspect).astype(np.float32)
        y = (((np.arange(rows) + 0.5) / rows - 0.5)).astype(np.float32)
        X, Y = np.meshgrid(x, y)
        _grid[key] = X, Y, rng.random((rows, cols)), rng.integers(0, 12, (rows, cols))
    return _grid[key]


def static_layers(cols, rows, aspect):
    """Bagian langit/bulan/cakrawala yang tidak berubah tiap frame (dihitung sekali)."""
    key = (cols, rows)
    s = _static.get(key)
    if s is not None:
        return s

    X, Y, rnd, hsh = grid(cols, rows, aspect)
    horizon_y = -0.03

    in_sky = Y < horizon_y
    in_field = ~in_sky
    sky_grad = smooth((horizon_y - Y) / 0.38)
    horizon_glow = smooth(1.0 - (horizon_y - Y) / 0.30)
    cloud_band = smooth(1.0 - np.abs(Y + 0.19) / 0.22)

    bg_sky = in_sky & (rnd < (0.14 + 0.18 * horizon_glow))
    bg_char = np.where(rnd < 0.06, AT[":"], AT["."])
    bg_lum = 0.12 + 0.18 * horizon_glow

    # Bulan 3D: seluruh geometri statis (lebih besar agar jadi fokus langit)
    moon_x, moon_y = aspect * 0.26, -0.25
    moon_r = 0.082
    mdx, mdy = X - moon_x, Y - moon_y
    mr = np.hypot(mdx, mdy)
    moon_halo = np.exp(-((mr / 0.22) ** 2)) * 0.42
    mnx = np.clip(mdx / moon_r, -1.0, 1.0)
    mny = np.clip(mdy / moon_r, -1.0, 1.0)
    mnz = np.sqrt(np.maximum(0.0, 1.0 - (mnx ** 2 + mny ** 2)))
    sun_dot = np.clip(mnx * 0.45 + mny * -0.25 + mnz * 0.86, 0.0, 1.0)
    crater = 0.88 + 0.12 * np.sin(mnx * 16.0 + mny * 12.0) * np.cos(mny * 18.0 - mnx * 9.0)
    moon_lum_base = 0.28 * mnz + (sun_dot ** 1.05) * crater * 0.95

    in_moon = in_sky & (mr <= moon_r)
    in_halo_m = in_sky & (mr > moon_r) & (mr < 0.28) & (rnd < moon_halo * 0.85)
    halo_char = np.where(rnd < 0.25, AT[":"], AT["."])

    moon_ch = FILL[np.clip((moon_lum_base * 3.2).astype(int), 0, 3), (hsh + (X * 8 + Y * 8).astype(int)) % 12]
    moon_ch = np.where((mr > moon_r * 0.88) & (sun_dot > 0.15), tangent_letter(-mdx, mdy), moon_ch)

    # Kandidat bintang (syarat awan tetap dinamis)
    dim_cand = in_sky & (rnd < 0.0065) & (rnd >= 0.0020) & (sky_grad > 0.08)
    bright_cand = in_sky & (rnd < 0.0020) & (sky_grad > 0.12)
    dim_char = np.where(rnd < 0.0038, AT[","], AT["."])
    bright_small = rnd < 0.0009

    # Siluet hutan cemara di cakrawala
    tree_peaks = (
        0.022
        + 0.024 * np.abs(np.sin(X * 26.0 + 0.4))
        + 0.016 * np.abs(np.sin(X * 61.0 - 1.1))
        + 0.010 * np.abs(np.cos(X * 115.0))
    )
    in_treeline = in_sky & (Y >= horizon_y - tree_peaks)
    treeline_char = np.where(Y < horizon_y - tree_peaks * 0.65, AT["^"], AT["#"])
    treeline_lum = 0.14 + 0.06 * (1.0 - (horizon_y - Y) / np.maximum(0.01, tree_peaks))

    depth_f = smooth((Y - horizon_y) / 0.55)
    grass_rand = rnd < (0.34 + 0.22 * depth_f)
    grass_fallback = np.where(rnd < 0.45, AT["|"], np.where(rnd < 0.75, AT["1"], AT["i"]))

    # Fase trigonometri statis untuk awan, riak bulan & kabut (hindari sin/cos mahal tiap frame)
    cl_a1 = 4.2 * X + 1.3 * np.sin(9.5 * Y)
    cl_b1 = 12.0 * Y - 2.1 * X
    cl_a2 = 9.8 * X - 17.0 * Y + 1.2
    cl_a3 = 16.0 * X + 24.0 * Y
    rip_phase = 4.2 * X + 1.8 * np.sin(16.0 * Y + 2.5 * X)
    mist_env = np.exp(-(((Y - horizon_y) / 0.032) ** 2))

    s = {
        "X": X, "Y": Y, "rnd": rnd, "hsh": hsh,
        "in_sky": in_sky, "in_field": in_field,
        "sky_grad": sky_grad, "cloud_band": cloud_band,
        "bg_sky": bg_sky, "bg_char": bg_char, "bg_lum": bg_lum,
        "moon_halo": moon_halo, "in_moon": in_moon, "in_halo_m": in_halo_m,
        "halo_char": halo_char, "moon_ch": moon_ch, "moon_lum_base": moon_lum_base,
        "dim_cand": dim_cand, "bright_cand": bright_cand,
        "dim_char": dim_char, "bright_small": bright_small,
        "in_treeline": in_treeline, "treeline_char": treeline_char, "treeline_lum": treeline_lum,
        "depth_f": depth_f, "grass_rand": grass_rand, "grass_fallback": grass_fallback,
        "cl_sin1": np.sin(cl_a1), "cl_cos1": np.cos(cl_a1),
        "cl_cosb": np.cos(cl_b1), "cl_sinb": np.sin(cl_b1),
        "cl_sin2": np.sin(cl_a2), "cl_cos2": np.cos(cl_a2),
        "cl_sin3": np.sin(cl_a3), "cl_cos3": np.cos(cl_a3),
        "rip_sin": np.sin(rip_phase), "rip_cos": np.cos(rip_phase),
        "mist_env": mist_env, "mist_sin": np.sin(3.5 * X), "mist_cos": np.cos(3.5 * X),
    }
    _static[key] = s
    return s


def build_meadow(aspect):
    """Membangkitkan posisi berbagai jenis bunga di lapangan luas (perspektif 3D -> 2D)."""
    if aspect in _meadow:
        return _meadow[aspect]

    rng = np.random.default_rng(2026)
    flowers = []

    # Sebar 360 bunga berbagai jenis dari dekat POV sampai jauh ke cakrawala
    # agar tulip utama menyatu alami dan penonton tidak langsung menebak mana yang menyala
    for _ in range(360):
        z = rng.uniform(1.05, 20.0)
        wx = rng.uniform(-1.18 * z, 1.18 * z)

        sx = wx / z
        sy = -0.02 + 0.35 / z            # proyeksi perspektif eye-level ke horizon

        # Hindari menimpa tepat di tubuh & batang tulip utama (skala lebih jauh & kecil)
        if abs(sx - 0.03) < 0.048 and -0.01 < sy < 0.14:
            continue
        if abs(sx) > aspect * 0.55 or sy > 0.55:
            continue

        kind = int(rng.integers(0, 6))   # 0: daisy, 1: lavender, 2: bellflower, 3: cherry, 4: cornflower, 5: wildstar
        phase = float(rng.uniform(0.0, TAU))
        size = float(0.028 / (z ** 0.72))
        flowers.append((sx, sy, z, kind, phase, size))

    # Urutkan dari jauh ke dekat (painter's algorithm)
    flowers.sort(key=lambda f: -f[2])
    _meadow[aspect] = flowers
    return flowers


def flower_layers(cols, rows, aspect):
    """Lapisan bunga lapangan (belakang & depan tulip) dibangun sekali, bukan tiap frame."""
    key = (cols, rows)
    cached = _flw.get(key)
    if cached is not None:
        return cached

    X, Y, rnd, hsh = grid(cols, rows, aspect)
    flowers = build_meadow(aspect)
    shape = X.shape

    def new_layer():
        return [np.full(shape, AT[" "], dtype=int), np.zeros(shape, np.float32),
                np.full(shape, GRASS_DIM, dtype=int), np.zeros(shape, bool), np.zeros(shape, np.float32)]

    back, front = new_layer(), new_layer()

    x_step = X[0, 1] - X[0, 0]
    y_step = Y[1, 0] - Y[0, 0]
    x_lo = X[0, 0] - 0.5 * x_step
    y_lo = Y[0, 0] - 0.5 * y_step
    tx_base, ty_flower = 0.03, 0.018

    for sx, sy, z, kind, phase, sz in flowers:
        cch, clum, ctag, cmask, cw_glow = front if z <= 3.60 else back
        fx, fy = sx, sy

        bx = abs(sz) * 2.2 + 0.015
        by = abs(sz) * 2.8 + 0.025
        x0 = max(0, int((fx - bx - x_lo) / x_step))
        x1 = min(cols, int((fx + bx - x_lo) / x_step) + 2)
        y0 = max(0, int((fy - by * 0.6 - y_lo) / y_step))
        y1 = min(rows, int((fy + by - y_lo) / y_step) + 2)
        if x0 >= x1 or y0 >= y1:
            continue

        Xw = X[y0:y1, x0:x1]
        Yw = Y[y0:y1, x0:x1]
        hw = hsh[y0:y1, x0:x1]
        cwch = cch[y0:y1, x0:x1]
        cw = clum[y0:y1, x0:x1]
        ctagw = ctag[y0:y1, x0:x1]
        cmaskw = cmask[y0:y1, x0:x1]
        cgw = cw_glow[y0:y1, x0:x1]

        d_tulip_f = math.hypot(fx - tx_base, fy - ty_flower)
        spill_w = (1.0 / (1.0 + (d_tulip_f / 0.14) ** 2.0)) * math.exp(-((d_tulip_f / 0.42) ** 2))
        head_base = 0.16 + 0.14 / max(1.0, z * 0.5)

        # Batang bunga kecil
        stem_h = sz * 1.8
        in_stem = (Yw > fy) & (Yw <= fy + stem_h) & (np.abs(Xw - fx) <= 0.0045)
        if in_stem.any():
            cwch[in_stem] = AT["|"]
            cw[in_stem] = 0.14
            cgw[in_stem] = 0.30 * spill_w
            ctagw[in_stem] = GRASS_DIM
            cmaskw[in_stem] = True

        dx = Xw - fx
        dy = Yw - fy
        d2 = dx * dx + dy * dy

        if kind == 0:
            in_head = d2 <= (sz * 0.85) ** 2
            cwch[in_head] = np.where(d2[in_head] < (sz * 0.28) ** 2, AT["o"], AT["*"])
            flw_tag = FLW_CREAM
        elif kind == 1:
            in_head = (np.abs(dx) <= sz * 0.42) & (dy >= -sz * 1.1) & (dy <= sz * 0.3)
            cwch[in_head] = np.where(hw[in_head] % 2 == 0, AT[":"], AT[";"])
            flw_tag = FLW_LAVENDER
        elif kind == 2:
            in_head = d2 <= (sz * 0.78) ** 2
            cwch[in_head] = np.where(dy[in_head] < 0, AT["u"], AT["o"])
            flw_tag = FLW_BLUE
        elif kind == 3:
            in_head = d2 <= (sz * 0.80) ** 2
            cwch[in_head] = np.where(d2[in_head] < (sz * 0.30) ** 2, AT["@"], AT["o"])
            flw_tag = FLW_PINK
        elif kind == 4:
            in_head = d2 <= (sz * 0.75) ** 2
            cwch[in_head] = np.where(hw[in_head] % 2 == 0, AT[":"], AT["."])
            flw_tag = FLW_LIGHTBLUE
        else:
            in_head = d2 <= (sz * 0.72) ** 2
            cwch[in_head] = np.where(hw[in_head] % 2 == 0, AT["+"], AT["x"])
            flw_tag = FLW_CREAM

        cw[in_head] = head_base
        cgw[in_head] = 0.42 * spill_w
        ctagw[in_head] = flw_tag
        cmaskw[in_head] = True

    _flw[key] = (back, front)
    return back, front


def paint_flowers(char, lum, tag, layer, glow):
    cch, clum, ctag, cmask, cw_glow = layer
    char[cmask] = cch[cmask]
    tag[cmask] = ctag[cmask]
    lum[cmask] = np.minimum(clum[cmask] + cw_glow[cmask] * glow, 0.78)


def tangent_letter(dx, dy):
    s = np.degrees(np.arctan2(-dy, dx)) % 180
    out = np.full(s.shape, AT["\\"])
    out[(s < 22.5) | (s >= 157.5)] = AT["-"]
    out[(s >= 22.5) & (s < 67.5)] = AT["/"]
    out[(s >= 67.5) & (s < 112.5)] = AT["|"]
    return out


# ==========================================
# RENDER FRAME VIDEO SINGKAT ASCII
# ==========================================
def frame(t, cols, rows, aspect):
    X, Y, rnd, hsh = grid(cols, rows, aspect)
    horizon_y = -0.03

    # Posisi setangkai tulip 3D lebih jauh & lebih kecil di tengah hamparan
    tx_base = 0.03
    ty_flower = 0.018
    ty_base = 0.145

    # Progres pencahayaan tulip pink (0 = redup menyatu dgn malam, 1 = bercahaya terang)
    glimmer_k = smooth((t - GLIMMER_START) / 3.2)
    burst_k = smooth((t - BLOOM_PEAK) / 1.4)
    pulse = 1.0 + 0.08 * np.sin(2.4 * t) + 0.04 * np.sin(5.1 * t)
    tulip_glow = np.clip(0.15 * glimmer_k + 0.85 * burst_k, 0.0, 1.0) * pulse

    # Gelombang cahaya lembut saat bunga tiba-tiba bercahaya terang
    aura_wave = np.zeros_like(X)
    if t >= BLOOM_PEAK:
        dt_b = t - BLOOM_PEAK
        r_from_tulip = np.hypot(X - tx_base, Y - ty_flower)
        wave_r = dt_b * 0.58
        aura_wave = np.exp(-(((r_from_tulip - wave_r) / 0.042) ** 2)) * np.exp(-dt_b / 1.7) * 0.65

    # Inisialisasi layer kanvas
    char = np.full(X.shape, AT[" "], dtype=int)
    lum = np.zeros(X.shape, dtype=np.float32)
    tag = np.full(X.shape, SKY_STAR, dtype=int)

    # 1. LANGIT MALAM: ATMOSFER BIRU, AWAN ASCII VOLUMETRIK, BINTANG, METEOR & BULAN 3D
    st = static_layers(cols, rows, aspect)
    in_sky = st["in_sky"]
    in_field = st["in_field"]
    sky_grad = st["sky_grad"]

    # Latar atmosfer langit malam biru lembut (seperti malam terang bulan di referensi)
    bg_sky = st["bg_sky"]
    char[bg_sky] = st["bg_char"][bg_sky]
    lum[bg_sky] = st["bg_lum"][bg_sky]
    tag[bg_sky] = SKY_GLOW

    # Awan malam ASCII volumetrik bergerak pelan melintasi langit (seperti referensi)
    cloud_x = X - (t * 0.014)
    p1, p2 = -0.0588 * t, 0.0294 * t
    p3, p4 = -0.1372 * t, -0.224 * t
    c1 = (st["cl_sin1"] * math.cos(p1) + st["cl_cos1"] * math.sin(p1)) * (
        st["cl_cosb"] * math.cos(p2) - st["cl_sinb"] * math.sin(p2))
    c2 = 0.55 * (st["cl_sin2"] * math.cos(p3) + st["cl_cos2"] * math.sin(p3))
    c3 = 0.30 * (st["cl_cos3"] * math.cos(p4) + st["cl_sin3"] * math.sin(p4))
    cloud_density = np.clip((c1 + c2 + c3 + 0.15) * st["cloud_band"], 0.0, 1.0)

    is_cloud = in_sky & (cloud_density > 0.36)
    cloud_lum = np.clip((cloud_density - 0.34) * 0.40 + 0.18 * st["moon_halo"], 0.0, 0.34)
    c_lvl = np.clip((cloud_lum * 4.2).astype(int), 0, 3)
    cloud_ch = FILL[c_lvl, (hsh + (cloud_x * 18 + Y * 14).astype(int)) % 12]
    char[is_cloud] = cloud_ch[is_cloud]
    lum[is_cloud] = cloud_lum[is_cloud]
    tag[is_cloud] = CLOUD_LIGHT

    # Bintang redup & bintang terang yang berkelap-kelip hidup
    twinkle_a = 0.30 + 0.70 * (0.5 + 0.5 * np.sin(2.4 * t + rnd * 900.0))
    twinkle_b = 0.20 + 0.80 * (0.5 + 0.5 * np.sin(4.6 * t + rnd * 1500.0 + X * 6.0))
    is_dim_star = st["dim_cand"] & (cloud_density < 0.55)
    is_bright_star = st["bright_cand"] & (cloud_density < 0.65)

    char[is_dim_star] = st["dim_char"][is_dim_star]
    lum[is_dim_star] = ((0.24 + 0.42 * twinkle_a) * sky_grad)[is_dim_star]
    tag[is_dim_star] = SKY_STAR

    bright_ch = np.where(twinkle_b > 0.70, AT["*"], np.where(st["bright_small"], AT["+"], AT["^"]))
    char[is_bright_star] = bright_ch[is_bright_star]
    lum[is_bright_star] = ((0.48 + 0.55 * twinkle_b) * sky_grad)[is_bright_star]
    tag[is_bright_star] = np.where(twinkle_b > 0.82, MOON_LIGHT, SKY_STAR)[is_bright_star]

    # Bintang jatuh melintas di langit malam kiri atas setiap ~8.5 detik
    t_meteor = t % 8.5
    if 1.1 < t_meteor < 2.2:
        m_u = (t_meteor - 1.1) / 1.1
        mx0, my0 = -aspect * 0.42, -0.36
        mx1, my1 = -aspect * 0.18, -0.22
        mx = mx0 + (mx1 - mx0) * m_u
        my = my0 + (my1 - my0) * m_u
        dx_m, dy_m = X - mx, Y - my
        vx_m, vy_m = mx1 - mx0, my1 - my0
        mlen = math.hypot(vx_m, vy_m)
        ux_m, uy_m = vx_m / mlen, vy_m / mlen
        along_m = dx_m * ux_m + dy_m * uy_m
        across_m = -dx_m * uy_m + dy_m * ux_m
        in_meteor = in_sky & (along_m <= 0.01) & (along_m >= -0.16) & (np.abs(across_m) < 0.0055)
        m_fade = np.exp(along_m * 20.0) * math.sin(m_u * math.pi)
        char[in_meteor] = np.where(along_m > -0.02, AT["*"], AT["-"])[in_meteor]
        lum[in_meteor] = np.clip(m_fade * 1.10, 0.0, 1.15)[in_meteor]
        tag[in_meteor] = MOON_LIGHT

    # Halo cahaya bulan lembut di atmosfer langit
    in_halo_m = st["in_halo_m"]
    char[in_halo_m] = st["halo_char"][in_halo_m]
    lum[in_halo_m] = np.maximum(lum[in_halo_m], (st["moon_halo"] * 0.72)[in_halo_m])
    tag[in_halo_m] = MOON_LIGHT

    # Permukaan bola bulan 3D (geometri statis, hanya kilau yang berdenyut)
    in_moon = st["in_moon"]
    moon_shimmer = 0.94 + 0.06 * math.sin(1.2 * t)
    char[in_moon] = st["moon_ch"][in_moon]
    lum[in_moon] = np.clip((st["moon_lum_base"] * moon_shimmer)[in_moon], 0.0, 1.20)
    tag[in_moon] = MOON_LIGHT

    # Siluet Hutan Cemara / Pepohonan Gelap di Garis Cakrawala (seperti referensi)
    in_treeline = st["in_treeline"]
    char[in_treeline] = st["treeline_char"][in_treeline]
    lum[in_treeline] = st["treeline_lum"][in_treeline]
    tag[in_treeline] = TREELINE

    # 2. LAPANGAN RUMPUT MALAM YANG LUAS (BILAH RUMPUT VERTIKAL + KUNANG-KUNANG)
    in_field = st["in_field"]
    depth_f = st["depth_f"]
    wind = np.sin(1.0 * t + X * 4.0 + Y * 6.0) * 0.010 * depth_f

    # Jarak dari pusat bunga tulip pink dengan peluruhan cahaya kuadrat terbalik (halus & natural)
    r_tulip = np.hypot((X - tx_base) * 0.85, (Y - ty_flower - 0.02) * 1.15)
    light_falloff = (1.0 / (1.0 + (r_tulip / (0.068 + 0.082 * burst_k)) ** 2.0)) * np.exp(-((r_tulip / 0.44) ** 2)) * tulip_glow
    pink_spill = light_falloff * (0.92 + 0.08 * rnd)

    # Aksen glow gelombang cahaya bulan di hamparan rumput & kabut cakrawala
    rp = -0.95 * t
    moon_ripple = np.clip(0.5 + 0.5 * (st["rip_sin"] * math.cos(rp) + st["rip_cos"] * math.sin(rp)), 0.0, 1.0)
    moon_ripple = (moon_ripple ** 2.2) * (0.25 + 0.75 * depth_f)
    mp = 0.5 * t
    horizon_mist = st["mist_env"] * (0.65 + 0.35 * (st["mist_sin"] * math.cos(mp) + st["mist_cos"] * math.sin(mp)))

    # Tekstur bilah rumput vertikal rapat dari bawah sampai cakrawala (seperti referensi)
    grass_noise = np.sin((X + wind) * 170.0 + rnd * 2.1) * np.cos(Y * 130.0)
    is_ripple = in_field & (moon_ripple > 0.48) & (rnd < 0.25 + 0.22 * moon_ripple)
    is_grass = in_field & (st["grass_rand"] | (grass_noise > 0.55) | is_ripple)
    grass_char = np.where(
        is_ripple & (moon_ripple > 0.72),
        AT["~"],
        np.where(wind > 0.005, AT["/"], np.where(wind < -0.005, AT["\\"], st["grass_fallback"])),
    )
    char[is_grass] = grass_char[is_grass]

    base_grass_lum = (0.14 + 0.18 * depth_f) + 0.20 * moon_ripple + 0.15 * horizon_mist + 0.58 * pink_spill + 0.22 * aura_wave
    field_cap = 0.52 + 0.58 * pink_spill
    lum[is_grass] = np.clip(base_grass_lum, 0.0, field_cap)[is_grass]
    grass_tag = np.where(
        horizon_mist > 0.52,
        HORIZON_MIST,
        np.where(moon_ripple > 0.55, FIELD_GLOW, np.where(pink_spill > 0.06, GRASS_LIT, GRASS_DIM)),
    )
    tag[is_grass] = grass_tag[is_grass]

    # Kunang-kunang lembut di hamparan rumput malam (aksen glow hijau-emas redup)
    ff_pulse = 0.5 + 0.5 * np.sin(2.1 * t + rnd * 400.0)
    is_firefly = in_field & (rnd < 0.0014) & (ff_pulse > 0.72)
    char[is_firefly] = AT["*"]
    lum[is_firefly] = (0.38 + 0.20 * ff_pulse)[is_firefly]
    tag[is_firefly] = GRASS_LIT

    # Lacak piksel milik tulip utama agar tidak tertimpa blending warna lapangan
    tulip_obj_mask = np.zeros(X.shape, dtype=bool)

    # 3. BERBAGAI JENIS BUNGA DI LAPANGAN MALAM (BELAKANG & DEPAN TULIP)
    flowers = build_meadow(aspect)
    # Grid seragam -> tiap bunga cukup digambar di jendela kecil di sekitarnya (bukan seluruh layar)
    x_step = X[0, 1] - X[0, 0]
    y_step = Y[1, 0] - Y[0, 0]
    x_lo = X[0, 0] - 0.5 * x_step
    y_lo = Y[0, 0] - 0.5 * y_step

    # Jendela sempit untuk tulip utama & halo cahayanya
    t_x0 = max(0, int((tx_base - 0.20 - x_lo) / x_step))
    t_x1 = min(cols, int((tx_base + 0.20 - x_lo) / x_step) + 2)
    t_y0 = max(0, int((ty_flower - 0.15 - y_lo) / y_step))
    t_y1 = min(rows, int((ty_base + 0.02 - y_lo) / y_step) + 2)
    h_x0 = max(0, int((tx_base - 0.30 - x_lo) / x_step))
    h_x1 = min(cols, int((tx_base + 0.30 - x_lo) / x_step) + 2)
    h_y0 = max(0, int((-0.36 - y_lo) / y_step))
    h_y1 = min(rows, int((0.14 - y_lo) / y_step) + 2)

    back_layer, front_layer = flower_layers(cols, rows, aspect)
    for pass_fg in (False, True):
        if pass_fg:
            paint_flowers(char, lum, tag, front_layer, tulip_glow)
            continue
        paint_flowers(char, lum, tag, back_layer, tulip_glow)

        # 4. SETANGKAI BUNGA TULIP PINK 3D ORGANIK (STRUKTUR KELOPAK, BATANG & DAUN JELAS)
        if not pass_fg:
            # Semua gambar tulip dibatasi ke jendela kecil di sekitarnya (hemat ~90% komputasi)
            Xt = X[t_y0:t_y1, t_x0:t_x1]
            Yt = Y[t_y0:t_y1, t_x0:t_x1]
            cwin = char[t_y0:t_y1, t_x0:t_x1]
            lwin = lum[t_y0:t_y1, t_x0:t_x1]
            gwin = tag[t_y0:t_y1, t_x0:t_x1]
            hwin = hsh[t_y0:t_y1, t_x0:t_x1]
            mwin = tulip_obj_mask[t_y0:t_y1, t_x0:t_x1]

            tulip_sway = 0.004 * math.sin(1.25 * t) + 0.0015 * math.sin(2.6 * t)

            # Batang Tulip Melengkung S-Curve Anggun (skala lebih kecil & jauh)
            stem_top_y = ty_flower + 0.028
            in_t_stem_y = (Yt >= stem_top_y) & (Yt <= ty_base)
            stem_prog = np.clip((Yt - stem_top_y) / (ty_base - stem_top_y), 0.0, 1.0)
            stem_bend = 0.004 * np.cos(stem_prog * np.pi) - 0.008 * np.sin(stem_prog * np.pi)
            stem_cx = tx_base + stem_bend + tulip_sway * ((1.0 - stem_prog) ** 1.35)
            stem_dx = Xt - stem_cx
            stem_r = 0.0042 + 0.0010 * stem_prog
            in_t_stem = in_t_stem_y & (np.abs(stem_dx) <= stem_r)
            # Ruang kontras tipis di kanan-kiri batang ramping agar siluetnya menonjol dari rumput
            in_stem_margin = in_t_stem_y & (np.abs(stem_dx) <= stem_r + 0.010) & ~in_t_stem
            cwin[in_stem_margin] = AT[" "]
            lwin[in_stem_margin] = 0.0
            stem_cyl = np.sqrt(np.maximum(0.0, 1.0 - np.clip(stem_dx / stem_r, -1.0, 1.0) ** 2))
            stem_ch = np.where(stem_cyl > 0.55, np.where(tulip_sway > 0.0015, AT["/"], AT["|"]), AT[":"])
            cwin[in_t_stem] = stem_ch[in_t_stem]
            lwin[in_t_stem] = ((0.42 + 0.28 * stem_cyl) + 0.85 * tulip_glow)[in_t_stem]
            gwin[in_t_stem] = STEM_LIT

            # Dua Daun Tulip Panjang Diagonal Ramping & Jelas (dengan ruang kontras tipis)
            leaf_specs = [
                # (side, anchor_prog, leaf_h, reach_x, max_w, arch_pow)
                (-1.0, 0.62, 0.098, 0.048, 0.0085, 0.88),
                (1.0, 0.86, 0.078, 0.046, 0.0078, 0.92),
            ]
            for side, anchor_p, l_h, l_reach, l_maxw, l_arch in leaf_specs:
                y_anchor = stem_top_y + anchor_p * (ty_base - stem_top_y)
                x_anchor = tx_base + 0.004 * math.cos(anchor_p * math.pi) - 0.008 * math.sin(anchor_p * math.pi)
                leaf_p = np.clip((y_anchor - Yt) / l_h, 0.0, 1.0)
                in_leaf_y = (Yt >= y_anchor - l_h) & (Yt <= y_anchor)
                leaf_wind = tulip_sway * (leaf_p ** 1.3) * 0.9
                leaf_cx = x_anchor + side * (l_reach * (leaf_p ** l_arch)) + leaf_wind
                leaf_w = l_maxw * np.sin((leaf_p ** 0.72) * np.pi) * (1.0 - 0.25 * leaf_p) + 0.0012
                leaf_dx = Xt - leaf_cx
                in_leaf = in_leaf_y & (np.abs(leaf_dx) <= leaf_w)
                in_leaf_margin = in_leaf_y & (np.abs(leaf_dx) <= leaf_w + 0.009) & ~in_leaf & ~in_t_stem
                cwin[in_leaf_margin] = AT[" "]
                lwin[in_leaf_margin] = 0.0
                leaf_fold = 1.0 - np.abs(leaf_dx) / np.maximum(0.0010, leaf_w)
                leaf_ch_arr = np.where(
                    leaf_fold > 0.55,
                    AT["\\"] if side < 0 else AT["/"],
                    np.where(leaf_fold > 0.22, AT[":"], AT["."]),
                )
                cwin[in_leaf] = leaf_ch_arr[in_leaf]
                lwin[in_leaf] = ((0.36 + 0.24 * leaf_fold) + 0.78 * tulip_glow)[in_leaf]
                gwin[in_leaf] = STEM_LIT
                mwin |= in_leaf

            # Kuncup / Kelopak Bunga Tulip 3D Lebih Ramping & Anggun
            cx_t = tx_base + 0.004 + tulip_sway
            dy_raw = Yt - ty_flower
            dx_raw = Xt - cx_t
            tilt = 0.20 + 0.04 * math.sin(1.25 * t - 0.35)
            ct, st_tilt = math.cos(tilt), math.sin(tilt)
            dx_t = dx_raw * ct + dy_raw * st_tilt
            dy_t = -dx_raw * st_tilt + dy_raw * ct

            in_cup_y = (dy_t >= -0.048) & (dy_t <= 0.034)
            h_norm = np.clip((0.034 - dy_t) / 0.082, 0.0, 1.0)

            cup_w = 0.025 * np.sin(np.pi * (h_norm ** 0.50)) + 0.005 * (h_norm ** 1.4)
            nx = np.clip(dx_t / np.maximum(0.0028, cup_w), -1.0, 1.0)

            tip_left = -0.040 * np.exp(-(((nx + 0.56) / 0.42) ** 2))
            tip_center = -0.044 * np.exp(-(((nx - 0.02) / 0.38) ** 2))
            tip_right = -0.038 * np.exp(-(((nx - 0.60) / 0.44) ** 2))
            top_bound = np.minimum(tip_center, np.minimum(tip_left, tip_right)) - 0.002

            in_tulip_petal = in_cup_y & (dy_t >= top_bound) & (np.abs(dx_t) <= cup_w)

            ny = np.clip(dy_t / 0.042, -1.0, 1.0)
            nz = np.sqrt(np.maximum(0.0, 1.0 - np.clip(nx ** 2 + 0.22 * (ny ** 2), 0.0, 1.0)))

            fold_l = np.exp(-(((nx + 0.34) / 0.075) ** 2))
            fold_r = np.exp(-(((nx - 0.36) / 0.075) ** 2))
            petal_seam = (fold_l + fold_r) * 0.48 * smooth((h_norm - 0.14) / 0.55)
            petal_vein = 0.05 * np.sin(nx * 22.0 + h_norm * 3.0)

            moon_diff = np.clip(nx * 0.52 + ny * -0.45 + nz * 0.72, 0.0, 1.0)
            moon_rim = (1.0 - nz) ** 2.0 * np.clip(nx * 0.5 - ny * 0.5, 0.0, 1.0)
            top_rim_glow = smooth((h_norm - 0.72) / 0.28) * 0.35

            core_dist = np.hypot((dx_t - 0.0012) * 1.20, (dy_t + 0.0015) * 0.88)
            core_intensity = np.exp(-((core_dist / 0.019) ** 1.7))

            unlit_3d = (0.18 + 0.16 * moon_diff + 0.14 * moon_rim) * (1.0 - 0.40 * petal_seam)
            lit_3d = (0.64 + 0.38 * nz + 0.62 * core_intensity + top_rim_glow + 0.20 * moon_rim + petal_vein) * (1.0 - 0.36 * petal_seam)

            petal_lum = unlit_3d * (1.0 - 0.6 * tulip_glow) + lit_3d * tulip_glow

            is_petal_edge = in_tulip_petal & ((np.abs(nx) > 0.80) | (dy_t < top_bound + 0.006))
            is_seam_line = in_tulip_petal & (petal_seam > 0.28) & (h_norm > 0.20)
            petal_level = np.clip((petal_lum * 2.8).astype(int), 0, 3)
            petal_char = FILL[petal_level, (hwin + (Xt * 15 + Yt * 24 + t * 2).astype(int)) % 12]
            petal_char = np.where(is_seam_line, np.where(nx < 0, AT["("], AT[")"]), petal_char)
            petal_char = np.where(is_petal_edge, tangent_letter(-dx_t, dy_t), petal_char)
            petal_char = np.where(in_tulip_petal & (core_intensity > 0.76) & (tulip_glow > 0.55) & ~is_seam_line, AT["@"], petal_char)

            cwin[in_tulip_petal] = petal_char[in_tulip_petal]
            lwin[in_tulip_petal] = np.clip(petal_lum, 0.0, 1.48)[in_tulip_petal]
            mwin |= in_tulip_petal | in_t_stem

            tulip_tag = np.where(
                tulip_glow < 0.15,
                TULIP_DARK,
                np.where(
                    ((core_intensity > 0.62) | (h_norm > 0.84)) & (tulip_glow > 0.55),
                    TULIP_CORE,
                    np.where(((np.abs(nx) < 0.52) | (h_norm > 0.68)) & (tulip_glow > 0.35), TULIP_ROSE, TULIP_PINK),
                ),
            )
            gwin[in_tulip_petal] = tulip_tag[in_tulip_petal]

    # 5. HALO CAHAYA & SERBUK SARI BERCAHAYA (GLOWING PINK POLLEN)
    cx_t = tx_base + 0.007 * math.sin(1.25 * t) + 0.003 * math.sin(2.6 * t)
    if tulip_glow > 0.25:
        Xh = X[h_y0:h_y1, h_x0:h_x1]
        Yh = Y[h_y0:h_y1, h_x0:h_x1]
        chw = char[h_y0:h_y1, h_x0:h_x1]
        lhw = lum[h_y0:h_y1, h_x0:h_x1]
        ghw = tag[h_y0:h_y1, h_x0:h_x1]
        rhw = rnd[h_y0:h_y1, h_x0:h_x1]

        dx_h = Xh - cx_t
        dy_h = Yh - ty_flower
        halo_r = np.hypot(dx_h * 0.85, dy_h * 1.05)
        halo_glow = np.exp(-((halo_r / (0.13 + 0.06 * burst_k)) ** 2)) * 0.55 * tulip_glow
        in_halo = (chw == AT[" "]) & (halo_glow > 0.08) & (rhw < halo_glow * 0.85)
        chw[in_halo] = np.where(rhw[in_halo] < 0.18, AT["*"], AT["."])
        lhw[in_halo] = (halo_glow * 1.35)[in_halo]
        ghw[in_halo] = TULIP_PINK

        drift_y = ((Yh + t * 0.035) * 42.0).astype(int)
        pollen_seed = np.sin(Xh * 190.0 + drift_y * 17.3) * np.cos(Yh * 160.0 - t * 2.0)
        near_center = (np.abs(dx_h) < 0.26) & (Yh < 0.12) & (Yh > -0.34)
        is_pollen = (chw == AT[" "]) & near_center & (pollen_seed > 0.984) & (rhw < 0.48 * burst_k)
        chw[is_pollen] = np.where(rhw[is_pollen] < 0.25, AT["+"], AT["*"])
        lhw[is_pollen] = 1.05 * burst_k
        ghw[is_pollen] = TULIP_ROSE

    # Gelombang cahaya tipis sesaat ketika bunga tiba-tiba bersinar
    dx_t = X - cx_t
    dy_t = Y - ty_flower
    is_wave = (aura_wave > 0.14) & (char == AT[" "])
    char[is_wave] = tangent_letter(-dx_t, dy_t)[is_wave]
    lum[is_wave] = (aura_wave * 0.95)[is_wave]
    tag[is_wave] = TULIP_ROSE

    # Komposit warna RGB halus (interpolasi kontinyu agar transisi pinggir glow sangat bersih & real)
    base_rgb = COLORS[np.clip(tag, 0, len(COLORS) - 1)].copy()
    if tulip_glow > 0.01:
        spill_mask = in_field & ~tulip_obj_mask
        # Aksen putihan lembut pada rumput di sekitar tulip agar bilah rumput lebih jelas
        w_white = np.where(spill_mask, np.clip(pink_spill * 0.75, 0.0, 0.48), 0.0)[..., None]
        white_sage = np.array([0.84, 0.93, 0.88], dtype=np.float32)
        base_rgb = base_rgb * (1.0 - w_white) + white_sage * w_white

        # Pendaran pink lembut meluruh halus tanpa batas tepi yang tegas/bold
        w_pink = np.where(spill_mask, np.clip((pink_spill ** 1.35) * 0.88, 0.0, 0.68), 0.0)[..., None]
        warm_pink = np.array([1.0, 0.42, 0.72], dtype=np.float32)
        base_rgb = base_rgb * (1.0 - w_pink) + warm_pink * w_pink

    col = np.clip(base_rgb * lum[..., None] * 255, 0, 255).astype(np.uint8)

    count = int((char != AT[" "]).sum())
    if t < GLIMMER_START:
        state_str = "NIGHT MEADOW"
    elif t < BLOOM_PEAK:
        state_str = "AWAKENING"
    else:
        state_str = "PINK TULIP GLOW"

    info = {
        "t": float(t),
        "state": state_str,
        "glow": float(tulip_glow),
    }

    return char, col, info, count


# ==========================================
# WINDOW & SHORT VIDEO VIEWER ENGINE
# ==========================================
TITLE = "ASCII - Ajetz_"
SIGN = "@aidildn_ · 2026"
SUBTITLE = "Pink Tulip in the Night Meadow · Short Video"

CW, CH, FONT_PX = 5, 8, 9
W, H = 1440, 720
COLS, ROWS = W // CW, H // CH
ASPECT = (COLS * CW) / (ROWS * CH)
TRAIL = 0.32
COLORS = np.array(TAG_COLOR, np.float32) / 255
DIM, PINK_UI, ROSE_UI = (120, 115, 138), (255, 125, 195), (255, 190, 225)
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"


def hud(info):
    return f"scene {info['state']:<16}  glow {info['glow']:.2f}  t {info['t']:05.2f}s / {LOOP:.0f}s"


def glyphs():
    font = pygame.font.SysFont(MONO, FONT_PX)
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
        self.buf = np.empty((COLS * CW, ROWS * CH, 3), np.uint8)
        self.tint_small = pygame.Surface((COLS, ROWS))
        self.fade = (int(TRAIL * 255),) * 3

    def reset(self):
        self.trail.fill((0, 0, 0))

    def draw(self, t):
        char, col, info, count = frame(t, COLS, ROWS, ASPECT)
        mask = self.atlas[char.T].transpose(0, 3, 1, 2).reshape(COLS * CW, ROWS * CH)
        buf = self.buf
        buf[..., 0] = mask
        buf[..., 1] = mask
        buf[..., 2] = mask
        pygame.surfarray.blit_array(self.shape, buf)
        pygame.surfarray.blit_array(self.tint_small, col.transpose(1, 0, 2))
        self.shape.blit(pygame.transform.scale(self.tint_small, self.shape.get_size()), (0, 0),
                        special_flags=pygame.BLEND_MULT)
        self.trail.fill(self.fade, special_flags=pygame.BLEND_MULT)
        self.trail.blit(self.shape, (0, 0), special_flags=pygame.BLEND_MAX)
        return self.trail, info, count


def blur(surf, k, radius):
    small = pygame.transform.smoothscale(surf, (W // k, H // k))
    if hasattr(pygame.transform, "gaussian_blur"):
        small = pygame.transform.gaussian_blur(small, max(1, radius // k))
    return pygame.transform.smoothscale(small, (W, H))


def build_glow(art):
    """Satu lapisan bloom lembut (cukup, dan jauh lebih ringan)."""
    hi = blur(art, 8, 18)
    hi.fill((int(255 * 0.78),) * 3, special_flags=pygame.BLEND_MULT)
    return hi


def window_size():
    info = pygame.display.Info()
    k = 1.0
    if info.current_w > 0 and info.current_h > 0:
        k = min(1.0, 0.88 * info.current_h / H, 0.95 * info.current_w / W)
    return int(W * k), int(H * k)


def main():
    pygame.init()
    size = window_size()
    window = pygame.display.set_mode(size)
    pygame.display.set_caption(TITLE)
    screen = pygame.Surface((W, H))
    small = pygame.font.SysFont(MONO, 16)
    canvas, clock = Canvas(glyphs()), pygame.time.Clock()
    t, paused = 0.0, False
    art, info, count = canvas.draw(t)

    toast_msg = ""
    toast_expire = 0.0
    take_screenshot = False

    text_cache = {}

    def txt(msg, color):
        key = (msg, color)
        surf = text_cache.get(key)
        if surf is None:
            surf = small.render(msg, True, color)
            text_cache[key] = surf
        return surf

    glow = build_glow(art)
    frame_no = 0
    ui_key = None
    tt = hud_surf = letters_surf = None

    # Workload bebas referensi siklik -> freeze+disable GC menghapus jeda koleksi
    # (spike 60ms+) tanpa risiko kebocoran memori.
    gc.collect()
    gc.freeze()
    gc.disable()

    last_p = time.perf_counter()

    while True:
        now_p = time.perf_counter()
        dt = now_p - last_p
        last_p = now_p

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                return
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, 27):
                    pygame.quit()
                    return
                elif e.key in (pygame.K_SPACE, ord(" ")):
                    paused = not paused
                    if paused:
                        toast_msg = "[PAUSED] Video Dijeda (Tekan SPASI untuk lanjut)"
                        toast_expire = time.time() + 999999.0
                    else:
                        toast_msg = "[PLAYING] Melanjutkan video..."
                        toast_expire = time.time() + 1.2
                elif e.key in (pygame.K_r, ord("r"), ord("R")):
                    t = 0.0
                    canvas.reset()
                    toast_msg = "[RESTART] Mengulang video dari awal (00.00s)"
                    toast_expire = time.time() + 1.8
                elif e.key in (pygame.K_s, ord("s"), ord("S")):
                    take_screenshot = True

        if not paused:
            t += min(dt, 1 / 30) * TIME_SCALE
            if t > LOOP:
                t = 0.0
                canvas.reset()
            art, info, count = canvas.draw(t)
            frame_no += 1
            # Bloom tiap 3 frame: gerak tetap 60 FPS, beban blur terpangkas
            if frame_no % 3 == 0:
                glow = build_glow(art)

        screen.fill((0, 0, 0))
        screen.blit(art, (0, 0))

        # Lapisan Glow & Bloom (dipakai ulang antar frame)
        screen.blit(glow, (0, 0), special_flags=pygame.BLEND_ADD)

        # Bingkai Sinematik (Letterbox Atas & Bawah layaknya pemutar video singkat)
        pygame.draw.rect(screen, (6, 6, 10), (0, 0, W, 56))
        pygame.draw.rect(screen, (6, 6, 10), (0, H - 84, W, 84))

        # Progress Bar Video Singkat
        bar_x, bar_y, bar_w, bar_h = 56, H - 84, W - 112, 3
        pygame.draw.rect(screen, (45, 40, 58), (bar_x, bar_y, bar_w, bar_h))
        prog_w = int(bar_w * min(1.0, t / LOOP))
        pygame.draw.rect(screen, PINK_UI, (bar_x, bar_y, prog_w, bar_h))

        # Watermark Judul Aplikasi (Sudut Kiri Atas) & Status REC / PLAY (Sudut Kanan Atas)
        title_badge = txt(TITLE, ROSE_UI)
        screen.blit(title_badge, (56, 18))

        # Teks dinamis dirender 10x/detik saja (hemat ~2 ms per frame)
        key = (int(t * 10), paused)
        if key != ui_key:
            ui_key = key
            rec_dot = "●" if (not paused and int(t * 2) % 2 == 0) else "❚❚" if paused else " "
            tt = small.render(f"{rec_dot} {t:05.2f}s / {LOOP:05.2f}s", True, PINK_UI)
            hud_surf = small.render(hud(info), True, DIM)
            letters_surf = small.render(f"letters {count:05,d} · {SUBTITLE}", True, DIM)

        screen.blit(tt, (W - 56 - tt.get_width(), 18))

        # UI & Watermark di Layar (Sudut Kiri Bawah)
        screen.blit(txt(SIGN, ROSE_UI), (56, H - 68))
        screen.blit(hud_surf, (56, H - 46))
        screen.blit(letters_surf, (56, H - 24))

        # Petunjuk Tombol Kontrol (Sudut Kanan Bawah)
        help_text = "[SPASI] Pause   [R] Restart   [S] Screenshot   [ESC] Exit"
        help_surf = txt(help_text, (135, 130, 155))
        screen.blit(help_surf, (W - 56 - help_surf.get_width(), H - 46))

        # Indikator Toast Notifikasi
        now = time.time()
        if toast_msg and now < toast_expire:
            toast_surf = txt(toast_msg, (255, 215, 240))
            tx = (W - toast_surf.get_width()) // 2
            screen.blit(toast_surf, (tx, 18))

        # Tangkap Screenshot jika tombol S ditekan
        if take_screenshot:
            take_screenshot = False
            base_dir = Path(__file__).resolve().parent
            img_dir = base_dir / "images"
            img_dir.mkdir(parents=True, exist_ok=True)
            shot_name = f"ajetz_tulip_{int(time.time())}.png"
            pygame.image.save(screen, str(img_dir / shot_name))
            pygame.image.save(screen, str(base_dir / shot_name))
            toast_msg = f"[SCREENSHOT TERSIMPAN] {shot_name}"
            toast_expire = time.time() + 2.5
            print(f"[SCREENSHOT] Berhasil disimpan ke images/{shot_name} dan {shot_name}")

        window.blit(screen if size == (W, H) else pygame.transform.smoothscale(screen, size), (0, 0))
        pygame.display.flip()

        # Pembatas 60 FPS: pygame clock pakai sleep+spin singkat (busy-wait murni
        # memaku 100% CPU -> throttling termal & frame spike di laptop)
        clock.tick(60)


if __name__ == "__main__":
    sys.exit(main())
