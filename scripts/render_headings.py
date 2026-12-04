"""Render transparent section heading SVGs in assets/type/*-{dark,light}.svg."""

from __future__ import annotations

from pathlib import Path

from svg_theme import esc, get_palette, slanted_cross_path, star4_path
from svg_typography import measure_serif_width, render_serif_path

W, H = 920, 44

SECTIONS = [
    ("pulse", "Vital Signs"),
    ("work", "Selected Work"),
    ("stack", "Stack"),
    ("activity", "Activity"),
    ("canvas", "Shared Canvas"),
    ("find-me", "Find Me"),
]


def render_heading(title: str, dark: bool) -> str:
    p = get_palette(dark)
    font_size = 22.0
    tracking = 1.2
    text_w = measure_serif_width(title, font_size, tracking)

    cx = W / 2.0
    gap = 22.0
    lx = cx - text_w / 2.0 - gap
    rx = cx + text_w / 2.0 + gap

    title_svg = render_serif_path(
        title,
        font_size=font_size,
        x=cx,
        y=30.0,
        align="center",
        letter_spacing=tracking,
        fill=p["ink"],
    )

    if dark:
        ornaments = (
            f'<path d="{star4_path(lx, 23, 3.8, 0.8, 1.35)}" fill="{p["accent"]}" opacity="0.85"/>'
            f'<path d="{star4_path(rx, 23, 3.8, 0.8, 1.35)}" fill="{p["accent"]}" opacity="0.85"/>'
        )
    else:
        ornaments = (
            f'<path d="{slanted_cross_path(lx, 23, 7.0, -22)}" stroke="{p["accent"]}" stroke-width="1.15" stroke-linecap="round"/>'
            f'<path d="{slanted_cross_path(rx, 23, 7.0, -22)}" stroke="{p["accent"]}" stroke-width="1.15" stroke-linecap="round"/>'
        )

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(title)}">',
            f'<line x1="40" y1="23" x2="{lx - 12:.1f}" y2="23" stroke="{p["hairline"]}" stroke-width="0.75"/>',
            ornaments,
            title_svg,
            f'<line x1="{rx + 12:.1f}" y1="23" x2="{W - 40}" y2="23" stroke="{p["hairline"]}" stroke-width="0.75"/>',
            "</svg>",
        ]
    )


def generate_headings(type_dir: Path) -> None:
    type_dir.mkdir(parents=True, exist_ok=True)
    for slug, title in SECTIONS:
        (type_dir / f"{slug}-dark.svg").write_text(render_heading(title, dark=True), encoding="utf-8")
        (type_dir / f"{slug}-light.svg").write_text(render_heading(title, dark=False), encoding="utf-8")
