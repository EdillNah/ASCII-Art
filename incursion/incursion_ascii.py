#!/usr/bin/env python3
"""
Planetary Incursion - Single-Source Continuity Voronoi Shatter
==============================================================
Uses ONLY ONE source image (`tabrakan` / `tabrakan ref`) for ALL 4 phases
so continent orientation, blue atmospheres, and sphere positions are 100%
identical across every transition with ZERO visual jumps:
  - Extracts 2 clean circular planet sprites (Planet 1 & Planet 2) with
    collision fire suppressed into a separate `impact_fire_layer`.
  - Applies selective landmass enhancement (`LAND_BOOST = 1.45`) with deep
    black shadows preserved (`SHADOW_THRESHOLD = 24`).
  - Phase 1 (0.0s -  5.5s): Slow opposing convergence (0.84x -> 1.0, 1.16x -> 1.0)
  - Phase 2 (5.5s -  9.0s): Fade-in Impact Fire Layer (0.4s) + magma cracks + shake
  - Phase 3 (9.0s - 13.0s): Voronoi chunk shattering (38 rocky chunks + 175 sparks)
  - Phase 4 (13.0s - 17.0s): Drifting cooling debris fading into deep space

Controls:
  SPACE : Pause / Resume
  R     : Restart from 0.0s
  B     : Toggle Selective Bloom ON / OFF
  S     : Save screenshot PNG
  ESC   : Exit
"""

from __future__ import annotations

import argparse
import math
import os
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pygame
from PIL import Image, ImageFilter

# ---------------------------------------------------------------------------
# TOP-LEVEL TUNING CONFIGURATION
# ---------------------------------------------------------------------------

ASSET_KEYS = {
    "impact": ["tabrakan", "tabrakan ref", "tabrakan_ref"],
}

# Timeline boundaries in seconds (total 17.0s)
PHASE_TIMES = (0.0, 5.5, 9.0, 13.0, 17.0)
FIRE_FADE_IN_DURATION = 0.40       # Fade-in of Impact Fire Layer at start of Phase 2

# Phase 1: Slow & Heavy Opposing Convergence
P1_START_SCALE = 0.84              # Planet 1 (upper-left) grows 0.84 -> 1.00
P2_START_SCALE = 1.16              # Planet 2 (lower-right) shrinks 1.16 -> 1.00
INITIAL_GAP_CELLS = 10             # Close starting separation (~8-12 grid cells)

# Exact measured sphere geometry in (160 x 75) grid space (CELL_W=8, CELL_H=9)
P1_CENTER = (66.0, 23.0)
P2_CENTER = (91.0, 51.0)
PLANET_RADIUS_PX = 174.0           # Exact circular radius in screen pixels
IMPACT_CENTER_PCT = (0.495, 0.495) # Contact point right between P1 & P2

# Selective Landmass Enhancement & Fire Suppression
LAND_BOOST = 1.45                  # Continent / island brightness boost (1.35 - 1.50)
LAND_GAMMA = 0.78                  # Mild gamma lift for readable island contours
SHADOW_THRESHOLD = 24              # Deep shadow cutoff (<= 24 stays pure #030406)
FIRE_SUPPRESS_RADIUS = 172.0       # Radius (px) around contact seam to clean fire for Phase 1

# Phase 3: Voronoi Chunk Shatter
CHUNK_COUNT = 38
FINE_DEBRIS_COUNT = 175
SHATTER_SPEED = 1.0

# Effects & Performance
SHAKE_INTENSITY = 1.0
BLOOM_ENABLED = True
BLOOM_ALPHA = 42                   # ~16% selective additive glow
BLOOM_LUM_CUTOFF = 128.0

# Window & Dense ASCII Grid (16:9 landscape, integer pixel snapping)
WINDOW_W = 1280
WINDOW_H = 720
GRID_COLS = 160
GRID_ROWS = 75
CELL_W = 8
CELL_H = 9
FONT_SIZE = 10
BG_COLOR = (3, 4, 6)  # #030406

# Pre-processing (<= 0.5 blur + UnsharpMask for crisp coastlines)
BLUR_RADIUS = 0.35

# Material-Aware Charsets (dark -> bright)
LAND_CHARS = " .:+xshWMH8#"
ATMO_CHARS = " .:-=ox358B#@"
FIRE_CHARS = " .:+*x%$#@"
CITY_CHARS = "*$#"

