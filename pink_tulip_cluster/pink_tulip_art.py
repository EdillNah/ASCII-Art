#!/usr/bin/env python3
"""
Animated Colored ASCII Art from Blueprint (tulip_referensi.jpeg)
================================================================
Uses `tulip_referensi.jpeg` as a pre-processed anti-moire density/color
blueprint to render a 60 FPS Colored ASCII Art bouquet with:
  - Pillow MaxFilter + subtle GaussianBlur bridging + LANCZOS downsampling (105x125)
  - Exact color preservation matching `tulip_referensi.jpeg`
  - Material-aware classification: Pink/Rose petals vs Sage/Olive foliage
  - Anchored organic wind sway + subtle living highlight shimmer + minimal crisp glow
  - Quantized (char, rgb) -> pygame.Surface glyph cache + Surface.blits()

Usage:
  python pink_tulip_art.py                # Launch 60 FPS pygame-ce window
  python pink_tulip_art.py --save out.png # Export single frame PNG
"""

from __future__ import annotations

import argparse
import math
import os
from typing import Dict, Tuple

import numpy as np
import pygame
from PIL import Image, ImageFilter

# ---------------------------------------------------------------------------
# Constants & Material Charsets
# ---------------------------------------------------------------------------

BG_COLOR = (4, 4, 6)  # #040406 - Pure clean deep black

PETAL_CHARS = " .:-=+xS539HMGQ8B%#@"
FOLIAGE_CHARS = " .:+x35SHMXW"

MAT_EMPTY = 0
MAT_PETAL = 1
MAT_FOLIAGE = 2

DEFAULT_COLS = 105
DEFAULT_ROWS = 125
CANVAS_W = 840
CANVAS_H = 1080


# ---------------------------------------------------------------------------
# 1. Anti-Moire Pre-Processing & Material Classification
# ---------------------------------------------------------------------------

def resolve_reference_path(path: str = "") -> str:
    """Finds the reference blueprint image in the project folder."""
    candidates = [path] if path else ["tulip_referensi.jpeg", "tulip_ref.jpeg"]
    script_dir = os.path.dirname(os.path.abspath(__file__))
    for cand in candidates:
        if not cand:
            continue
        if os.path.exists(cand):
            return cand
        joined = os.path.join(script_dir, cand)
        if os.path.exists(joined):
            return joined
    raise FileNotFoundError(
        f"Reference image not found. Checked: {', '.join(c for c in candidates if c)}"
    )


