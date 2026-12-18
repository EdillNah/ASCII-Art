#!/usr/bin/env python3
"""
Dense Bold Colored ASCII Art from Blueprint (tulip_referensi.jpeg)
==================================================================
Faithfully reconstructs `tulip_referensi.jpeg` into a dense, bold, animated
Colored ASCII Art bouquet in `pygame-ce` at 30-60 FPS:
  - Grid: 126 cols x 114 rows matching the 3:4 portrait aspect of tulip_referensi.jpeg
  - Font: 10px Bold Consolas (tightly packed 6x9 px cells, 1:1 integer pixel snapping)
  - Anti-moire bridging: MaxFilter(size=7) + GaussianBlur(radius=2.0) + LANCZOS
  - Full intact silhouette matching `tulip_referensi.jpeg` (no chopped petals)
  - Bold botanical colors (no blown-out white) + subtle crisp glow (alpha=20)
  - Gentle anchored wind sway (no mouse tracking) + subtle living shimmer

Usage:
  python pink_tulip_art.py                # Launch 1:1 crisp pygame-ce window
  python pink_tulip_art.py --save out.png # Export single 1:1 PNG
"""

from __future__ import annotations

import argparse
import os
from typing import Dict, Tuple

import numpy as np
import pygame
from PIL import Image, ImageFilter

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BG_COLOR = (4, 4, 6)  # #040406 - Pure clean black

# Smaller portrait window (646 x 814) keeping 126x114 flower grid & crisp 1:1 glyphs
DEFAULT_COLS = 126
DEFAULT_ROWS = 114
CELL_W = 5
CELL_H = 7
FONT_SIZE = 7

# Glow disabled by default so every petal contour and ASCII glyph stays razor-sharp
BLOOM_ENABLED = False
BLOOM_ALPHA = 18       # Optional subtle glow if toggled with [G]

BLUR_RADIUS = 2.0
LUM_THRESHOLD = 12.0   # Lower threshold so more edge/detail ASCII chars appear

# Gentle anchored wind sway
SWAY_AMP = 3.6

# Dense material-specific ASCII charsets (dark -> bright)
PETAL_CHARS = " .:+=*xS539HMGQ8B%#@"
FOLIAGE_CHARS = " .:+x35SHMXW"

# Highlight clamp on petals (rich pale blush, avoids blown-out pure white)
PETAL_MAX_RGB = np.array([245.0, 195.0, 212.0], dtype=np.float32)

MAT_EMPTY = 0
MAT_PETAL = 1
MAT_FOLIAGE = 2