MAT_EMPTY = 0
MAT_LAND = 1
MAT_ATMO = 2
MAT_FIRE = 3
MAT_CITY = 4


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
# Single-Source Loader, Fire Suppression & Selective Landmass Enhancement
# ---------------------------------------------------------------------------

def find_asset_path(base_names: List[str]) -> str:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    search_dirs = [script_dir, os.getcwd()]
    extensions = (".jpeg", ".jpg", ".png")

    for directory in search_dirs:
        if not os.path.isdir(directory):
            continue
        lower_map = {f.lower(): f for f in os.listdir(directory)}
        for name in base_names:
            for ext in extensions:
                candidate = (name + ext).lower()
                if candidate in lower_map:
                    return os.path.join(directory, lower_map[candidate])

    raise FileNotFoundError(
        f"Asset not found for {base_names} (.jpg/.jpeg/.png) in {search_dirs}"
    )


def load_single_source_grid(path: str, cols: int = GRID_COLS, rows: int = GRID_ROWS) -> np.ndarray:
    """
    Loads `tabrakan` with UnsharpMask(radius=1.5, percent=130) and minimal blur
    (<= 0.5) before LANCZOS downsampling so coastlines & islands stay crisp.
    """
    img = Image.open(path).convert("RGB")
    img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=130, threshold=2))
    if BLUR_RADIUS > 0.0:
        img = img.filter(ImageFilter.GaussianBlur(radius=BLUR_RADIUS))

    src_w, src_h = img.size
    canvas_px_w = cols * CELL_W
    canvas_px_h = rows * CELL_H
    src_aspect = src_w / float(src_h)
    dst_aspect = canvas_px_w / float(canvas_px_h)

    if src_aspect < dst_aspect:
        fit_h_px = canvas_px_h
        fit_w_px = int(round(fit_h_px * src_aspect))
    else:
        fit_w_px = canvas_px_w
        fit_h_px = int(round(fit_w_px / src_aspect))

    fit_cols = max(1, min(cols, int(round(fit_w_px / float(CELL_W)))))
    fit_rows = max(1, min(rows, int(round(fit_w_px / float(CELL_H))))) if src_aspect >= dst_aspect else max(1, min(rows, int(round(fit_h_px / float(CELL_H)))))

    resized = img.resize((fit_cols, fit_rows), Image.Resampling.LANCZOS)
    lanczos_arr = np.asarray(resized, dtype=np.float32)

    # Light max3 mix preserves thin coastlines & golden city lights
    max_img = img.filter(ImageFilter.MaxFilter(size=3)).resize((fit_cols, fit_rows), Image.Resampling.LANCZOS)
    max_arr = np.asarray(max_img, dtype=np.float32)
    combined = np.clip(0.72 * lanczos_arr + 0.28 * max_arr, 0.0, 255.0)

    grid = np.zeros((rows, cols, 3), dtype=np.float32)
    ox = (cols - fit_cols) // 2
    oy = (rows - fit_rows) // 2
    grid[oy:oy + fit_rows, ox:ox + fit_cols] = combined
    return grid


