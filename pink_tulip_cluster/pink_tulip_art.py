#!/usr/bin/env python3
"""
3D Colored ASCII Art: Pink Tulip Bouquet (60° High-Angle, 30-60 FPS)
====================================================================
Real-time procedural 3D ASCII shader rendered with NumPy + pygame-ce using a
pre-rendered glyph atlas, per-cell Z-buffer, 6-petal parametric tulip chalices,
4-6 char thick Bezier stems, sweeping ribbon leaves, 5-stop pink gradients,
downscale/upscale bloom, and organic wind + shimmer animation.

Usage:
  python pink_tulip_art.py                    # Open 30-60 FPS pygame-ce window
  python pink_tulip_art.py --save out.png     # Save single high-res frame PNG
  python pink_tulip_art.py --terminal         # Print single ANSI TrueColor frame
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import dataclass
from typing import Tuple

import numpy as np
import pygame

# ---------------------------------------------------------------------------
# Constants & Palettes
# ---------------------------------------------------------------------------

BG_RGB = np.array([5.0, 5.0, 7.0], dtype=np.float32)  # #050507

CHARSETS = {
    "shader": " .:x35SXHWM#@",
    "classic": " .:-=+*#%@",
    "block": " ░▒▓█",
}

# 5-Stop Muted Velvet Dusty Rose / Soft Mauve Pink Palette
PINK_STOPS = np.array([0.00, 0.24, 0.52, 0.80, 1.00], dtype=np.float32)
PINK_COLORS = np.array([
    [74.0, 25.0, 44.0],    # #4A192C - Deep burgundy (inner shadow / crevice)
    [122.0, 48.0, 78.0],   # #7A304E - Plum rose (mid-shadow)
    [184.0, 92.0, 126.0],  # #B85C7E - Dusty rose pink (base)
    [223.0, 155.0, 179.0], # #DF9BB3 - Soft pastel pink (lit)
    [245.0, 208.0, 222.0], # #F5D0DE - Reddish-white blush (peak highlight)
], dtype=np.float32)

# Soft Olive-Yellow Pistil / Stamen Accent
PISTIL_DARK = np.array([142.0, 150.0, 59.0], dtype=np.float32)  # #8E963B
PISTIL_LIGHT = np.array([176.0, 184.0, 82.0], dtype=np.float32) # #B0B852

# Natural Sage & Moss Green Palette
GREEN_DARK = np.array([27.0, 48.0, 34.0], dtype=np.float32)    # #1B3022 - Dark pine
GREEN_MID = np.array([62.0, 99.0, 67.0], dtype=np.float32)     # #3E6343 - Moss green
GREEN_VEIN = np.array([115.0, 150.0, 91.0], dtype=np.float32)  # #73965B - Warm sage / light olive


# ---------------------------------------------------------------------------
# 3D Scene Specifications (6 Tulips + 8 Sweeping Ribbon Leaves)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TulipSpec3D:
    base_xyz: Tuple[float, float, float]
    ctrl_xyz: Tuple[float, float, float]
    tip_xyz: Tuple[float, float, float]
    scale: float
    tilt_x_deg: float
    tilt_y_deg: float
    openness: float
    rot_offset_deg: float
    sway_amp: float
    sway_freq: float
    sway_phase: float
    hue_shift: float


# Tall portrait composition with bouquet anchored at the very bottom edge (row = rows - 1)
BOUQUET_3D: list[TulipSpec3D] = [
    # 1. Tall upper-center hero tulip
    TulipSpec3D(
        base_xyz=(0.00, -0.02, -1.42),
        ctrl_xyz=(0.04, 0.00, -0.22),
        tip_xyz=(0.08, 0.04, 0.72),
        scale=1.18, tilt_x_deg=-10.0, tilt_y_deg=10.0,
        openness=0.60, rot_offset_deg=24.0,
        sway_amp=0.028, sway_freq=1.12, sway_phase=0.0, hue_shift=0.0,
    ),
    # 2. Tall upper-left tulip (leaning gracefully left)
    TulipSpec3D(
        base_xyz=(-0.05, -0.06, -1.42),
        ctrl_xyz=(-0.22, -0.06, -0.18),
        tip_xyz=(-0.44, -0.04, 0.80),
        scale=1.12, tilt_x_deg=-6.0, tilt_y_deg=-24.0,
        openness=0.54, rot_offset_deg=48.0,
        sway_amp=0.032, sway_freq=1.00, sway_phase=1.3, hue_shift=-0.10,
    ),
    # 3. Upper-right tulip (leaning right)
    TulipSpec3D(
        base_xyz=(0.04, -0.04, -1.42),
        ctrl_xyz=(0.24, -0.02, -0.24),
        tip_xyz=(0.48, 0.02, 0.56),
        scale=1.08, tilt_x_deg=-12.0, tilt_y_deg=26.0,
        openness=0.66, rot_offset_deg=-16.0,
        sway_amp=0.030, sway_freq=1.22, sway_phase=2.5, hue_shift=0.12,
    ),
    # 4. Mid-left lower tulip
    TulipSpec3D(
        base_xyz=(-0.06, 0.02, -1.42),
        ctrl_xyz=(-0.24, 0.10, -0.50),
        tip_xyz=(-0.42, 0.16, 0.10),
        scale=1.06, tilt_x_deg=-10.0, tilt_y_deg=-32.0,
        openness=0.56, rot_offset_deg=60.0,
        sway_amp=0.024, sway_freq=0.95, sway_phase=3.7, hue_shift=0.16,
    ),
    # 5. Lower-right foreground tulip (tilted forward, showing dark inner bowl + pistil)
    TulipSpec3D(
        base_xyz=(0.03, 0.04, -1.42),
        ctrl_xyz=(0.18, 0.14, -0.56),
        tip_xyz=(0.30, 0.24, -0.02),
        scale=1.06, tilt_x_deg=-24.0, tilt_y_deg=16.0,
        openness=0.76, rot_offset_deg=12.0,
        sway_amp=0.024, sway_freq=1.18, sway_phase=5.0, hue_shift=-0.06,
    ),
]


@dataclass(frozen=True)
class LeafSpec3D:
    p0: Tuple[float, float, float]
    p1: Tuple[float, float, float]
    p2: Tuple[float, float, float]
    max_width: float
    bright_bias: float
    sway_phase: float


LEAVES_3D: list[LeafSpec3D] = [
    # Broad lanceolate sweeping outer-left leaf rising from bottom edge
    LeafSpec3D((-0.05, -0.02, -1.42), (-0.30, 0.00, -0.36), (-0.58, 0.06, 0.16), 0.130, 0.08, 0.4),
    # Broad lanceolate sweeping outer-right leaf rising from bottom edge
    LeafSpec3D((0.05, -0.02, -1.42), (0.32, 0.02, -0.38), (0.60, 0.08, 0.08), 0.126, 0.06, 1.8),
    # Tall inner-left leaf framing upper stems
    LeafSpec3D((-0.03, -0.06, -1.42), (-0.18, -0.06, -0.20), (-0.30, -0.08, 0.36), 0.110, 0.04, 2.9),
    # Tall inner-right leaf framing upper stems
    LeafSpec3D((0.03, -0.06, -1.42), (0.18, -0.04, -0.22), (0.32, -0.04, 0.32), 0.106, 0.08, 4.1),
    # Foreground left low arching leaf anchoring at bottom edge
    LeafSpec3D((-0.04, 0.04, -1.44), (-0.26, 0.16, -0.68), (-0.54, 0.24, -0.34), 0.135, 0.10, 0.9),
    # Foreground right low arching leaf anchoring at bottom edge
    LeafSpec3D((0.04, 0.04, -1.44), (0.26, 0.18, -0.70), (0.54, 0.26, -0.36), 0.132, 0.08, 3.3),
    # Center-left clasping leaf
    LeafSpec3D((-0.01, 0.02, -1.42), (-0.10, 0.08, -0.36), (-0.14, 0.12, 0.20), 0.104, 0.12, 2.1),
    # Center-right clasping leaf
    LeafSpec3D((0.02, 0.02, -1.42), (0.10, 0.10, -0.38), (0.16, 0.14, 0.16), 0.100, 0.10, 5.0),
]


# ---------------------------------------------------------------------------
# 3D Camera (60° High-Angle Top-Down Perspective) & Math Helpers
# ---------------------------------------------------------------------------

class Camera3D:
    """Perspective camera at 60-degree elevation looking downward."""

    def __init__(
        self,
        elev_deg: float = 60.0,
        cam_dist: float = 2.45,
        look_at: Tuple[float, float, float] = (0.0, 0.02, 0.36),
        focal: float = 1.95,
    ) -> None:
        elev = math.radians(elev_deg)
        self.look_at = np.array(look_at, dtype=np.float32)
        self.focal = float(focal)

        self.pos = self.look_at + np.array(
            [0.0, cam_dist * math.cos(elev), cam_dist * math.sin(elev)],
            dtype=np.float32,
        )
        self.right = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        self.forward = np.array([0.0, -math.cos(elev), -math.sin(elev)], dtype=np.float32)
        self.up = np.array([0.0, -math.sin(elev), math.cos(elev)], dtype=np.float32)
        self.view_dir = -self.forward

    def project(self, pts: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        rel = pts - self.pos
        xc = rel @ self.right
        yc = rel @ self.up
        depth = np.maximum(0.25, rel @ self.forward)
        sx = (xc / depth) * self.focal
        sy = -(yc / depth) * self.focal
        return sx, sy, depth


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def depth_fog_factor(depth: np.ndarray, d_near: float = 2.15, rate: float = 0.72) -> np.ndarray:
    return np.exp(-np.maximum(0.0, depth - d_near) * rate)


def shade_pink_5stop(lum: np.ndarray, hue_shift: float = 0.0) -> np.ndarray:
    """5-stop gradient: #4A1230 -> #8C1D52 -> #D93878 -> #FF85B3 -> #FFE3EE."""
    t = np.clip(lum, 0.0, 1.0)
    r = np.interp(t, PINK_STOPS, PINK_COLORS[:, 0])
    g = np.interp(t, PINK_STOPS, PINK_COLORS[:, 1])
    b = np.interp(t, PINK_STOPS, PINK_COLORS[:, 2])
    rgb = np.stack([r, g, b], axis=-1)
    if hue_shift != 0.0:
        shift = np.array([hue_shift * 8.0, -hue_shift * 12.0, hue_shift * 16.0], dtype=np.float32)
        rgb = np.clip(rgb + shift, 0.0, 255.0)
    return rgb