def build_blueprint_grid(
    image_path: str,
    cols: int = DEFAULT_COLS,
    rows: int = DEFAULT_ROWS,
    blur_radius: float = 1.8,
    lum_threshold: float = 18.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Pre-processes `tulip_referensi.jpeg` to eliminate moire gaps between the
    source ASCII letters while preserving its exact original colors.
    """
    img = Image.open(image_path).convert("RGB")

    # Bridge character gaps with MaxFilter(5) + light GaussianBlur(1.8)
    # so the true stroke RGB colors of `tulip_referensi.jpeg` are preserved.
    bridged = img.filter(ImageFilter.MaxFilter(size=5))
    smoothed = bridged.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    # Downsample with LANCZOS to target ASCII grid (105 x 125)
    resized = smoothed.resize((cols, rows), Image.Resampling.LANCZOS)
    raw_rgb = np.asarray(resized, dtype=np.float32)

    raw_lum = (
        0.299 * raw_rgb[..., 0]
        + 0.587 * raw_rgb[..., 1]
        + 0.114 * raw_rgb[..., 2]
    )

    active_mask = raw_lum >= lum_threshold

    r = raw_rgb[..., 0]
    g = raw_rgb[..., 1]

    # Material classification per cell
    is_petal = active_mask & (r > g * 1.15) & (r > 40.0)
    is_foliage = active_mask & (~is_petal)

    mat_grid = np.zeros((rows, cols), dtype=np.uint8)
    mat_grid[is_petal] = MAT_PETAL
    mat_grid[is_foliage] = MAT_FOLIAGE

    # Preserve exact RGB colors from `tulip_referensi.jpeg`
    exact_rgb = np.clip(raw_rgb, 0.0, 255.0)

    # Normalized luminance [0..1] for character density mapping & depth ordering
    max_lum = max(float(np.percentile(raw_lum[active_mask], 99.5)) if np.any(active_mask) else 255.0, 1.0)
    lum_norm = np.clip((raw_lum - lum_threshold) / (max_lum - lum_threshold + 1e-6), 0.0, 1.0)
    lum_norm[~active_mask] = 0.0

    # Depth ordering for back-to-front draw during wind sway
    row_norm = np.linspace(0.0, 1.0, rows, dtype=np.float32)[:, None]
    z_grid = np.full((rows, cols), 0.2, dtype=np.float32)
    z_foliage = 0.24 + 0.34 * lum_norm + 0.14 * (1.0 - row_norm)
    z_petal = 0.52 + 0.38 * lum_norm + 0.10 * np.clip((row_norm - 0.15) / 0.55, 0.0, 1.0)
    z_grid[is_foliage] = np.clip(z_foliage[is_foliage], 0.2, 0.72)
    z_grid[is_petal] = np.clip(z_petal[is_petal], 0.45, 1.0)

    return active_mask, mat_grid, exact_rgb, lum_norm, z_grid


# ---------------------------------------------------------------------------
# 2. Quantized Glyph Cache (60 FPS Renderer)
# ---------------------------------------------------------------------------

def _load_crisp_font(font_size: int) -> pygame.font.Font:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/courbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, font_size)
            except OSError:
                continue
    return pygame.font.SysFont("consolas", font_size, bold=True) or pygame.font.Font(None, font_size)


class GlyphCache:
    """Caches (char, quantized_rgb) -> pygame.Surface for 60 FPS blitting."""

    def __init__(self, font_size: int = 8, quant_step: int = 8) -> None:
        self.font = _load_crisp_font(font_size)
        self.quant_step = quant_step
        self.cache: Dict[Tuple[str, Tuple[int, int, int]], pygame.Surface] = {}

    def get(self, ch: str, r: int, g: int, b: int) -> pygame.Surface:
        q = self.quant_step
        qr = min(255, (r // q) * q)
        qg = min(255, (g // q) * q)
        qb = min(255, (b // q) * q)
        key = (ch, (qr, qg, qb))
        surf = self.cache.get(key)
        if surf is None:
            surf = self.font.render(ch, True, (qr, qg, qb), BG_COLOR)
            if pygame.display.get_surface() is not None:
                surf = surf.convert()
            self.cache[key] = surf
        return surf


# ---------------------------------------------------------------------------
# 3. Animated 2.5D Scene Controller
# ---------------------------------------------------------------------------

class TulipBlueprintAnimator:
    """Renders the pre-processed blueprint with wind sway, shimmer, and parallax."""

    def __init__(
        self,
        image_path: str,
        cols: int = DEFAULT_COLS,
        rows: int = DEFAULT_ROWS,
        font_size: int = 8,
    ) -> None:
        self.cols = cols
        self.rows = rows

        # Fit 105 x 125 grid cleanly on 840 x 1080 portrait canvas
        self.cell_w = 7
        self.cell_h = 8
        self.pad_x = (CANVAS_W - cols * self.cell_w) // 2
        self.pad_y = (CANVAS_H - rows * self.cell_h) // 2

        active_mask, mat_grid, rgb_grid, lum_norm, z_grid = build_blueprint_grid(
            image_path, cols=cols, rows=rows
        )

        # Pre-extract only active cells as compact 1D NumPy arrays for 60 FPS
        ar, ac = np.nonzero(active_mask)
        self.n_active = int(ar.size)
        self.r_arr = ar.astype(np.float32)
        self.c_arr = ac.astype(np.float32)
        self.mat_arr = mat_grid[ar, ac]
        self.rgb_arr = rgb_grid[ar, ac]          # (N, 3) float32
        self.lum_arr = lum_norm[ar, ac]          # (N,) float32
        self.z_arr = z_grid[ar, ac]              # (N,) float32

        # Base screen coordinates
        self.base_x = self.pad_x + self.c_arr * self.cell_w
        self.base_y = self.pad_y + self.r_arr * self.cell_h

        # Anchored wind weights: row > 85% anchored (weight = 0.0)
        anchor_row = 0.85 * rows
        raw_w = np.clip(1.0 - self.r_arr / anchor_row, 0.0, 1.0)
        self.wind_weight = np.where(self.r_arr > anchor_row, 0.0, raw_w ** 1.7)

        # Base charset indices
        self.is_petal = self.mat_arr == MAT_PETAL
        self.is_petal_hl = self.is_petal & (self.lum_arr > 0.58)
        self.p_len = len(PETAL_CHARS)
        self.f_len = len(FOLIAGE_CHARS)

        self.base_idx = np.where(
            self.is_petal,
            np.clip(np.rint(self.lum_arr * (self.p_len - 1)).astype(np.int32), 1, self.p_len - 1),
            np.clip(np.rint(self.lum_arr * (self.f_len - 1)).astype(np.int32), 1, self.f_len - 1),
        )

        # Precompute phase arguments for vectorized wind & shimmer
        self.phase_x1 = self.c_arr * 0.035
        self.phase_x2 = self.r_arr * 0.020
        self.phase_y = self.c_arr * 0.030
        self.shimmer_phase = -self.r_arr * 0.08 + self.c_arr * 0.06

        # Sort back-to-front by z so front petals draw over back stems/leaves during sway/parallax
        order = np.argsort(self.z_arr, kind="mergesort")
        self.r_arr = self.r_arr[order]
        self.c_arr = self.c_arr[order]
        self.mat_arr = self.mat_arr[order]
        self.rgb_arr = self.rgb_arr[order]
        self.lum_arr = self.lum_arr[order]
        self.z_arr = self.z_arr[order]
        self.base_x = self.base_x[order]
        self.base_y = self.base_y[order]
        self.wind_weight = self.wind_weight[order]
        self.is_petal = self.is_petal[order]
        self.is_petal_hl = self.is_petal_hl[order]
        self.base_idx = self.base_idx[order]
        self.phase_x1 = self.phase_x1[order]
        self.phase_x2 = self.phase_x2[order]
        self.phase_y = self.phase_y[order]
        self.shimmer_phase = self.shimmer_phase[order]

        self.glyphs = GlyphCache(font_size=font_size, quant_step=4)

    def render_to_surface(
        self,
        main_surf: pygame.Surface,
        t: float,
    ) -> None:
        main_surf.fill(BG_COLOR)
        if self.n_active == 0:
            return

        # Anchored multi-frequency wind sway (no mouse parallax)
        sway_x = (
            np.sin(t * 1.4 + self.phase_x1) * 6.0
            + np.sin(t * 2.7 + self.phase_x2) * 2.0
        ) * self.wind_weight
        sway_y = np.cos(t * 1.1 + self.phase_y) * 1.8 * self.wind_weight

        px = np.rint(self.base_x + sway_x).astype(np.int32)
        py = np.rint(self.base_y + sway_y).astype(np.int32)

        # Subtle living shimmer (±5% brightness, -1/0/+1 char shift on highlights)
        pulse = np.sin(t * 2.0 + self.shimmer_phase)
        bright_mod = (1.0 + 0.05 * pulse)[:, None]
        rgb_mod = np.clip(self.rgb_arr * bright_mod, 0.0, 255.0).astype(np.int32)

        # Dynamic -1, 0, +1 index shift on petal highlights
        char_shift = np.where(self.is_petal_hl, np.rint(pulse).astype(np.int32), 0)
        dyn_idx = self.base_idx + char_shift
        dyn_idx = np.where(
            self.is_petal,
            np.clip(dyn_idx, 1, self.p_len - 1),
            np.clip(dyn_idx, 1, self.f_len - 1),
        )

        # Assemble blit list using cached (char, quantized_rgb) surfaces
        get_glyph = self.glyphs.get
        p_chars = PETAL_CHARS
        f_chars = FOLIAGE_CHARS

        px_list = px.tolist()
        py_list = py.tolist()
        idx_list = dyn_idx.tolist()
        pet_list = self.is_petal.tolist()
        r_list = rgb_mod[:, 0].tolist()
        g_list = rgb_mod[:, 1].tolist()
        b_list = rgb_mod[:, 2].tolist()

        blit_list = [
            (
                get_glyph(p_chars[idx] if is_p else f_chars[idx], rr, gg, bb),
                (x, y),
            )
            for x, y, idx, is_p, rr, gg, bb in zip(
                px_list, py_list, idx_list, pet_list, r_list, g_list, b_list
            )
        ]

        main_surf.blits(blit_list, doreturn=False)


# ---------------------------------------------------------------------------
# 4. Pygame-CE Application & PNG Export
# ---------------------------------------------------------------------------

def run_app(image_path: str = "", font_size: int = 8) -> None:
    ref_path = resolve_reference_path(image_path)
    pygame.init()
    pygame.display.set_caption("Pink Tulip Bouquet - Animated Colored ASCII Art")

    # Fit portrait 840x1080 nicely on current screen while keeping resizable
    info = pygame.display.Info()
    max_h = int(info.current_h * 0.90) if info.current_h > 0 else CANVAS_H
    if max_h < CANVAS_H:
        scale = max_h / float(CANVAS_H)
        win_w, win_h = int(CANVAS_W * scale), int(CANVAS_H * scale)
    else:
        win_w, win_h = CANVAS_W, CANVAS_H

    screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    main_surface = pygame.Surface((CANVAS_W, CANVAS_H)).convert()
    hud_font = pygame.font.SysFont("consolas", 13) or pygame.font.Font(None, 15)

    animator = TulipBlueprintAnimator(ref_path, cols=DEFAULT_COLS, rows=DEFAULT_ROWS, font_size=font_size)

    clock = pygame.time.Clock()
    running = True
    paused = False
    glow_enabled = True
    t = 0.0
    status_msg = ""
    status_timer = 0.0

    bloom_size = (CANVAS_W // 4, CANVAS_H // 4)

    while running:
        dt = clock.tick(60) / 1000.0
        if not paused:
            t += dt
        if status_timer > 0.0:
            status_timer = max(0.0, status_timer - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((max(360, event.w), max(460, event.h)), pygame.RESIZABLE)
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
                    status_timer = 1.5
                elif event.key == pygame.K_s:
                    pygame.image.save(main_surface, "pink_tulip_cluster.png")
                    status_msg = "Saved: pink_tulip_cluster.png"
                    status_timer = 2.0

        animator.render_to_surface(main_surface, t)

        if glow_enabled:
            # Minimal glow (~7% alpha) so ASCII glyphs remain razor-sharp and clear
            bloom_small = pygame.transform.smoothscale(main_surface, bloom_size)
            bloom_up = pygame.transform.smoothscale(bloom_small, (CANVAS_W, CANVAS_H))
            bloom_up.set_alpha(18)
            main_surface.blit(bloom_up, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        # Aspect-preserving blit into resizable window
        sw, sh = screen.get_size()
        screen.fill(BG_COLOR)
        fit_scale = min(sw / float(CANVAS_W), sh / float(CANVAS_H))
        tw, th = int(CANVAS_W * fit_scale), int(CANVAS_H * fit_scale)
        ox, oy = (sw - tw) // 2, (sh - th) // 2

        if tw == CANVAS_W and th == CANVAS_H:
            screen.blit(main_surface, (ox, oy))
        else:
            screen.blit(pygame.transform.smoothscale(main_surface, (tw, th)), (ox, oy))

        fps = clock.get_fps()
        hint = f"FPS: {fps:4.1f} | Cache: {len(animator.glyphs.cache)} | [SPACE] Pause [G] Glow [S] Save [ESC] Quit"
        if status_timer > 0.0 and status_msg:
            hint = f"{status_msg} | {hint}"
        hud = hud_font.render(hint, True, (105, 115, 135))
        screen.blit(hud, (12, sh - 20))

        pygame.display.flip()

    pygame.quit()


def save_png(output_path: str, image_path: str = "", font_size: int = 8) -> None:
    ref_path = resolve_reference_path(image_path)
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    main_surface = pygame.Surface((CANVAS_W, CANVAS_H))
    animator = TulipBlueprintAnimator(ref_path, cols=DEFAULT_COLS, rows=DEFAULT_ROWS, font_size=font_size)
    animator.render_to_surface(main_surface, t=0.0)

    bloom_small = pygame.transform.smoothscale(main_surface, (CANVAS_W // 4, CANVAS_H // 4))
    bloom_up = pygame.transform.smoothscale(bloom_small, (CANVAS_W, CANVAS_H))
    bloom_up.set_alpha(18)
    main_surface.blit(bloom_up, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    pygame.image.save(main_surface, output_path)
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Animated 2.5D Colored ASCII Art from tulip_referensi.jpeg")
    parser.add_argument("--ref", type=str, default="", help="Path to reference image (default: tulip_referensi.jpeg)")
    parser.add_argument("--save", type=str, default="", help="Save a 840x1080 PNG frame and exit")
    parser.add_argument("--font-size", type=int, default=8, help="Monospace font size in px (default: 8)")
    args = parser.parse_args()

    if args.save:
        save_png(args.save, image_path=args.ref, font_size=args.font_size)
        print(f"Saved 840x1080 ASCII art to: {args.save}")
    else:
        run_app(image_path=args.ref, font_size=args.font_size)


if __name__ == "__main__":
    main()
