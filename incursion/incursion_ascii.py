#!/usr/bin/env python3
"""
Planetary Incursion - 100% Procedural Earth Colored ASCII Art
=============================================================
Fully procedural (ZERO external image assets, no Pillow required):
  - Generates two 3D ray-cast Earth globes directly in numpy using embedded
    geographic continent outlines (Americas, Europe, Africa, Asia, Australia,
    Greenland, Madagascar, Japan, Indonesia, polar ice caps), desert/forest
    biomes, cobalt oceans, wispy clouds, terminator golden city lights, and
    a RAZOR-SHARP ASCII atmospheric rim light (no blurry glow halo).
  - Builds a jagged molten Impact Fire Layer right along the contact seam.
  - Phase 1 (0.0s -  5.5s): Slow opposing convergence (0.84x -> 1.0, 1.16x -> 1.0)
  - Phase 2 (5.5s -  9.0s): Fade-in Impact Fire Layer (0.4s) + magma cracks + shake
  - Phase 3 (9.0s - 13.0s): Voronoi chunk shattering (38 rocky chunks + 175 sparks)
  - Phase 4 (13.0s - 17.0s): Drifting cooling debris fading into deep space

Controls:
  SPACE : Pause / Resume
  R     : Restart from 0.0s
  B     : Toggle optional Bloom ON / OFF
  S     : Save screenshot PNG
  ESC   : Exit
"""

from __future__ import annotations

import argparse
import math
import os
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pygame

# ---------------------------------------------------------------------------
# TOP-LEVEL TUNING CONFIGURATION
# ---------------------------------------------------------------------------

# Procedural Earth Surface Tuning
PLANET_1_SEED = 17
PLANET_2_SEED = 43
P1_CENTER_LONLAT = (-32.0, 18.0)   # Planet 1: Americas + Atlantic + Europe/Africa
P2_CENTER_LONLAT = (58.0, 8.0)     # Planet 2: Africa + Arabia + India + Asia + Australia
ATMO_THICKNESS = 0.085             # Crisp thin ASCII rim light band width (ratio of R)
CLOUD_AMOUNT = 0.24                # Subtle cloud veil (keeps continents super readable)
CITY_LIGHT_DENSITY = 0.78          # Golden city lights on dark dusk coastlines

# Timeline boundaries in seconds (total 17.0s)
PHASE_TIMES = (0.0, 5.5, 9.0, 13.0, 17.0)
FIRE_FADE_IN_DURATION = 0.40       # Fade-in of Impact Fire Layer at start of Phase 2

# Phase 1: Slow & Heavy Opposing Convergence
P1_START_SCALE = 0.84              # Planet 1 (upper-left) grows 0.84 -> 1.00
P2_START_SCALE = 1.16              # Planet 2 (lower-right) shrinks 1.16 -> 1.00
INITIAL_GAP_CELLS = 10             # Close starting separation (~8-12 grid cells)

# Exact sphere geometry in (160 x 75) grid space (CELL_W=8, CELL_H=9)
P1_CENTER = (65.0, 26.0)
P2_CENTER = (92.0, 48.0)
PLANET_RADIUS_PX = 156.0           # Exact circular radius in screen pixels (fits with headroom)
IMPACT_CENTER_PCT = (0.491, 0.493) # Contact point right between P1 & P2

# Selective Landmass Enhancement & Shadow Cutoff
LAND_BOOST = 1.18                  # Crisp Earth green/tan saturation & clarity
LAND_GAMMA = 0.88                  # Balanced midtone lift (keeps ocean blue & deserts warm)
SHADOW_THRESHOLD = 14              # Deep night shadow cutoff (<= 14 stays pure #030406)

# Phase 3: Voronoi Chunk Shatter
CHUNK_COUNT = 38
FINE_DEBRIS_COUNT = 175
SHATTER_SPEED = 1.0

# Effects & Performance (Crisp ASCII by default — NO blurry glow halo!)
SHAKE_INTENSITY = 1.0
BLOOM_ENABLED = False              # Toggleable at runtime with [B]
BLOOM_ALPHA = 32
BLOOM_LUM_CUTOFF = 165.0

# Optional blurry outer rim glow (OFF by default — rim light is crisp ASCII chars)
RIM_GLOW_ENABLED = False
RIM_GLOW_INTENSITY = 0.55
RIM_GLOW_SPREAD = 6
RIM_COLOR = (65, 185, 255)
RIM_FADE_DURATION = 1.2

# Window & Dense ASCII Grid (16:9 landscape, integer pixel snapping)
WINDOW_W = 1280
WINDOW_H = 720
GRID_COLS = 160
GRID_ROWS = 75
CELL_W = 8
CELL_H = 9
FONT_SIZE = 10
BG_COLOR = (3, 4, 6)  # #030406

# Material-Aware Charsets (dark -> bright)
LAND_CHARS = " .:+xshWMH8#"
OCEAN_CHARS = " .:-~=+*x%"
ATMO_CHARS = " .:-=ox358B#@"
FIRE_CHARS = " .:+*x%$#@"
CITY_CHARS = "*$#"

MAT_EMPTY = 0
MAT_LAND = 1
MAT_ATMO = 2
MAT_FIRE = 3
MAT_CITY = 4
MAT_OCEAN = 5

# ---------------------------------------------------------------------------
# Embedded Earth Continent Outlines (lon, lat in degrees — ZERO external files)
# ---------------------------------------------------------------------------

EARTH_CONTINENTS: Tuple[Sequence[Tuple[float, float]], ...] = (
    # North America
    (
        (-168, 66), (-162, 55), (-145, 60), (-130, 54), (-124, 48), (-123, 38),
        (-117, 32), (-110, 23), (-104, 19), (-92, 15), (-83, 9), (-78, 8),
        (-81, 14), (-87, 21), (-90, 21), (-97, 20), (-97, 26), (-90, 29),
        (-83, 29), (-80, 25), (-81, 31), (-76, 35), (-74, 41), (-69, 44),
        (-61, 46), (-66, 51), (-56, 52), (-64, 60), (-78, 62), (-82, 54),
        (-92, 57), (-95, 63), (-108, 68), (-128, 70), (-150, 71), (-164, 69),
    ),
    # Greenland
    (
        (-52, 60), (-42, 61), (-30, 68), (-18, 75), (-22, 82), (-46, 83),
        (-66, 78), (-56, 70),
    ),
    # South America
    (
        (-79, 9), (-72, 12), (-62, 10), (-50, 1), (-35, -6), (-38, -14),
        (-42, -23), (-48, -28), (-53, -35), (-63, -41), (-67, -54), (-73, -53),
        (-73, -40), (-71, -28), (-71, -18), (-81, -5), (-78, 2),
    ),
    # Europe
    (
        (-9, 37), (-9, 43), (-2, 43), (-4, 48), (2, 51), (8, 54), (10, 58),
        (5, 61), (12, 67), (26, 71), (32, 69), (40, 67), (58, 69), (60, 52),
        (42, 46), (29, 45), (27, 40), (22, 37), (18, 41), (13, 45), (16, 38),
        (10, 44), (5, 43), (0, 39), (-5, 36),
    ),
    # UK & Ireland
    ((-6, 50), (-5, 58), (0, 58), (2, 52), (-2, 50)),
    # Africa
    (
        (-17, 15), (-15, 22), (-10, 30), (-6, 35), (10, 37), (11, 33),
        (20, 32), (32, 31), (36, 22), (43, 12), (51, 11), (42, -2),
        (40, -14), (35, -24), (28, -33), (18, -34), (14, -22), (12, -10),
        (9, 4), (2, 6), (-8, 5), (-16, 11),
    ),
    # Madagascar
    ((44, -25), (49, -13), (50, -17), (47, -25)),
    # Asia
    (
        (27, 40), (36, 37), (40, 31), (35, 22), (43, 13), (58, 22), (52, 26),
        (48, 30), (57, 25), (67, 25), (72, 20), (77, 8), (82, 16), (89, 22),
        (96, 16), (100, 13), (104, 1), (100, 6), (104, 10), (109, 13), (106, 20),
        (114, 22), (121, 28), (122, 35), (128, 35), (130, 42), (140, 48),
        (142, 56), (160, 58), (162, 51), (170, 60), (178, 66), (165, 70),
        (140, 72), (114, 74), (86, 72), (60, 69), (60, 52), (42, 46), (34, 42),
    ),
    # Japan
    ((130, 32), (135, 34), (141, 37), (144, 44), (140, 43), (136, 36), (130, 34)),
    # Sumatra / Java
    ((95, 5), (105, -6), (115, -8), (114, -10), (102, -6), (94, 3)),
    # Borneo
    ((109, 1), (116, 6), (119, 1), (116, -4), (110, -2)),
    # Philippines
    ((120, 18), (124, 14), (126, 7), (122, 6), (120, 13)),
    # Australia
    (
        (114, -22), (122, -16), (131, -12), (137, -15), (142, -11), (146, -18),
        (153, -28), (150, -37), (140, -38), (132, -32), (116, -34), (113, -27),
    ),
    # New Zealand
    ((168, -46), (174, -41), (178, -37), (174, -36), (169, -43)),
)