def shade_green_3stop(lum: np.ndarray) -> np.ndarray:
    """3-stop emerald gradient: #0E3024 -> #1F6B4E -> #3DA877."""
    t = np.clip(lum, 0.0, 1.0)
    stops = np.array([0.0, 0.48, 1.0], dtype=np.float32)
    cols = np.stack([GREEN_DARK, GREEN_MID, GREEN_VEIN], axis=0)
    r = np.interp(t, stops, cols[:, 0])
    g = np.interp(t, stops, cols[:, 1])
    b = np.interp(t, stops, cols[:, 2])
    return np.stack([r, g, b], axis=-1)


def _rotation_matrix_xy(tilt_x_deg: float, tilt_y_deg: float) -> np.ndarray:
    rx = math.radians(tilt_x_deg)
    ry = math.radians(tilt_y_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    return my @ mx


# ---------------------------------------------------------------------------
# Fast Vectorized 3D Scene Renderer (Z-Buffered)
# ---------------------------------------------------------------------------

class TulipSceneRenderer:
    """Pre-allocates reusable grid buffers & petal meshes for 30-60 FPS."""

    def __init__(self, cols: int, rows: int, char_aspect: float) -> None:
        self.cols = cols
        self.rows = rows
        # Tall portrait framing: stems reach bottom edge (row=rows-1) with headroom above
        self.cam = Camera3D(elev_deg=18.0, cam_dist=3.05, look_at=(0.0, 0.0, -0.04), focal=2.12)

        aspect = (cols * char_aspect) / float(rows)
        self.ys = np.linspace(-1.0, 1.0, rows, dtype=np.float32)
        self.xs = np.linspace(-aspect, aspect, cols, dtype=np.float32)
        self.gx, self.gy = np.meshgrid(self.xs, self.ys)

        self.x_min = float(self.xs[0])
        self.x_max = float(self.xs[-1])
        self.y_min = float(self.ys[0])
        self.y_max = float(self.ys[-1])
        self.dx_cell = (self.x_max - self.x_min) / (cols - 1)
        self.dy_cell = (self.y_max - self.y_min) / (rows - 1)

        # Precompute unit petal parameter grid (28x28 = 784 pts/petal, pinhole-free & 30+ FPS)
        nu, nv = 28, 28
        u_1d = np.linspace(-1.0, 1.0, nu, dtype=np.float32)
        v_1d = np.linspace(0.02, 1.0, nv, dtype=np.float32)
        self.uu, self.vv = np.meshgrid(u_1d, v_1d)
        self.w_prof = (np.sin(math.pi * 0.88 * self.vv) ** 0.52) * (0.72 + 0.35 * self.vv)
        self.edge_crevice = 1.0 - 0.34 * (self.uu ** 6.0)
        self.vein_pattern = np.sin(self.uu * 11.0) * np.sin(math.pi * self.vv)

        # Precompute curve t samples
        self.curve_ts = np.linspace(0.0, 1.0, 24, dtype=np.float32)[:, None]

        # Reusable output buffers
        self.rgb_buf = np.empty((rows, cols, 3), dtype=np.float32)
        self.lum_buf = np.empty((rows, cols), dtype=np.float32)
        self.z_buf = np.empty((rows, cols), dtype=np.float32)

    def _splat_zbuf(
        self,
        sx: np.ndarray,
        sy: np.ndarray,
        depth: np.ndarray,
        rgb: np.ndarray,
        lum: np.ndarray,
    ) -> None:
        ci = np.rint((sx - self.x_min) / self.dx_cell).astype(np.int32)
        ri = np.rint((sy - self.y_min) / self.dy_cell).astype(np.int32)

        valid = (ci >= 0) & (ci < self.cols) & (ri >= 0) & (ri < self.rows)
        ci = ci[valid]
        ri = ri[valid]
        d = depth[valid]
        if d.size == 0:
            return

        c_rgb = rgb[valid]
        c_lum = lum[valid]

        flat_idx = ri * self.cols + ci
        z_flat = self.z_buf.ravel()

        z_min_cell = np.full(self.rows * self.cols, 1e6, dtype=np.float32)
        np.minimum.at(z_min_cell, flat_idx, d)
        keep = (d <= z_min_cell[flat_idx] + 1e-5) & (d < z_flat[flat_idx])

        ri_k = ri[keep]
        ci_k = ci[keep]
        self.z_buf[ri_k, ci_k] = d[keep]
        self.rgb_buf[ri_k, ci_k] = c_rgb[keep]
        self.lum_buf[ri_k, ci_k] = c_lum[keep]

    def _draw_stem(
        self,
        spec: TulipSpec3D,
        sway_x: float,
        sway_y: float,
        light_dir: np.ndarray,
    ) -> None:
        p0 = np.array(spec.base_xyz, dtype=np.float32)
        p1 = np.array(spec.ctrl_xyz, dtype=np.float32) + np.array([sway_x * 0.45, sway_y * 0.45, 0.0], dtype=np.float32)
        # End stem 0.048 units below bud base for a crisp visible gap between stem and rounded U-cup
        p2 = np.array(spec.tip_xyz, dtype=np.float32) + np.array([sway_x, sway_y, -0.048], dtype=np.float32)

        ts = self.curve_ts
        omt = 1.0 - ts
        pts = (omt * omt) * p0 + 2.0 * omt * ts * p1 + (ts * ts) * p2
        sx, sy, depth = self.cam.project(pts)

        # 4-6 character thick cylindrical stem
        max_screen_r = 0.044 * self.cam.focal / float(np.min(depth))
        c0 = max(0, int((float(np.min(sx)) - max_screen_r - self.x_min) / self.dx_cell) - 1)
        c1 = min(self.cols, int((float(np.max(sx)) + max_screen_r - self.x_min) / self.dx_cell) + 2)
        r0 = max(0, int((float(np.min(sy)) - max_screen_r - self.y_min) / self.dy_cell) - 1)
        r1 = min(self.rows, int((float(np.max(sy)) + max_screen_r - self.y_min) / self.dy_cell) + 2)
        if c0 >= c1 or r0 >= r1:
            return

        gx_sub = self.gx[r0:r1, c0:c1]
        gy_sub = self.gy[r0:r1, c0:c1]

        dx = gx_sub[..., None] - sx[None, None, :]
        dy = gy_sub[..., None] - sy[None, None, :]
        dist_sq = dx * dx + dy * dy
        idx = np.argmin(dist_sq, axis=-1)
        min_dist = np.sqrt(np.take_along_axis(dist_sq, idx[..., None], axis=-1)[..., 0])

        best_t = ts[idx, 0]
        best_depth = depth[idx]

        # Solid continuous 3-4 char stem contrasting cleanly with wide rounded bud base
        world_r = (0.036 - 0.004 * best_t) * (0.90 + 0.10 * spec.scale)
        screen_r = (world_r / best_depth) * self.cam.focal
        mask = min_dist <= screen_r
        if not np.any(mask):
            return

        tan_x = np.gradient(sx)
        tan_y = np.gradient(sy)
        tlen = np.hypot(tan_x, tan_y) + 1e-8
        tx, ty = tan_x[idx] / tlen[idx], tan_y[idx] / tlen[idx]
        best_dx = np.take_along_axis(dx, idx[..., None], axis=-1)[..., 0]
        best_dy = np.take_along_axis(dy, idx[..., None], axis=-1)[..., 0]
        signed_d = np.where(tx * best_dy - ty * best_dx >= 0.0, min_dist, -min_dist)

        nx = np.clip(signed_d / (screen_r + 1e-6), -1.0, 1.0)
        nz = np.sqrt(np.maximum(0.05, 1.0 - nx * nx))
        ndotl = np.maximum(0.0, nx * light_dir[0] + nz * light_dir[2])

        # Visible all the way down to the bottom border with subtle depth darkening
        fog = depth_fog_factor(best_depth, d_near=3.35, rate=0.32) * (0.48 + 0.52 * smoothstep(0.0, 0.20, best_t))
        lum = np.clip((0.20 + 0.65 * ndotl) * fog, 0.05, 0.90)
        rgb = BG_RGB + (shade_green_3stop(lum) - BG_RGB) * fog[..., None]

        z_sub = self.z_buf[r0:r1, c0:c1]
        update = mask & (best_depth < z_sub)
        z_sub[update] = best_depth[update]
        self.rgb_buf[r0:r1, c0:c1][update] = rgb[update]
        self.lum_buf[r0:r1, c0:c1][update] = lum[update]

    def _draw_leaf(
        self,
        leaf: LeafSpec3D,
        t_anim: float,
        light_dir: np.ndarray,
    ) -> None:
        sway_x = 0.028 * math.sin(t_anim * 0.95 + leaf.sway_phase)
        sway_y = 0.016 * math.cos(t_anim * 0.80 + leaf.sway_phase)

        p0 = np.array(leaf.p0, dtype=np.float32)
        p1 = np.array(leaf.p1, dtype=np.float32) + np.array([sway_x * 0.4, sway_y * 0.4, 0.0], dtype=np.float32)
        p2 = np.array(leaf.p2, dtype=np.float32) + np.array([sway_x, sway_y, 0.0], dtype=np.float32)

        ts = self.curve_ts
        omt = 1.0 - ts
        pts = (omt * omt) * p0 + 2.0 * omt * ts * p1 + (ts * ts) * p2
        sx, sy, depth = self.cam.project(pts)

        max_screen_w = leaf.max_width * self.cam.focal / float(np.min(depth))
        c0 = max(0, int((float(np.min(sx)) - max_screen_w - self.x_min) / self.dx_cell) - 1)
        c1 = min(self.cols, int((float(np.max(sx)) + max_screen_w - self.x_min) / self.dx_cell) + 2)
        r0 = max(0, int((float(np.min(sy)) - max_screen_w - self.y_min) / self.dy_cell) - 1)
        r1 = min(self.rows, int((float(np.max(sy)) + max_screen_w - self.y_min) / self.dy_cell) + 2)
        if c0 >= c1 or r0 >= r1:
            return

        gx_sub = self.gx[r0:r1, c0:c1]
        gy_sub = self.gy[r0:r1, c0:c1]

        dx = gx_sub[..., None] - sx[None, None, :]
        dy = gy_sub[..., None] - sy[None, None, :]
        dist_sq = dx * dx + dy * dy
        idx = np.argmin(dist_sq, axis=-1)
        min_dist = np.sqrt(np.take_along_axis(dist_sq, idx[..., None], axis=-1)[..., 0])

        best_t = ts[idx, 0]
        best_depth = depth[idx]

        # Broad lanceolate leaf: wide from base through mid, tapering smoothly to tip
        world_w = leaf.max_width * (0.52 + 0.62 * np.sin(math.pi * (best_t ** 0.58))) * (1.0 - 0.88 * (best_t ** 1.65))
        world_w = np.maximum(0.0, world_w)
        screen_w = (world_w / best_depth) * self.cam.focal
        mask = (best_t > 0.01) & (best_t < 0.99) & (min_dist <= screen_w)
        if not np.any(mask):
            return

        tan_x = np.gradient(sx)
        tan_y = np.gradient(sy)
        tlen = np.hypot(tan_x, tan_y) + 1e-8
        tx, ty = tan_x[idx] / tlen[idx], tan_y[idx] / tlen[idx]
        best_dx = np.take_along_axis(dx, idx[..., None], axis=-1)[..., 0]
        best_dy = np.take_along_axis(dy, idx[..., None], axis=-1)[..., 0]
        signed_d = np.where(tx * best_dy - ty * best_dx >= 0.0, min_dist, -min_dist)

        norm_w = np.clip(signed_d / (screen_w + 1e-6), -1.0, 1.0)
        nx = np.sign(norm_w) * 0.45 + norm_w * 0.32
        ny = (best_t - 0.5) * 0.35
        nz = np.sqrt(np.maximum(0.1, 1.0 - nx * nx - ny * ny))
        nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
        ndotl = np.maximum(0.0, (nx * light_dir[0] + ny * light_dir[1] + nz * light_dir[2]) / nlen)

        vein = 0.06 * np.sin(norm_w * 14.0)
        center_rib = np.exp(-((norm_w * 4.5) ** 2)) * 0.22

        fog = depth_fog_factor(best_depth, d_near=3.35, rate=0.32) * (0.45 + 0.55 * smoothstep(0.0, 0.18, best_t))
        lum = np.clip((0.18 + leaf.bright_bias + 0.54 * ndotl + center_rib + vein) * fog, 0.05, 0.94)
        rgb = BG_RGB + (shade_green_3stop(lum) - BG_RGB) * fog[..., None]

        z_sub = self.z_buf[r0:r1, c0:c1]
        update = mask & (best_depth < z_sub)
        z_sub[update] = best_depth[update]
        self.rgb_buf[r0:r1, c0:c1][update] = rgb[update]
        self.lum_buf[r0:r1, c0:c1][update] = lum[update]

    def _draw_tulip_bud(
        self,
        spec: TulipSpec3D,
        sway_x: float,
        sway_y: float,
        t_anim: float,
        light_dir: np.ndarray,
    ) -> None:
        # Subtle head tilt oscillation from wind
        tx_deg = spec.tilt_x_deg + sway_y * 16.0
        ty_deg = spec.tilt_y_deg + sway_x * 22.0
        rot_m = _rotation_matrix_xy(tx_deg, ty_deg)
        origin = np.array(spec.tip_xyz, dtype=np.float32) + np.array([sway_x, sway_y, 0.0], dtype=np.float32)

        # Plump rounded goblet matching reference: wide U-bottom, 3 scalloped upper lobes
        bud_h = 0.31 * spec.scale
        bud_r = 0.178 * spec.scale
        uu, vv = self.uu, self.vv

        # Shimmer pulse rippling gently across petals
        shimmer = 0.045 * np.sin(t_anim * 2.0 + spec.sway_phase + vv * 5.0 + uu * 3.0)

        # 6 concave overlapping petals: taller inner 3 + slightly lower cupping outer 3
        # Creates the characteristic 3-lobed scalloped tulip crown & dark petal crevices
        whorl = [
            (0.0 + spec.rot_offset_deg, 0.86, 1.07, 62.0, 0.00),
            (120.0 + spec.rot_offset_deg, 0.86, 1.07, 62.0, 0.00),
            (240.0 + spec.rot_offset_deg, 0.86, 1.07, 62.0, 0.00),
            (60.0 + spec.rot_offset_deg, 1.02, 0.90, 68.0, 0.06),
            (180.0 + spec.rot_offset_deg, 1.02, 0.90, 68.0, 0.06),
            (300.0 + spec.rot_offset_deg, 1.02, 0.90, 68.0, 0.06),
        ]

        for phi_deg, r_mult, h_mult, span_deg, flare_extra in whorl:
            phi0 = math.radians(phi_deg)
            half_span = math.radians(span_deg)
            angle = phi0 + uu * half_span * self.w_prof

            # Wide rounded U-bottom immediately above the stem gap, curving gently inward at top tips
            inward_cup = -0.18 * (vv ** 2.2)
            open_flare = (spec.openness + flare_extra) * (vv ** 1.45) * 0.22
            bowl_r = bud_r * r_mult * (0.44 + 0.74 * (np.sin(math.pi * 0.52 * vv) ** 0.55) + open_flare + inward_cup)
            petal_r = bowl_r * (1.0 - 0.12 * (uu * uu))

            lx = petal_r * np.cos(angle)
            ly = petal_r * np.sin(angle)
            lz = bud_h * h_mult * (vv ** 0.88)

            pts_local = np.stack([lx, ly, lz], axis=-1)
            du_vec = np.gradient(pts_local, axis=1)
            dv_vec = np.gradient(pts_local, axis=0)
            n_local = np.cross(du_vec, dv_vec)
            n_local /= np.linalg.norm(n_local, axis=-1, keepdims=True) + 1e-8

            pts_world = pts_local @ rot_m.T + origin
            n_world = n_local @ rot_m.T

            # Double-sided shading: dark inner cavity vs lit outer cup
            ndotv = np.sum(n_world * self.cam.view_dir, axis=-1)
            is_inner = ndotv < 0.0
            n_eff = np.where(is_inner[..., None], -n_world, n_world)

            ndotl = np.maximum(0.0, np.sum(n_eff * light_dir, axis=-1))

            # Fresnel rim light at grazing angles & petal tips (avoid burned flat white center)
            fresnel = (1.0 - np.abs(ndotv)) ** 2.4
            rim_hl = fresnel * smoothstep(0.35, 0.98, vv) * 0.48
            tip_edge = smoothstep(0.84, 1.0, vv) * 0.20

            # Richer velvet base on outer cup so lower belly stays lush dusty rose
            inner_cavity = np.where(is_inner, 0.10 + 0.22 * (vv ** 1.3), 0.22)
            lum = np.clip(
                (inner_cavity + 0.52 * ndotl + rim_hl + tip_edge + 0.04 * self.vein_pattern + shimmer)
                * self.edge_crevice,
                0.04,
                0.96,
            )

            rgb = shade_pink_5stop(lum, hue_shift=spec.hue_shift)
            sx, sy, depth = self.cam.project(pts_world)
            fog = depth_fog_factor(depth, d_near=3.45, rate=0.30)
            rgb = BG_RGB + (rgb - BG_RGB) * fog[..., None]
            lum = lum * fog

            self._splat_zbuf(sx, sy, depth, rgb, lum)

        # Olive-yellow pistil / stamen accent deep inside the dark open bowl
        ang_p = np.linspace(0.0, 2.0 * math.pi, 18, dtype=np.float32)
        rad_p = np.linspace(0.0, bud_r * 0.28, 6, dtype=np.float32)
        aa, rr = np.meshgrid(ang_p, rad_p)
        pistil_local = np.stack([
            rr * np.cos(aa),
            rr * np.sin(aa),
            np.full_like(rr, bud_h * 0.46) + 0.03 * (1.0 - rr / (bud_r * 0.28 + 1e-6)),
        ], axis=-1)
        pistil_world = pistil_local @ rot_m.T + origin
        psx, psy, pdepth = self.cam.project(pistil_world)
        t_p = 1.0 - (rr / (bud_r * 0.28 + 1e-6))
        p_rgb = PISTIL_DARK * (1.0 - t_p[..., None]) + PISTIL_LIGHT * t_p[..., None]
        p_lum = 0.62 + 0.28 * t_p
        self._splat_zbuf(psx, psy, pdepth, p_rgb, p_lum)

    def render_frame(self, t_anim: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
        """Renders one animated 3D frame, returning (lum_grid, rgb_grid)."""
        self.rgb_buf[:] = BG_RGB
        self.lum_buf[:] = 0.0
        self.z_buf[:] = 1e6

        # Upper-front-left directional light so tulip bellies & petals catch soft velvet highlights
        light_dir = np.array([-0.38, 0.68, 0.63], dtype=np.float32)
        light_dir /= np.linalg.norm(light_dir)

        # Compute per-tulip organic wind sway once
        sways = [
            (
                spec.sway_amp * math.sin(t_anim * spec.sway_freq + spec.sway_phase),
                spec.sway_amp * 0.55 * math.cos(t_anim * spec.sway_freq * 0.85 + spec.sway_phase),
            )
            for spec in BOUQUET_3D
        ]

        for spec, (sx, sy) in zip(BOUQUET_3D, sways):
            self._draw_stem(spec, sx, sy, light_dir)

        for leaf in LEAVES_3D:
            self._draw_leaf(leaf, t_anim, light_dir)

        for spec, (sx, sy) in zip(BOUQUET_3D, sways):
            self._draw_tulip_bud(spec, sx, sy, t_anim, light_dir)

        return self.lum_buf, np.clip(self.rgb_buf, 0.0, 255.0)


# ---------------------------------------------------------------------------
# Fast Glyph Atlas & Pygame-CE 30-60 FPS Renderer
# ---------------------------------------------------------------------------

def _find_monospace_font(size: int) -> pygame.font.Font:
    candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/lucon.ttf",
        "C:/Windows/Fonts/cour.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, size)
            except OSError:
                continue
    return pygame.font.SysFont("consolas", size) or pygame.font.Font(None, size)


def build_glyph_atlas(ramp: str, font_size: int = 10) -> Tuple[np.ndarray, int, int]:
    """
    Pre-renders each character in `ramp` into a tightly packed (char_w, char_h)
    uint16 fixed-point alpha mask [0..256] in (W, H) orientation for fast
    zero-transpose NumPy frame assembly.
    """
    font = _find_monospace_font(font_size)
    char_w = max(6, int(round(font_size * 0.68)))
    char_h = max(9, int(round(font_size * 1.05)))

    masks = np.zeros((len(ramp), char_w, char_h), dtype=np.uint16)
    for i, ch in enumerate(ramp):
        if ch == " ":
            continue
        surf = font.render(ch, True, (255, 255, 255), (0, 0, 0))
        sw, sh = surf.get_size()
        arr = pygame.surfarray.array3d(surf).astype(np.float32) / 255.0
        # Grayscale luminance in (sw, sh) orientation
        g = arr.mean(axis=2)
        ox = max(0, (char_w - sw) // 2)
        oy = max(0, (char_h - sh) // 2)
        cw = min(sw, char_w - ox)
        ch_fit = min(sh, char_h - oy)
        sx0 = max(0, (sw - char_w) // 2)
        sy0 = max(0, (sh - char_h) // 2)
        masks[i, ox:ox + cw, oy:oy + ch_fit] = np.clip(g[sx0:sx0 + cw, sy0:sy0 + ch_fit] * 256.0, 0, 256).astype(np.uint16)

    return masks, char_w, char_h


class FastAsciiCompositor:
    """Reusable buffer compositor: only shades non-background cells for 30-60 FPS."""

    def __init__(self, cols: int, rows: int, char_w: int, char_h: int) -> None:
        self.cols = cols
        self.rows = rows
        self.cw = char_w
        self.ch = char_h
        self.bg_u8 = BG_RGB.astype(np.uint8)
        self.bg_u16 = BG_RGB.astype(np.uint16)[None, None, None, :]
        self.buf = np.empty((cols, rows, char_w, char_h, 3), dtype=np.uint8)

    def compose(
        self,
        lum_grid: np.ndarray,
        rgb_grid: np.ndarray,
        glyph_masks: np.ndarray,
    ) -> np.ndarray:
        ramp_len = glyph_masks.shape[0]
        # Dense character distribution: keep mid-to-bright surfaces solid (@ # M W H X S 5 3)
        shaped_lum = np.power(np.clip(lum_grid, 0.0, 1.0), 0.86)
        char_idx = np.clip((shaped_lum * (ramp_len - 1)).astype(np.int32), 0, ramp_len - 1)
        active = (lum_grid >= 0.03) & (char_idx > 0)

        self.buf[:] = self.bg_u8
        active_t = active.T
        if np.any(active_t):
            idx_a = char_idx.T[active_t]
            fg_a = rgb_grid.transpose(1, 0, 2)[active_t].astype(np.uint16)[:, None, None, :]
            m = glyph_masks[idx_a][..., None]
            inv_m = 256 - m
            self.buf[active_t] = ((m * fg_a + inv_m * self.bg_u16) >> 8).astype(np.uint8)

        return self.buf.transpose(0, 2, 1, 3, 4).reshape(self.cols * self.cw, self.rows * self.ch, 3)


def compose_ascii_pixels(
    lum_grid: np.ndarray,
    rgb_grid: np.ndarray,
    glyph_masks: np.ndarray,
) -> np.ndarray:
    """Convenience wrapper for single-frame calls."""
    rows, cols = lum_grid.shape
    _, cw, ch = glyph_masks.shape
    return FastAsciiCompositor(cols, rows, cw, ch).compose(lum_grid, rgb_grid, glyph_masks)


def run_pygame_app(
    cols: int = 128,
    rows: int = 136,
    font_size: int = 9,
    charset_name: str = "shader",
) -> None:
    pygame.init()
    pygame.display.set_caption("Pink Tulip Cluster 3D - Dense Glowing ASCII Shader")

    charset_keys = list(CHARSETS.keys())
    charset_idx = charset_keys.index(charset_name) if charset_name in charset_keys else 0

    masks, char_w, char_h = build_glyph_atlas(CHARSETS[charset_keys[charset_idx]], font_size=font_size)
    art_w = cols * char_w
    art_h = rows * char_h
    pad_x, pad_top, pad_bottom = 16, 16, 0
    win_w = art_w + pad_x * 2
    win_h = art_h + pad_top + pad_bottom

    # Fit nicely to desktop resolution if needed
    info = pygame.display.Info()
    max_w = int(info.current_w * 0.94) if info.current_w > 0 else win_w
    max_h = int(info.current_h * 0.90) if info.current_h > 0 else win_h
    scale = min(1.0, max_w / win_w, max_h / win_h)
    disp_w, disp_h = int(win_w * scale), int(win_h * scale)

    screen = pygame.display.set_mode((disp_w, disp_h))
    main_surf = pygame.Surface((art_w, art_h))
    bloom_small_size = (max(64, art_w // 4), max(64, art_h // 4))

    renderer = TulipSceneRenderer(cols=cols, rows=rows, char_aspect=char_w / float(char_h))
    compositor = FastAsciiCompositor(cols=cols, rows=rows, char_w=char_w, char_h=char_h)
    hud_font = pygame.font.SysFont("consolas", 13) or pygame.font.Font(None, 15)

    clock = pygame.time.Clock()
    running = True
    paused = False
    glow_enabled = True
    t_anim = 0.0
    status_msg = ""
    status_timer = 0.0

    while running:
        dt = clock.tick(60) / 1000.0
        if not paused:
            t_anim += dt
        if status_timer > 0.0:
            status_timer = max(0.0, status_timer - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                    status_msg = "Paused" if paused else "Playing"
                    status_timer = 1.5
                elif event.key == pygame.K_g:
                    glow_enabled = not glow_enabled
                    status_msg = f"Glow: {'ON' if glow_enabled else 'OFF'}"
                    status_timer = 1.8
                elif event.key == pygame.K_c:
                    charset_idx = (charset_idx + 1) % len(charset_keys)
                    cs = charset_keys[charset_idx]
                    masks, char_w, char_h = build_glyph_atlas(CHARSETS[cs], font_size=font_size)
                    status_msg = f"Charset: {cs}"
                    status_timer = 1.8
                elif event.key == pygame.K_s:
                    out_file = "pink_tulip_cluster.png"
                    pygame.image.save(screen, out_file)
                    status_msg = f"Saved: {out_file}"
                    status_timer = 2.5

        lum_grid, rgb_grid = renderer.render_frame(t_anim)
        pixels_wh3 = compositor.compose(lum_grid, rgb_grid, masks)
        pygame.surfarray.blit_array(main_surf, pixels_wh3)

        # Composite onto display (with fast downscale->upscale BLEND_RGB_ADD bloom ~35%)
        screen.fill((int(BG_RGB[0]), int(BG_RGB[1]), int(BG_RGB[2])))

        if scale < 1.0:
            target_surf = pygame.transform.smoothscale(main_surf, (int(art_w * scale), int(art_h * scale)))
        else:
            target_surf = main_surf

        dx_off = int(pad_x * scale)
        dy_off = int(pad_top * scale)
        screen.blit(target_surf, (dx_off, dy_off))

        if glow_enabled:
            bloom_small = pygame.transform.smoothscale(target_surf, bloom_small_size)
            bloom_up = pygame.transform.smoothscale(bloom_small, target_surf.get_size())
            bloom_up.set_alpha(48)  # Subtle velvety sheen without neon washout
            screen.blit(bloom_up, (dx_off, dy_off), special_flags=pygame.BLEND_RGB_ADD)

        fps = clock.get_fps()
        hint = f"FPS: {fps:4.1f}  |  [SPACE] Pause  [G] Glow  [C] Charset  [S] Save PNG  [ESC] Quit"
        if status_timer > 0.0 and status_msg:
            hint = f"{status_msg}  |  {hint}"
        hud = hud_font.render(hint, True, (115, 130, 155))
        screen.blit(hud, (14, disp_h - 20))

        pygame.display.flip()

    pygame.quit()


# ---------------------------------------------------------------------------
# Headless PNG / Terminal Helpers
# ---------------------------------------------------------------------------

def save_static_png(
    output_path: str,
    cols: int = 128,
    rows: int = 136,
    font_size: int = 9,
    charset_name: str = "shader",
) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    masks, char_w, char_h = build_glyph_atlas(CHARSETS[charset_name], font_size=font_size)
    art_w, art_h = cols * char_w, rows * char_h
    main_surf = pygame.Surface((art_w, art_h))

    renderer = TulipSceneRenderer(cols=cols, rows=rows, char_aspect=char_w / float(char_h))
    lum_grid, rgb_grid = renderer.render_frame(0.0)
    pixels_wh3 = compose_ascii_pixels(lum_grid, rgb_grid, masks)
    pygame.surfarray.blit_array(main_surf, pixels_wh3)

    out_surf = pygame.Surface((art_w + 32, art_h + 16))
    out_surf.fill((int(BG_RGB[0]), int(BG_RGB[1]), int(BG_RGB[2])))
    out_surf.blit(main_surf, (16, 16))

    bloom_small = pygame.transform.smoothscale(main_surf, (max(64, art_w // 4), max(64, art_h // 4)))
    bloom_up = pygame.transform.smoothscale(bloom_small, (art_w, art_h))
    bloom_up.set_alpha(48)
    out_surf.blit(bloom_up, (16, 16), special_flags=pygame.BLEND_RGB_ADD)

    pygame.image.save(out_surf, output_path)
    pygame.quit()


def print_ansi_truecolor(
    cols: int = 120,
    rows: int = 56,
    charset_name: str = "shader",
) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ramp = CHARSETS[charset_name]
    renderer = TulipSceneRenderer(cols=cols, rows=rows, char_aspect=0.52)
    lum_grid, rgb_grid = renderer.render_frame(0.0)

    char_idx = np.clip((lum_grid * (len(ramp) - 1)).astype(np.int32), 0, len(ramp) - 1)
    char_idx[lum_grid < 0.03] = 0

    bg_esc = f"\x1b[48;2;{int(BG_RGB[0])};{int(BG_RGB[1])};{int(BG_RGB[2])}m"
    reset = "\x1b[0m"
    out_lines: list[str] = []

    for r in range(rows):
        parts = [bg_esc]
        prev_fg = None
        for c in range(cols):
            idx = int(char_idx[r, c])
            if idx == 0:
                parts.append(" ")
                continue
            fg = (int(rgb_grid[r, c, 0]), int(rgb_grid[r, c, 1]), int(rgb_grid[r, c, 2]))
            if fg != prev_fg:
                parts.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                prev_fg = fg
            parts.append(ramp[idx])
        parts.append(reset)
        out_lines.append("".join(parts))

    sys.stdout.write("\n".join(out_lines) + "\n")
    sys.stdout.flush()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="3D Colored ASCII Art: Pink Tulip Bouquet (60° High-Angle, 30-60 FPS)"
    )
    parser.add_argument("--cols", type=int, default=128, help="ASCII grid width (default: 128)")
    parser.add_argument("--rows", type=int, default=136, help="ASCII grid height (default: 136)")
    parser.add_argument("--font-size", type=int, default=9, help="Monospace font size in px (default: 9)")
    parser.add_argument(
        "--charset",
        choices=list(CHARSETS.keys()),
        default="shader",
        help="ASCII character density ramp",
    )
    parser.add_argument("--save", type=str, default="", help="Save high-res PNG and exit")
    parser.add_argument("--terminal", action="store_true", help="Print ANSI TrueColor to terminal and exit")
    args = parser.parse_args()

    if args.save:
        save_static_png(args.save, cols=args.cols, rows=args.rows, font_size=args.font_size, charset_name=args.charset)
        print(f"Saved high-resolution ASCII art to: {args.save}")
    elif args.terminal:
        print_ansi_truecolor(cols=min(args.cols, 130), rows=min(args.rows, 60), charset_name=args.charset)
    else:
        run_pygame_app(cols=args.cols, rows=args.rows, font_size=args.font_size, charset_name=args.charset)


if __name__ == "__main__":
    main()
