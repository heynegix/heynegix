"""Shared color palettes and minimal geometric SVG primitives (transparent GitHub canvas)."""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

DARK = {
    "mode": "dark",
    "canvas": "#0d1117",
    "ink": "#F0F3F8",
    "ink_soft": "#C4CCDA",
    "muted": "#7D8590",
    "hairline": "#2A313D",
    "accent": "#A9C6F5",
    "accent_bright": "#D8E7FF",
    "accent_dim": "#3B5278",
}

LIGHT = {
    "mode": "light",
    "canvas": "#ffffff",
    "ink": "#11131A",
    "ink_soft": "#333A48",
    "muted": "#656D76",
    "hairline": "#D8DEE6",
    "accent": "#3D5A80",
    "accent_bright": "#243B59",
    "accent_dim": "#9FB2CC",
}

MONO_FONT = "'Cascadia Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
SERIF_FALLBACK_FONT = "'Sorts Mill Goudy', 'Times New Roman', Georgia, serif"


def get_palette(dark: bool) -> dict[str, str]:
    return DARK if dark else LIGHT


def esc(text: str) -> str:
    return escape(str(text), {'"': "&quot;", "'": "&apos;"})


def star4_path(
    cx: float,
    cy: float,
    r_outer: float,
    r_inner: float | None = None,
    stretch_y: float = 1.35,
) -> str:
    """Return a sharp elongated 4-pointed star SVG path echoing the avatar's eye stars."""
    rx = r_outer
    ry = r_outer * stretch_y
    ri = r_inner if r_inner is not None else r_outer * 0.20
    return (
        f"M {cx:.2f} {cy - ry:.2f} "
        f"Q {cx + ri * 0.42:.2f} {cy - ri * 0.42:.2f} {cx + rx:.2f} {cy:.2f} "
        f"Q {cx + ri * 0.42:.2f} {cy + ri * 0.42:.2f} {cx:.2f} {cy + ry:.2f} "
        f"Q {cx - ri * 0.42:.2f} {cy + ri * 0.42:.2f} {cx - rx:.2f} {cy:.2f} "
        f"Q {cx - ri * 0.42:.2f} {cy - ri * 0.42:.2f} {cx:.2f} {cy - ry:.2f} Z"
    )


def slanted_cross_path(cx: float, cy: float, size: float, angle_deg: float = -22.0) -> str:
    """Return a two-stroke SVG path for the tilted cross mark on the witch hat."""
    rad = math.radians(angle_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    a1x, a1y = cx - size * 0.55 * sin_a, cy - size * 0.55 * cos_a
    a2x, a2y = cx + size * 0.55 * sin_a, cy + size * 0.55 * cos_a
    b1x, b1y = cx - size * 0.42 * cos_a, cy + size * 0.42 * sin_a
    b2x, b2y = cx + size * 0.42 * cos_a, cy - size * 0.42 * sin_a
    return f"M {a1x:.2f} {a1y:.2f} L {a2x:.2f} {a2y:.2f} M {b1x:.2f} {b1y:.2f} L {b2x:.2f} {b2y:.2f}"