# ---------------------------------------------------------------------------
# 1. Anti-Moire Pre-Processing & Exact Silhouette Reconstruction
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
    blur_radius: float = 0.8,
    lum_threshold: float = 14.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Samples `tulip_referensi.jpeg` per-cell using top-stroke averaging inside
    each grid patch (eliminating moire black gaps without smearing bright
    highlights into dark petal creases, preserving exact upper-flower lighting).
    """
    img = Image.open(image_path).convert("RGB")
    # Light 0.8px blur removes JPEG compression speckle while preserving exact stroke lighting
    clean_img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    # Sub-pixel patch grid: 12x16 samples per ASCII cell
    patch_w, patch_h = 12, 16
    sampled_img = clean_img.resize((cols * patch_w, rows * patch_h), Image.Resampling.LANCZOS)
    patches = (
        np.asarray(sampled_img, dtype=np.float32)
        .reshape(rows, patch_h, cols, patch_w, 3)
        .transpose(0, 2, 1, 3, 4)
        .reshape(rows, cols, patch_h * patch_w, 3)
    )

    p_lum = 0.299 * patches[..., 0] + 0.587 * patches[..., 1] + 0.114 * patches[..., 2]
    # Average the top 28% brightest pixels in each cell to capture true stroke color & lighting
    k_top = max(1, int((patch_h * patch_w) * 0.28))
    top_idx = np.argpartition(p_lum, -k_top, axis=2)[..., -k_top:]
    top_rgb = np.take_along_axis(patches, top_idx[..., None], axis=2)
    raw_rgb = top_rgb.mean(axis=2)

    raw_lum = (
        0.299 * raw_rgb[..., 0]
        + 0.587 * raw_rgb[..., 1]
        + 0.114 * raw_rgb[..., 2]
    )

    active_mask = raw_lum >= lum_threshold

    r = raw_rgb[..., 0]
    g = raw_rgb[..., 1]
    b = raw_rgb[..., 2]

    # Material classification: petals (including pale blush highlights) satisfy R >= G and B >= G*0.85
    is_petal = active_mask & (r >= g) & (b >= g * 0.85) & (r > 22.0)
    is_foliage = active_mask & (~is_petal)

    mat_grid = np.zeros((rows, cols), dtype=np.uint8)
    mat_grid[is_petal] = MAT_PETAL
    mat_grid[is_foliage] = MAT_FOLIAGE

    # Sharp, faithful botanical colors preserving the exact lighting of `tulip_referensi.jpeg`
    final_rgb = raw_rgb.copy()
    luma_vec = raw_lum[..., None]

    # S-curve contrast tuned to keep dark creases deep & highlights glowing without flattening
    luma_norm_c = np.clip(luma_vec / 215.0, 0.0, 1.0)
    contrast_gain = np.where(
        luma_norm_c < 0.42,
        0.88 + 0.32 * (luma_norm_c / 0.42),
        1.04 + 0.18 * ((luma_norm_c - 0.42) / 0.58),
    )

    # Petals: rich saturation (1.36x) + proportional blush cap
    p_sat = luma_vec + (raw_rgb - luma_vec) * 1.36
    p_contrasted = np.clip(p_sat * contrast_gain, 0.0, 255.0)
    p_scale = np.minimum(1.0, 245.0 / np.maximum(p_contrasted[..., 0:1], 1e-6))
    p_toned = np.minimum(
        p_contrasted * p_scale,
        np.array([245.0, 192.0, 210.0], dtype=np.float32)[None, None, :],
    )
    final_rgb[is_petal] = p_toned[is_petal]

    # Foliage: sharp separation between dark pine/olive shadows and vibrant sage/moss highlights
    f_sat = luma_vec + (raw_rgb - luma_vec) * 1.34
    f_contrasted = np.clip(f_sat * contrast_gain * 1.08, 0.0, 225.0)
    final_rgb[is_foliage] = f_contrasted[is_foliage]

    # Dense luminance mapping preserving exact lighting gradient on upper flowers
    f_lum = (
        0.299 * final_rgb[..., 0]
        + 0.587 * final_rgb[..., 1]
        + 0.114 * final_rgb[..., 2]
    )
    max_lum = max(float(np.percentile(f_lum[active_mask], 99.5)) if np.any(active_mask) else 225.0, 1.0)
    lum_linear = np.clip((f_lum - lum_threshold) / (max_lum - lum_threshold + 1e-6), 0.0, 1.0)
    lum_dense = np.power(lum_linear, 0.85)
    lum_dense[~active_mask] = 0.0

    # Depth ordering for back-to-front draw during wind sway
    row_norm = np.linspace(0.0, 1.0, rows, dtype=np.float32)[:, None]
    z_grid = np.full((rows, cols), 0.2, dtype=np.float32)
    z_foliage = 0.24 + 0.34 * lum_dense + 0.14 * (1.0 - row_norm)
    z_petal = 0.52 + 0.38 * lum_dense + 0.10 * np.clip((row_norm - 0.15) / 0.55, 0.0, 1.0)
    z_grid[is_foliage] = np.clip(z_foliage[is_foliage], 0.2, 0.72)
    z_grid[is_petal] = np.clip(z_petal[is_petal], 0.45, 1.0)

    return active_mask, mat_grid, final_rgb, lum_dense, z_grid


# ---------------------------------------------------------------------------
# 2. Bold Crisp Glyph Cache (10px Bold Consolas)
# ---------------------------------------------------------------------------

def _load_bold_font(font_size: int) -> pygame.font.Font:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf",   # Bold Consolas for thick, dense ASCII
        "C:/Windows/Fonts/courbd.ttf",
        "C:/Windows/Fonts/consola.ttf",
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
    """Caches (char, quantized_rgb) -> pygame.Surface for 60 FPS 1:1 blitting."""

    def __init__(self, font_size: int = FONT_SIZE, quant_step: int = 8) -> None:
        self.font = _load_bold_font(font_size)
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
# 3. Animated Dense ASCII Scene
# ---------------------------------------------------------------------------

class TulipBlueprintAnimator:
    """Renders dense, bold, 1:1 pixel-snapped ASCII art with gentle wind sway."""

    def __init__(
        self,
        image_path: str,
        cols: int = DEFAULT_COLS,
        rows: int = DEFAULT_ROWS,
        font_size: int = FONT_SIZE,
        pad_x: int = 12,
        pad_y: int = 10,
    ) -> None:
        self.cols = cols
        self.rows = rows
        self.cell_w = CELL_W
        self.cell_h = CELL_H
        self.pad_x = pad_x
        self.pad_y = pad_y

        active_mask, mat_grid, rgb_grid, lum_dense, z_grid = build_blueprint_grid(
            image_path, cols=cols, rows=rows
        )

        ar, ac = np.nonzero(active_mask)
        self.n_active = int(ar.size)
        self.r_arr = ar.astype(np.float32)
        self.c_arr = ac.astype(np.float32)
        self.mat_arr = mat_grid[ar, ac]
        self.rgb_arr = rgb_grid[ar, ac]
        self.lum_arr = lum_dense[ar, ac]
        self.z_arr = z_grid[ar, ac]

        self.base_x = self.pad_x + self.c_arr * self.cell_w
        self.base_y = self.pad_y + self.r_arr * self.cell_h

        # Anchored wind weights: bottom bundle (>85% row) anchored at 0.0
        anchor_row = 0.85 * rows
        raw_w = np.clip(1.0 - self.r_arr / anchor_row, 0.0, 1.0)
        self.wind_weight = np.where(self.r_arr > anchor_row, 0.0, raw_w ** 1.7)

        self.is_petal = self.mat_arr == MAT_PETAL
        self.is_petal_hl = self.is_petal & (self.lum_arr > 0.58)
        self.p_len = len(PETAL_CHARS)
        self.f_len = len(FOLIAGE_CHARS)

        self.base_idx = np.where(
            self.is_petal,
            np.clip(np.rint(self.lum_arr * (self.p_len - 1)).astype(np.int32), 1, self.p_len - 1),
            np.clip(np.rint(self.lum_arr * (self.f_len - 1)).astype(np.int32), 1, self.f_len - 1),
        )

        self.phase_x1 = self.c_arr * 0.035
        self.phase_x2 = self.r_arr * 0.020
        self.phase_y = self.c_arr * 0.030
        self.shimmer_phase = -self.r_arr * 0.08 + self.c_arr * 0.06

        # Sort back-to-front by z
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

    def render_to_surface(self, target_surf: pygame.Surface, t: float, ox: int = 0, oy: int = 0) -> None:
        target_surf.fill(BG_COLOR)
        if self.n_active == 0:
            return

        sway_x = (
            np.sin(t * 1.35 + self.phase_x1) * SWAY_AMP
            + np.sin(t * 2.5 + self.phase_x2) * (SWAY_AMP * 0.28)
        ) * self.wind_weight
        sway_y = np.cos(t * 1.05 + self.phase_y) * (SWAY_AMP * 0.30) * self.wind_weight

        px = np.rint(ox + self.base_x + sway_x).astype(np.int32)
        py = np.rint(oy + self.base_y + sway_y).astype(np.int32)

        pulse = np.sin(t * 2.0 + self.shimmer_phase)
        bright_mod = (1.0 + 0.05 * pulse)[:, None]
        rgb_mod = self.rgb_arr * bright_mod
        rgb_mod[self.is_petal] = np.minimum(rgb_mod[self.is_petal], PETAL_MAX_RGB[None, :])
        rgb_mod = np.clip(rgb_mod, 0.0, 255.0).astype(np.int32)

        char_shift = np.where(self.is_petal_hl, np.rint(pulse).astype(np.int32), 0)
        dyn_idx = self.base_idx + char_shift
        dyn_idx = np.where(
            self.is_petal,
            np.clip(dyn_idx, 1, self.p_len - 1),
            np.clip(dyn_idx, 1, self.f_len - 1),
        )

        get_glyph = self.glyphs.get
        p_chars = PETAL_CHARS
        f_chars = FOLIAGE_CHARS

        blit_list = [
            (
                get_glyph(p_chars[idx] if is_p else f_chars[idx], rr, gg, bb),
                (int(x), int(y)),
            )
            for x, y, idx, is_p, rr, gg, bb in zip(
                px.tolist(),
                py.tolist(),
                dyn_idx.tolist(),
                self.is_petal.tolist(),
                rgb_mod[:, 0].tolist(),
                rgb_mod[:, 1].tolist(),
                rgb_mod[:, 2].tolist(),
            )
        ]

        target_surf.blits(blit_list, doreturn=False)


# ---------------------------------------------------------------------------
# 4. Pygame-CE 1:1 Crisp Window & PNG Export
# ---------------------------------------------------------------------------

def run_app(image_path: str = "", font_size: int = FONT_SIZE) -> None:
    ref_path = resolve_reference_path(image_path)
    pygame.init()
    pygame.display.set_caption("Pink Tulip Bouquet - Dense Bold Colored ASCII Art")

    art_w = DEFAULT_COLS * CELL_W
    art_h = DEFAULT_ROWS * CELL_H
    canvas_w = art_w + 16
    canvas_h = art_h + 16

    info = pygame.display.Info()
    max_h = int(info.current_h * 0.94) if info.current_h > 0 else canvas_h
    win_w = canvas_w
    win_h = min(canvas_h, max_h)

    screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    hud_font = pygame.font.SysFont("consolas", 11) or pygame.font.Font(None, 13)

    animator = TulipBlueprintAnimator(
        ref_path, cols=DEFAULT_COLS, rows=DEFAULT_ROWS, font_size=font_size, pad_x=8, pad_y=8
    )

    clock = pygame.time.Clock()
    running = True
    paused = False
    glow_enabled = BLOOM_ENABLED
    t = 0.0
    status_msg = ""
    status_timer = 0.0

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
                    pygame.image.save(screen, "pink_tulip_cluster.png")
                    status_msg = "Saved: pink_tulip_cluster.png"
                    status_timer = 2.0

        sw, sh = screen.get_size()
        ox = (sw - canvas_w) // 2
        oy = (sh - canvas_h) // 2

        animator.render_to_surface(screen, t, ox=ox, oy=oy)

        if glow_enabled:
            bloom_small = pygame.transform.smoothscale(screen, (max(64, sw // 4), max(64, sh // 4)))
            bloom_up = pygame.transform.smoothscale(bloom_small, (sw, sh))
            bloom_up.set_alpha(BLOOM_ALPHA)
            screen.blit(bloom_up, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        fps = clock.get_fps()
        hint = f"FPS: {fps:4.1f} | [SPACE] Pause [G] Glow({'ON' if glow_enabled else 'OFF'}) [S] Save [ESC] Quit"
        if status_timer > 0.0 and status_msg:
            hint = f"{status_msg} | {hint}"
        hud = hud_font.render(hint, True, (95, 105, 125))
        screen.blit(hud, (10, sh - 18))

        pygame.display.flip()

    pygame.quit()


def save_png(output_path: str, image_path: str = "", font_size: int = FONT_SIZE) -> None:
    ref_path = resolve_reference_path(image_path)
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    canvas_w = DEFAULT_COLS * CELL_W + 16
    canvas_h = DEFAULT_ROWS * CELL_H + 16

    surf = pygame.Surface((canvas_w, canvas_h))
    animator = TulipBlueprintAnimator(
        ref_path, cols=DEFAULT_COLS, rows=DEFAULT_ROWS, font_size=font_size, pad_x=8, pad_y=8
    )
    animator.render_to_surface(surf, t=0.0, ox=0, oy=0)

    if BLOOM_ENABLED:
        bloom_small = pygame.transform.smoothscale(surf, (canvas_w // 4, canvas_h // 4))
        bloom_up = pygame.transform.smoothscale(bloom_small, (canvas_w, canvas_h))
        bloom_up.set_alpha(BLOOM_ALPHA)
        surf.blit(bloom_up, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    pygame.image.save(surf, output_path)
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Dense Bold Colored ASCII Art from tulip_referensi.jpeg")
    parser.add_argument("--ref", type=str, default="", help="Path to reference image (default: tulip_referensi.jpeg)")
    parser.add_argument("--save", type=str, default="", help="Save a 1:1 PNG frame and exit")
    parser.add_argument("--font-size", type=int, default=FONT_SIZE, help="Font size in px (default: 10)")
    args = parser.parse_args()

    if args.save:
        save_png(args.save, image_path=args.ref, font_size=args.font_size)
        print(f"Saved dense bold ASCII art to: {args.save}")
    else:
        run_app(image_path=args.ref, font_size=args.font_size)


if __name__ == "__main__":
    main()