# ---------------------------------------------------------------------------
# Easing & Color Helpers
# ---------------------------------------------------------------------------

def ease_in_out_sine(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def compute_luminance(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def cooling_palette(cool: float) -> Tuple[float, float, float]:
    """Cooling decay: white-yellow -> orange -> ember red -> dark gray -> fade."""
    c = max(0.0, min(1.0, cool))
    stops = (0.0, 0.24, 0.52, 0.80, 1.0)
    cols = (
        (255.0, 242.0, 195.0),
        (255.0, 148.0, 42.0),
        (172.0, 42.0, 24.0),
        (68.0, 74.0, 88.0),
        (18.0, 22.0, 30.0),
    )
    for i in range(len(stops) - 1):
        s0, s1 = stops[i], stops[i + 1]
        if c <= s1:
            u = (c - s0) / max(1e-6, s1 - s0)
            return (
                cols[i][0] + (cols[i + 1][0] - cols[i][0]) * u,
                cols[i][1] + (cols[i + 1][1] - cols[i][1]) * u,
                cols[i][2] + (cols[i + 1][2] - cols[i][2]) * u,
            )
    return 18.0, 22.0, 30.0


def step_down_char(orig_ch: str, cool: float) -> str:
    """Gradually reduces character density (@ -> # -> x -> .) as debris cools."""
    if cool < 0.24:
        return orig_ch
    if cool < 0.48:
        if orig_ch in ("@", "$", "%", "W", "M", "B", "H", "8"):
            return "#"
        return orig_ch
    if cool < 0.72:
        if orig_ch in (" ", "."):
            return orig_ch
        return "x" if orig_ch in ("@", "#", "$", "%", "W", "M", "8", "B", "H", "5") else "+"
    if cool < 0.90:
        return ":" if orig_ch not in (" ", ".") else "."
    return "."


# ---------------------------------------------------------------------------
# Procedural 3D Noise & Earth Globe Generator (Zero External Images)
# ---------------------------------------------------------------------------

def _hash3_value(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    h = (
        ix * np.int64(374761393)
        + iy * np.int64(668265263)
        + iz * np.int64(2147483647)
        + np.int64(seed * 1274126177)
    )
    h = (h ^ (h >> 13)) * np.int64(1274126177)
    h = h ^ (h >> 16)
    return ((h & np.int64(0xFFFF)).astype(np.float32) / 32767.5) - 1.0


def _value_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)

    fx = (x - ix).astype(np.float32)
    fy = (y - iy).astype(np.float32)
    fz = (z - iz).astype(np.float32)

    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    uz = fz * fz * (3.0 - 2.0 * fz)

    c000 = _hash3_value(ix, iy, iz, seed)
    c100 = _hash3_value(ix + 1, iy, iz, seed)
    c010 = _hash3_value(ix, iy + 1, iz, seed)
    c110 = _hash3_value(ix + 1, iy + 1, iz, seed)
    c001 = _hash3_value(ix, iy, iz + 1, seed)
    c101 = _hash3_value(ix + 1, iy, iz + 1, seed)
    c011 = _hash3_value(ix, iy + 1, iz + 1, seed)
    c111 = _hash3_value(ix + 1, iy + 1, iz + 1, seed)

    x00 = c000 + (c100 - c000) * ux
    x10 = c010 + (c110 - c010) * ux
    x01 = c001 + (c101 - c001) * ux
    x11 = c011 + (c111 - c011) * ux

    y0 = x00 + (x10 - x00) * uy
    y1 = x01 + (x11 - x01) * uy
    return y0 + (y1 - y0) * uz


def _fbm_3d(
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    seed: int,
    octaves: int = 4,
    lacunarity: float = 2.05,
    gain: float = 0.52,
) -> np.ndarray:
    total = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for o in range(octaves):
        total += _value_noise_3d(x * freq, y * freq, z * freq, seed + o * 31) * amp
        norm += amp
        freq *= lacunarity
        amp *= gain
    return total / max(1e-6, norm)


def _points_in_poly(lon: np.ndarray, lat: np.ndarray, poly: Sequence[Tuple[float, float]]) -> np.ndarray:
    """Vectorized ray-casting point-in-polygon in (lon, lat) degree coordinates."""
    inside = np.zeros(lon.shape, dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = (y1 > lat) != (y2 > lat)
        denom = (y2 - y1) if abs(y2 - y1) > 1e-6 else 1e-6
        x_int = (x2 - x1) * (lat - y1) / denom + x1
        inside ^= cond & (lon < x_int)
    return inside


def _earth_land_mask(lon: np.ndarray, lat: np.ndarray, coast_jitter: np.ndarray) -> np.ndarray:
    """Evaluates real Earth continents + Antarctica with subtle organic coastline jitter."""
    j_lon = lon + coast_jitter * 2.8
    j_lat = lat + coast_jitter * 2.0
    land = np.zeros(lon.shape, dtype=bool)
    for poly in EARTH_CONTINENTS:
        land |= _points_in_poly(j_lon, j_lat, poly)
    # Antarctica polar cap
    land |= (j_lat < -68.0 + coast_jitter * 3.5)
    return land


def _earth_desert_mask(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Major arid/desert regions (Sahara, Arabia, Outback, SW US, Gobi) for authentic Earth hues."""
    sahara = (lon > -16.0) & (lon < 36.0) & (lat > 14.0) & (lat < 33.0)
    arabia = (lon > 36.0) & (lon < 60.0) & (lat > 14.0) & (lat < 32.0)
    gobi = (lon > 85.0) & (lon < 112.0) & (lat > 37.0) & (lat < 46.0)
    outback = (lon > 118.0) & (lon < 142.0) & (lat > -31.0) & (lat < -19.0)
    sw_us = (lon > -118.0) & (lon < -102.0) & (lat > 24.0) & (lat < 37.0)
    return sahara | arabia | gobi | outback | sw_us


def generate_earth_planet(
    center: Tuple[float, float],
    radius_px: float,
    light_dir: Tuple[float, float, float],
    center_lonlat: Tuple[float, float],
    seed: int,
    rows: int = GRID_ROWS,
    cols: int = GRID_COLS,
) -> np.ndarray:
    """
    Ray-casts a recognizable 3D Earth sphere onto the ASCII grid:
      - Real Earth continents, islands, coastlines & polar ice caps
      - Deep royal/cobalt oceans + shallow turquoise coastal edges
      - Forest greens, Sahara/Arabia/Outback desert tans, wispy cloud swirls
      - Golden dusk city lights on coastlines
      - Crisp razor-sharp ASCII cyan-blue atmospheric rim (NO blurry glow halo!)
    """
    rr, cc = np.meshgrid(
        np.arange(rows, dtype=np.float32),
        np.arange(cols, dtype=np.float32),
        indexing="ij",
    )
    dx = (cc - center[0]) * CELL_W
    dy = (rr - center[1]) * CELL_H
    r_norm = np.hypot(dx, dy) / max(1.0, radius_px)

    inside = r_norm <= 1.0
    rgb = np.zeros((rows, cols, 3), dtype=np.float32)
    if not np.any(inside):
        return rgb

    nx = dx[inside] / radius_px
    ny = dy[inside] / radius_px
    nz = np.sqrt(np.maximum(0.0, 1.0 - nx * nx - ny * ny))

    # Orthographic sphere -> geographic (lon, lat) rotated to center_lonlat
    lon0 = math.radians(center_lonlat[0])
    lat0 = math.radians(center_lonlat[1])
    sin_lat0, cos_lat0 = math.sin(lat0), math.cos(lat0)

    # Note: screen +Y is downward, so north is -ny
    y_up = -ny
    sin_lat = np.clip(y_up * cos_lat0 + nz * sin_lat0, -1.0, 1.0)
    lat = np.degrees(np.arcsin(sin_lat))
    x_rot = nx
    z_rot = nz * cos_lat0 - y_up * sin_lat0
    lon = np.degrees(np.arctan2(x_rot, z_rot) + lon0)
    lon = ((lon + 180.0) % 360.0) - 180.0

    # Subtle 3D noise for organic coastlines, terrain variation & clouds
    coast_jitter = _fbm_3d(nx * 4.2, ny * 4.2, nz * 4.2, seed + 17, octaves=3)
    detail = _fbm_3d(nx * 6.5, ny * 6.5, nz * 6.5, seed + 109, octaves=3)
    clouds = _fbm_3d(nx * 3.0 + 0.5, ny * 4.2 - 0.3, nz * 3.0, seed + 307, octaves=4)
    city_noise = _value_noise_3d(nx * 18.0, ny * 18.0, nz * 18.0, seed + 521)

    is_land = _earth_land_mask(lon, lat, coast_jitter)
    is_polar = (np.abs(lat) > 68.0 - coast_jitter * 4.0) | ((lat > 61.0) & (lon > -56.0) & (lon < -20.0) & is_land)
    is_desert = is_land & _earth_desert_mask(lon, lat) & (~is_polar)

    # Lighting direction (bright clear Earth view + dramatic curved night crescent)
    lx, ly, lz = light_dir
    llen = max(1e-6, math.sqrt(lx * lx + ly * ly + lz * lz))
    lx, ly, lz = lx / llen, ly / llen, lz / llen
    ndotl = np.clip(nx * lx + ny * ly + nz * lz, -1.0, 1.0)
    diffuse = np.clip((ndotl + 0.14) / 1.14, 0.0, 1.0)

    # Rich Earth Oceans (vivid cobalt/blue marble -> dark navy night side)
    ocean_depth = np.clip(0.5 + 0.5 * detail, 0.0, 1.0)
    pr = 20.0 + 22.0 * ocean_depth
    pg = 76.0 + 54.0 * ocean_depth
    pb = 172.0 + 70.0 * ocean_depth

    # Earth Landmasses: lush green (forest/plains) vs warm tan/ochre (deserts)
    v = np.clip(0.5 + 0.5 * detail, 0.0, 1.0)
    green_r = 46.0 + 38.0 * v
    green_g = 136.0 + 48.0 * v
    green_b = 56.0 + 22.0 * v

    tan_r = 186.0 + 26.0 * v
    tan_g = 160.0 + 24.0 * v
    tan_b = 104.0 + 20.0 * v

    pr = np.where(is_land, green_r, pr)
    pg = np.where(is_land, green_g, pg)
    pb = np.where(is_land, green_b, pb)

    pr = np.where(is_desert, tan_r, pr)
    pg = np.where(is_desert, tan_g, pg)
    pb = np.where(is_desert, tan_b, pb)

    # Polar ice caps (Antarctica, Greenland, Arctic rim)
    ice_r, ice_g, ice_b = 216.0, 232.0, 248.0
    pr = np.where(is_polar, ice_r, pr)
    pg = np.where(is_polar, ice_g, pg)
    pb = np.where(is_polar, ice_b, pb)

    # Apply directional solar shading (keeps crisp night shadow, readable continents)
    shade = 0.05 + 0.95 * (diffuse ** 1.12)
    pr *= shade
    pg *= shade
    pb *= shade

    # Subtle wispy white clouds (won't cover continents!)
    cloud_alpha = np.clip((clouds - 0.14) / 0.34, 0.0, 1.0) * CLOUD_AMOUNT * (diffuse ** 1.1)
    pr = pr * (1.0 - cloud_alpha) + 232.0 * cloud_alpha
    pg = pg * (1.0 - cloud_alpha) + 240.0 * cloud_alpha
    pb = pb * (1.0 - cloud_alpha) + 252.0 * cloud_alpha

    # Golden city lights on twilight / dark continent edges
    twilight = np.clip(1.0 - np.abs(ndotl - 0.04) / 0.34, 0.0, 1.0)
    city_cutoff = 0.72 - CITY_LIGHT_DENSITY * 0.22
    is_city = is_land & (~is_polar) & (twilight > 0.15) & (city_noise > city_cutoff)
    c_str = np.clip((city_noise[is_city] - city_cutoff) / 0.32, 0.45, 1.0)
    pr[is_city] = np.clip(210.0 + 45.0 * c_str, 0.0, 255.0)
    pg[is_city] = np.clip(165.0 + 55.0 * c_str, 0.0, 235.0)
    pb[is_city] = np.clip(55.0 + 40.0 * c_str, 0.0, 110.0)

    # Razor-sharp ASCII Atmospheric Rim Light (NO blurry glow — pure colored chars on sphere edge!)
    rn = r_norm[inside]
    rim_start = 1.0 - ATMO_THICKNESS
    rim_band = np.clip((rn - rim_start) / max(1e-4, ATMO_THICKNESS), 0.0, 1.0)
    lit_rim = np.clip((ndotl + 0.30) / 0.85, 0.0, 1.0) ** 1.05
    rim_a = (rim_band ** 1.02) * lit_rim * 0.98

    # Crisp electric sky-blue -> icy cyan-white directly on the rim characters
    rim_r = 86.0 + 148.0 * (rim_band ** 1.25)
    rim_g = 198.0 + 54.0 * rim_band
    rim_b = 255.0
    pr = pr * (1.0 - rim_a) + rim_r * rim_a
    pg = pg * (1.0 - rim_a) + rim_g * rim_a
    pb = pb * (1.0 - rim_a) + rim_b * rim_a

    # Keep outer edge cleanly bounded inside sphere radius R
    rgb[inside, 0] = np.clip(pr, 0.0, 255.0)
    rgb[inside, 1] = np.clip(pg, 0.0, 255.0)
    rgb[inside, 2] = np.clip(pb, 0.0, 255.0)
    return rgb


def generate_impact_fire_layer(
    rows: int = GRID_ROWS,
    cols: int = GRID_COLS,
    seed: int = 808,
) -> np.ndarray:
    """
    Procedurally synthesizes the molten diagonal collision seam, white-hot core,
    flickering orange corona, and stray ejected fire droplets between P1 & P2.
    """
    rr, cc = np.meshgrid(
        np.arange(rows, dtype=np.float32),
        np.arange(cols, dtype=np.float32),
        indexing="ij",
    )
    p1x, p1y = P1_CENTER[0] * CELL_W, P1_CENTER[1] * CELL_H
    p2x, p2y = P2_CENTER[0] * CELL_W, P2_CENTER[1] * CELL_H
    px, py = cc * CELL_W, rr * CELL_H

    d1 = np.hypot(px - p1x, py - p1y)
    d2 = np.hypot(px - p2x, py - p2y)

    ax = p2x - p1x
    ay = p2y - p1y
    alen = max(1e-6, math.hypot(ax, ay))
    nx, ny = ax / alen, ay / alen
    tx, ty = -ny, nx

    mx = 0.5 * (p1x + p2x)
    my = 0.5 * (p1y + p2y)
    rel_x = px - mx
    rel_y = py - my

    along_axis = rel_x * nx + rel_y * ny
    along_seam = rel_x * tx + rel_y * ty

    zz = np.zeros_like(rr)
    warp = _fbm_3d(cc * 0.14, rr * 0.16, zz, seed, octaves=4)
    sparks = _value_noise_3d(cc * 0.45, rr * 0.45, zz + 1.7, seed + 55)

    seam_width = 24.0 + 26.0 * np.exp(-((along_seam / 78.0) ** 2))
    seam_dist = np.abs(along_axis + warp * 22.0) / np.maximum(1.0, seam_width)
    seam_len = np.abs(along_seam) / 142.0

    core = np.exp(-((seam_dist * 1.15) ** 2 + (seam_len * 1.25) ** 2))
    corona = np.clip((1.0 - seam_dist * 0.65) * (1.0 - seam_len * 0.85), 0.0, 1.0)
    corona = np.clip(corona + warp * 0.28, 0.0, 1.0)

    in_overlap = (d1 <= PLANET_RADIUS_PX + 28.0) & (d2 <= PLANET_RADIUS_PX + 28.0)
    jet_zone = (np.abs(along_axis) < 42.0) & (np.abs(along_seam) < 168.0) & (sparks > 0.36)
    intensity = np.where(in_overlap, np.maximum(core * 1.25, corona * 0.92), 0.0)
    intensity = np.where(jet_zone, np.maximum(intensity, (sparks - 0.30) * 1.45), intensity)
    intensity = np.clip(intensity, 0.0, 1.0)

    fire = np.zeros((rows, cols, 3), dtype=np.float32)
    active = intensity > 0.14
    t = np.clip((intensity[active] - 0.14) / 0.86, 0.0, 1.0)
    fire[active, 0] = np.clip(165.0 + 135.0 * t, 0.0, 255.0)
    fire[active, 1] = np.clip(38.0 + 215.0 * (t ** 1.15), 0.0, 248.0)
    fire[active, 2] = np.clip(12.0 + 185.0 * (t ** 2.65), 0.0, 205.0)

    outside_both = (d1 > PLANET_RADIUS_PX) & (d2 > PLANET_RADIUS_PX)
    near_seam = (np.abs(along_axis) < 55.0) & (np.abs(along_seam) < 185.0)
    ember = outside_both & near_seam & (sparks > 0.68)
    fire[ember] = np.array([255.0, 145.0, 42.0], dtype=np.float32)
    return fire


def build_procedural_scene() -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Single-source procedural Earth scene builder (0% jump between Phase 1 and Phase 2)."""
    planet_1 = generate_earth_planet(
        center=P1_CENTER,
        radius_px=PLANET_RADIUS_PX,
        light_dir=(0.48, -0.34, 0.81),
        center_lonlat=P1_CENTER_LONLAT,
        seed=PLANET_1_SEED,
    )
    planet_2 = generate_earth_planet(
        center=P2_CENTER,
        radius_px=PLANET_RADIUS_PX,
        light_dir=(0.50, -0.26, 0.82),
        center_lonlat=P2_CENTER_LONLAT,
        seed=PLANET_2_SEED,
    )

    clean_full = np.where(compute_luminance(planet_2)[..., None] >= SHADOW_THRESHOLD, planet_2, planet_1)
    impact_fire_layer = generate_impact_fire_layer()

    fire_active = compute_luminance(impact_fire_layer) >= SHADOW_THRESHOLD
    grid_impact = clean_full.copy()
    grid_impact[fire_active] = np.clip(
        clean_full[fire_active] * 0.22 + impact_fire_layer[fire_active], 0.0, 255.0
    )
    return planet_1, planet_2, clean_full, impact_fire_layer, grid_impact


def classify_and_enhance(rgb: np.ndarray, boost_land: bool = True) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Separates every grid cell into Earth material categories:
      MAT_EMPTY : lum < SHADOW_THRESHOLD (pure #030406 night space)
      MAT_FIRE  : intense orange/red/yellow collision fire
      MAT_ATMO  : bright icy cyan-blue crisp rim light characters
      MAT_OCEAN : royal/cobalt blue ocean water
      MAT_CITY  : bright golden city-light dots
      MAT_LAND  : green forests, ochre deserts, polar ice caps
    """
    lum = compute_luminance(rgb)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    mat = np.zeros(lum.shape, dtype=np.uint8)
    out = rgb.copy()

    active = lum >= SHADOW_THRESHOLD
    out[~active] = 0.0

    # Collision fire & white-hot core (keeps warm Sahara/Arabia desert tan inside MAT_LAND!)
    is_fire = active & (((r > b * 1.95) & (r > 155.0) & (r > g * 1.18)) | ((r > 228.0) & (g > 175.0) & (b < 145.0)))
    # Crisp bright cyan atmospheric rim characters (distinct from deep ocean blue!)
    is_atmo = active & (~is_fire) & (b > 180.0) & (g > 155.0) & (b > r * 1.08)
    # Deep cobalt / sapphire ocean
    is_ocean = active & (~is_fire) & (~is_atmo) & (b > r * 1.35) & (b > g * 1.12)
    # Golden city lights inside dark continents
    is_city = active & (~is_fire) & (~is_atmo) & (~is_ocean) & (r > 190.0) & (g > 145.0) & (b < 115.0)
    # Earth continents, deserts & polar caps
    is_land = active & (~is_fire) & (~is_atmo) & (~is_ocean) & (~is_city)

    mat[is_ocean] = MAT_OCEAN
    mat[is_land] = MAT_LAND
    mat[is_city] = MAT_CITY
    mat[is_atmo] = MAT_ATMO
    mat[is_fire] = MAT_FIRE

    if boost_land:
        if np.any(is_land):
            l_rgb = np.clip(out[is_land] / 255.0, 0.0, 1.0)
            l_rgb = np.power(l_rgb, LAND_GAMMA) * 255.0 * LAND_BOOST
            l_lum = (0.299 * l_rgb[:, 0] + 0.587 * l_rgb[:, 1] + 0.114 * l_rgb[:, 2])[:, None]
            l_rgb = l_lum + (l_rgb - l_lum) * 1.16
            out[is_land] = np.clip(l_rgb, 0.0, 248.0)

        if np.any(is_ocean):
            out[is_ocean] = np.clip(out[is_ocean] * 1.05, 0.0, 230.0)

        if np.any(is_city):
            out[is_city] = np.clip(out[is_city] * 1.15, 0.0, 255.0)

    out_lum = compute_luminance(out)
    return mat, np.clip(out, 0.0, 255.0), out_lum


def pick_material_char(mat_id: int, lum_val: float) -> str:
    lv = max(0.0, min(1.0, (lum_val - SHADOW_THRESHOLD) / (255.0 - SHADOW_THRESHOLD)))
    if mat_id == MAT_FIRE:
        return FIRE_CHARS[min(len(FIRE_CHARS) - 1, max(1, int(round(lv * (len(FIRE_CHARS) - 1)))))]
    if mat_id == MAT_ATMO:
        return ATMO_CHARS[min(len(ATMO_CHARS) - 1, max(1, int(round(lv * (len(ATMO_CHARS) - 1)))))]
    if mat_id == MAT_OCEAN:
        return OCEAN_CHARS[min(len(OCEAN_CHARS) - 1, max(1, int(round(lv * (len(OCEAN_CHARS) - 1)))))]
    if mat_id == MAT_CITY:
        return CITY_CHARS[min(len(CITY_CHARS) - 1, int(round(lv * (len(CITY_CHARS) - 1))))]
    return LAND_CHARS[min(len(LAND_CHARS) - 1, max(1, int(round(lv * (len(LAND_CHARS) - 1)))))]


# ---------------------------------------------------------------------------
# Transform, Damage Fields & Voronoi Chunk Partition
# ---------------------------------------------------------------------------

def transform_around(
    src: np.ndarray,
    src_cx: float,
    src_cy: float,
    dst_cx: float,
    dst_cy: float,
    scale: float,
) -> np.ndarray:
    """Fast vectorized bilinear scale around a planet's own center on (75, 160)."""
    rows, cols, _ = src.shape
    inv_s = 1.0 / max(0.05, scale)

    ys = (np.arange(rows, dtype=np.float32) - dst_cy) * inv_s + src_cy
    xs = (np.arange(cols, dtype=np.float32) - dst_cx) * inv_s + src_cx

    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    fx = (xs - x0)[None, :, None]
    fy = (ys - y0)[:, None, None]
    x1 = x0 + 1
    y1 = y0 + 1

    vx0 = (x0 >= 0) & (x0 < cols)
    vx1 = (x1 >= 0) & (x1 < cols)
    vy0 = (y0 >= 0) & (y0 < rows)
    vy1 = (y1 >= 0) & (y1 < rows)

    x0c = np.clip(x0, 0, cols - 1)
    x1c = np.clip(x1, 0, cols - 1)
    y0c = np.clip(y0, 0, rows - 1)
    y1c = np.clip(y1, 0, rows - 1)

    p00 = src[np.ix_(y0c, x0c)] * (vy0[:, None, None] & vx0[None, :, None])
    p01 = src[np.ix_(y0c, x1c)] * (vy0[:, None, None] & vx1[None, :, None])
    p10 = src[np.ix_(y1c, x0c)] * (vy1[:, None, None] & vx0[None, :, None])
    p11 = src[np.ix_(y1c, x1c)] * (vy1[:, None, None] & vx1[None, :, None])

    return (p00 * (1.0 - fx) + p01 * fx) * (1.0 - fy) + (p10 * (1.0 - fx) + p11 * fx) * fy


def build_damage_fields(rows: int, cols: int, seed: int = 91) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    rr, cc = np.meshgrid(
        np.linspace(0.0, 1.0, rows, dtype=np.float32),
        np.linspace(0.0, 1.0, cols, dtype=np.float32),
        indexing="ij",
    )
    ic, ir = IMPACT_CENTER_PCT
    impact_dist = np.hypot((cc - ic) * 1.35, rr - ir)
    seam_dist = np.abs((cc - ic) * 0.72 + (rr - ir) * 0.92)

    warp = (
        0.055 * np.sin(cc * 18.0 + rr * 14.0)
        + 0.038 * np.cos(cc * 29.0 - rr * 25.0)
        + 0.025 * rng.standard_normal((rows, cols)).astype(np.float32)
    )
    v1 = 1.0 - np.clip(np.abs(np.sin((cc * 17.0 - rr * 15.0) + warp * 9.0)), 0.0, 1.0)
    v2 = 1.0 - np.clip(np.abs(np.sin((cc * 25.0 + rr * 22.0) - warp * 7.5)), 0.0, 1.0)
    crack_field = np.maximum(v1 ** 6.5, v2 ** 7.5)
    crack_field = np.clip(crack_field * (1.0 + 1.15 * np.exp(-seam_dist * 5.2)), 0.0, 1.0)
    return impact_dist, seam_dist, crack_field


@dataclass(frozen=True)
class VoronoiChunk:
    chunk_id: int
    cells_x: np.ndarray
    cells_y: np.ndarray
    orig_rgb: np.ndarray
    orig_mat: np.ndarray
    orig_chars: Tuple[str, ...]
    vx: float
    vy: float
    drag: float
    release_delay: float
    cool_duration: float
    hot_flash_bias: float


def build_voronoi_chunks(
    grid_impact: np.ndarray,
    pad_x: int,
    pad_y: int,
    chunk_count: int = CHUNK_COUNT,
    seed: int = 123,
) -> List[VoronoiChunk]:
    """Partitions active enhanced cells into 38 irregular Voronoi chunks."""
    rng = np.random.default_rng(seed)
    mat_grid, enh_rgb, lum_grid = classify_and_enhance(grid_impact, boost_land=True)
    ar, ac = np.nonzero(mat_grid != MAT_EMPTY)
    if ar.size == 0:
        return []

    ic_col = GRID_COLS * IMPACT_CENTER_PCT[0]
    ic_row = GRID_ROWS * IMPACT_CENTER_PCT[1]
    ic_px = WINDOW_W * IMPACT_CENTER_PCT[0]
    ic_py = WINDOW_H * IMPACT_CENTER_PCT[1]

    dist_all = np.hypot((ac - ic_col) * 1.1, ar - ic_row)
    weights = 1.0 / (1.0 + 0.04 * dist_all)
    weights /= weights.sum()
    seed_idx = rng.choice(ar.size, size=min(chunk_count, ar.size), replace=False, p=weights)
    seed_r = ar[seed_idx].astype(np.float32)
    seed_c = ac[seed_idx].astype(np.float32)

    wr = ar.astype(np.float32) + 2.2 * np.sin(ac * 0.27 + ar * 0.19)
    wc = ac.astype(np.float32) + 2.4 * np.cos(ar * 0.23 - ac * 0.21)
    d2 = (wr[:, None] - seed_r[None, :]) ** 2 + (wc[:, None] - seed_c[None, :]) ** 2
    labels = np.argmin(d2, axis=1)

    chunks: List[VoronoiChunk] = []
    for k in range(seed_r.size):
        sel = labels == k
        if not np.any(sel):
            continue
        cr, cc = ar[sel], ac[sel]
        cx_px = pad_x + cc.astype(np.float32) * CELL_W
        cy_px = pad_y + cr.astype(np.float32) * CELL_H

        dx = float(cx_px.mean()) - ic_px
        dy = float(cy_px.mean()) - ic_py
        dist_px = math.hypot(dx, dy)
        ang = math.atan2(dy, dx) if dist_px > 2.0 else float(rng.uniform(0.0, math.tau))
        ang += float(rng.uniform(-0.24, 0.24))

        prox = math.exp(-dist_px / 220.0)
        speed = (58.0 + 185.0 * prox) * float(rng.uniform(0.82, 1.22)) * SHATTER_SPEED
        release_delay = (1.0 - prox) * 0.85 * float(rng.uniform(0.65, 1.15))
        drag = float(rng.uniform(0.32, 0.56))
        cool_duration = float(rng.uniform(4.2, 6.8))

        orig_rgb = enh_rgb[cr, cc].copy()
        orig_mat = mat_grid[cr, cc].copy()
        orig_chars = tuple(
            pick_material_char(int(m), float(lv))
            for m, lv in zip(orig_mat.tolist(), lum_grid[cr, cc].tolist())
        )

        chunks.append(
            VoronoiChunk(
                chunk_id=k,
                cells_x=cx_px,
                cells_y=cy_px,
                orig_rgb=orig_rgb,
                orig_mat=orig_mat,
                orig_chars=orig_chars,
                vx=math.cos(ang) * speed,
                vy=math.sin(ang) * speed,
                drag=drag,
                release_delay=release_delay,
                cool_duration=cool_duration,
                hot_flash_bias=0.28 + 0.72 * prox,
            )
        )
    return chunks


# ---------------------------------------------------------------------------
# Stars, Sparks & Fine Debris
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Star:
    x: float
    y: float
    depth: float
    char: str
    color: Tuple[int, int, int]
    phase: float


@dataclass(frozen=True)
class Particle:
    spawn_t: float
    life: float
    x0: float
    y0: float
    vx: float
    vy: float
    drag: float
    char: str


def create_starfield(count: int = 88, seed: int = 42) -> List[Star]:
    rng = random.Random(seed)
    return [
        Star(
            x=rng.uniform(0.0, WINDOW_W),
            y=rng.uniform(0.0, WINDOW_H),
            depth=rng.uniform(0.25, 0.85),
            char=rng.choice([".", ".", ".", "+", "*"]),
            color=rng.choice([(150, 175, 215), (190, 210, 240), (225, 215, 190), (120, 145, 185)]),
            phase=rng.uniform(0.0, math.tau),
        )
        for _ in range(count)
    ]


def create_seam_sparks(count: int = 85, seed: int = 55) -> List[Particle]:
    rng = random.Random(seed)
    cx, cy = WINDOW_W * IMPACT_CENTER_PCT[0], WINDOW_H * IMPACT_CENTER_PCT[1]
    t1, t2 = PHASE_TIMES[1], PHASE_TIMES[2]
    out: List[Particle] = []
    for _ in range(count):
        off = rng.uniform(-70.0, 70.0)
        ang = rng.uniform(0.0, math.tau)
        spd = rng.uniform(75.0, 220.0)
        out.append(
            Particle(
                spawn_t=rng.uniform(t1, t2 - 0.1),
                life=rng.uniform(0.45, 1.35),
                x0=cx + off * 0.78,
                y0=cy - off * 0.52,
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd,
                drag=0.35,
                char=rng.choice(["*", "+", "."]),
            )
        )
    return out


def create_fine_debris(count: int = FINE_DEBRIS_COUNT, seed: int = 303) -> List[Particle]:
    rng = random.Random(seed)
    cx, cy = WINDOW_W * IMPACT_CENTER_PCT[0], WINDOW_H * IMPACT_CENTER_PCT[1]
    t2 = PHASE_TIMES[2]
    out: List[Particle] = []
    for _ in range(count):
        ang = rng.uniform(0.0, math.tau)
        spd = rng.uniform(95.0, 320.0) * SHATTER_SPEED
        out.append(
            Particle(
                spawn_t=t2 + rng.uniform(0.0, 0.55),
                life=rng.uniform(3.4, 6.8),
                x0=cx + rng.uniform(-32.0, 32.0),
                y0=cy + rng.uniform(-28.0, 28.0),
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd,
                drag=rng.uniform(0.45, 0.78),
                char=rng.choice(["*", "+", "x", ":", "."]),
            )
        )
    return out


# ---------------------------------------------------------------------------
# Quantized Glyph Cache
# ---------------------------------------------------------------------------

def _load_crisp_font(size: int) -> pygame.font.Font:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/courbd.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, size)
            except OSError:
                continue
    return pygame.font.SysFont("consolas", size, bold=True) or pygame.font.Font(None, size)


class QuantizedGlyphCache:
    """Glyph cache: (char, r // 12, g // 12, b // 12) -> pygame.Surface."""

    def __init__(self, font_size: int = FONT_SIZE, quant: int = 12) -> None:
        self.font = _load_crisp_font(font_size)
        self.quant = quant
        self.cache: Dict[Tuple[str, int, int, int], pygame.Surface] = {}

    def get(self, ch: str, r: int, g: int, b: int) -> pygame.Surface:
        q = self.quant
        qr = max(0, min(255, (r // q) * q))
        qg = max(0, min(255, (g // q) * q))
        qb = max(0, min(255, (b // q) * q))
        key = (ch, qr // q, qg // q, qb // q)
        surf = self.cache.get(key)
        if surf is None:
            surf = self.font.render(ch, True, (qr, qg, qb), BG_COLOR)
            if pygame.display.get_surface() is not None:
                surf = surf.convert()
            self.cache[key] = surf
        return surf


# ---------------------------------------------------------------------------
# Procedural Planetary Incursion Engine
# ---------------------------------------------------------------------------

class ProceduralIncursionEngine:
    def __init__(self) -> None:
        (
            self.planet_1,
            self.planet_2,
            self.clean_full,
            self.impact_fire_layer,
            self.grid_impact,
        ) = build_procedural_scene()

        self.impact_dist, self.seam_dist, self.crack_field = build_damage_fields(GRID_ROWS, GRID_COLS)
        self.total_duration = PHASE_TIMES[4]

        self.pad_x = (WINDOW_W - GRID_COLS * CELL_W) // 2
        self.pad_y = (WINDOW_H - GRID_ROWS * CELL_H) // 2

        vx = P2_CENTER[0] - P1_CENTER[0]
        vy = P2_CENTER[1] - P1_CENTER[1]
        vlen = max(1e-6, math.hypot(vx, vy))
        ux, uy = vx / vlen, vy / vlen
        self.p1_start = (
            P1_CENTER[0] - ux * INITIAL_GAP_CELLS,
            P1_CENTER[1] - uy * INITIAL_GAP_CELLS,
        )
        self.p2_start = (
            P2_CENTER[0] + ux * INITIAL_GAP_CELLS,
            P2_CENTER[1] + uy * INITIAL_GAP_CELLS,
        )

        self.chunks = build_voronoi_chunks(
            self.grid_impact, self.pad_x, self.pad_y, chunk_count=CHUNK_COUNT, seed=123
        )
        self.stars = create_starfield(88, seed=42)
        self.seam_sparks = create_seam_sparks(85, seed=55)
        self.fine_debris = create_fine_debris(FINE_DEBRIS_COUNT, seed=303)

        rr, cc = np.meshgrid(
            np.linspace(0.0, 1.0, GRID_ROWS, dtype=np.float32),
            np.linspace(0.0, 1.0, GRID_COLS, dtype=np.float32),
            indexing="ij",
        )
        self.shimmer_phase = rr * 9.0 - cc * 11.0
        self.flicker_phase = rr * 19.0 + cc * 15.0

        self.glyphs = QuantizedGlyphCache(font_size=FONT_SIZE, quant=12)
        self.glow_surf = pygame.Surface((WINDOW_W, WINDOW_H))
        self.bloom_small_size = (WINDOW_W // 4, WINDOW_H // 4)

        self.rim_glow_surf = pygame.Surface((WINDOW_W // 2, WINDOW_H // 2))
        self.rim_pass1_size = (WINDOW_W // 4, WINDOW_H // 4)
        self.rim_pass2_size = (
            max(16, WINDOW_W // max(1, RIM_GLOW_SPREAD)),
            max(10, WINDOW_H // max(1, RIM_GLOW_SPREAD)),
        )
        self._chunk_rim_cells = self._build_chunk_rim_index()

    def _build_chunk_rim_index(self) -> list:
        p1x = self.pad_x + P1_CENTER[0] * CELL_W
        p1y = self.pad_y + P1_CENTER[1] * CELL_H
        p2x = self.pad_x + P2_CENTER[0] * CELL_W
        p2y = self.pad_y + P2_CENTER[1] * CELL_H
        r_min = 0.88 * PLANET_RADIUS_PX
        r_max = 1.04 * PLANET_RADIUS_PX

        rim_entries = []
        for ck_idx, ck in enumerate(self.chunks):
            idxs = []
            strengths = []
            for i in range(ck.cells_x.size):
                px = float(ck.cells_x[i])
                py = float(ck.cells_y[i])
                d1 = math.hypot(px - p1x, py - p1y)
                d2 = math.hypot(px - p2x, py - p2y)
                in_r1 = (r_min <= d1 <= r_max) and (d2 >= 0.88 * PLANET_RADIUS_PX)
                in_r2 = (r_min <= d2 <= r_max) and (d1 >= 0.88 * PLANET_RADIUS_PX)
                if not (in_r1 or in_r2):
                    continue
                if ck.orig_mat[i] != MAT_ATMO:
                    continue
                rr = float(ck.orig_rgb[i, 0])
                gg = float(ck.orig_rgb[i, 1])
                bb = float(ck.orig_rgb[i, 2])
                lv = 0.299 * rr + 0.587 * gg + 0.114 * bb
                ratio = max(d1 / PLANET_RADIUS_PX if in_r1 else 0.0, d2 / PLANET_RADIUS_PX if in_r2 else 0.0)
                edge_n = max(0.0, min(1.0, (ratio - 0.88) / 0.12))
                lum_n = max(0.0, min(1.0, (lv - 80.0) / 140.0))
                idxs.append(i)
                strengths.append((0.35 + 0.65 * lum_n) * (0.55 + 0.45 * edge_n))
            if idxs:
                rim_entries.append((ck_idx, idxs, strengths))
        return rim_entries

    @staticmethod
    def _rim_halo_rgb(strength: float, gain: float) -> Tuple[int, int, int]:
        s = max(0.0, min(1.0, strength))
        cr, cg, cb = RIM_COLOR
        low_r, low_g, low_b = cr * 0.46, cg * 0.74, cb * 0.90
        hi_r, hi_g, hi_b = min(255.0, cr * 1.54), min(255.0, cg * 1.14), min(255.0, cb * 1.00)
        return (
            max(0, min(255, int((low_r + (hi_r - low_r) * s) * gain))),
            max(0, min(255, int((low_g + (hi_g - low_g) * s) * gain))),
            max(0, min(255, int((low_b + (hi_b - low_b) * s) * gain))),
        )

    def _draw_grid(
        self,
        grid_rgb: np.ndarray,
        shake_x: float,
        shake_y: float,
        bloom_enabled: bool,
        main_blits: list,
        glow_blits: list,
        planet_circles: Optional[list] = None,
        rim_gain: float = 0.0,
    ) -> bool:
        mat_grid, enh_rgb, lum_grid = classify_and_enhance(grid_rgb, boost_land=True)
        active_r, active_c = np.nonzero(mat_grid != MAT_EMPTY)
        if active_r.size == 0:
            return False

        get_glyph = self.glyphs.get
        off_x = int(round(self.pad_x + shake_x))
        off_y = int(round(self.pad_y + shake_y))

        # Crisp ASCII rim light (always active on sphere outer edges, NO blurry glow)
        has_rim_halo = False
        rim_mask = None
        rim_strength = None
        if planet_circles:
            rr_idx = active_r.astype(np.float32)
            cc_idx = active_c.astype(np.float32)
            px_a = off_x + cc_idx * CELL_W
            py_a = off_y + rr_idx * CELL_H

            in_any_rim = np.zeros(active_r.size, dtype=bool)
            best_ratio = np.zeros(active_r.size, dtype=np.float32)
            dists = [(np.hypot(px_a - cx, py_a - cy), rad) for cx, cy, rad in planet_circles]
            for i, (di, rad) in enumerate(dists):
                if rad <= 1.0:
                    continue
                on_edge = (di >= 0.89 * rad) & (di <= 1.04 * rad)
                for j, (dj, rad_j) in enumerate(dists):
                    if j != i and rad_j > 1.0:
                        on_edge &= (dj >= 0.88 * rad_j)
                in_any_rim |= on_edge
                best_ratio = np.where(on_edge, np.maximum(best_ratio, di / rad), best_ratio)

            if np.any(in_any_rim):
                ar_m = active_r[in_any_rim]
                ac_m = active_c[in_any_rim]
                mats_m = mat_grid[ar_m, ac_m]
                lums_m = lum_grid[ar_m, ac_m]
                is_lit_rim = (mats_m == MAT_ATMO) & (lums_m >= 95.0)
                if np.any(is_lit_rim):
                    rim_mask = np.zeros(active_r.size, dtype=bool)
                    rim_mask[np.nonzero(in_any_rim)[0][is_lit_rim]] = True
                    edge_n = np.clip((best_ratio - 0.89) / 0.11, 0.0, 1.0)
                    lum_n = np.clip((lum_grid[active_r, active_c] - 95.0) / 140.0, 0.0, 1.0)
                    rim_strength = (0.35 + 0.65 * lum_n) * (0.55 + 0.45 * edge_n)

                    # Crisp cyan-white ASCII highlight directly on outer rim glyphs
                    enh_rgb = enh_rgb.copy()
                    r_idx = active_r[rim_mask]
                    c_idx = active_c[rim_mask]
                    ln = lum_n[rim_mask]
                    en = edge_n[rim_mask]
                    tr = 110.0 + (225.0 - 110.0) * ln
                    tg = 205.0 + (246.0 - 205.0) * ln
                    tb = 255.0
                    w = np.clip((0.25 + 0.35 * ln) * (0.45 + 0.55 * en), 0.0, 0.62)
                    enh_rgb[r_idx, c_idx, 0] = enh_rgb[r_idx, c_idx, 0] * (1.0 - w) + tr * w
                    enh_rgb[r_idx, c_idx, 1] = enh_rgb[r_idx, c_idx, 1] * (1.0 - w) + tg * w
                    enh_rgb[r_idx, c_idx, 2] = enh_rgb[r_idx, c_idx, 2] * (1.0 - w) + tb * w
                    has_rim_halo = RIM_GLOW_ENABLED and rim_gain > 0.01

        rgb_int = np.clip(enh_rgb, 0, 255).astype(np.int32)
        rim_surf = self.rim_glow_surf
        rim_draw_circle = pygame.draw.circle
        if has_rim_halo:
            rim_surf.fill((0, 0, 0))

        for k, (r, c) in enumerate(zip(active_r.tolist(), active_c.tolist())):
            m = int(mat_grid[r, c])
            lv = float(lum_grid[r, c])
            ch = pick_material_char(m, lv)
            px = off_x + c * CELL_W
            py = off_y + r * CELL_H
            if -CELL_W < px < WINDOW_W and -CELL_H < py < WINDOW_H:
                g_surf = get_glyph(ch, int(rgb_int[r, c, 0]), int(rgb_int[r, c, 1]), int(rgb_int[r, c, 2]))
                main_blits.append((g_surf, (px, py)))
                if bloom_enabled and m in (MAT_FIRE, MAT_CITY) and lv >= BLOOM_LUM_CUTOFF:
                    glow_blits.append((g_surf, (px, py)))
                if has_rim_halo and rim_mask is not None and rim_mask[k]:
                    hcol = self._rim_halo_rgb(float(rim_strength[k]), rim_gain)
                    rim_draw_circle(rim_surf, hcol, ((px + 4) >> 1, (py + 4) >> 1), 3)
        return has_rim_halo

    def render(self, screen: pygame.Surface, t: float, bloom_enabled: bool = BLOOM_ENABLED) -> str:
        t0, t1, t2, t3, t4 = PHASE_TIMES
        screen.fill(BG_COLOR)
        if bloom_enabled:
            self.glow_surf.fill((0, 0, 0))

        get_glyph = self.glyphs.get
        main_blits = []
        glow_blits = []
        has_rim_glow = False
        rim_pulse = 1.0 + 0.06 * math.sin(t * 2.0)
        shake_x = 0.0
        shake_y = 0.0
        flash_alpha = 0.0

        if t1 <= t < t2:
            u = (t - t1) / (t2 - t1)
            amp = (1.5 + 3.5 * u) * SHAKE_INTENSITY
            shake_x = math.sin(t * 48.0) * amp + math.cos(t * 31.0) * (amp * 0.45)
            shake_y = math.cos(t * 41.0) * (amp * 0.88)
        elif t2 <= t < t3:
            local_t = t - t2
            amp = (10.5 * math.exp(-local_t * 1.25) + 1.2) * SHAKE_INTENSITY
            shake_x = math.sin(t * 56.0) * amp + math.cos(t * 33.0) * (amp * 0.5)
            shake_y = math.cos(t * 49.0) * (amp * 0.85)
            if local_t < 0.28:
                flash_alpha = (1.0 - ease_out_cubic(local_t / 0.28)) * 0.62

        # 1. Background parallax starfield
        star_shift = (t / self.total_duration) * 0.06
        cx_s, cy_s = WINDOW_W * 0.5, WINDOW_H * 0.5
        for st in self.stars:
            tw = 0.55 + 0.45 * math.sin(t * 2.0 + st.phase)
            sx = cx_s + (st.x - cx_s) * (1.0 + star_shift * st.depth) + shake_x * 0.2
            sy = cy_s + (st.y - cy_s) * (1.0 + star_shift * st.depth) + shake_y * 0.2
            if 0 <= sx < WINDOW_W and 0 <= sy < WINDOW_H:
                main_blits.append(
                    (get_glyph(st.char, int(st.color[0] * tw), int(st.color[1] * tw), int(st.color[2] * tw)), (int(sx), int(sy)))
                )

        # ---- PHASE 1: SLOW OPPOSING APPROACH (0.0s - 5.5s) ----
        if t < t1:
            e = ease_in_out_sine((t - t0) / (t1 - t0))
            s1 = P1_START_SCALE + (1.0 - P1_START_SCALE) * e
            x1 = self.p1_start[0] + (P1_CENTER[0] - self.p1_start[0]) * e
            y1 = self.p1_start[1] + (P1_CENTER[1] - self.p1_start[1]) * e

            s2 = P2_START_SCALE + (1.0 - P2_START_SCALE) * e
            x2 = self.p2_start[0] + (P2_CENTER[0] - self.p2_start[0]) * e
            y2 = self.p2_start[1] + (P2_CENTER[1] - self.p2_start[1]) * e

            lay1 = transform_around(self.planet_1, P1_CENTER[0], P1_CENTER[1], x1, y1, s1)
            lay2 = transform_around(self.planet_2, P2_CENTER[0], P2_CENTER[1], x2, y2, s2)
            grid = np.where(compute_luminance(lay2)[..., None] >= SHADOW_THRESHOLD, lay2, lay1)

            # Subtle breathing shimmer on crisp cyan rim chars (no blur!)
            is_blue = (grid[..., 2] > 175.0) & (grid[..., 1] > 145.0) & (grid[..., 2] > grid[..., 0] * 1.15)
            shimmer = 1.0 + 0.08 * np.sin(t * 2.5 + self.shimmer_phase)
            grid[is_blue] *= shimmer[is_blue, None]
            off_x = int(round(self.pad_x + shake_x))
            off_y = int(round(self.pad_y + shake_y))
            planet_circles = [
                (off_x + x1 * CELL_W, off_y + y1 * CELL_H, PLANET_RADIUS_PX * s1),
                (off_x + x2 * CELL_W, off_y + y2 * CELL_H, PLANET_RADIUS_PX * s2),
            ]
            has_rim_glow = self._draw_grid(
                np.clip(grid, 0.0, 255.0),
                shake_x,
                shake_y,
                bloom_enabled,
                main_blits,
                glow_blits,
                planet_circles=planet_circles,
                rim_gain=RIM_GLOW_INTENSITY * rim_pulse,
            )
            phase_label = "PHASE 1: SLOW APPROACH"

        # ---- PHASE 2: 0% JUMP IMPACT — FADE-IN FIRE LAYER + MAGMA CRACKS (5.5s - 9.0s) ----
        elif t < t2:
            local_t = t - t1
            u = local_t / (t2 - t1)

            fire_alpha = min(1.0, local_t / FIRE_FADE_IN_DURATION)
            grid = self.clean_full + self.impact_fire_layer * fire_alpha
            if fire_alpha >= 1.0:
                grid = self.grid_impact.copy()

            active = compute_luminance(grid) >= SHADOW_THRESHOLD
            seam_band = np.exp(-((self.seam_dist / (0.045 + 0.085 * u)) ** 2))
            heat_seam = seam_band * u * 0.90
            hot_col = np.array([255.0, 195.0 + 55.0 * u, 80.0 + 130.0 * (u ** 1.5)], dtype=np.float32)
            grid[active] = grid[active] * (1.0 - heat_seam[active, None]) + hot_col * heat_seam[active, None]

            damage_r = 0.14 + 0.54 * (u ** 1.15)
            crack_mask = active & (self.impact_dist < damage_r) & (self.crack_field > (0.79 - 0.28 * u))
            flick = 0.62 + 0.38 * np.sin(t * 20.0 + self.flicker_phase)
            ch = np.clip((self.crack_field - 0.45) / 0.55, 0.0, 1.0)
            m_rgb = np.stack([np.full_like(ch, 255.0), 85.0 + 160.0 * ch, 20.0 + 150.0 * (ch ** 2)], axis=-1)
            grid[crack_mask] = m_rgb[crack_mask] * flick[crack_mask, None]

            off_x = int(round(self.pad_x + shake_x))
            off_y = int(round(self.pad_y + shake_y))
            planet_circles = [
                (off_x + P1_CENTER[0] * CELL_W, off_y + P1_CENTER[1] * CELL_H, PLANET_RADIUS_PX),
                (off_x + P2_CENTER[0] * CELL_W, off_y + P2_CENTER[1] * CELL_H, PLANET_RADIUS_PX),
            ]
            has_rim_glow = self._draw_grid(
                np.clip(grid, 0.0, 255.0),
                shake_x,
                shake_y,
                bloom_enabled,
                main_blits,
                glow_blits,
                planet_circles=planet_circles,
                rim_gain=RIM_GLOW_INTENSITY * rim_pulse,
            )
            phase_label = "PHASE 2: BUILDING PRESSURE"

        # ---- PHASE 3 & 4: VORONOI CHUNK SHATTER & COOLING AFTERMATH (9.0s - 17.0s) ----
        else:
            exp_t = t - t2
            phase_label = "PHASE 3: CHUNK SHATTER" if t < t3 else "PHASE 4: DRIFTING DEBRIS"
            rim_fade = max(0.0, 1.0 - exp_t / RIM_FADE_DURATION) if RIM_GLOW_ENABLED else 0.0
            rim_chunk_offsets = {}

            for ck_idx, ck in enumerate(self.chunks):
                tau = max(0.0, exp_t - ck.release_delay)
                if tau > 0.0:
                    disp = (1.0 - math.exp(-ck.drag * tau)) / ck.drag
                    dx = ck.vx * disp + shake_x
                    dy = ck.vy * disp + shake_y
                    cool = min(1.0, tau / ck.cool_duration)
                else:
                    dx = shake_x
                    dy = shake_y
                    cool = 0.0
                if rim_fade > 0.01:
                    rim_chunk_offsets[ck_idx] = (dx, dy)

                flash_w = ck.hot_flash_bias * math.exp(-exp_t * 1.45) * 0.72
                cool_rgb = cooling_palette(cool)
                cool_mix = min(1.0, max(0.0, (cool - 0.12) / 0.88))
                end_fade = 1.0 - max(0.0, (t - (t4 - 1.4)) / 1.4)

                cx_arr = ck.cells_x + dx
                cy_arr = ck.cells_y + dy
                for i in range(ck.cells_x.size):
                    px = int(cx_arr[i])
                    py = int(cy_arr[i])
                    if -CELL_W < px < WINDOW_W and -CELL_H < py < WINDOW_H:
                        br, bg, bb = float(ck.orig_rgb[i, 0]), float(ck.orig_rgb[i, 1]), float(ck.orig_rgb[i, 2])
                        hr = br + (255.0 - br) * flash_w
                        hg = bg + (235.0 - bg) * flash_w
                        hb = bb + (165.0 - bb) * flash_w

                        rr = int((hr * (1.0 - cool_mix) + cool_rgb[0] * cool_mix) * end_fade)
                        gg = int((hg * (1.0 - cool_mix) + cool_rgb[1] * cool_mix) * end_fade)
                        bb_i = int((hb * (1.0 - cool_mix) + cool_rgb[2] * cool_mix) * end_fade)
                        if rr + gg + bb_i < 20:
                            continue

                        ch = step_down_char(ck.orig_chars[i], cool) if tau > 0.0 else ck.orig_chars[i]
                        g_surf = get_glyph(ch, rr, gg, bb_i)
                        main_blits.append((g_surf, (px, py)))
                        if bloom_enabled and (flash_w > 0.25 or (ck.orig_mat[i] == MAT_FIRE and cool < 0.25)):
                            glow_blits.append((g_surf, (px, py)))

            if rim_fade > 0.01 and self._chunk_rim_cells:
                rim_gain = RIM_GLOW_INTENSITY * rim_fade
                self.rim_glow_surf.fill((0, 0, 0))
                rim_draw_circle = pygame.draw.circle
                for ck_idx, idxs, strengths in self._chunk_rim_cells:
                    ck = self.chunks[ck_idx]
                    dx, dy = rim_chunk_offsets[ck_idx]
                    for i, st_val in zip(idxs, strengths):
                        px = int(ck.cells_x[i] + dx)
                        py = int(ck.cells_y[i] + dy)
                        if -CELL_W < px < WINDOW_W and -CELL_H < py < WINDOW_H:
                            hcol = self._rim_halo_rgb(st_val, rim_gain)
                            rim_draw_circle(self.rim_glow_surf, hcol, ((px + 4) >> 1, (py + 4) >> 1), 3)
                has_rim_glow = True

        # 2. Phase 2 Seam Sparks
        if t1 <= t < t2 + 0.9:
            for sp in self.seam_sparks:
                tau = t - sp.spawn_t
                if 0.0 <= tau <= sp.life:
                    u = tau / sp.life
                    fade = 1.0 - u
                    px = int(sp.x0 + sp.vx * tau + shake_x)
                    py = int(sp.y0 + sp.vy * tau + shake_y)
                    if 0 <= px < WINDOW_W and 0 <= py < WINDOW_H:
                        g_surf = get_glyph(sp.char, int(255 * fade), int((195 - 90 * u) * fade), int(70 * fade))
                        main_blits.append((g_surf, (px, py)))
                        if bloom_enabled and fade > 0.35:
                            glow_blits.append((g_surf, (px, py)))

        # 3. Phase 3 Sparse Subtle Shockwave Ring ('.' and ':' only)
        if t2 <= t < t2 + 2.0:
            rt = t - t2
            icx = WINDOW_W * IMPACT_CENTER_PCT[0] + shake_x
            icy = WINDOW_H * IMPACT_CENTER_PCT[1] + shake_y
            radius = 30.0 + rt * 280.0
            fade = max(0.0, (1.0 - rt / 2.0) ** 1.6)
            n_pts = 56
            for i in range(n_pts):
                ang = (i / float(n_pts)) * math.tau
                rx = int(icx + math.cos(ang) * radius)
                ry = int(icy + math.sin(ang) * radius * 0.88)
                if 0 <= rx < WINDOW_W and 0 <= ry < WINDOW_H:
                    if i % 2 == 0:
                        main_blits.append((get_glyph(".", int(195 * fade), int(115 * fade), int(65 * fade)), (rx, ry)))
                    else:
                        main_blits.append((get_glyph(":", int(95 * fade), int(145 * fade), int(195 * fade)), (rx, ry)))

        # 4. Phase 3 & 4 Fine Shatter Debris Particles
        if t >= t2:
            end_fade = 1.0 - max(0.0, (t - (t4 - 1.4)) / 1.4)
            for dp in self.fine_debris:
                tau = t - dp.spawn_t
                if 0.0 <= tau <= dp.life:
                    cool = tau / dp.life
                    disp = (1.0 - math.exp(-dp.drag * tau)) / dp.drag
                    px = int(dp.x0 + dp.vx * disp + shake_x)
                    py = int(dp.y0 + dp.vy * disp + shake_y)
                    if -CELL_W < px < WINDOW_W and -CELL_H < py < WINDOW_H:
                        cr, cg, cb = cooling_palette(cool)
                        rr, gg, bb_i = int(cr * end_fade), int(cg * end_fade), int(cb * end_fade)
                        if rr + gg + bb_i > 22:
                            ch = step_down_char(dp.char, cool)
                            g_surf = get_glyph(ch, rr, gg, bb_i)
                            main_blits.append((g_surf, (px, py)))
                            if bloom_enabled and cool < 0.28:
                                glow_blits.append((g_surf, (px, py)))

        if main_blits:
            screen.blits(main_blits, doreturn=False)

        if RIM_GLOW_ENABLED and has_rim_glow:
            rim_p1 = pygame.transform.smoothscale(self.rim_glow_surf, self.rim_pass1_size)
            rim_p2 = pygame.transform.smoothscale(rim_p1, self.rim_pass2_size)
            rim_p3 = pygame.transform.smoothscale(rim_p2, (WINDOW_W // 2, WINDOW_H // 2))
            rim_up = pygame.transform.smoothscale(rim_p3, (WINDOW_W, WINDOW_H))
            screen.blit(rim_up, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        if bloom_enabled and glow_blits:
            self.glow_surf.blits(glow_blits, doreturn=False)
            bloom_small = pygame.transform.smoothscale(self.glow_surf, self.bloom_small_size)
            bloom_up = pygame.transform.smoothscale(bloom_small, (WINDOW_W, WINDOW_H))
            bloom_up.set_alpha(BLOOM_ALPHA)
            screen.blit(bloom_up, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        if flash_alpha > 0.01:
            flash = pygame.Surface((WINDOW_W, WINDOW_H))
            flash.fill((255, 215, 145))
            flash.set_alpha(int(255 * flash_alpha))
            screen.blit(flash, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        return phase_label


# ---------------------------------------------------------------------------
# Interactive Pygame-CE Loop
# ---------------------------------------------------------------------------

def run_app() -> None:
    pygame.init()
    pygame.display.set_caption("Planetary Incursion - Procedural Earth ASCII")
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    hud_font = pygame.font.SysFont("consolas", 13) or pygame.font.Font(None, 15)

    engine = ProceduralIncursionEngine()
    clock = pygame.time.Clock()

    running = True
    paused = False
    bloom_enabled = BLOOM_ENABLED
    t = 0.0
    status_msg = ""
    status_timer = 0.0

    while running:
        dt = clock.tick(60) / 1000.0
        if not paused:
            t = (t + dt) % engine.total_duration
        if status_timer > 0.0:
            status_timer = max(0.0, status_timer - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                    status_msg = "Paused" if paused else "Playing"
                    status_timer = 1.4
                elif event.key == pygame.K_r:
                    t = 0.0
                    status_msg = "Restarted"
                    status_timer = 1.2
                elif event.key == pygame.K_b:
                    bloom_enabled = not bloom_enabled
                    status_msg = f"Bloom: {'ON' if bloom_enabled else 'OFF'}"
                    status_timer = 1.4
                elif event.key == pygame.K_s:
                    out = f"incursion_{t:.1f}s.png"
                    pygame.image.save(screen, out)
                    status_msg = f"Saved: {out}"
                    status_timer = 2.0

        phase_label = engine.render(screen, t, bloom_enabled=bloom_enabled)
        fps = clock.get_fps()
        hud_text = (
            f"{phase_label}  ({t:4.1f}s / {engine.total_duration:.0f}s)  |  "
            f"FPS: {fps:4.1f}  |  [SPACE] Pause  [R] Restart  [B] Bloom  [S] Save  [ESC] Exit"
        )
        if status_timer > 0.0 and status_msg:
            hud_text = f"{status_msg}  |  {hud_text}"
        screen.blit(hud_font.render(hud_text, True, (130, 145, 170)), (14, WINDOW_H - 22))
        pygame.display.flip()

    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Planetary Incursion - Procedural Earth ASCII")
    parser.add_argument("--save-times", type=str, default="", help="Export PNGs at timestamps (e.g. 0.4,5.4,5.9,8.2,9.8)")
    args = parser.parse_args()

    if args.save_times:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.init()
        screen = pygame.Surface((WINDOW_W, WINDOW_H))
        engine = ProceduralIncursionEngine()
        for raw in args.save_times.split(","):
            ts = float(raw.strip())
            engine.render(screen, ts, bloom_enabled=BLOOM_ENABLED)
            out = f"incursion_{ts:.1f}s.png"
            pygame.image.save(screen, out)
            print(f"Saved: {out}")
        pygame.quit()
    else:
        run_app()


if __name__ == "__main__":
    main()
