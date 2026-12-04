"""Render transparent borderless Trinary Orbital Diagram for Python, Java, and Rust."""

from __future__ import annotations

from pathlib import Path

from svg_theme import MONO_FONT, esc, get_palette, star4_path
from svg_typography import render_serif_path

W, H = 920, 162


def render_stack(profile: dict, dark: bool) -> str:
    p = get_palette(dark)
    stack = profile.get("stack", [])[:3]
    xs = [200.0, 460.0, 720.0]
    cy = 72.0
    r = 46.0
    periods = [22.0, 29.0, 37.0]

    # Single sweeping celestial arc linking the three orbital circles (passing above the center typography)
    connecting_arc = (
        f'<path d="M 110 {cy + 28} Q 460 {cy - 76} 810 {cy + 28}" '
        f'fill="none" stroke="{p["accent"] if dark else p["hairline"]}" stroke-width="0.85" opacity="{0.36 if dark else 0.90}"/>'
    )

    nodes: list[str] = []
    for idx, (item, nx) in enumerate(zip(stack, xs)):
        name = str(item.get("name", "Lang"))
        role = str(item.get("role", ""))
        circle_stroke = p["ink"] if not dark else p["hairline"]
        circle_op = "0.28" if not dark else "1.0"

        name_svg = render_serif_path(
            name,
            font_size=20.0,
            x=0.0,
            y=6.5,
            align="center",
            letter_spacing=0.6,
            fill=p["ink"],
        )

        if dark:
            orb_detail = (
                f'<g class="orb-{idx}">'
                f'  <circle cx="0" cy="0" r="{r + 7}" fill="none" stroke="{p["accent_dim"]}" stroke-width="0.6" opacity="0.55"/>'
                f'  <path d="{star4_path(r + 7, 0, 3.6, 0.75, 1.35)}" fill="{p["accent_bright"]}"/>'
                "</g>"
            )
        else:
            orb_detail = (
                f'<line x1="0" y1="{-r - 5}" x2="0" y2="{-r + 3}" stroke="{p["accent"]}" stroke-width="1.0"/>'
                f'<line x1="0" y1="{r - 3}" x2="0" y2="{r + 5}" stroke="{p["accent"]}" stroke-width="1.0"/>'
            )

        nodes.append(
            "\n".join(
                [
                    f'<g transform="translate({nx}, {cy})">',
                    f'  <circle cx="0" cy="0" r="{r}" fill="none" stroke="{circle_stroke}" stroke-width="1.0" opacity="{circle_op}"/>',
                    f'  {orb_detail}',
                    f'  {name_svg}',
                    "</g>",
                    f'<text x="{nx}" y="144" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="0.8" fill="{p["muted"]}">{esc(role)}</text>',
                ]
            )
        )

    anim_css = ""
    if dark:
        anim_css = (
            "@keyframes spinCW { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }\n"
            "@keyframes spinCCW { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }\n"
            f".orb-0 {{ animation: spinCW {periods[0]}s linear infinite; }}\n"
            f".orb-1 {{ animation: spinCCW {periods[1]}s linear infinite; }}\n"
            f".orb-2 {{ animation: spinCW {periods[2]}s linear infinite; }}\n"
        )

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Stack: Python, Java, Rust">',
            f"<style>.mono {{ font-family: {MONO_FONT}; }}\n{anim_css}</style>",
            connecting_arc,
            "".join(nodes),
            "</svg>",
        ]
    )


def generate_stack(profile: dict, assets_dir: Path) -> None:
    (assets_dir / "stack-dark.svg").write_text(render_stack(profile, dark=True), encoding="utf-8")
    (assets_dir / "stack-light.svg").write_text(render_stack(profile, dark=False), encoding="utf-8")
