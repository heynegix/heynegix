"""Render minimalist transparent X monogram SVG (assets/x-{dark,light}.svg)."""

from __future__ import annotations

from pathlib import Path

from svg_theme import esc, get_palette, star4_path

SIZE = 64


def render_x_icon(profile: dict, dark: bool) -> str:
    p = get_palette(dark)
    x_handle = str(profile.get("x_handle", "YOUR_X_HANDLE")).lstrip("@")

    orbit = ""
    css = ""
    if dark:
        css = "<style>@keyframes orb { from { transform: rotate(0deg); } to { transform: rotate(360deg); } } .x-orb { animation: orb 18s linear infinite; }</style>"
        orbit = (
            '<g transform="translate(32, 32)">'
            '  <g class="x-orb">'
            f'    <path d="{star4_path(25, 0, 3.0, 0.65, 1.35)}" fill="{p["accent_bright"]}"/>'
            "  </g>"
            "</g>"
        )

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" width="48" role="img" aria-label="X @{esc(x_handle)}">',
            css,
            f'<circle cx="32" cy="32" r="25" fill="none" stroke="{p["hairline"]}" stroke-width="1.1"/>',
            orbit,
            f'<path d="M 24 24 L 40 40 M 40 24 L 33.5 30.5 M 30.5 33.5 L 24 40" stroke="{p["ink"]}" stroke-width="2.1" stroke-linecap="round"/>',
            "</svg>",
        ]
    )


def generate_signal(profile: dict, assets_dir: Path) -> None:
    (assets_dir / "x-dark.svg").write_text(render_x_icon(profile, dark=True), encoding="utf-8")
    (assets_dir / "x-light.svg").write_text(render_x_icon(profile, dark=False), encoding="utf-8")
