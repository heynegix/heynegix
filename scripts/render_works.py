"""Render transparent project title wordmark SVGs (assets/type/work-{1,2}-{dark,light}.svg)."""

from __future__ import annotations

from pathlib import Path

from svg_theme import esc, get_palette, star4_path
from svg_typography import measure_serif_width, render_serif_path

W, H = 440, 42


def render_work_title(work: dict, index: int, dark: bool) -> str:
    p = get_palette(dark)
    name = str(work.get("name", f"Project {index + 1}"))
    font_size = 26.0 if len(name) <= 16 else 22.0
    tracking = 0.8
    text_w = measure_serif_width(name, font_size, tracking)
    cx = W / 2.0

    title_svg = render_serif_path(
        name,
        font_size=font_size,
        x=cx,
        y=28.0,
        align="center",
        letter_spacing=tracking,
        fill=p["ink"],
    )

    if dark:
        accent_mark = f'<path d="{star4_path(cx + text_w / 2.0 + 12.0, 18.0, 3.4, 0.7, 1.35)}" fill="{p["accent"]}"/>'
    else:
        half = min(84.0, text_w * 0.42)
        accent_mark = f'<line x1="{cx - half:.1f}" y1="36" x2="{cx + half:.1f}" y2="36" stroke="{p["accent"]}" stroke-width="0.9" opacity="0.65"/>'

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(name)}">',
            title_svg,
            accent_mark,
            "</svg>",
        ]
    )


def generate_works(profile: dict, type_dir: Path) -> None:
    type_dir.mkdir(parents=True, exist_ok=True)
    works = profile.get("works", [])[:2]
    for idx, work in enumerate(works, start=1):
        (type_dir / f"work-{idx}-dark.svg").write_text(render_work_title(work, idx - 1, dark=True), encoding="utf-8")
        (type_dir / f"work-{idx}-light.svg").write_text(render_work_title(work, idx - 1, dark=False), encoding="utf-8")
