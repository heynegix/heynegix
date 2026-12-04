"""Render tiny transparent real-time lunar phase disc SVG (assets/moon-{dark,light}.svg)."""

from __future__ import annotations

from pathlib import Path

from astronomy import compute_moon_phase, moon_disc_svg
from svg_theme import esc, get_palette

SIZE = 44


def render_lunar_disc(dark: bool, moon: dict | None = None) -> str:
    p = get_palette(dark)
    if moon is None:
        moon = compute_moon_phase()
    phase_name = str(moon["phase_name"])
    frac = float(moon["phase_fraction"])

    lit_col = p["accent_bright"] if dark else p["accent"]
    shadow_col = p["canvas"]
    stroke_col = p["accent"] if dark else p["ink"]

    disc = moon_disc_svg(22.0, 22.0, 15.5, frac, lit_col, shadow_col, stroke_col)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" width="32" role="img" aria-label="Moon phase: {esc(phase_name)}">',
            disc,
            "</svg>",
        ]
    )


def generate_lunar(assets_dir: Path, moon: dict | None = None) -> None:
    if moon is None:
        moon = compute_moon_phase()
    (assets_dir / "moon-dark.svg").write_text(render_lunar_disc(dark=True, moon=moon), encoding="utf-8")
    (assets_dir / "moon-light.svg").write_text(render_lunar_disc(dark=False, moon=moon), encoding="utf-8")