def extract_clean_planets_and_fire(
    grid_raw: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Splits `tabrakan` into:
      planet_1: clean upper-left circular sphere (fire suppressed)
      planet_2: clean lower-right circular sphere (fire suppressed)
      clean_full: clean combined `tabrakan` without collision fire
      impact_fire_layer: isolated fire/spark pixels from the contact seam
    """
    rows, cols, _ = grid_raw.shape
    rr, cc = np.meshgrid(
        np.arange(rows, dtype=np.float32),
        np.arange(cols, dtype=np.float32),
        indexing="ij",
    )

    # Pixel-space distances from each planet center & impact seam center
    d1_px = np.hypot((cc - P1_CENTER[0]) * CELL_W, (rr - P1_CENTER[1]) * CELL_H)
    d2_px = np.hypot((cc - P2_CENTER[0]) * CELL_W, (rr - P2_CENTER[1]) * CELL_H)

    ic_c = cols * IMPACT_CENTER_PCT[0]
    ic_r = rows * IMPACT_CENTER_PCT[1]
    d_imp_px = np.hypot((cc - ic_c) * CELL_W, (rr - ic_r) * CELL_H)

    # Diagonal collision seam line (bottom-left -> top-right)
    seam_dist = np.abs((cc - ic_c) * 0.72 + (rr - ic_r) * 0.92) / float(cols)

    r = grid_raw[..., 0]
    g = grid_raw[..., 1]
    b = grid_raw[..., 2]

    # Detect fire pixels in central contact zone + thin diagonal spark streaks
    strong_fire = (r > 160.0) & (r > b * 1.6)
    warm_glow = (r > 82.0) & (r > b * 1.55) & (r > g * 1.12)
    in_fire_zone = d_imp_px < FIRE_SUPPRESS_RADIUS
    in_diagonal_streak = (d_imp_px < FIRE_SUPPRESS_RADIUS * 1.85) & (seam_dist < 0.042)

    fire_mask = (in_fire_zone & (strong_fire | warm_glow)) | (in_diagonal_streak & warm_glow)

    # Separate fire pixels into their own layer
    impact_fire_layer = np.zeros_like(grid_raw)
    impact_fire_layer[fire_mask] = grid_raw[fire_mask]

    # Suppress fire in clean planets -> dark shadow surface (or dim atmosphere rim near edge)
    clean_full = grid_raw.copy()
    near_rim = (np.abs(d1_px - PLANET_RADIUS_PX) < 16.0) | (np.abs(d2_px - PLANET_RADIUS_PX) < 16.0)
    clean_full[fire_mask & (~near_rim)] = np.array([10.0, 12.0, 16.0], dtype=np.float32)
    clean_full[fire_mask & near_rim] = np.array([28.0, 56.0, 78.0], dtype=np.float32)

    # Exact circular masks for Planet 1 & Planet 2 (split overlap cleanly by bisecting plane)
    in_c1 = d1_px <= PLANET_RADIUS_PX + 4.0
    in_c2 = d2_px <= PLANET_RADIUS_PX + 4.0
    closer_to_p1 = d1_px <= d2_px

    mask_p1 = in_c1 & ((~in_c2) | closer_to_p1)
    mask_p2 = in_c2 & ((~in_c1) | (~closer_to_p1))

    # Feather outer 2px softly so sphere edges stay smooth
    planet_1 = np.zeros_like(clean_full)
    planet_2 = np.zeros_like(clean_full)
    planet_1[mask_p1] = clean_full[mask_p1]
    planet_2[mask_p2] = clean_full[mask_p2]

    # Also capture any stray debris/sparks OUTSIDE both spheres into the fire layer
    outside_both = (~in_c1) & (~in_c2) & (compute_luminance(grid_raw) >= SHADOW_THRESHOLD)
    impact_fire_layer[outside_both] = grid_raw[outside_both]

    return planet_1, planet_2, clean_full, impact_fire_layer


def classify_and_enhance(rgb: np.ndarray, boost_land: bool = True) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Separates every grid cell into 4 categories while preserving deep black shadows:
      MAT_EMPTY : lum < SHADOW_THRESHOLD (24) — NEVER boosted!
      MAT_FIRE  : intense orange/red/yellow collision fire
      MAT_ATMO  : cool cyan-blue outer atmosphere rim (kept balanced)
      MAT_LAND  : warm/green-brown continents & islands (boosted by LAND_BOOST & gamma 0.78)
      MAT_CITY  : bright golden city-light clusters
    Returns (mat_grid, enhanced_rgb, lum_grid).
    """
    lum = compute_luminance(rgb)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    mat = np.zeros(lum.shape, dtype=np.uint8)
    out = rgb.copy()

    # Keep deep shadow strictly pure black (#030406)
    active = lum >= SHADOW_THRESHOLD
    out[~active] = 0.0

    # Atmosphere blue rim (cyan-blue dominant)
    is_atmo = active & (((b > r * 1.22) & (b > 28.0)) | ((b > 185.0) & (b > r)))
    # Collision fire & white-hot core
    is_fire = active & (((r > b * 1.48) & (r > 135.0)) | ((r > 195.0) & (g > 165.0) & (r >= b)))
    # Golden city lights inside continents
    is_city = active & (~is_atmo) & (~is_fire) & (r > 145.0) & (g > 110.0) & (b < 115.0)
    # Continents & islands (midtone warm/olive/brown — not shadow, not blue rim, not explosion)
    is_land = active & (~is_atmo) & (~is_fire) & (~is_city)

    mat[is_land] = MAT_LAND
    mat[is_city] = MAT_CITY
    mat[is_atmo] = MAT_ATMO
    mat[is_fire] = MAT_FIRE

    if boost_land:
        # Selective Landmass Enhancement: gamma 0.78 + LAND_BOOST (1.45) + warm earthy contrast
        if np.any(is_land):
            l_rgb = np.clip(out[is_land] / 255.0, 0.0, 1.0)
            l_rgb = np.power(l_rgb, LAND_GAMMA) * 255.0 * LAND_BOOST
            # Slight local saturation lift so olive/brown islands stand out clearly from dark oceans
            l_lum = (0.299 * l_rgb[:, 0] + 0.587 * l_rgb[:, 1] + 0.114 * l_rgb[:, 2])[:, None]
            l_rgb = l_lum + (l_rgb - l_lum) * 1.18
            out[is_land] = np.clip(l_rgb, 0.0, 235.0)

        # Keep city lights crisp warm gold
        if np.any(is_city):
            out[is_city] = np.clip(out[is_city] * 1.18, 0.0, 255.0)

        # Keep blue atmosphere sharp without overpowering nearby continents
        if np.any(is_atmo):
            out[is_atmo] = np.clip(out[is_atmo] * 0.94, 0.0, 240.0)

    out_lum = compute_luminance(out)
    return mat, np.clip(out, 0.0, 255.0), out_lum


def pick_material_char(mat_id: int, lum_val: float) -> str:
    lv = max(0.0, min(1.0, (lum_val - SHADOW_THRESHOLD) / (255.0 - SHADOW_THRESHOLD)))
    if mat_id == MAT_FIRE:
        return FIRE_CHARS[min(len(FIRE_CHARS) - 1, max(1, int(round(lv * (len(FIRE_CHARS) - 1)))))]
    if mat_id == MAT_ATMO:
        return ATMO_CHARS[min(len(ATMO_CHARS) - 1, max(1, int(round(lv * (len(ATMO_CHARS) - 1)))))]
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
    """Partitions active enhanced cells of `tabrakan` into 38 irregular Voronoi chunks."""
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
# Single-Source Continuity Engine
# ---------------------------------------------------------------------------

class SingleSourceIncursionEngine:
    def __init__(self) -> None:
        self.grid_impact = load_single_source_grid(find_asset_path(ASSET_KEYS["impact"]))

        # Extract 2 clean circular planets + isolated Impact Fire Layer from ONE source
        (
            self.planet_1,
            self.planet_2,
            self.clean_full,
            self.impact_fire_layer,
        ) = extract_clean_planets_and_fire(self.grid_impact)

        self.impact_dist, self.seam_dist, self.crack_field = build_damage_fields(GRID_ROWS, GRID_COLS)
        self.total_duration = PHASE_TIMES[4]

        self.pad_x = (WINDOW_W - GRID_COLS * CELL_W) // 2
        self.pad_y = (WINDOW_H - GRID_ROWS * CELL_H) // 2

        # Phase 1 close starting centers (~INITIAL_GAP_CELLS away along the collision axis)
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

        # Build Voronoi chunks directly from the exact same `tabrakan` grid (with landmass boost!)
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

    def _draw_grid(
        self,
        grid_rgb: np.ndarray,
        shake_x: float,
        shake_y: float,
        bloom_enabled: bool,
        main_blits: list,
        glow_blits: list,
    ) -> None:
        mat_grid, enh_rgb, lum_grid = classify_and_enhance(grid_rgb, boost_land=True)
        active_r, active_c = np.nonzero(mat_grid != MAT_EMPTY)
        if active_r.size == 0:
            return
        get_glyph = self.glyphs.get
        rgb_int = np.clip(enh_rgb, 0, 255).astype(np.int32)
        off_x = int(round(self.pad_x + shake_x))
        off_y = int(round(self.pad_y + shake_y))

        for r, c in zip(active_r.tolist(), active_c.tolist()):
            m = int(mat_grid[r, c])
            lv = float(lum_grid[r, c])
            ch = pick_material_char(m, lv)
            px = off_x + c * CELL_W
            py = off_y + r * CELL_H
            if -CELL_W < px < WINDOW_W and -CELL_H < py < WINDOW_H:
                g_surf = get_glyph(ch, int(rgb_int[r, c, 0]), int(rgb_int[r, c, 1]), int(rgb_int[r, c, 2]))
                main_blits.append((g_surf, (px, py)))
                if bloom_enabled and m in (MAT_FIRE, MAT_ATMO, MAT_CITY) and lv >= BLOOM_LUM_CUTOFF:
                    glow_blits.append((g_surf, (px, py)))

    def render(self, screen: pygame.Surface, t: float, bloom_enabled: bool = BLOOM_ENABLED) -> str:
        t0, t1, t2, t3, t4 = PHASE_TIMES
        screen.fill(BG_COLOR)
        if bloom_enabled:
            self.glow_surf.fill((0, 0, 0))

        get_glyph = self.glyphs.get
        main_blits = []
        glow_blits = []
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

        # ---- PHASE 1: CLEAN SINGLE-SOURCE OPPOSING APPROACH (0.0s - 5.5s) ----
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
            # Planet 2 closer during approach -> composites cleanly over Planet 1
            grid = np.where(compute_luminance(lay2)[..., None] >= SHADOW_THRESHOLD, lay2, lay1)

            is_blue = (grid[..., 2] > grid[..., 0] * 1.15) & (grid[..., 2] > 35.0)
            shimmer = 1.0 + 0.08 * np.sin(t * 2.5 + self.shimmer_phase)
            grid[is_blue] *= shimmer[is_blue, None]
            self._draw_grid(np.clip(grid, 0.0, 255.0), shake_x, shake_y, bloom_enabled, main_blits, glow_blits)
            phase_label = "PHASE 1: SLOW APPROACH"

        # ---- PHASE 2: 0% JUMP IMPACT — FADE-IN FIRE LAYER + MAGMA CRACKS (5.5s - 9.0s) ----
        elif t < t2:
            local_t = t - t1
            u = local_t / (t2 - t1)

            # Fade in the isolated Impact Fire Layer (0.0 -> 1.0 over 0.4s) right onto clean_full
            fire_alpha = min(1.0, local_t / FIRE_FADE_IN_DURATION)
            grid = self.clean_full + self.impact_fire_layer * fire_alpha
            # Preserve exact original pixels where fire_alpha == 1.0
            if fire_alpha >= 1.0:
                grid = self.grid_impact.copy()

            active = compute_luminance(grid) >= SHADOW_THRESHOLD
            # Heat the diagonal collision seam progressively (orange -> yellow -> white)
            seam_band = np.exp(-((self.seam_dist / (0.045 + 0.085 * u)) ** 2))
            heat_seam = seam_band * u * 0.90
            hot_col = np.array([255.0, 195.0 + 55.0 * u, 80.0 + 130.0 * (u ** 1.5)], dtype=np.float32)
            grid[active] = grid[active] * (1.0 - heat_seam[active, None]) + hot_col * heat_seam[active, None]

            # Procedural magma cracks spreading into both planets
            damage_r = 0.14 + 0.54 * (u ** 1.15)
            crack_mask = active & (self.impact_dist < damage_r) & (self.crack_field > (0.79 - 0.28 * u))
            flick = 0.62 + 0.38 * np.sin(t * 20.0 + self.flicker_phase)
            ch = np.clip((self.crack_field - 0.45) / 0.55, 0.0, 1.0)
            m_rgb = np.stack([np.full_like(ch, 255.0), 85.0 + 160.0 * ch, 20.0 + 150.0 * (ch ** 2)], axis=-1)
            grid[crack_mask] = m_rgb[crack_mask] * flick[crack_mask, None]

            self._draw_grid(np.clip(grid, 0.0, 255.0), shake_x, shake_y, bloom_enabled, main_blits, glow_blits)
            phase_label = "PHASE 2: BUILDING PRESSURE"

        # ---- PHASE 3 & 4: VORONOI CHUNK SHATTER & COOLING AFTERMATH (9.0s - 17.0s) ----
        else:
            exp_t = t - t2
            phase_label = "PHASE 3: CHUNK SHATTER" if t < t3 else "PHASE 4: DRIFTING DEBRIS"

            for ck in self.chunks:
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
                        if bloom_enabled and (flash_w > 0.18 or (ck.orig_mat[i] in (MAT_FIRE, MAT_ATMO) and cool < 0.25)):
                            glow_blits.append((g_surf, (px, py)))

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
    pygame.display.set_caption("Planetary Incursion - Single-Source Continuity")
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    hud_font = pygame.font.SysFont("consolas", 13) or pygame.font.Font(None, 15)

    engine = SingleSourceIncursionEngine()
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
    parser = argparse.ArgumentParser(description="Planetary Incursion - Single-Source Continuity")
    parser.add_argument("--save-times", type=str, default="", help="Export PNGs at timestamps (e.g. 0.4,5.4,5.9,8.2,9.8)")
    args = parser.parse_args()

    if args.save_times:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.init()
        screen = pygame.Surface((WINDOW_W, WINDOW_H))
        engine = SingleSourceIncursionEngine()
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
