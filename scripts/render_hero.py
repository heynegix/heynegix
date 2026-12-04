"""Render transparent hero title SVGs (assets/hero-title-{dark,light}.svg) below the polyglot portrait."""

from __future__ import annotations

from pathlib import Path

from svg_theme import esc, get_palette, slanted_cross_path, star4_path
from svg_typography import measure_serif_width, render_serif_path

W, H = 920, 92
CX = W / 2.0

_TITLE_STARS = [
    (74, 24, 2.5, 4.3, 0.2),
    (156, 62, 3.2, 5.9, 1.1),
    (238, 28, 2.1, 7.1, 0.7),
    (684, 28, 2.2, 6.7, 1.5),
    (768, 60, 3.1, 5.3, 0.4),
    (846, 24, 2.6, 4.7, 1.9),
]


def render_hero_title(profile: dict, dark: bool) -> str:
    p = get_palette(dark)
    display_name = str(profile.get("display_name", "YOUR_NAME"))

    name_size = 50.0 if len(display_name) <= 14 else (42.0 if len(display_name) <= 19 else 34.0)
    tracking = 1.6
    text_w = measure_serif_width(display_name, name_size, tracking)
    name_y = 62.0
    line_y = 48.0
    gap = 28.0
    lx = max(64.0, CX - text_w / 2.0 - gap)
    rx = min(W - 64.0, CX + text_w / 2.0 + gap)

    name_svg = render_serif_path(
        display_name,
        font_size=name_size,
        x=CX,
        y=name_y,
        align="center",
        letter_spacing=tracking,
        fill=p["ink"],
    )

    hairlines = (
        f'<line x1="56" y1="{line_y}" x2="{lx:.1f}" y2="{line_y}" stroke="{p["hairline"]}" stroke-width="0.8"/>'
        f'<line x1="{rx:.1f}" y1="{line_y}" x2="{W - 56}" y2="{line_y}" stroke="{p["hairline"]}" stroke-width="0.8"/>'
    )

    if dark:
        css = (
            "<style>"
            "@keyframes twinkle { 0%, 100% { opacity: 0.2; transform: scale(0.85); } 50% { opacity: 0.92; transform: scale(1.12); } }"
            ".twinkle { animation: twinkle 5s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }"
            "</style>"
        )
        ornaments = [
            f'<path d="{star4_path(lx, line_y, 3.6, 0.75, 1.35)}" fill="{p["accent"]}"/>',
            f'<path d="{star4_path(rx, line_y, 3.6, 0.75, 1.35)}" fill="{p["accent"]}"/>',
        ]
        for idx, (sx, sy, sr, dur, delay) in enumerate(_TITLE_STARS):
            col = p["accent"] if idx % 2 == 0 else p["ink"]
            ornaments.append(
                f'<path class="twinkle" style="animation-duration:{dur}s;animation-delay:{delay}s" '
                f'd="{star4_path(sx, sy, sr, sr * 0.2, 1.38)}" fill="{col}"/>'
            )
    else:
        css = ""
        ornaments = [
            f'<path d="{slanted_cross_path(lx, line_y, 7.5, -22)}" stroke="{p["accent"]}" stroke-width="1.15" stroke-linecap="round"/>',
            f'<path d="{slanted_cross_path(rx, line_y, 7.5, -22)}" stroke="{p["accent"]}" stroke-width="1.15" stroke-linecap="round"/>',
            f'<path d="{slanted_cross_path(120, 28, 9.0, -22)}" stroke="{p["hairline"]}" stroke-width="1.0" stroke-linecap="round"/>',
            f'<path d="{slanted_cross_path(800, 28, 9.0, -22)}" stroke="{p["hairline"]}" stroke-width="1.0" stroke-linecap="round"/>',
        ]

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(display_name)}">',
            css,
            hairlines,
            "".join(ornaments),
            name_svg,
            "</svg>",
        ]
    )


def generate_hero_title(profile: dict, assets_dir: Path) -> None:
    (assets_dir / "hero-title-dark.svg").write_text(render_hero_title(profile, dark=True), encoding="utf-8")
    (assets_dir / "hero-title-light.svg").write_text(render_hero_title(profile, dark=False), encoding="utf-8")
